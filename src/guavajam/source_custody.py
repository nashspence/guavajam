"""Bounded recognition of native inputs that must stay outside publication custody."""
from dataclasses import dataclass
import io
import json
from pathlib import Path
import zipfile
import zlib

from .asset_policy import AssetError
from .contracts.asset import OBLIGATIONS as ASSET_OBLIGATIONS
from .contracts.source import OBLIGATIONS

MAX_ARCHIVE_BYTES = ASSET_OBLIGATIONS['asset.bytes'].parameter('maximum_bytes')
MAX_ARCHIVE_MEMBER_BYTES = MAX_ARCHIVE_BYTES
MAX_ARCHIVE_TOTAL_BYTES = ASSET_OBLIGATIONS['asset.source-budgets'].parameter('maximum_total_bytes')
MAX_ARCHIVE_MEMBERS = ASSET_OBLIGATIONS['asset.source-budgets'].parameter('maximum_references')
MAX_ARCHIVE_DEPTH = OBLIGATIONS['source.private-archives'].parameter('maximum_depth')
ARCHIVE_SIGNATURES = frozenset(bytes.fromhex(value) for value in OBLIGATIONS['source.private-archives'].parameter('zip_signatures'))
ARCHIVE_COMPRESSION = frozenset(OBLIGATIONS['source.private-archives'].parameter('compression_methods'))
JSON_MARKER_FIELD = OBLIGATIONS['source.private-json'].parameter('marker_field')
NATIVE_ARCHIVE_SCHEMA = OBLIGATIONS['source.private-json'].parameter('archive_schema')
MAPPING_FIELD = OBLIGATIONS['source.private-json'].parameter('mapping_field')
SELECTION_FIELDS = OBLIGATIONS['source.private-json'].parameter('selection_fields')
NODE_FIELDS = OBLIGATIONS['source.private-json'].parameter('node_fields')


@dataclass
class _Budget:
    members: int = 0
    expanded_bytes: int = 0


def _native_json(raw):
    try:
        data = json.loads(raw)  # Also recognizes JSON's UTF-16/32 encodings.
    except (ValueError, UnicodeError):
        return False
    except RecursionError:
        raise AssetError('JSON exceeds the native-input inspection depth') from None
    items = data if isinstance(data, list) else [data]
    for item in items:
        if not isinstance(item, dict):
            continue
        if item.get(JSON_MARKER_FIELD) == NATIVE_ARCHIVE_SCHEMA:
            return True
        if (isinstance(item.get(MAPPING_FIELD), dict) and any(field in item for field in SELECTION_FIELDS)
                and any(isinstance(node, dict) and all(field in node for field in NODE_FIELDS)
                        for node in item[MAPPING_FIELD].values())):
            return True
    return False


def _is_archive(source):
    source.seek(0)
    signature = source.read(4)
    # Keep damaged ZIP headers fail-closed; is_zipfile also finds ZIPs with stubs.
    result = signature in ARCHIVE_SIGNATURES or zipfile.is_zipfile(source)
    source.seek(0)
    return result


def _archive(source, budget, depth):
    if depth >= MAX_ARCHIVE_DEPTH:
        raise AssetError('archive exceeds native-input inspection nesting limit')
    try:
        with zipfile.ZipFile(source) as archive:
            members = archive.infolist()
            if budget.members + len(members) > MAX_ARCHIVE_MEMBERS:
                raise AssetError('archive exceeds native-input inspection member count')
            budget.members += len(members)
            for member in members:
                if member.flag_bits & 1:
                    raise AssetError('encrypted archive cannot complete native-input inspection')
                if member.compress_type not in ARCHIVE_COMPRESSION:
                    raise AssetError('unsupported archive compression cannot complete native-input inspection')
                if member.file_size > MAX_ARCHIVE_MEMBER_BYTES:
                    raise AssetError('archive member exceeds native-input inspection byte limit')
                budget.expanded_bytes += member.file_size
                if budget.expanded_bytes > MAX_ARCHIVE_TOTAL_BYTES:
                    raise AssetError('archive exceeds native-input inspection expanded-byte limit')
                with archive.open(member) as stream:
                    raw = stream.read(MAX_ARCHIVE_MEMBER_BYTES + 1)
                if len(raw) != member.file_size:
                    raise AssetError('archive member differs from its inspected size')
                if _native_json(raw):
                    return True
                nested = io.BytesIO(raw)
                if _is_archive(nested) and _archive(nested, budget, depth + 1):
                    return True
    except AssetError:
        raise
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, OSError, ValueError, zlib.error):
        # Neither paths nor contents from a private input belong in diagnostics.
        raise AssetError('archive cannot complete native-input inspection') from None
    return False


def native_path(path: Path, max_json_bytes: int):
    size = path.stat().st_size
    with path.open('rb') as stream:
        if _is_archive(stream):
            if size > MAX_ARCHIVE_BYTES:
                raise AssetError('archive exceeds native-input inspection byte limit')
            return _archive(stream, _Budget(), 0)
        raw = stream.read(max_json_bytes + 1)
    if len(raw) > max_json_bytes:
        prefix = raw.lstrip(b'\xef\xbb\xbf\xff\xfe\x00 \t\r\n')
        if path.suffix.lower() == '.json' or not prefix or prefix.startswith((b'{', b'[')):
            raise AssetError('JSON source exceeds native-input inspection byte limit')
        return False
    return _native_json(raw)


def native_conversation(raw: bytes) -> bool:
    source = io.BytesIO(raw)
    if _is_archive(source):
        if len(raw) > MAX_ARCHIVE_BYTES:
            raise AssetError('archive exceeds native-input inspection byte limit')
        return _archive(source, _Budget(), 0)
    return _native_json(raw)
