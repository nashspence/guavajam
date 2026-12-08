"""Release verified assets only for an externally trusted edition on remote publication tip.

Private pins do not authorize delivery. Public eligibility and object identity
are monotonic; retention may only extend. Records are written by a separately privileged
operator, never a PR job or the optional view. Missing records deny delivery.
Multiple object writes are intentionally not a distributed transaction: retry
reconciles exact records and public delivery without signing another edition.
"""
from .contracts.cli import asset_release as argument_parser
from pathlib import Path
import json
import re
import sys
import subprocess

from .asset_policy import AssetError, AssetPolicy, response_chunks, key_identity
from .contracts.asset import OBLIGATIONS
from .asset_storage import S3, credentials
from .gateway_index import validate as validate_pin
from .object_store import check_response
from .publication_protocol import discover, oid, resolve, run
from .publication_ref import PUBLICATION_REF
from .publication_commit import verify
from .prepare_publication import prepare


class Releases:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def path(key):
        digest,extension=key_identity(key)
        return (OBLIGATIONS['asset.release-record'].parameter('directory')+
                OBLIGATIONS['asset.locator'].parameter('path_prefix').lstrip('/')+digest+'.'+extension+'.json')

    def _load(self, key):
        item = self.store.head(self.path(key))
        if item is None:
            return None, None
        record=OBLIGATIONS['asset.pin-record']
        declaration=OBLIGATIONS['asset.release-record']
        maximum=record.parameter('maximum_record_bytes')
        if item.content_type != record.parameter('record_mime') or not 0 < item.byte_count <= maximum:
            raise AssetError('invalid release record metadata')
        with self.store.read(item) as received:
            check_response(received, item)
            raw = b''.join(response_chunks(received, maximum))
        if len(raw)!=item.byte_count:raise AssetError('truncated release record')
        from .publication_protocol import _json
        value = _json(raw)
        if (not isinstance(value, dict) or set(value) != set(declaration.parameter('fields'))
                or value['schema'] != declaration.parameter('schema')):
            raise AssetError('invalid release record')
        oid(value['publication'])
        AssetPolicy(value['origin'])
        validate_pin(value['asset'], key)
        pin = value['asset']
        if pin['retain_until'] and (not item.retain_until or item.retain_until < pin['retain_until']
                                  or item.retention_mode != pin['retention_mode']):
            raise AssetError('release record retention differs')
        return value, item

    def get(self, key):
        return self._load(key)[0]

    @staticmethod
    def _compatible(key, mapping, origin, previous):
        """Already released bytes may be reused, never reassigned to a new version."""
        AssetPolicy(origin)
        validate_pin(mapping, key)
        if previous:
            if previous['origin'] != origin:
                raise AssetError('release origin differs from the existing delivery authority')
            old = previous['asset']
            immutable = OBLIGATIONS['asset.pin-custody'].parameter('immutable_fields')
            if any(old[field] != mapping[field] for field in immutable):
                raise AssetError('released URL already identifies another object')
            if old['retain_until'] and (not mapping['retain_until'] or mapping['retain_until'] < old['retain_until']
                                        or mapping['retention_mode'] != old['retention_mode']):
                raise AssetError('cannot weaken a released retention commitment')
        return previous

    def check(self, key, mapping, origin):
        return self._compatible(key, mapping, origin, self.get(key))

    def put(self, key, mapping, publication, origin):
        oid(publication)
        previous, observed = self._load(key)
        self._compatible(key, mapping, origin, previous)
        if previous and previous['asset'] == mapping:
            return False
        # Only a retention extension may update an existing record. Preserve
        # its original issuing authority and exact byte/version identity.
        authority = previous['publication'] if previous else publication
        value = {'schema': OBLIGATIONS['asset.release-record'].parameter('schema'), 'publication': authority, 'origin': origin, 'asset': mapping}
        raw = (json.dumps(value, sort_keys=True) + '\n').encode()
        record=OBLIGATIONS['asset.pin-record']
        if len(raw)>record.parameter('maximum_record_bytes'):raise AssetError('release record exceeds byte bound')
        self.store.upload(self.path(key), raw, record.parameter('record_mime'),
                          cache_control=OBLIGATIONS['asset.pin-custody'].parameter('cache_control'),
                          previous=observed, create_only=observed is None,
                          retention_mode=mapping['retention_mode'], retain_until=mapping['retain_until'])
        if self.get(key) != value:
            raise AssetError('release record readback differs')
        return True


