"""Explicit per-release schema associations, separate from intrinsic schema facts."""
import re

DIRECTIONS = frozenset({'accepted-input', 'emitted-output'})
MAX_ASSOCIATIONS = 4096


def validate(value):
    """Validate inert record framing without importing or resolving schema resources."""
    if type(value) is not list or len(value) > MAX_ASSOCIATIONS:
        raise ValueError('schema usage must be a bounded explicit association list')
    identities = []
    for item in value:
        if (type(item) is not dict or item.keys() != {'component', 'root', 'directions'}
                or type(item['component']) is not str
                or re.fullmatch(r'[a-z][a-z0-9-]*', item['component']) is None
                or type(item['root']) is not str or not item['root'] or len(item['root'].encode('utf-8')) > 8192
                or any(ord(char) < 32 for char in item['root'])
                or type(item['directions']) is not list or not 1 <= len(item['directions']) <= len(DIRECTIONS)
                or any(type(direction) is not str or direction not in DIRECTIONS for direction in item['directions'])
                or item['directions'] != sorted(set(item['directions']))):
            raise ValueError('unsupported schema usage association')
        identities.append((item['component'], item['root']))
    if identities != sorted(set(identities)):
        raise ValueError('schema usage associations must have unique ordered owners')
    return value


def select(native, value):
    """Every selected schema needs its own explicit use, including unchanged schemas."""
    validate(value)
    result = {(item['component'], item['root']): tuple(item['directions']) for item in value}
    expected = {(name, contract['root']) for name, component in native['components'].items()
                for contract in component['native'] if contract['profile'] == 'guavajam.json-schema.v1'}
    if result.keys() != expected:
        raise ValueError('schema usage has missing or unowned native subjects')
    return result
