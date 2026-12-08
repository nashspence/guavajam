#!/usr/bin/env python3
"""Preserve signed source Git objects and deduplicated assets; verify against external trust."""
from .contracts.cli import source_archive as argument_parser
from .repository import repository_root
from .publication_ref import PUBLICATION_REF
from pathlib import Path
import argparse,hashlib,json,os,re,subprocess,sys,tempfile
from .asset_policy import AssetError,load_policy,public_response,response_chunks
from .publication_commit import verify
from .source_snapshot import snapshot,git
from .contracts.publication import OBLIGATIONS
from .contracts.asset import OBLIGATIONS as ASSET_OBLIGATIONS
from .contracts.media import OBLIGATIONS as MEDIA_OBLIGATIONS


def _dependency_profile():
    mime = {**dict(ASSET_OBLIGATIONS['asset.image-types'].parameter('mime_types')),
            **dict(MEDIA_OBLIGATIONS['media.delivery'].parameter('mime_types')),
            'bin': ASSET_OBLIGATIONS['asset.opaque-download'].parameter('mime_type')}
    recordings = set(MEDIA_OBLIGATIONS['media.audio'].parameter('source_extensions') +
                     MEDIA_OBLIGATIONS['media.video'].parameter('source_extensions'))
    return (mime, recordings, ASSET_OBLIGATIONS['asset.bytes'].parameter('maximum_bytes'),
            MEDIA_OBLIGATIONS['media.budgets'].parameter('maximum_media_bytes'))


def references(root,files,manuscript):
    from .validate_sources import SOURCE_EXTENSIONS,parse_document,walk
    from .supporting_gfm import record_path,load_gfm_record
    from .media import declarations
    from .validate_sources import validate_front_matter,inspect_manuscript_syntax
    policy=load_policy(root);urls=set()
    for relative in files:
        if relative.suffix.lower() not in SOURCE_EXTENSIONS or not relative.is_relative_to(Path(manuscript).parent):continue
        if record_path(relative):ast,*_=load_gfm_record(root/relative,root=root)
        else:
            ast,errors=parse_document(root/relative,relative)
            if errors:raise AssetError('; '.join(errors))
        for node in walk(ast['blocks']):
            if node['t'] in {'Link','Image'} and policy and policy.manages(node['c'][2][0]):
                policy.parse(node['c'][2][0]);urls.add(node['c'][2][0])
        if relative==Path(manuscript):
            _,body,line,_=validate_front_matter(relative,(root/relative).read_text('utf-8'));info,_=inspect_manuscript_syntax(relative,body,line)
            for item in declarations(ast,policy.origin if policy else '',info['anchors']):
                urls.update(item[k] for k in ('src','poster','captions') if k in item)
    return sorted(urls)


def output_directory(path,repo):
    path=Path(path).absolute()
    if path.exists() or path.resolve().is_relative_to(Path(repo).resolve()):raise AssetError('archive output must be new and outside the source checkout')
    return path


def bundle_revision(repo, revision, destination):
    """Preserve the chosen commit's ancestry without unrelated branch objects.

    A disposable bare repository borrows immutable source objects, owns its one
    advertised ref and creates the bundle. It never changes the source's refs,
    runs its hooks, or includes drafts merely because they have local refs.
    """
    repo = Path(repo).resolve()
    object_path = git(repo, 'rev-parse', '--git-path', 'objects').decode().strip()
    objects = (repo / object_path).resolve()
    if any(char in str(objects) for char in '\n\r'):
        raise AssetError('source object directory cannot be represented safely')
    object_format = git(repo, 'rev-parse', '--show-object-format').decode().strip()
    with tempfile.TemporaryDirectory(prefix='guavajam-bundle-') as temporary:
        bare = Path(temporary)
        git(bare, 'init', '--bare', '--quiet', '--object-format=' + object_format)
        (bare / 'objects/info/alternates').write_text(str(objects) + '\n')
        git(bare, 'update-ref', PUBLICATION_REF, revision)
        git(bare, 'symbolic-ref', 'HEAD', PUBLICATION_REF)
        git(bare, 'bundle', 'create', str(destination), 'HEAD', PUBLICATION_REF)


def export(repo,revision,output,*,fingerprints=(),allowed_signers=None,response_factory=public_response):
    record=verify(repo,revision,fingerprints=fingerprints,allowed_signers=allowed_signers,online_media=False)
    output=output_directory(output,repo)
    layout=OBLIGATIONS['publication.archive-layout']
    mime_types,recordings,small_bytes,media_bytes=_dependency_profile()
    delivery=MEDIA_OBLIGATIONS['media.delivery']
    prefix=ASSET_OBLIGATIONS['asset.locator'].parameter('path_prefix').lstrip('/')
    # Build under the new directory's parent and publish it atomically after verification.
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.guavajam-archive-',dir=output.parent) as directory:
        stage=Path(directory)/'archive';stage.mkdir(mode=0o700)
        bundle=stage/layout.parameter('bundle_name')
        bundle_revision(repo, revision, bundle)
        objects={}
        with snapshot(repo,revision) as (root,files):
            policy=load_policy(root)
            for url in references(root,files,record['manuscript']):
                digest,extension=policy.parse(url);key=prefix+digest+'.'+extension
                target=stage/layout.parameter('objects_directory')/key;target.parent.mkdir(parents=True,exist_ok=True)
                mime=mime_types[extension]
                limit=media_bytes if extension in recordings else small_bytes
                size,hasher=0,hashlib.sha256()
                with response_factory(url,mime,timeout=delivery.parameter('timeout_seconds')) as received,target.open('xb') as saved:
                    if received.status!=delivery.parameter('success_status') or received.getheader('Content-Type','').partition(';')[0]!=mime:raise AssetError('archive source did not return the full approved media type')
                    for chunk in response_chunks(received,limit):size+=len(chunk);hasher.update(chunk);saved.write(chunk)
                if hasher.hexdigest()!=digest:raise AssetError('archive asset SHA-256 differs from signed source')
                objects[key]={'url':url,'sha256':digest,'byte_count':size,'content_type':mime}
        data={'schema':layout.parameter('schema'),'revision':revision,'manuscript':record['manuscript'],
              'git_bundle_sha256':file_hash(bundle),'objects':objects}
        (stage/layout.parameter('inventory_name')).write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
        check(stage,revision,fingerprints=fingerprints,allowed_signers=allowed_signers)
        stage.rename(output)
    return len(objects)


