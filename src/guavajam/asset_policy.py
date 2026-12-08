"""Shared offline asset policy and bounded, DNS-pinned HTTPS resolution."""

from __future__ import annotations

import hashlib
import http.client
import io
import ipaddress
import json
import re
import queue
import threading
import socket
import ssl
import time
import warnings
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .contracts.asset import OBLIGATIONS

MAX_BYTES = OBLIGATIONS['asset.bytes'].parameter('maximum_bytes')
MAX_ASSETS = OBLIGATIONS['asset.source-budgets'].parameter('maximum_references')
MAX_TOTAL_BYTES = OBLIGATIONS['asset.source-budgets'].parameter('maximum_total_bytes')
TIMEOUT = OBLIGATIONS['asset.delivery'].parameter('timeout_seconds')
MIME = dict(OBLIGATIONS['asset.image-types'].parameter('mime_types'))
ASSET_PATH = re.compile(re.escape(OBLIGATIONS['asset.locator'].parameter('path_prefix')) +
    r"([0-9a-f]{64})\.(" + '|'.join(map(re.escape,OBLIGATIONS['asset.locator'].parameter('extensions'))) + r")\Z")
HOST = re.compile(OBLIGATIONS['asset.origin'].parameter('host_pattern'))


class AssetError(ValueError):
    pass



def key_identity(key: str) -> tuple[str,str]:
    """Parse the same exact native asset identity used by source locators."""
    locator=OBLIGATIONS['asset.locator']
    pattern=(re.escape(locator.parameter('path_prefix').lstrip('/'))+r'([0-9a-f]{64})\.('+
             '|'.join(map(re.escape,locator.parameter('extensions')))+r')\Z')
    match=re.fullmatch(pattern,key) if isinstance(key,str) else None
    if match is None:raise AssetError('invalid asset key')
    return match[1],match[2]


def dependency_profile():
    """One native MIME and byte profile for preserving source dependencies."""
    from .contracts.media import OBLIGATIONS as MEDIA_OBLIGATIONS
    mime = {**dict(OBLIGATIONS['asset.image-types'].parameter('mime_types')),
            **dict(MEDIA_OBLIGATIONS['media.delivery'].parameter('mime_types')),
            'bin': OBLIGATIONS['asset.opaque-download'].parameter('mime_type')}
    recordings = set(MEDIA_OBLIGATIONS['media.audio'].parameter('source_extensions') +
                     MEDIA_OBLIGATIONS['media.video'].parameter('source_extensions'))
    return (mime, recordings, OBLIGATIONS['asset.bytes'].parameter('maximum_bytes'),
            MEDIA_OBLIGATIONS['media.budgets'].parameter('maximum_media_bytes'))


@dataclass(frozen=True)
class AssetPolicy:
    origin: str

    def __post_init__(self):
        # Require one canonical spelling, with no port, userinfo, IDN or path.
        if not isinstance(self.origin, str) or not self.origin.startswith("https://") or not HOST.fullmatch(self.origin[8:]):
            raise AssetError("asset origin must be a canonical HTTPS DNS origin without a path or port")

    def parse(self, target: str) -> tuple[str, str]:
        # Compare the ENTIRE parsed Markdown destination, without URL normalization.
        # Thus empty ?, #, percent escapes, backslashes and authority tricks all fail.
        prefix = self.origin + "/"
        if not target.startswith(prefix):
            raise AssetError("unsupported/external URI: asset must use the approved asset origin")
        match = ASSET_PATH.fullmatch(target[len(self.origin):])
        if not match:
            raise AssetError("asset URL requires exact /sha256/<64 lowercase hex>.<approved image extension or bin>")
        return match[1], match[2]

    def manages(self, target: str) -> bool:
        try:
            return urlsplit(target).hostname == self.origin[8:]
        except ValueError:
            return target.startswith(self.origin)

    def parse_image(self, target: str) -> tuple[str, str]:
        digest, extension = self.parse(target)
        if extension not in MIME:
            raise AssetError('only validated image types may be rendered inline')
        return digest, extension


def load_policy(root: Path) -> AssetPolicy | None:
    path = root / "content" / "asset-policy.json"
    if not path.exists():
        return None  # Sources without remote assets do not require an asset policy.
    if path.is_symlink() or path.resolve() != path.absolute():
        raise AssetError("content/asset-policy.json must not be a symlink")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise AssetError("cannot read content/asset-policy.json") from exc
    if not isinstance(data, dict) or set(data) != set(OBLIGATIONS['asset.origin'].parameter('fields')):
        raise AssetError("content/asset-policy.json must contain only origin")
    return AssetPolicy(data["origin"])


