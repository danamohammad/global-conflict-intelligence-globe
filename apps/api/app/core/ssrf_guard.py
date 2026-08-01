"""SSRF protection for any URL-fetching collector code.

Rejects URLs that resolve to loopback, link-local, private ranges, or the
cloud metadata address 169.254.169.254, and enforces http/https-only schemes.
Collectors MUST call `assert_safe_url` (or `is_safe_url`) before issuing any
outbound request built from configuration or third-party content.
"""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

ALLOWED_SCHEMES = {"http", "https"}

CLOUD_METADATA_IPS = {"169.254.169.254"}


class UnsafeUrlError(ValueError):
    pass


def _is_blocked_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True  # unparsable -> treat as unsafe

    if ip_str in CLOUD_METADATA_IPS:
        return True

    return bool(
        ip.is_loopback
        or ip.is_link_local
        or ip.is_private
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def is_safe_url(url: str, resolver=None) -> bool:
    """Return True if the URL is safe to fetch.

    `resolver` is an injectable hostname->[ip,...] resolver for testing;
    defaults to socket.getaddrinfo.
    """
    try:
        parsed = urlparse(url)
    except Exception:
        return False

    if parsed.scheme not in ALLOWED_SCHEMES:
        return False
    if not parsed.hostname:
        return False

    hostname = parsed.hostname

    # If the hostname itself is a literal IP, check it directly.
    try:
        ipaddress.ip_address(hostname)
        return not _is_blocked_ip(hostname)
    except ValueError:
        pass

    resolve = resolver or (lambda h: [info[4][0] for info in socket.getaddrinfo(h, None)])
    try:
        addresses = resolve(hostname)
    except Exception:
        return False

    if not addresses:
        return False

    return all(not _is_blocked_ip(addr) for addr in addresses)


def assert_safe_url(url: str, resolver=None) -> None:
    if not is_safe_url(url, resolver=resolver):
        raise UnsafeUrlError(f"Refusing to fetch unsafe URL: {url}")
