"""Optional work discovery; reading and source identities remain script-free."""
from __future__ import annotations

import hashlib
from html import escape
import json
import re
from pathlib import Path

from guavajam.catalog import CatalogError, encoded
from .search_index import create_index, emit_browser_assets



def document_menu(view):
    """Share the reader's compact icon menu without linking another document's tools."""
    from .icons import icon
    from .citation_routes import document_contents, relative_href
    links = [(document_contents(view), 'list-tree', 'Contents')]
    if view == 'index.html':
        links += [('documents.html', 'files', 'Documents'), ('search.html', 'search', 'Search')]
    label = 'Version links' if view == 'index.html' else 'Document links'
    return ('<nav class="guavajam-actions guavajam-version-menu" aria-label="' + label + '" tabindex="0">' +
            ''.join('<a href="' + escape(relative_href(view, target), quote=True) + '">' + icon(name) + text + '</a>'
                    for target, name, text in links) + '</nav>')

def publication_navigation(reader, view, revision, *, work_title, edition_number,
                           published="", in_collection=False, site_origin=None, issued=None, proof):
    """Site-owned readers get a breadcrumb and verified inline publication metadata.

    No source content or reusable render-cache copy is changed. Generated
    reading pages remain fully script-free.
    """
    provisional = view.get('preview')
    if type(provisional) is not bool or (provisional and (proof is not None or issued is not None or published or edition_number is not None)) or (not provisional and proof is None):
        raise CatalogError('site navigation: source identity and issuance disagree')
    from .presentation_identity import draft_record, source_citation
    record = draft_record(view) if provisional else proof
    from .site import citation_control, edition_label
    label = 'Draft' if provisional else edition_label(edition_number)
    from .icons import icon
    from .citation_downloads import add_passage_links
    from .citation_routes import relative_href, passage_json
    from guavajam.bibliography import ordered_authors, author_text
    authors = author_text(ordered_authors(view["facts"]), identifiers=False)
    from .navigation_manifest import load_navigation
    source_navigation = load_navigation(reader, view, allow_preview=provisional)
    paths = [details['view'] for details in view['documents'].values()]
    paths.append('documents.html')
    destinations = {details['view']: source for source, details in view['documents'].items()}
    additions = (Path(__file__).parent / 'styles/catalog.css').read_text('utf-8')
    for relative in paths:
        path = reader / relative
        prefix = '../' if relative.startswith('supporting/') else ''
        root = prefix + '../../../'
        parts = []
        if in_collection:
            parts.append('<li><a href="' + root + '../../index.html">GuavaJam</a></li>')
        parts.append('<li><a href="' + root + 'index.html">' + escape(work_title) + '</a></li>')
        if relative == 'index.html':
            # The manuscript's bibliographic identity appears in its metadata.
            parts.append('<li><span aria-current="page">' +
                         escape(label) + '</span></li>')
        else:
            parts.append('<li><a href="' + prefix + 'index.html">' +
                         escape(label) + '</a></li>')
            current = ('Documents' if relative == 'documents.html' else
                       view['documents'][destinations[relative]]['title'])
            parts.append('<li>' + ('<h1 aria-current="page">' if relative == 'documents.html'
                                   else '<span aria-current="page">') + escape(current) +
                         ('</h1>' if relative == 'documents.html' else '</span>') + '</li>')
        navigation = ('<nav class="guavajam-navigation" aria-label="Breadcrumb" tabindex="0"><ol>' +
                      ''.join(parts) + '</ol></nav>\n')
        if relative == 'documents.html':
            cited = json.loads((reader.parent / ('DRAFT.json' if provisional else 'CITATION.json')).read_text('utf-8'))
            cited_href = prefix + ('../DRAFT.json' if provisional else '../CITATION.json')
            document_title = ''
        else:
            source = destinations[relative]
            document_title = view['documents'][source]['title'] if source != 'content/manuscript.md' else ''
            if source == 'content/manuscript.md':
                cited_href = prefix + 'source.citation.json'
            else:
                cited_href = prefix + 'supporting/' + Path(relative).stem + '.citation.json' if not prefix else Path(relative).stem + '.citation.json'
            cited = json.loads((path.parent / Path(cited_href).name).read_text('utf-8'))
        text = path.read_text('utf-8')
        if text.count('<main ') != 1 or text.count('</style>') != 1:
            raise CatalogError('work navigation: expected one generated reading landmark and stylesheet')
        # Breadcrumb labels describe the reader surface, not manuscript metadata.
        text = text.replace('</style>', '\n' + additions + '</style>', 1)
        text = text.replace('<header class="guavajam-status"><span>Verified signed source</span></header>', '', 1)
        text = text.replace('<main ', navigation + '<main ', 1)
        # Only the site-owned copy changes: the standalone renderer and cache
        # retain the original generated directory heading.
        if relative == 'documents.html':
            # The site builder replaces this intermediate, signed-source-derived
            # directory with bounded static pages after creating the SQLite
            # search artifact. Standalone renders remain unchanged.
            text = text.replace('<h1>Documents in this edition</h1>', '', 1)
        if relative != 'documents.html':
            from guavajam.supporting_metadata import split_frontmatter
            from .citation_routes import source_download
            from .metadata import reader_metadata
            from .identities import element_ids
            details = view['documents'][source]
            facts, fields = view['facts'], ()
            if source != 'content/manuscript.md':
                facts, fields, _ = split_frontmatter((reader / source_download(relative)).read_text('utf-8'))
            pattern = r'<header class="guavajam-reader-metadata">.*?</header>'
            without_metadata, count = re.subn(pattern, '', text, count=1, flags=re.S)
            if count != 1:
                raise CatalogError('work navigation: expected one metadata introduction')
            metadata_html = reader_metadata(facts=facts, publication=view['facts'], source=source,
                revision=revision, source_sha256=details['source_sha256'], view=relative,
                fields=fields, metadata_anchor=details.get('metadata_anchor'),
                used=set(element_ids(without_metadata)) | set(details['anchors']), issued=issued,
                provisional=provisional, source_bundle=provisional)
            text = re.sub(pattern, lambda _: metadata_html, text, count=1, flags=re.S)
        if relative != 'documents.html':
            # The native TOC moves to Contents on the site-owned reader only.
            # The standalone renderer and its immutable cache keep their own TOC.
            text = re.sub(r'<nav\b[^>]*class="guavajam-contents"[^>]*>.*?</nav>',
                          '', text, count=1, flags=re.S)
        citation_html = citation_control(
            cited, cited_href, title=work_title, authors=authors, published=published,
            edition_number=edition_number, document_title=document_title,
            heading=relative != 'documents.html', provisional=provisional)
        menu = ''
        if relative != 'documents.html':
            # The renderer's utility directory is useful standalone but
            # redundant with the version menu in site-owned readers.
            text = re.sub(r'<nav\b[^>]*class="guavajam-document-nav"[^>]*>.*?</nav>',
                          '', text, count=1, flags=re.S)
            menu = document_menu(relative)
        # The route menu precedes the document's metadata and source content.
        text, replaced = re.subn(r'<article class="guavajam-edition"[^>]*>',
                                lambda match: menu + match.group(0) + (citation_html if relative == 'documents.html' else ''),
                                text, count=1)
        if relative != 'documents.html':
            anchors = source_navigation['documents'][source]['anchors']
            for entry in anchors:
                anchor = entry['anchor']
                target = reader / passage_json(relative, anchor)
                target.parent.mkdir(parents=True, exist_ok=True)
                raw = encoded(source_citation(record, anchor=anchor, document=source, provisional=provisional))
                target.write_bytes(raw)
                view['files'][target.relative_to(reader).as_posix()] = hashlib.sha256(raw).hexdigest()
            text = add_passage_links(text, relative, anchors)
        if replaced != 1:
            raise CatalogError('work navigation: expected one generated document article')
        # The site owns its footer; the source metadata remains in the reader.
        from .site import generator_footer
        text, replaced = re.subn(r'<footer>.*?</footer>', generator_footer(), text, count=1, flags=re.S)
        if replaced != 1:
            raise CatalogError('work navigation: expected one renderer footer')
        from .icons import finish_html
        text = finish_html(text, site_origin=site_origin)
        path.write_text(text, encoding='utf-8')
        view['files'][relative] = hashlib.sha256(text.encode('utf-8')).hexdigest()
    (reader / 'VIEW.json').write_bytes(encoded(view))


