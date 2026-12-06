"""Accepted credential-free presentation locations and operator-selected origins."""
from urllib.parse import urlsplit
from guavajam.contracts.behavior import Obligation


SITE_ORIGIN=Obligation("presentation.site-origin","optional operator-selected presentation origin",
    ("Converting the optional site-origin argument; source content does not select this value.",),
    "Accept an omitted value as None. Otherwise require whitespace-free HTTP(S) text with a hostname, "
    "no credentials, C0 control characters or backslashes, and no nonempty query or fragment. "
    "Only an empty path or a single slash is an origin. Normalize the hostname through IDNA, retain "
    "IPv6 brackets, remove a default port and retain a valid nondefault port. Conversion performs no network request.",
    (("default_ports",(("http",80),("https",443))),("allowed_paths",("","/"))))


def normalize_http_location(value):
    """Normalize a credential-free HTTP(S) presentation location without fetching it."""
    if not isinstance(value, str) or any(c.isspace() or ord(c) < 32 for c in value) or '\\' in value:
        raise ValueError('site origin must be an HTTP(S) origin without credentials, query or fragment')
    parsed = urlsplit(value)
    default_ports=dict(SITE_ORIGIN.parameter('default_ports'))
    if (parsed.scheme not in default_ports or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment):
        raise ValueError('site origin must be an HTTP(S) origin without credentials, query or fragment')
    host = parsed.hostname.encode('idna').decode('ascii')
    host = '[' + host + ']' if ':' in host else host
    port = parsed.port
    if port is not None and port != default_ports[parsed.scheme]:
        host += ':' + str(port)
    return parsed.scheme + '://' + host + parsed.path


def normalize_site_origin(value):
    """Accept an operator-selected HTTP(S) origin, never infer one from source."""
    if value is None:
        return None
    location = normalize_http_location(value)
    parsed = urlsplit(location)
    if parsed.path not in SITE_ORIGIN.parameter('allowed_paths'):
        raise ValueError('site origin must be an HTTP(S) origin without credentials, path, query or fragment')
    return parsed.scheme + '://' + parsed.netloc
