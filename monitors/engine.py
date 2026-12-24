import http.client
import socket
import ssl
import time

from django.db import transaction
from .models import Monitor, Check, Incident
from .alerts import evaluate
from .security import resolve_target, connected_socket


def probe(url):
    u, host, port, address = resolve_target(url)
    if u.scheme == "https":
        conn = http.client.HTTPSConnection(host, port, timeout=8, context=ssl.create_default_context())
    else:
        conn = http.client.HTTPConnection(host, port, timeout=8)

    # Keep the original hostname for TLS SNI, certificate verification and Host.
    # Connect to the already validated numeric socket address only.
    conn._create_connection = lambda _address, timeout=8, source_address=None: connected_socket(address, timeout)
    try:
        path = (u.path or "/") + ("?" + u.query if u.query else "")
        conn.request("GET", path, headers={"User-Agent": "StackPulse/1.0"})
        # Only inspect response headers. We never follow redirects or read the body.
        return conn.getresponse().status
    finally:
        conn.close()


def run_check(monitor):
    start = time.perf_counter()
    code = None
    error = ""
    try:
        code = probe(monitor.url)
    except ssl.SSLCertVerificationError:
        error = "SSL certificate verification failed."
    except ssl.SSLError:
        error = "SSL/TLS connection failed."
    except TimeoutError:
        error = "Request timed out."
    except socket.gaierror:
        error = "DNS resolution failed."
    except ValueError as exc:
        # URL policy errors are controlled. Avoid storing arbitrary exception data.
        if str(exc).startswith(("Use a public HTTP(S)", "Destination blocked:", "No public address", "This hostname is not in")):
            error = str(exc)
        else:
            error = "Invalid URL or request."
    except (OSError, http.client.HTTPException, UnicodeError):
        error = "Network or HTTP connection failed."
    elapsed = round((time.perf_counter() - start) * 1000, 2)
    ok = code == monitor.expected_status
    if not ok and not error:
        error = f"Unexpected HTTP status {code}"

    with transaction.atomic():
        m = Monitor.objects.select_for_update().filter(pk=monitor.pk).first()
        if not m or not m.active:
            return
        # A monitor may have been edited, paused or checked while the probe ran.
        if (m.url, m.expected_status, m.last_checked) != (
            monitor.url, monitor.expected_status, monitor.last_checked
        ):
            return
        result = Check.objects.create(
            monitor=m, status_code=code, response_ms=elapsed,
            success=ok, error=error[:250],
        )
        m.last_checked = result.checked_at
        m.save(update_fields=["last_checked"])
        if ok:
            m.incidents.filter(recovered__isnull=True).update(recovered=result.checked_at)
        elif not m.incidents.filter(recovered__isnull=True).exists():
            Incident.objects.create(monitor=m, started=result.checked_at, reason=error[:250])
        evaluate(m, result)
    monitor.last_checked = result.checked_at
    return result
