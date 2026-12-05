"""The finite inert JSON encoding shared by native contract tools."""
import hashlib
import json

PROFILE = "guavajam.contract-json.v1"
MAX_DEPTH = 64


class EncodingError(ValueError):
    pass


def canonical(value):
    """UTF-8, sorted text keys, exact integers, no floating JSON numbers, one LF."""
    def check(item, depth=0):
        if depth > MAX_DEPTH:
            raise EncodingError("inert record nesting exceeds the supported profile")
        if item is None or type(item) in {str, bool, int}:
            return
        if type(item) is list:
            for child in item:
                check(child, depth + 1)
            return
        if type(item) is dict and all(type(key) is str for key in item):
            for child in item.values():
                check(child, depth + 1)
            return
        raise EncodingError("unsupported inert JSON value")
    check(value)
    try:
        return (json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")) + "\n").encode("utf-8")
    except (ValueError,UnicodeError) as exc:
        raise EncodingError("inert value cannot be encoded in the finite UTF-8 profile") from exc


def digest(raw):
    return hashlib.sha256(raw).hexdigest()



def decode(raw,*,maximum):
    """Require exact bounded canonical bytes; duplicate or ambiguous JSON is rejected."""
    if type(raw) is not bytes or type(maximum) is not int or maximum<1 or len(raw)>maximum:
        raise EncodingError("inert bytes exceed their explicit finite profile")
    try:
        value=json.loads(raw.decode("utf-8"))
        if canonical(value)!=raw:
            raise EncodingError("inert JSON bytes are not canonical")
        return value
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise EncodingError("invalid canonical inert JSON bytes") from exc