def remote_publication(repo, expected, remote='origin'):
    """Fetch only the operator-configured remote publication tip; never trust a PR's HEAD."""
    oid(expected)
    if not isinstance(remote, str) or not re.fullmatch(OBLIGATIONS['asset.release-authorization'].parameter('remote_name_pattern'), remote):
        raise AssetError('use an operator-configured remote name')
    ref = OBLIGATIONS['asset.release-authorization'].parameter('tracking_ref')
    run(repo, '-c', 'protocol.ext.allow=never', '-c', 'fetch.fsckObjects=true',
        'fetch', '--no-tags', '--no-write-fetch-head', '--no-recurse-submodules',
        remote, PUBLICATION_REF + ':' + ref, limit=65536)
    tip = resolve(repo, ref)
    if tip != expected:
        raise AssetError('remote publication tip differs from the reviewed release tip; retry against its exact tip')
    return tip


def _release_result(revision,tip,count,applied):
    declaration=OBLIGATIONS['asset.release-authorization']
    values={'schema':declaration.parameter('schema'),'revision':revision,'publication_tip':tip,
            'assets':count,'applied':applied,'public_delivery_verified':applied}
    return {name:values[name] for name in declaration.parameter('fields')}


def release(repo, revision, expected_tip, *, store, release_store, fingerprints=(), allowed_signers=None,
            remote='origin', apply=False, require_retention=False):
    repo = Path(repo).resolve(strict=True)
    oid(revision)
    tip = remote_publication(repo, expected_tip, remote)
    trust = {'fingerprints': fingerprints, 'allowed_signers': allowed_signers}
    # Only a content-changing commit on accepted first-parent publication history
    # qualifies. Source programs, hooks and filters never run.
    catalog, _ = discover(repo, ref=tip, **trust)
    if revision not in {edition['revision'] for edition in catalog['editions']}:
        raise AssetError('release revision is not an edition on accepted first-parent publication history')
    prepared = prepare(repo, revision, store=store, require_retention=require_retention)
    releases = Releases(release_store)
    origin = prepared['asset_origin']
    mappings = {item['key']: {k: v for k, v in item.items() if k != 'key'} for item in prepared['assets']}
    for key, mapping in mappings.items():
        releases.check(key, mapping, origin)
    if not apply:
        return _release_result(revision,tip,len(mappings),False)
    # A concurrent publication advance rejects this execution before the first public write.
    remote_publication(repo, expected_tip, remote)
    for key, mapping in mappings.items():
        releases.put(key, mapping, revision, origin)
    # Failures here are partial release, not rollback. Issued mappings are kept;
    # an identical invocation rechecks authority/bytes and retries delivery.
    verify(repo, revision, online_media=True, require_retention=require_retention, **trust)
    return _release_result(revision,tip,len(mappings),True)


def release_stores(repo, release_env, *, apply=False):
    """Separate private qualification reads from release-prefix reads/writes.

    A provider with a single prefix per key need not give the release writer
    access to private bytes. Explicit files prevent inherited credential mixing.
    """
    declaration=OBLIGATIONS['asset.release-authorization']
    store = S3(credentials(repo), operation=declaration.parameter('inspection_operation'))
    release_store = S3(credentials(repo, {'S3_ENV': str(release_env)}),
                       operation=declaration.parameter('issuance_operation' if apply else 'inspection_operation'))
    left, right = store.config, release_store.config
    if (any(getattr(left, field) != getattr(right, field) for field in
            declaration.parameter('storage_fields'))
            or left.access_key == right.access_key):
        raise AssetError('release requires a distinct credential for the same configured storage')
    return store, release_store


def main(argv=None):
    parser = argument_parser()
    args = parser.parse_args(argv)
    try:
        store, release_store = release_stores(args.repo, args.release_env, apply=args.apply)
        from .manage_assets import operator_lock
        with operator_lock(args.repo):
            result = release(args.repo, args.revision, args.expected_tip, store=store, release_store=release_store,
                             fingerprints=args.trusted_gpg_fingerprint, allowed_signers=args.ssh_allowed_signers,
                             remote=args.remote, apply=args.apply, require_retention=args.require_retention)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        # Do not print source text, object IDs, provider bodies or credentials.
        print('Asset release failed; already released assets remain public. Reconcile and retry the same revision.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
