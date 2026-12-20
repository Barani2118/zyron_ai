"""The permission gate for websites. A site is scanned only when its host is on the allowed list."""
from urllib.parse import urlparse


def validate_url(value, allowed_hosts):
    """Return (clean_url, error). Exactly one of the two is None."""
    value = (value or "").strip()
    if not value:
        return None, "Enter a website URL."
    parsed = urlparse(value if "://" in value else "http://" + value)
    if parsed.scheme not in ("http", "https"):
        return None, "Only http:// and https:// addresses are supported."
    host = (parsed.hostname or "").lower()
    if not host:
        return None, "That URL has no host name."
    if parsed.username or parsed.password:
        return None, "URLs that contain a username or password are not allowed."
    try:
        parsed.port
    except ValueError:
        return None, "That URL has an invalid port number."
    if host not in [h.lower() for h in allowed_hosts]:
        return None, (f"'{host}' is not on the allowed host list. Add it to ALLOWED_HOSTS in the .env file "
                      "only if you own it or have written permission to test it.")
    return parsed._replace(fragment="").geturl(), None


def host_allowed(url, allowed_hosts):
    host = (urlparse(url).hostname or "").lower()
    return bool(host) and host in [h.lower() for h in allowed_hosts]