def svg_errors(raw: bytes) -> list[str]:
    # Decode first: byte searches alone miss UTF-16 DTDs/entities.
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return ["SVG must use UTF-8"]
    if re.search(r"<!DOCTYPE|<!ENTITY|<\?(?!xml\s)", text, re.I):
        return ["SVG DTD, entity declarations and processing instructions prohibited"]
    try:
        root = ET.fromstring(text)
    except (ET.ParseError, ValueError):
        return ["invalid SVG XML"]
    namespace = OBLIGATIONS['asset.passive-svg'].parameter('namespace')
    allowed = OBLIGATIONS['asset.passive-svg'].parameter('elements')
    errors = []
    if root.tag != namespace + "svg":
        errors.append("SVG root must be SVG namespace <svg>")
    for node in root.iter():
        if node.tag not in {namespace + name for name in allowed}:
            errors.append("SVG element is not permitted by the passive asset profile")
        for key, value in node.attrib.items():
            name = key.split("}")[-1].lower()
            if (name.startswith("on") or name in OBLIGATIONS['asset.passive-svg'].parameter('forbidden_attributes')
                    or (key.startswith("{") and key not in OBLIGATIONS['asset.passive-svg'].parameter('xml_attributes'))
                    or re.search(r"url\s*\(|@import|expression\s*\(", value, re.I)
                    or "\\" in value):
                errors.append("SVG attribute is not permitted by the passive asset profile")
    return sorted(set(errors))


def verify_bytes(raw: bytes, extension: str, content_type: str) -> str:
    if extension == 'bin':
        if len(raw) > MAX_BYTES:
            raise AssetError('asset exceeds 10 MiB limit')
        from .source_custody import native_conversation
        if native_conversation(raw):
            raise AssetError('native conversation JSON and archives are private import inputs, not publication assets')
        return OBLIGATIONS['asset.opaque-download'].parameter('mime_type')
    if not raw or len(raw) > MAX_BYTES:
        raise AssetError("asset is empty or exceeds 10 MiB limit")
    expected = MIME.get(extension)
    if expected is None or content_type.split(";", 1)[0].strip().lower() != expected:
        raise AssetError("asset response MIME type does not match extension")
    if extension == "svg":
        errors = svg_errors(raw)
        if errors:
            raise AssetError("; ".join(errors))
    else:
        from PIL import Image
        raster_format = dict(OBLIGATIONS['asset.image-types'].parameter('raster_formats'))[extension]
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(raw), formats=[raster_format]) as image:
                    if image.format != raster_format:
                        raise AssetError("actual image type does not match extension")
                    if image.width * image.height > OBLIGATIONS['asset.image-types'].parameter('maximum_pixels'):
                        raise AssetError("image exceeds 40 million pixel limit")
                    if getattr(image, "n_frames", 1) != OBLIGATIONS['asset.image-types'].parameter('frames'):
                        raise AssetError("animated images are not supported")
                    image.verify()
                # verify() alone does not necessarily decompress pixel data.
                with Image.open(io.BytesIO(raw), formats=[raster_format]) as image:
                    image.load()
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError,
                Image.DecompressionBombWarning) as exc:
            raise AssetError("invalid or unsafe raster image") from exc
    return expected


def public_addresses(host: str) -> list[str]:
    result = queue.Queue(maxsize=1)
    def resolve():
        try:
            result.put(socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM))
        except OSError as exc:
            result.put(exc)
    # getaddrinfo has no Python socket timeout; bound DNS separately.
    threading.Thread(target=resolve, daemon=True).start()
    try:
        records = result.get(timeout=TIMEOUT)
    except queue.Empty as exc:
        raise AssetError("asset origin DNS lookup timed out") from exc
    if isinstance(records, OSError):
        raise AssetError("asset origin DNS lookup failed") from records
    addresses = sorted({record[4][0] for record in records})
    from .asset_network import allowed_networks
    networks = allowed_networks(host)
    if not addresses or any(not ipaddress.ip_address(address).is_global
                            and not any(ipaddress.ip_address(address) in network for network in networks)
                            for address in addresses):
        raise AssetError("asset origin must resolve exclusively to public or explicitly authorized addresses")
    return addresses


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    """Connect only to prevalidated IPs, retaining TLS hostname/SNI verification."""

    def __init__(self, host: str, addresses: list[str], timeout: float):
        super().__init__(host, timeout=timeout, context=ssl.create_default_context())
        self.addresses = addresses

    def connect(self):
        # No second hostname resolution: prevent DNS rebinding between check/use.
        last_error = None
        deadline = time.monotonic() + self.timeout
        for address in self.addresses:
            raw = None
            try:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                raw = socket.create_connection((address, 443), timeout=remaining)
                raw.settimeout(max(0.001, deadline - time.monotonic()))
                self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
                self.transport = self.sock
                return
            except OSError as exc:
                last_error = exc
                if raw is not None:
                    raw.close()
        raise AssetError("cannot establish verified TLS connection to asset origin") from last_error


