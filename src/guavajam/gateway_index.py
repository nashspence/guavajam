"""Private, provider-neutral sidecars bind digest URLs to verified object identities."""
import json

from .asset_policy import AssetError, response_chunks, key_identity, dependency_profile
from .contracts.asset import OBLIGATIONS
from .object_store import ObjectStore, check_response, immutable_version, valid_etag, valid_version

def validate(value, key):
    declaration=OBLIGATIONS['asset.pin-record']
    digest,extension=key_identity(key)
    if not isinstance(value,dict) or set(value)!=set(declaration.parameter('fields')):
        raise AssetError('invalid asset mapping fields')
    if value['schema']!=declaration.parameter('schema') or value['sha256']!=digest or value['extension']!=extension:
        raise AssetError('asset mapping identity differs')
    version = value['version_id']
    if (version is not None and not valid_version(version)) or not valid_etag(value['etag']):
        raise AssetError('invalid pinned object identity')
    mime,recordings,small_bytes,media_bytes=dependency_profile()
    limit=media_bytes if extension in recordings else small_bytes
    if type(value['byte_count']) is not int or not 0 <= value['byte_count'] <= limit or (value['byte_count'] == 0 and extension != 'bin'):
        raise AssetError('invalid asset byte count')
    until, mode = value['retain_until'], value['retention_mode']
    if until is None:
        if mode is not None:
            raise AssetError('retention mode requires a retention time')
    elif (type(until) is not int or not 0 < until <= declaration.parameter('maximum_retain_until')
          or mode not in declaration.parameter('retention_modes') or not immutable_version(version)):
        raise AssetError('invalid asset retention commitment')
    if value['content_type'] != mime[extension]:
        raise AssetError('asset MIME differs from extension')


class Index:
    def __init__(self, store: ObjectStore):
        self.store = store

    @staticmethod
    def path(key):
        digest,extension=key_identity(key)
        return (OBLIGATIONS['asset.locator'].parameter('path_prefix').lstrip('/')+
                OBLIGATIONS['asset.pin-record'].parameter('directory')+digest+'.'+extension+'.json')

    def _load(self, key):
        item = self.store.head(self.path(key))
        if item is None:
            return None, None
        declaration=OBLIGATIONS['asset.pin-record']
        maximum=declaration.parameter('maximum_record_bytes')
        if item.content_type != declaration.parameter('record_mime') or not 0 < item.byte_count <= maximum:
            raise AssetError('invalid private asset mapping metadata')
        with self.store.read(item) as received:
            check_response(received, item)
            raw = b''.join(response_chunks(received, maximum))
        if len(raw) != item.byte_count:
            raise AssetError('truncated private asset mapping')
        try:
            value = json.loads(raw)
        except (ValueError, TypeError):
            raise AssetError('invalid private asset mapping') from None
        validate(value, key)
        if value['retain_until'] and (not item.retain_until or item.retain_until < value['retain_until']
                                      or item.retention_mode != value['retention_mode']):
            raise AssetError('private mapping retention differs from its pinned commitment')
        return value, item

    def get(self, key):
        return self._load(key)[0]

    def put(self, key, value):
        validate(value, key)
        previous, observed = self._load(key)
        if previous:
            if any(previous[k] != value[k] for k in OBLIGATIONS['asset.pin-custody'].parameter('immutable_fields')):
                raise AssetError('digest URL is pinned to another object; investigate instead of replacing it')
            if previous['retain_until'] and (not value['retain_until'] or value['retain_until'] < previous['retain_until']
                                            or value['retention_mode'] != previous['retention_mode']):
                raise AssetError('never weaken an existing retention commitment')
        if previous == value:
            return
        raw = (json.dumps(value, sort_keys=True) + '\n').encode()
        # Apply the sidecar's lock atomically with the PUT, not after publication
        # of a mapping that claims retention. Readback is mandatory in the store.
        declaration=OBLIGATIONS['asset.pin-record']
        if len(raw)>declaration.parameter('maximum_record_bytes'):raise AssetError('private asset mapping exceeds byte bound')
        self.store.upload(self.path(key), raw, declaration.parameter('record_mime'),
                          cache_control=OBLIGATIONS['asset.pin-custody'].parameter('cache_control'),
                          previous=observed, create_only=observed is None,
                          retention_mode=value['retention_mode'], retain_until=value['retain_until'])
        if self.get(key) != value:
            raise AssetError('asset mapping readback differs')