def build_work_indexes(output, catalog, *, repository='', search_assets=None, proposed=None):
    """Share one builder/runtime, while keeping every logical corpus physical."""
    output = Path(output)
    if proposed is not None:
        from .proposed_version import ProposedVersion
        if not isinstance(proposed, ProposedVersion) or catalog is not None or repository:
            raise CatalogError('draft search requires one explicit proposed source')
        tip, editions = proposed.revision, [proposed.source()]
    else:
        tip, editions = catalog['tip'], catalog['editions']
    entry = {'repository': repository, 'path': '', 'tip': tip}
    databases = {'versions': create_index(output, [entry], filename='versions.sqlite', scope='versions', proposed=proposed),
                 'documents': {}, 'passages': {}}
    for edition in editions:
        sha = edition['revision']
        for scope in ['documents', 'passages']:
            databases[scope][sha] = create_index(output, [entry],
                filename='editions/' + sha + '/search/' + scope + '.sqlite', scope=scope, revision=sha, proposed=proposed)
    databases['history'] = create_index(output, [entry], filename='history.sqlite', scope='history', proposed=proposed)
    if search_assets is None:
        emit_browser_assets(output)
    elif search_assets and search_assets != '../../':
        raise CatalogError('work search: unsupported shared runtime location')
    return databases