def file_hash(path):
    hasher=hashlib.sha256()
    chunk_bytes=OBLIGATIONS['publication.archive-layout'].parameter('hash_chunk_bytes')
    with Path(path).open('rb') as stream:
        while chunk:=stream.read(chunk_bytes):hasher.update(chunk)
    return hasher.hexdigest()


def check(archive,revision,*,fingerprints=(),allowed_signers=None):
    layout=OBLIGATIONS['publication.archive-layout']
    archive=Path(archive).resolve();manifest=archive/layout.parameter('inventory_name')
    mime_types,recordings,small_bytes,media_bytes=_dependency_profile()
    prefix=ASSET_OBLIGATIONS['asset.locator'].parameter('path_prefix').lstrip('/')
    maximum=layout.parameter('maximum_inventory_bytes')
    if allowed_signers and Path(allowed_signers).resolve().is_relative_to(archive):raise AssetError('archive cannot supply its own signing authority')
    if not manifest.is_file() or manifest.is_symlink() or manifest.stat().st_size>maximum:raise AssetError('invalid archive inventory')
    with manifest.open('rb') as stream:raw=stream.read(maximum+1)
    if len(raw)>maximum:raise AssetError('invalid archive inventory')
    data=json.loads(raw.decode('utf-8'))
    if not isinstance(data,dict) or set(data)!=set(layout.parameter('inventory_fields')) or data['schema']!=layout.parameter('schema') or data['revision']!=revision:
        raise AssetError('archive differs from the externally selected source revision')
    bundle=archive/layout.parameter('bundle_name')
    if bundle.is_symlink() or not bundle.is_file() or file_hash(bundle)!=data['git_bundle_sha256']:raise AssetError('Git bundle digest differs')
    with tempfile.TemporaryDirectory(prefix='guavajam-restore-') as directory:
        restored=Path(directory)/'source.git'
        try:
            result=subprocess.run(['git','clone','--bare','--no-hardlinks',str(bundle),str(restored)],capture_output=True,check=False,
                timeout=OBLIGATIONS['publication.archive-recovery'].parameter('restore_timeout_seconds'))
        except (OSError,subprocess.SubprocessError) as exc:
            raise AssetError('Git bundle could not restore source objects within its deadline') from exc
        if result.returncode:raise AssetError('Git bundle could not restore source objects')
        record=verify(restored,revision,fingerprints=fingerprints,allowed_signers=allowed_signers,online_media=False)
        if record['manuscript']!=data['manuscript']:raise AssetError('archive manuscript differs from the signed edition')
        with snapshot(restored,revision) as (root,files):
            policy=load_policy(root);urls=references(root,files,record['manuscript'])
            expected={prefix+'.'.join(policy.parse(url)):url for url in urls}
        if not isinstance(data['objects'],dict) or set(expected)!=set(data['objects']):raise AssetError('archive object inventory omits or adds signed dependencies')
        for key,url in expected.items():
            item=data['objects'][key];target=archive/layout.parameter('objects_directory')/key
            if not isinstance(item,dict) or set(item)!=set(layout.parameter('object_fields')) or type(item.get('byte_count')) is not int or item['byte_count']<0:
                raise AssetError('invalid archive dependency inventory')
            if not target.is_file() or target.is_symlink() or not target.resolve().is_relative_to(archive/layout.parameter('objects_directory')):
                raise AssetError('archive dependency is missing or unsafe')
            digest,extension=key.removeprefix(prefix).split('.')
            if item['content_type']!=mime_types[extension]:raise AssetError('saved dependency MIME differs from native type')
            limit=media_bytes if extension in recordings else small_bytes
            if target.stat().st_size>limit:raise AssetError('saved dependency exceeds byte budget')
            if item.get('url')!=url or item.get('sha256')!=digest or file_hash(target)!=digest or target.stat().st_size!=item.get('byte_count'):
                raise AssetError('saved dependency differs from signed source bytes')
            if extension=='bin':
                from .asset_policy import verify_bytes
                if target.stat().st_size>small_bytes:raise AssetError('opaque archive asset exceeds byte budget')
                verify_bytes(target.read_bytes(),'bin',mime_types['bin'])
            else:
                from .media_formats import inspect
                with target.open('rb') as stream:inspect(stream,extension)
        return len(expected)


def main():
    parser = argument_parser()
    args = parser.parse_args()
    try:
        trust={'fingerprints':args.trusted_gpg_fingerprint,'allowed_signers':args.ssh_allowed_signers}
        count=export(repository_root(),args.revision,args.directory,**trust) if args.operation=='export' else check(args.directory,args.revision,**trust)
        print('Verified source archive dependencies:',count);return 0
    except (AssetError,OSError,ValueError,KeyError,TypeError) as exc:print('Source archive failed: '+str(exc),file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
