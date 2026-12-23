# Connect directly to a validated public IP; do not follow redirects.
import socket, ssl, ipaddress, http.client, time
from urllib.parse import urlsplit
from django.db import transaction
from django.utils import timezone
from .models import Monitor, Check, Incident
from .alerts import evaluate

def target(url):
    u = urlsplit(url)
    if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.fragment:
        raise ValueError('Use a public HTTP(S) URL without credentials or fragments.')
    port = u.port or (443 if u.scheme == 'https' else 80)
    if port != (443 if u.scheme == 'https' else 80): raise ValueError('Only standard HTTP(S) ports are allowed.')
    host = u.hostname.encode('idna').decode('ascii')
    ips = [x[4][0] for x in socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)]
    if not ips or any(not ipaddress.ip_address(ip).is_global or ipaddress.ip_address(ip).is_multicast for ip in ips):
        raise ValueError('Only public unicast addresses are allowed.')
    return u, host, port, ips[0]

def probe(url):
    u, host, port, ip = target(url)
    conn = http.client.HTTPSConnection(host,port,timeout=8,context=ssl.create_default_context()) if u.scheme=='https' else http.client.HTTPConnection(host,port,timeout=8)
    conn._create_connection = lambda address, timeout, source_address: socket.create_connection((ip,port),timeout,source_address)
    try:
        conn.request('GET', (u.path or '/') + ('?'+u.query if u.query else ''),headers={'User-Agent':'StackPulse/1.0'})
        return conn.getresponse().status
    finally: conn.close()

def run_check(monitor):
    start=time.perf_counter(); code=None; error=''
    try: code=probe(monitor.url)
    except (OSError, ValueError, http.client.HTTPException) as exc: error=str(exc)[:250]
    ok=code==monitor.expected_status
    if not ok and not error: error=f'Unexpected HTTP status {code}'
    with transaction.atomic():
        m=Monitor.objects.select_for_update().get(pk=monitor.pk)
        if not m.active: return
        result=Check.objects.create(monitor=m,status_code=code,response_ms=round((time.perf_counter()-start)*1000,2),success=ok,error=error)
        m.last_checked=result.checked_at; m.save(update_fields=['last_checked'])
        if ok: m.incidents.filter(recovered__isnull=True).update(recovered=result.checked_at)
        elif not m.incidents.filter(recovered__isnull=True).exists(): Incident.objects.create(monitor=m,started=result.checked_at,reason=error)
        evaluate(m, result)
    return result
