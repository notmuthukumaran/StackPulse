"""Shared URL policy for forms, API and the monitoring worker.

Only public HTTP(S) destinations are allowed. Resolve and validate every
address at check time, then connect directly to a validated socket address.
"""
import ipaddress
import re
import socket
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError

PUBLIC_ONLY = "Use a public HTTP(S) URL on port 80 (HTTP) or 443 (HTTPS), without credentials or fragments."
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z", re.ASCII)
LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".home.arpa", ".onion", ".test", ".invalid")
# Reject transition mechanisms that may encode a destination in an IPv6 address.
TRANSITION_NETWORKS = tuple(ipaddress.ip_network(n) for n in (
    "64:ff9b::/96", "64:ff9b:1::/48", "2002::/16", "2001::/32"
))


def public_address(value):
    try:
        if "%" in value:  # IPv6 scope identifiers are not permitted.
            return False
        ip = ipaddress.ip_address(value)
        if not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_link_local or ip.is_loopback:
            return False
        if ip.version == 6 and (
            ip.ipv4_mapped is not None or any(ip in n for n in TRANSITION_NETWORKS)
        ):
            return False
        return True
    except ValueError:
        return False


def parse_target(value):
    """Validate the URL and normalize the hostname without making a DNS request."""
    if not isinstance(value, str) or any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value) or "\\" in value:
        raise ValueError(PUBLIC_ONLY)
    try:
        u = urlsplit(value)
        if u.scheme not in ("http", "https") or not u.hostname or "@" in u.netloc or "%" in u.netloc or "#" in value:
            raise ValueError(PUBLIC_ONLY)
        standard = 443 if u.scheme == "https" else 80
        port = standard if u.port is None else u.port
        if port != standard:
            raise ValueError(PUBLIC_ONLY)
        host = u.hostname.rstrip(".").encode("idna").decode("ascii").lower()
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if "." not in host or len(host) > 253 or not all(LABEL.fullmatch(label) for label in host.split(".")) or host.rsplit(".", 1)[-1].isdigit():
                raise ValueError(PUBLIC_ONLY)
            if host.endswith(LOCAL_SUFFIXES):
                raise ValueError(PUBLIC_ONLY)
        else:
            if not public_address(host):
                raise ValueError(PUBLIC_ONLY)
        if settings.MONITOR_RESTRICT_HOSTS and host not in settings.MONITOR_ALLOWED_HOSTS:
            raise ValueError("This hostname is not in the administrator's monitoring allowlist.")
        return u, host, port
    except (ValueError, UnicodeError) as exc:
        if str(exc) == "This hostname is not in the administrator's monitoring allowlist.":
            raise
        raise ValueError(PUBLIC_ONLY) from None


def validate_monitor_url(value):
    try:
        parse_target(value)
    except ValueError as exc:
        raise ValidationError(str(exc)) from None


def resolve_target(value):
    """Resolve both address families and reject the entire answer if any IP is unsafe."""
    u, host, port = parse_target(value)
    addresses = socket.getaddrinfo(host, port, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM)
    if not addresses:
        raise ValueError("No public address resolved for this hostname.")
    for family, kind, protocol, _, sockaddr in addresses:
        if family not in (socket.AF_INET, socket.AF_INET6) or not public_address(sockaddr[0]) or sockaddr[1] != port:
            raise ValueError("Destination blocked: DNS resolved to a non-public address.")
        if family == socket.AF_INET6 and sockaddr[3]:
            raise ValueError("Destination blocked: scoped IPv6 address.")
    return u, host, port, addresses[0]


def connected_socket(address_info, timeout):
    """Use the validated numeric socket address; never resolve the hostname again."""
    family, kind, protocol, _, sockaddr = address_info
    sock = socket.socket(family, kind, protocol)
    try:
        sock.settimeout(timeout)
        sock.connect(sockaddr)
        return sock
    except BaseException:
        sock.close()
        raise


def template_policy(request):
    return {"allow_public_signup": settings.ALLOW_PUBLIC_SIGNUP}
