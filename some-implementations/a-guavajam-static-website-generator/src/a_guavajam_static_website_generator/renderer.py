"""Render a pinned GuavaJam-convention Git tree as a disposable, script-free view.

No GitHub API, source-program execution, B2 credentials, runtime JavaScript, or
release identity is required. Callers explicitly supply an independently
trusted revision/signature policy, or request an unmistakable draft preview.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
from html import escape
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from guavajam.media import asset, declarations, MediaError, SLUG
from guavajam.source_ast import walk
from .icons import finish_html, link_mime, normalize_site_origin

READER = 'gfm+raw_html+tex_math_dollars+yaml_metadata_block'
REV = re.compile(r'[0-9a-f]{40}\Z')
RECORD = re.compile(r'content/(?:manuscript\.md|supporting/[a-z0-9]+(?:-[a-z0-9]+)*\.md)\Z')
IMAGE = {'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'webp': 'image/webp', 'svg': 'image/svg+xml'}


class RenderError(ValueError):
    pass


def process(command, *, cwd=None, data=None, limit=16 * 1024 * 1024):
    if command[0] == 'git':
        from guavajam.publication_protocol import run
        try:
            return run(cwd or '.', *command[1:], limit=limit)
        except (ValueError, OSError) as exc:
            raise RenderError(str(exc)) from exc
    try:
        result = subprocess.run(command, cwd=cwd, input=data, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=45, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RenderError('required Git/Pandoc command failed or timed out') from exc
    if result.returncode or len(result.stdout) > limit or len(result.stderr) > 65536:
        raise RenderError('Git/Pandoc rejected the pinned source or output budget')
    return result.stdout


def revision(repo, sha):
    if not REV.fullmatch(sha):
        raise RenderError('use a full 40-character lowercase SHA-1 commit, not a tag or branch')
    if process(['git', '--no-replace-objects', 'rev-parse', '--verify', sha + '^{commit}'], cwd=repo).strip().decode() != sha:
        raise RenderError('revision must resolve to itself')
    process(['git','--no-replace-objects','fsck','--strict','--no-reflogs','--no-dangling',sha],cwd=repo)
    return sha


def git_blob(repo, sha, path, *, maximum=8 * 1024 * 1024):
    if not RECORD.fullmatch(path):
        raise RenderError('source path is outside the GuavaJam manuscript/supporting convention')
    mode = process(['git', '--no-replace-objects', 'ls-tree', sha, '--', path], cwd=repo)
    if not mode.startswith(b'100644 blob ') and not mode.startswith(b'100755 blob '):
        raise RenderError('rendering requires committed regular files, never symlinks')
    return process(['git', '--no-replace-objects', 'show', sha + ':' + path], cwd=repo, limit=maximum)


def pandoc(ast_or_markdown: bytes, *, reader=READER, writer='json', id_prefix=None):
    return process(['pandoc', '--from=' + reader, '--to=' + writer, '--wrap=none', '--mathml', *(['--id-prefix='+id_prefix] if id_prefix else [])],
                   data=ast_or_markdown, limit=32 * 1024 * 1024)


def _href(url, *, kind, path, sha, repo, origin, supporting, downloads, source_root):
    parsed = urlsplit(url)
    if parsed.scheme:
        if parsed.scheme == 'mailto' and kind == 'Link' and parsed.netloc == '' and parsed.path and not parsed.query:
            return url
        if parsed.scheme != 'https' or parsed.username or parsed.password:
            raise RenderError('links must be HTTPS or mailto, without credentials')
        if kind == 'Image':
            asset(url, origin, set(IMAGE))
        return url
    if parsed.netloc or parsed.query or url.startswith(('/', '\\')) or '\\' in url:
        raise RenderError('absolute, ambiguous or query-string local links prohibited')
    local = unquote(parsed.path)
    fragment = unquote(parsed.fragment)
    if local.startswith(('/', '\\')) or '\\' in local or '\x00' in local:
        raise RenderError('ambiguous decoded local link')
    if not local:
        if fragment and re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',fragment): return '#' + fragment
        raise RenderError('invalid local fragment')
    relative = PurePosixPath(path).parent
    resolved = relative.joinpath(local)
    # A lexical POSIX path resolver that rejects traversal outside the work.
    parts = []
    for component in resolved.parts:
        if component == '..':
            if not parts: raise RenderError('traversal in document links')
            parts.pop()
        elif component not in {'.', ''}: parts.append(component)
    dest = '/'.join(parts)
    if supporting.contains(dest) and kind == 'Link':
        if fragment and not supporting.has_anchor(dest, fragment, stable_only=True):raise RenderError('unresolved source fragment')
        if dest == 'content/manuscript.md':
            href = ('../' if '/supporting/' in path else '') + 'index.html'
        else:
            href = ('supporting/' if path.endswith('/manuscript.md') else '') + PurePosixPath(dest).stem + '.html'
        return href + (('#' + fragment) if fragment else '')
    if kind == 'Image' and dest.startswith('content/assets/'):
        ext = PurePosixPath(dest).suffix.removeprefix('.')
        if ext not in IMAGE: raise RenderError('only passive local PNG/JPEG/WebP images are supported')
        raw = _snapshot_blob(source_root, dest, 10 * 1024 * 1024)
        if len(raw) > 10 * 1024 * 1024 or not raw: raise RenderError('local image too large')
        return 'data:' + IMAGE[ext] + ';base64,' + base64.b64encode(raw).decode('ascii')
    if kind == 'Link' and dest.startswith('content/'):
        # Export the whole supplement; fragments belong to its native reader.
        raw = _snapshot_blob(source_root, dest, 20 * 1024 * 1024)
        name = downloads.add(raw)
        return ('../' if '/supporting/' in path else '') + 'downloads/' + name
    raise RenderError('unresolved local link outside the committed publication content')


def _transform(ast, *, path, sha, repo, origin, supporting, downloads, metadata_anchors, media=True, source=None, source_root=None):
    from guavajam.validate_sources import validate_front_matter,validate_work_fields,validate_pandoc_front_matter,inspect_manuscript_syntax,walk
    from guavajam.table_captions import normalize_table_captions
    from .presentation import prepare_presentation_ast, group_media_transcripts, make_media, present_manuscript_images
    from .navigation import extract
    if media:
        front,body,line,errors=validate_front_matter(Path(path),source)
        info,issues=inspect_manuscript_syntax(Path(path),body,line);errors.extend(issues)
        if front is not None:
            errors.extend(validate_work_fields(Path(path),front))
            errors.extend(validate_pandoc_front_matter(Path(path),front,ast))
        if errors:raise RenderError('; '.join(errors[:8]))
        anchors=info['anchors']
        raw=[n['c'][1] for n in walk(ast['blocks']) if n['t'] in {'RawInline','RawBlock'} and n['c'][0]=='html']
        expected=[part for anchor in anchors for part in ('<a id="'+anchor+'">','</a>')]
        if sorted(raw)!=sorted(expected):raise RenderError('unreviewed raw HTML in manuscript')
        ast,errors=normalize_table_captions(ast,source,Path(path),lambda text:json.loads(pandoc(text.encode())))
        if errors:raise RenderError('; '.join(errors))
        items=declarations(ast,origin,anchors)
        navigation=extract(ast)
        media_blocks = {}
        for block in ast['blocks']:
            if block.get('t')=='CodeBlock' and 'guavajam-media' in block['c'][0][1]:
                from guavajam.media import decode
                item=decode(block['c'][1],origin)
                block.clear();block.update(t='RawBlock',c=['html',make_media(item)])
                media_blocks[id(block)] = item
        ast=prepare_presentation_ast(ast,navigation)
        ast=group_media_transcripts(ast, media_blocks)
    else:
        from guavajam.supporting_gfm import parse_gfm_record
        from .supporting import present
        from guavajam.asset_policy import AssetPolicy
        ast,positions=parse_gfm_record(source,policy=AssetPolicy(origin) if origin else None);anchors=set(positions);items=[]
        from guavajam.supporting_metadata import split_frontmatter
        front, fields, _ = split_frontmatter(source)
        navigation=extract(ast,positions)
        navigation['metadata'] = fields
        if anchor := metadata_anchors.get(path):
            navigation['metadata_anchor'] = anchor
        if front.get('abstract'):
            navigation['text'] = front['abstract'] + ' ' + navigation['text']
        ast=present(ast,positions,navigation)
    for node in walk(ast['blocks']):
        if node['t'] in ('Link','Image'):
            url=node['c'][2][0]
            if url.startswith('#') and unquote(url[1:]) not in anchors :raise RenderError('unresolved explicit source fragment')
            node['c'][2][0]=_href(url,kind=node['t'],path=path,sha=sha,repo=repo,origin=origin,supporting=supporting,downloads=downloads,source_root=source_root)
            # Only the generator's relative content-addressed export is a local download.
            if node['t'] == 'Link' and re.fullmatch(r'(?:\.\./)?downloads/[0-9a-f]{64}\.bin', node['c'][2][0]):
                node['c'][0][2].append(['download', ''])
                if mime := link_mime(url): node['c'][0][2].append(['type', mime])
    if media:
        def image_download(image):
            source = image['c'][2][0]
            if source.startswith('data:'):
                # The exact already-resolved local image bytes use the existing
                # bounded content-addressed download registry, not a second
                # copy of the data URI in the HTML or a mutable checkout path.
                header, encoded_image = source.split(',', 1)
                mime = header.removeprefix('data:').removesuffix(';base64')
                raw_image = base64.b64decode(encoded_image, validate=True)
                name = downloads.add(raw_image)
                ext = next(ext for ext, value in IMAGE.items() if value == mime)
                return 'downloads/' + name, mime, name.removesuffix('.bin') + '.' + ext
            # Managed images have already passed _href's exact origin/type check.
            return source, IMAGE[PurePosixPath(urlsplit(source).path).suffix[1:]], ''
        ast = present_manuscript_images(ast, items, image_download)
        from .code_listings import present_code_listings
        def code_download(raw):
            name = downloads.add(raw)
            return 'downloads/' + name, name.removesuffix('.bin') + '.txt'
        ast = present_code_listings(ast, source, code_download)
    return ast,items,anchors,front,navigation


def _html(*, title, language, revision_sha, path, body, css, origin, preview, facts=None, details=None, navigation='', site_origin=None, indexable=True, metadata_html=''):
    if not re.fullmatch(r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*', language):
        language = 'en'
    if preview:
        css += '\n' + (Path(__file__).parent / 'styles/preview.css').read_text('utf-8')
    if '</style' in css.lower() or '@import' in css or re.search(r'url\s*\(', css, re.I):
        raise RenderError('presentation stylesheet requires static self-contained CSS')
    if origin and (not origin.startswith('https://') or any(c in origin for c in '\"<> ')):
        raise RenderError('invalid media origin')
    csp = ("default-src 'none'; style-src 'unsafe-inline'; "
           f"img-src data: {origin}; media-src {origin or chr(39)+"none"+chr(39)}; "
           "script-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
    # Only issued source documents belong in search results. Keep directories
    # and unsigned previews crawlable so robots can read their noindex rule.
    robots = 'index, follow' if indexable and not preview and RECORD.fullmatch(path) else 'noindex, follow'
    facts=facts or {};head=['<meta name="robots" content="' + robots + '">']
    if facts:
        from guavajam.bibliography import ordered_authors
        head.append('<meta name="citation_title" content="'+escape(title,quote=True)+'">')
        for author in ordered_authors(facts):
            head.append('<meta name="author" content="'+escape(author['name'],quote=True)+'">')
            head.append('<meta name="citation_author" content="'+escape(author['name'],quote=True)+'">')
        if (details or facts).get('abstract'):head.append('<meta name="description" content="'+escape((details or facts)['abstract'],quote=True)+'">')
    if preview:
        head.append('<meta name="guavajam:preview" content="unsigned">')
    main_id='guavajam-main';number=1
    from .identities import element_ids
    used=set(element_ids(metadata_html + body))
    while main_id in used:number+=1;main_id='guavajam-main-'+str(number)
    semantic=' itemscope itemtype="https://schema.org/'+facts['schema_type']+'"' if path == 'content/manuscript.md' and facts.get('schema_type') else ''
    status = ('' if preview else '<header class="guavajam-status"><span>Verified signed source</span></header>\n')
    accessible = ('<span class="guavajam-preview-accessible">Unsigned proposed edition, not issued.</span>'
                  if preview else '')
    root = '<html class="guavajam-preview-new-page"' if preview else '<html'
    return finish_html('<!doctype html>\n' + root + ' lang="' + escape(language, quote=True) + '"><head>\n'
            '<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta http-equiv="Content-Security-Policy" content="' + escape(csp, quote=True) + '">\n'
            '<meta name="generator" content="a-guavajam-static-website-generator">\n'
            + '\n'.join(head) + '\n<title>' + escape(title) + ' — GuavaJam</title>\n<style>' + css + '</style></head><body>\n'
            '<a class="guavajam-skip" href="#'+main_id+'">Skip to content</a>\n'
            + status + navigation + '\n'
            # A native fragment bypass needs no focusable main container.
            # WebKit #272624 can lose the reading position when Back restores its focus.
            '<main id="'+main_id+'"><article class="guavajam-edition"'+semantic+'>\n'
            + accessible + metadata_html + ('<hr class="guavajam-document-divider">' if metadata_html else '') + body +
            '\n</article></main><footer><p>' +
            ('The committed Git revision identifies the draft source. ' if preview
             else 'The Git revision is the edition identity. ') +
            'This HTML is an optional, disposable presentation, not a separately issued edition.</p></footer></body></html>\n',
            site_origin=site_origin, asset_origin=origin)


def _snapshot_blob(root, path, maximum):
    from .navigation_manifest import owned
    target = owned(root, path)
    if not target.is_file() or target.stat().st_size > maximum:
        raise RenderError('source snapshot file exceeds its individual input limit: ' + path)
    with target.open('rb') as stream:
        raw = stream.read(maximum + 1)
    if len(raw) > maximum:
        raise RenderError('source snapshot changed while reading: ' + path)
    return raw


class _Downloads:
    def __init__(self, output):
        self.output, self.total, self.names = output, 0, set()

    def add(self, raw):
        name = hashlib.sha256(raw).hexdigest() + '.bin'
        if name not in self.names:
            self.total += len(raw)
            if len(self.names) >= 256 or self.total > 256 * 1024 * 1024:
                raise RenderError('supplemental downloads exceed the explicit 256-file/256-MiB output budget')
            directory = self.output / 'downloads'
            directory.mkdir(exist_ok=True)
            (directory / name).write_bytes(raw)
            self.names.add(name)
        return name


def _render_snapshot(root, files, sha, output, *, preview, site_origin, supporting, proof=None):
    from guavajam.asset_policy import AssetPolicy
    from guavajam.supporting_gfm import parse_gfm_record
    from guavajam.validate_sources import validate_front_matter, inspect_manuscript_syntax
    from guavajam.catalog import encoded
    from .presentation_identity import source_citation
    from .navigation_manifest import file_inventory, write_json, write_document
    from .navigation import document_directory, reader_navigation
    from .citation_routes import source_download
    manuscript = 'content/manuscript.md'
    source = _snapshot_blob(root, manuscript, 8 * 1024 * 1024)
    policy_path = root / 'content/asset-policy.json'
    if policy_path.exists():
        try:
            data = json.loads(_snapshot_blob(root, 'content/asset-policy.json', 32768))
            if set(data) != {'origin'}:
                raise ValueError()
            origin = AssetPolicy(data['origin']).origin
        except (ValueError, TypeError):
            raise RenderError('invalid canonical HTTPS asset policy') from None
    else:
        origin = ''
    from .supporting import metadata_anchor
    metadata_anchors, metadata_bytes = {}, 0
    for relative in files:
        path = relative.as_posix()
        if not RECORD.fullmatch(path) or '/supporting/' not in path:
            continue
        raw = _snapshot_blob(root, path, 8 * 1024 * 1024)
        ast, positions = parse_gfm_record(raw.decode('utf-8'), policy=AssetPolicy(origin) if origin else None)
        supporting.add(path, ast, positions)
        if anchor := metadata_anchor(ast, positions):
            metadata_bytes += len(path.encode('utf-8')) + len(anchor.encode('utf-8')) + 256
            if metadata_bytes > 64 * 1024 * 1024:
                raise RenderError('document metadata routes exceed the 64-MiB operation budget')
            metadata_anchors[path] = anchor
        del ast
    _, body, line, _ = validate_front_matter(Path(manuscript), source.decode('utf-8'))
    info, _ = inspect_manuscript_syntax(Path(manuscript), body, line)
    supporting.add(manuscript, {'blocks': []}, info['anchors'], manuscript=True)
    output.mkdir()
    downloads = _Downloads(output)
    documents, descriptors = {}, {}
    summary_bytes = 0
    manuscript_facts = {}
    canonical = {'hash_algorithm': 'sha1', 'revision': sha, 'manuscript': manuscript}
    css = (Path(__file__).parent / 'styles/reading.css').read_text('utf-8')

    def paths():
        yield manuscript
        for relative in files:
            path = relative.as_posix()
            if RECORD.fullmatch(path) and '/supporting/' in path:
                yield path

    def write(name, raw):
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)

    for path in paths():
        source = _snapshot_blob(root, path, 8 * 1024 * 1024)
        ast = json.loads(pandoc(source)) if path == manuscript else None
        ast, items, anchors, meta, navigation = _transform(
            ast, path=path, sha=sha, repo=None, origin=origin, supporting=supporting,
            downloads=downloads, metadata_anchors=metadata_anchors, media=path == manuscript, source=source.decode('utf-8'), source_root=root)
        from .identities import writer_prefix, restore_source_ids
        prefix = writer_prefix(anchors)
        body = pandoc(json.dumps(ast, ensure_ascii=False).encode('utf-8'),
                      reader='json', writer='html5', id_prefix=prefix).decode('utf-8')
        del ast
        body = restore_source_ids(body, anchors, prefix)
        from .presentation import prepare_code_focus
        body = prepare_code_focus(body)
        if path == manuscript:
            manuscript_facts = meta
            title, language, dest = meta['title'], meta.get('language', 'en'), 'index.html'
        else:
            title, language, dest = meta['title'], manuscript_facts.get('language', 'en'), 'supporting/' + Path(path).stem + '.html'
        detail = {'title': title, 'language': language, 'anchors': sorted(anchors),
                  'view': dest, 'source_sha256': hashlib.sha256(source).hexdigest(),
                  **({'abstract': meta['abstract']} if meta.get('abstract') else {})}
        if anchor := metadata_anchors.get(path):
            detail['metadata_anchor'] = anchor
        documents[path] = detail
        summary_bytes += len(encoded(detail)) + len(path.encode('utf-8')) + 256
        if summary_bytes > 64 * 1024 * 1024:
            raise RenderError('rendered document manifest exceeds its 64-MiB operation budget')
        descriptors[path] = write_document(output, canonical, preview, path, {**detail, **navigation})
        from .metadata import reader_metadata
        from .identities import element_ids
        metadata_html = reader_metadata(facts=meta, publication=manuscript_facts, source=path,
            revision=sha, source_sha256=detail['source_sha256'], view=dest,
            fields=navigation.get('metadata', ()), metadata_anchor=detail.get('metadata_anchor'),
            used=set(element_ids(body)) | set(anchors), provisional=preview)
        write(dest, _html(title=title, language=language, revision_sha=sha, path=path, body=body,
                         css=css, origin=origin, preview=preview, facts=manuscript_facts, details=detail,
                         navigation=reader_navigation(path), site_origin=site_origin, metadata_html=metadata_html).encode('utf-8'))
        record = proof if proof is not None else {
            'schema': 'guavajam.source-citation.v1', **canonical, 'documents': {path: anchors},
            'citation_facts': manuscript_facts, 'document_titles': {path: title} if path != manuscript else {}}
        download = source_download(dest)
        write(download, source)
        write(str(PurePosixPath(download).with_suffix('.citation.json')), encoded(source_citation(record, document=path, provisional=preview)))
        del navigation, source, body
    directory = _html(title='Documents in this edition', language='en', revision_sha=sha,
        path='', body='<h1>Documents in this edition</h1>' + document_directory({'documents': documents}),
        css=css, origin=origin, preview=preview, site_origin=site_origin,
        navigation='<nav class="guavajam-document-nav" aria-label="Edition documents"><a href="index.html">Manuscript</a></nav>')
    write('documents.html', directory.encode('utf-8'))
    write_json(output / 'NAV.json', {'schema': 'guavajam.navigation.v1', 'layout': 'documents',
        'canonical': canonical, 'preview': preview, 'documents': descriptors})
    write_json(output / 'VIEW.json', {'schema': 'guavajam.view.v1', 'canonical': canonical,
        'renderer': 'a-guavajam-static-website-generator', 'preview': preview,
        'facts': manuscript_facts, 'documents': documents, 'files': file_inventory(output)})
    return len(documents)


def render(repo: Path, sha: str, output: Path, *, fingerprints=(), allowed_signers=None, preview=False, site_origin=None):
    from guavajam.source_snapshot import snapshot
    from guavajam.source_inventory import source_inventory
    import tempfile
    site_origin = normalize_site_origin(site_origin)
    if not process(['pandoc', '--version']).startswith(b'pandoc 3.12.1\n'):
        raise RenderError('Pandoc 3.12.1 is required')
    repo = Path(repo).resolve()
    revision(repo, sha)
    proof = None
    if preview:
        if fingerprints or allowed_signers:
            raise RenderError('preview cannot be combined with publication trust settings')
    else:
        if bool(fingerprints) == bool(allowed_signers):
            raise RenderError('signed rendering requires an external GPG fingerprint or SSH allowed signers')
        from guavajam.publication_commit import verify
        try:
            proof = verify(repo, sha, fingerprints=fingerprints, allowed_signers=allowed_signers, online_media=False)
        except (ValueError, OSError) as exc:
            raise RenderError(str(exc)) from exc
    output = Path(output).absolute()
    if output.resolve() != output or output.is_symlink() or output.exists() and any(output.iterdir()):
        raise RenderError('destination must be a new or empty directory without symlink ancestors')
    output.parent.mkdir(parents=True, exist_ok=True)
    with snapshot(repo, sha) as (root, files), source_inventory() as supporting:
        with tempfile.TemporaryDirectory(prefix='.guavajam-render-', dir=output.parent) as temporary:
            stage = Path(temporary) / 'read'
            count = _render_snapshot(root, files, sha, stage, preview=preview,
                                     site_origin=site_origin, supporting=supporting, proof=proof)
            if output.exists():
                output.rmdir()
            stage.rename(output)
    return count


COMMANDS = {'init': 'bootstrap', 'preview-docker': 'preview_docker', 'index': 'index',
            'preview': 'preview', 'update': 'update', 'site': 'site', 'render': 'renderer'}


def argument_parser(prog=None):
    p=argparse.ArgumentParser(prog=prog, description=__doc__, epilog="Use a complete source Git repository with the exact full commit and the pinned Pandoc toolchain. Supply external SSH or GPG trust for verified rendering; unsigned preview is explicitly provisional. The output directory must be new. Verified rendering checks source and signatures without verifying public asset delivery; readers need access to referenced assets. Use site for a work history and index for a collection.")
    p.add_argument('--repo',required=True, type=Path, help="Path to the source Git repository.")
    p.add_argument('--revision',required=True, help="Full exact commit to render.")
    p.add_argument('--output',required=True,type=Path, help="New destination for the edition view.")
    p.add_argument('--site-origin', type=normalize_site_origin, help='Optional deployed HTTP(S) origin for link classification')
    trust=p.add_mutually_exclusive_group(required=True)
    trust.add_argument('--trusted-gpg-fingerprint',action='append',default=[], help="Externally trusted GPG fingerprint; repeat for multiple trusted signers.")
    trust.add_argument('--ssh-allowed-signers',type=Path, help="External SSH allowed-signers policy file.")
    trust.add_argument('--unsigned-preview',action='store_true', help="Render explicitly unverified draft source, never public publication.")
    return p


def main(argv=None):
    import importlib
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in COMMANDS:
        command = argv.pop(0)
        if command != 'render':
            return importlib.import_module('.' + COMMANDS[command], __package__).main(argv)
    p = argument_parser()
    args=p.parse_args(argv)
    try:
        number=render(args.repo,args.revision,args.output,
                      fingerprints=args.trusted_gpg_fingerprint,allowed_signers=args.ssh_allowed_signers,
                      preview=args.unsigned_preview, site_origin=args.site_origin)
    except (RenderError,MediaError,OSError,UnicodeError,ValueError) as exc:
        print('GuavaJam rendering failed: '+str(exc),file=sys.stderr);return 1
    print(f'Wrote {number} source document view(s) and their navigation; Git revision remains the canonical edition.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