@contextmanager
def public_response(url: str, accept: str, *, timeout=TIMEOUT, method="GET", range_value=None):
    """One unauthenticated HTTPS GET with DNS pinning, a deadline and no redirects."""
    parsed = urlsplit(url)
    host = parsed.hostname
    if (parsed.scheme != "https" or host is None or not HOST.fullmatch(host)
            or parsed.netloc != host or parsed.fragment or parsed.query):
        raise AssetError("public URL requires a canonical HTTPS host and path")
    deadline = time.monotonic() + timeout
    addresses = public_addresses(host)
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise AssetError("public download deadline exceeded")
    connection = PinnedHTTPSConnection(host, addresses, remaining)
    def abort():
        transport = getattr(connection, "transport", None)
        if transport is not None:
            try:
                transport.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            transport.close()
    watchdog = threading.Timer(remaining, abort)
    watchdog.daemon = True
    watchdog.start()
    try:
        if range_value is not None and not re.fullmatch(r'bytes=(?:[0-9]+-[0-9]*|-[1-9][0-9]*)',range_value):raise AssetError('invalid internal range request')
        connection.request(method, parsed.path or "/", headers={
            "Accept": accept, "Accept-Encoding": OBLIGATIONS['asset.delivery'].parameter('content_encoding'), "User-Agent": "GuavaJam-source-verifier/1", **({"Range":range_value} if range_value else {})})
        yield connection.getresponse()
        if time.monotonic() >= deadline:
            raise AssetError("public download deadline exceeded")
    except (OSError, http.client.HTTPException) as exc:
        raise AssetError(f"public download failed at {url}") from exc
    finally:
        watchdog.cancel()
        connection.close()


def response_chunks(response, limit):
    if response.getheader("Content-Encoding", OBLIGATIONS['asset.delivery'].parameter('content_encoding')).lower() != OBLIGATIONS['asset.delivery'].parameter('content_encoding'):
        raise AssetError("encoded response prohibited")
    length = response.getheader("Content-Length")
    if length is not None and (not re.fullmatch(r"[0-9]+", length) or int(length) > limit):
        raise AssetError("invalid or oversized Content-Length")
    size = 0
    while chunk := response.read1(min(OBLIGATIONS['asset.delivery'].parameter('maximum_chunk_bytes'), limit + 1 - size)):
        size += len(chunk)
        if size > limit:
            raise AssetError("download exceeds size limit")
        yield chunk
    if length is not None and size != int(length):
        raise AssetError("response is truncated")


def fetch_asset(policy: AssetPolicy, url: str, *, response_factory=public_response) -> tuple[bytes, str]:
    digest, extension = policy.parse(url)
    with response_factory(url, MIME.get(extension, OBLIGATIONS['asset.opaque-download'].parameter('mime_type'))) as response:
        if response.status != OBLIGATIONS['asset.delivery'].parameter('success_status'):
            raise AssetError(f"asset fetch requires HTTP 200 (received {response.status}); redirects prohibited")
        raw = b"".join(response_chunks(response, MAX_BYTES))
        if hashlib.sha256(raw).hexdigest() != digest:
            raise AssetError("asset SHA-256 does not match URL")
        media_type = verify_bytes(raw, extension, response.getheader("Content-Type", ""))
        if extension == 'bin' and (
                response.getheader('Content-Type','').partition(';')[0].strip().lower() != media_type
                or response.getheader('Content-Disposition','').partition(';')[0].strip().lower() != OBLIGATIONS['asset.opaque-download'].parameter('disposition')
                or response.getheader('X-Content-Type-Options','').lower() != OBLIGATIONS['asset.opaque-download'].parameter('content_type_options')):
            raise AssetError('opaque asset requires octet-stream, attachment and nosniff headers')
        return raw, media_type


