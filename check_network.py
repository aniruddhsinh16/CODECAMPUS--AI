"""Check Gemini API DNS and TCP reachability without reading API credentials."""
import os
import socket
import urllib.parse
import urllib.request

HOST = "generativelanguage.googleapis.com"
PORT = 443


def safe_proxy_endpoint(value):
    """Return only the proxy scheme, host, and port; never return user info."""
    if not value:
        return "configured"
    candidate = value.strip()
    if "://" not in candidate:
        candidate = "//" + candidate
    try:
        parsed = urllib.parse.urlsplit(candidate)
        host = parsed.hostname
        port = parsed.port
        if not host:
            return "configured (endpoint format not recognized; details hidden)"
        endpoint = host if port is None else f"{host}:{port}"
        scheme = parsed.scheme or "proxy"
        credentials = "; credentials hidden" if parsed.username or parsed.password else ""
        return f"{scheme}://{endpoint}{credentials}"
    except ValueError:
        return "configured (endpoint format not recognized; details hidden)"


def check_proxy_settings():
    names = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
             "http_proxy", "https_proxy", "all_proxy", "no_proxy")
    seen = set()
    print("Proxy environment settings:")
    for name in names:
        value = os.environ.get(name)
        if value:
            print(f"  {name}: {safe_proxy_endpoint(value) if 'proxy' in name.lower() and 'no_proxy' not in name.lower() else 'configured (details hidden)'}")
            seen.add(name.lower())
    try:
        proxies = urllib.request.getproxies()
    except Exception as exc:
        print(f"  System proxy lookup failed ({type(exc).__name__}); details hidden")
        proxies = {}
    for name, value in proxies.items():
        if name.lower() not in seen:
            print(f"  system {name}: {safe_proxy_endpoint(value)}")
    if not seen and not proxies:
        print("  No proxy settings detected by Python.")


def check_dns():
    print(f"DNS lookup for {HOST}:")
    try:
        results = socket.getaddrinfo(HOST, PORT, type=socket.SOCK_STREAM)
        addresses = sorted({item[4][0] for item in results})
        print("  Resolved addresses:", ", ".join(addresses))
        return True
    except OSError as exc:
        print(f"  Failed ({type(exc).__name__}: {exc})")
        return False


def check_tcp():
    print(f"TCP connection to {HOST}:{PORT}:")
    try:
        with socket.create_connection((HOST, PORT), timeout=8):
            print("  Connected successfully.")
            return True
    except OSError as exc:
        print(f"  Failed ({type(exc).__name__}: {exc})")
        return False


if __name__ == "__main__":
    check_proxy_settings()
    dns_ok = check_dns()
    tcp_ok = check_tcp()
    print("Summary:", "DNS ok" if dns_ok else "DNS failed", ";",
          "TCP 443 ok" if tcp_ok else "TCP 443 failed")
