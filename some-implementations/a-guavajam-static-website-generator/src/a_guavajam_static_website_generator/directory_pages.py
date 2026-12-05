"""Bounded, crawlable HTML directories enhanced by the existing work SQLite worker.

Static pages are rendered from verified catalog/NAV records, never from a
client-side metadata index. Searching/sorting uses the same opt-in SQLite
runtime and query code as the work browser. No JavaScript is required to reach
any document or edition through page links.
"""
from __future__ import annotations

import hashlib
from html import escape
import json
from pathlib import Path

from guavajam.catalog import encoded

from .navigation import document_directory
from .icons import disclosure_summary, icon, link_icon
from .pagination import PAGE_SIZE, _slices, _static_pager, page_control
from .search_artifact import download_attributes, emit_download
from .site import page


def search_progress(identifier):
    """A reserved inline slot keeps loading feedback from moving its label."""
    return ('<span class="guavajam-search-progress" aria-hidden="true">'
            '<span class="guavajam-search-spinner" id="' + identifier + '" hidden></span></span>')


def select_field(name, label, options):
    """Keep the native select and share only its disclosure artwork."""
    identifier = 'guavajam-' + name
    return ('<div><label for="' + identifier + '">' + escape(label) + '</label>'
            '<span class="guavajam-select-shell"><select id="' + identifier + '" name="' + name + '">' +
            options + '</select><span class="guavajam-choice-chevron" aria-hidden="true">' +
            icon('chevron-right') + '</span></span></div>')


def filter_choices(sorts, *, supporting=False):
    fields = select_field('sort', 'Sort', sorts)
    if supporting:
        fields += select_field('supporting', 'Supporting documents',
                               '<option value="all">Include</option><option value="manuscript">Exclude</option>')
    return '<div class="guavajam-filter-choice-row">' + fields + '</div>'


def search_query(label):
    """The same query and submit/download row for every search scope."""
    return ('<div class="guavajam-query-row"><div class="guavajam-query-field">'
            '<label class="guavajam-visually-hidden" for="guavajam-query">' + escape(label) + '</label>'
            '<input id="guavajam-query" name="q" type="search" maxlength="256" autocomplete="off"></div>'
            '<div class="guavajam-search-submit"><button type="submit">Search</button></div></div>')


def search_listing_open(title, total, *, controls='', result_class='guavajam-editions',
                        feed_href=None, feed_title=None, database_href=None, dedicated=False):
    """One stable heading, reserved feedback slots and coherent reflow groups."""
    body = '<section class="guavajam-listing" aria-labelledby="guavajam-works-heading">'
    body += '<div class="guavajam-list-header guavajam-scrollline"><div class="guavajam-list-identity">'
    if database_href or controls:
        body += '<span class="guavajam-search-toggle-slot">'
        if database_href:
            label = 'Download ' + title.lower() + ' search database (SQLite)'
            body += ('<a id="guavajam-search-download" class="guavajam-search-toggle" href="' +
                     escape(database_href, quote=True) + '" download type="application/vnd.sqlite3" '
                     'data-guavajam-icon="" aria-label="' + escape(label, quote=True) + '" title="' +
                     escape(label, quote=True) + '">' + link_icon('file-down', 'Download SQLite') + '</a>')
        if controls:
            body += ('<button id="guavajam-search-toggle" '
                     'class="guavajam-search-toggle" type="button" hidden aria-expanded="false" '
                     'aria-controls="guavajam-index-search" aria-label="Search ' + escape(title, quote=True) +
                     '" title="Search ' + escape(title, quote=True) + '">' + link_icon('search', 'Search') + '</button>')
        body += '</span>'
    body += ('<h2 class="guavajam-list-heading" id="guavajam-works-heading" '
             'data-static-heading="' + escape(title, quote=True) + '">' + escape(title) + '</h2>')
    feed_link = ''
    if feed_href:
        label = feed_title or 'Subscribe to ' + title
        feed_link = ('<a class="guavajam-feed-link" href="' + escape(feed_href, quote=True) +
                 '" aria-label="' + escape(label, quote=True) + '" title="' +
                 escape(label, quote=True) + '">' + link_icon('rss', 'Subscribe') + '</a>')
    if controls:
        body += (search_progress('guavajam-search-spinner') +
                 '<span class="guavajam-search-cancel-slot"><button id="guavajam-search-cancel" '
                 'class="guavajam-page-control" type="button" hidden aria-label="Cancel search" '
                 'title="Cancel search">' + link_icon('x', 'Cancel search') + '</button></span>')
    body += ('</div><div class="guavajam-list-status"><div class="guavajam-list-count guavajam-scrollline" tabindex="0" role="group" aria-label="List count">'
             '<p class="guavajam-meta" id="guavajam-search-status" role="status" aria-live="polite">'
             + str(total) + ' total</p></div>' + feed_link + '</div></div>' + controls +
             '<hr class="guavajam-list-divider"' + (' hidden' if dedicated else '') + '>')
    if controls:
        body += ('<span id="guavajam-search-progress-status" class="guavajam-visually-hidden" '
                 'role="status" aria-live="polite"></span>'
                 '<ol id="guavajam-search-results" class="' + result_class + ' guavajam-record-list" hidden></ol>')
    return body


def search_listing_close(*, interactive):
    body = ''
    if interactive:
        body += ('<nav class="guavajam-pagination" aria-label="List pages" hidden>' +
                 page_control('prev', identifier='guavajam-search-prev') +
                 '<span class="guavajam-page-label" id="guavajam-search-page"></span>' +
                 page_control('next', identifier='guavajam-search-next') + '</nav>')
    return body + '</section>'


def _sqlite_controls(*, kind, edition, root, runtime, download, provisional=False):
    """Use the same optional search panel as the works index.

    JavaScript reveals the heading toggle, then initializes the worker
    only when a search executes. Static HTML stays independent of JavaScript.
    """
    history = kind == 'editions'
    passages = kind == 'passages'
    label = ('Search versions and commit messages' if history else
             'Search passages in this version' if passages else 'Search supporting-document titles and abstracts')
    sorts = (('<option value="publication">Publication order (newest)</option>'
              '<option value="oldest">Publication order (oldest)</option>'
              '<option value="date-newest">Commit date (newest)</option>'
              '<option value="date-oldest">Commit date (oldest)</option>'
              '<option value="relevance">Relevance</option>') if history else
             ('<option value="publication">Source order</option>'
              '<option value="title">Title (A–Z)</option>'
              '<option value="relevance">Relevance</option>'))
    return ('<div class="guavajam-index-search guavajam-directory-enhancement" '
            'id="guavajam-index-search" hidden>' +
            '<form id="guavajam-search" role="search" '
            + ('data-preview="true" ' if provisional else '') +
            'data-scope="' + ('versions' if history else 'passages' if passages else 'documents') + '" data-directory="' + escape(kind, quote=True) + '" '
            'data-root="' + escape(root, quote=True) + '" ' +
            download_attributes(download, prefix=root) +
            ' data-worker="' + escape(root + runtime + 'search-worker.js', quote=True) + '">'
            + ('<fieldset class="guavajam-search-scope"><legend class="guavajam-visually-hidden">Search scope</legend>'
             '<div class="guavajam-scope-options"><label><input type="radio" name="search-scope" value="versions" checked>Versions</label>'
             '<label><input type="radio" name="search-scope" value="history">Complete history</label></div></fieldset>' if history else '') +
            search_query(label) +
            '<details class="guavajam-search-filters">' + disclosure_summary('Filters and sort') +
            '<div class="guavajam-filter-fields">' + filter_choices(sorts, supporting=passages or history) + '</div></details>'
            '<input type="hidden" name="kind" value="' + ('passages' if passages else escape(kind, quote=True)) + '">'
            '<input type="hidden" name="edition" value="' + escape(edition, quote=True) + '">' +
            '</form></div><script src="' + escape(root + runtime + 'search.js', quote=True) +
            '" defer></script>')


def _history_row(edition, *, links_prefix):
    revision, label, date, message = edition
    subject, _, details = message.partition('\n')
    date_html = ('<time datetime="' + escape(date, quote=True) + '">' + escape(date) + '</time> · ') if date else ''

    html = ('<li><article><h3><a href="' + escape(links_prefix + revision + '/read/index.html', quote=True) +
            '">' + escape(label) + '</a>' +
            '</h3><p class="guavajam-meta guavajam-scrollline" tabindex="0" aria-label="Version date and source">' + date_html + '<code title="' + escape(revision, quote=True) +
            '">' + escape(revision[:12]) + '</code></p>' +
            '<p class="guavajam-message">' + escape(subject) + '</p>')
    if details.strip():
        html += ('<details class="guavajam-message-detail"><summary>Full commit message</summary>'
                 '<p class="guavajam-message">' + escape(details) + '</p></details>')
    return html + '</article></li>'


def _write_work(output, entries, title, *, collection, runtime, download, database_href=None, site_origin=None, provisional=False):
    chunks = _slices(reversed(entries))  # full verified history, newest first
    for number, chunk in enumerate(chunks, 1):
        first = number == 1
        root = '' if first else '../'
        destination = output / 'index.html' if first else output / 'page' / f'{number}.html'
        destination.parent.mkdir(parents=True, exist_ok=True)
        crumbs = ((root + '../../index.html', 'GuavaJam'),) if collection else ()
        if not first:
            crumbs += ((root + 'index.html', title),)
        controls = ''
        if download is not None:
            controls = _sqlite_controls(kind='editions', edition='all', root=root,
                                     runtime=runtime, download=download, provisional=provisional)
        body = search_listing_open('Versions', len(entries), controls=controls,
                                   feed_href=None if provisional else root + 'feed.atom', feed_title='Subscribe to work editions',
                                    database_href=root + database_href if database_href else None)
        body += ('<section id="guavajam-static-section" class="guavajam-directory">'
                 '<ol class="guavajam-editions guavajam-record-list">' +
                 ''.join(_history_row(item, links_prefix=root + 'editions/') for item in chunk) +
                 '</ol>')
        if not entries:
            body += '<p>No published versions.</p>'
        body += _static_pager(number, len(chunks), first_href='index.html' if first else '../index.html',
                              page_prefix='page/' if first else '')
        body += '</section>' + search_listing_close(interactive=download is not None)
        destination.write_text(page(title if first else f'{title} — page {number}',
                                    body, search=download is not None, ancestors=crumbs,
                                     breadcrumb_current=title if first else f'Page {number}', site_origin=site_origin,
                                     feed_href=None if provisional else root + 'feed.atom', feed_title=title + ' — Editions', provisional=provisional), encoding='utf-8')


def _write_documents(output, entries, *, collection, runtime, downloads, native=False, site_origin=None, provisional=False):
    for position, (revision, _, date, _) in enumerate(entries, 1):
        version_label = 'Draft' if provisional else 'v' + str(position)
        read = output / 'editions' / revision / 'read'
        download = downloads.get(revision)
        view_path = read / 'VIEW.json'
        view = json.loads(view_path.read_text('utf-8'))
        from .navigation_manifest import load_navigation
        navigation = load_navigation(read, view, allow_preview=provisional)
        documents = [(path, doc) for path, doc in view['documents'].items()
                     if path != 'content/manuscript.md']
        chunks = _slices(documents)
        title = view['facts']['title']
        for number, chunk in enumerate(chunks, 1):
            first = number == 1
            read_root = '' if first else '../../'
            root = read_root + '../../../'
            target = read / 'documents.html' if first else read / 'documents' / 'page' / f'{number}.html'
            target.parent.mkdir(parents=True, exist_ok=True)
            crumbs = (((root + '../../index.html', 'GuavaJam'),) if collection else ()) + (
                (root + 'index.html', title), (read_root + 'index.html', version_label))
            controls = ''
            if download is not None:
                controls = _sqlite_controls(kind='documents', edition=revision, root=root,
                                         runtime=runtime, download=download, provisional=provisional)
            body = search_listing_open('Documents', len(documents), controls=controls,
                database_href=root + 'editions/' + revision + '/search/documents.sqlite' if native else None)
            body += ('<section id="guavajam-static-section" class="guavajam-directory">' +
                     document_directory({'documents': {path: {**doc, 'metadata': navigation['documents'][path].get('metadata', [])}
                                                     for path, doc in chunk}}, prefix=read_root,
                                        headings=True))
            body += _static_pager(number, len(chunks),
                                  first_href='documents.html' if first else '../../documents.html',
                                  page_prefix='documents/page/' if first else '')
            body += '</section>' + search_listing_close(interactive=download is not None)
            html = page('Documents' if first else f'Documents — page {number}', body,
                        search=download is not None, ancestors=crumbs, breadcrumb_current='Documents', site_origin=site_origin, provisional=provisional)
            target.write_text(html, encoding='utf-8')
            relative = target.relative_to(read).as_posix()
            view['files'][relative] = hashlib.sha256(html.encode('utf-8')).hexdigest()
        view_path.write_bytes(encoded(view))



def _write_contents(output, entries, *, collection, site_origin=None, provisional=False):
    """Give every source document the same script-free author-outline view."""
    from .citation_routes import document_contents, relative_href
    from .navigation import section_outline
    for position, (revision, _, _, _) in enumerate(entries, 1):
        version_label = 'Draft' if provisional else 'v' + str(position)
        read = output / 'editions' / revision / 'read'
        view_path = read / 'VIEW.json'
        view = json.loads(view_path.read_text('utf-8'))
        from .navigation_manifest import load_navigation
        navigation = load_navigation(read, view, allow_preview=provisional)
        manuscript = navigation['canonical']['manuscript']
        for source, doc in navigation['documents'].items():
            relative = document_contents(doc['view'])
            reader_href = relative_href(relative, doc['view'])
            roots = section_outline(doc['anchors'])

            def contents(nodes):
                return '<ol>' + ''.join(
                    '<li><p class="guavajam-contents-entry guavajam-scrollline" tabindex="0" aria-label="Contents entry: ' + escape(node['record']['title'], quote=True) + '">'
                    '<a class="guavajam-contents-link" href="' + escape(reader_href, quote=True) + '#' + escape(node['record']['anchor'], quote=True) +
                    '" aria-label="Go to section ' + escape(node['record']['title'], quote=True) + '">' + link_icon('link', 'Go to section') + '</a>' +
                    '<span class="guavajam-link-label">' + escape(node['record']['title']) + '</span></p>' +
                    (contents(node['children']) if node['children'] else '') + '</li>'
                    for node in nodes) + '</ol>'

            ancestors = ((( '../../../../../index.html', 'GuavaJam'),) if collection else ()) + (
                ('../../../index.html', view['facts']['title']), ('index.html', version_label))
            if source != manuscript:
                ancestors += ((doc['view'], doc['title']),)
            ancestors = tuple((relative_href(relative, href), label) for href, label in ancestors)
            kind = 'Manuscript' if source == manuscript else 'Document'
            body = '<h2>Table of Contents</h2>' + ('<nav class="guavajam-contents-directory" aria-label="' + kind + ' outline">'
                    '<div class="guavajam-contents-list">' + contents(roots) + '</div></nav>' if roots
                    else '<p>No individually titled sections were declared in this ' + kind.lower() + '.</p>')
            html = page(doc['title'] + ' — Contents', body,
                        ancestors=ancestors, breadcrumb_current='Contents', site_origin=site_origin, provisional=provisional)
            target = read / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(html, encoding='utf-8')
            view['files'][relative] = hashlib.sha256(html.encode('utf-8')).hexdigest()
        view_path.write_bytes(encoded(view))


def _write_search(output, entries, *, collection, runtime, downloads, native, site_origin=None, provisional=False):
    """An edition search surface has no independently generated passage listing."""
    for position, (revision, _, _, _) in enumerate(entries, 1):
        version_label = 'Draft' if provisional else 'v' + str(position)
        read = output / 'editions' / revision / 'read'
        view_path = read / 'VIEW.json'
        view = json.loads(view_path.read_text('utf-8'))
        title = view['facts']['title']
        root = '../../../'
        crumbs = (((root + '../../index.html', 'GuavaJam'),) if collection else ()) + (
            (root + 'index.html', title), ('index.html', version_label))
        descriptor = downloads.get(revision)
        controls = (_sqlite_controls(kind='passages', edition=revision, root=root,
                     runtime=runtime, download=descriptor, provisional=provisional) if descriptor else '')
        total = sum(len(doc['anchors']) for doc in view['documents'].values())
        body = search_listing_open('Passages', total, controls=controls,
            result_class='guavajam-passages', dedicated=True,
            database_href=root + 'editions/' + revision + '/search/passages.sqlite' if native else None)
        body += search_listing_close(interactive=descriptor is not None)
        html = page(title + ' — Search', body, search=descriptor is not None,
                    ancestors=crumbs, breadcrumb_current='Search', site_origin=site_origin, provisional=provisional)
        raw = html.encode('utf-8')
        (read / 'search.html').write_bytes(raw)
        view['files']['search.html'] = hashlib.sha256(raw).hexdigest()
        view_path.write_bytes(encoded(view))


def build_directories(output, editions, *, collection, search_assets, databases, site_origin=None, proposed=None):
    """Select the physical artifact for each directory, never all-history SQL filtering."""
    output = Path(output)
    provisional = proposed is not None
    if provisional:
        from .proposed_version import ProposedVersion
        if not isinstance(proposed, ProposedVersion) or len(editions) != 1 or editions[0][:3] != (proposed.revision, 'Draft', ''):
            raise ValueError('draft directories require one exact proposed source')
    interactive = databases is not None and (bool(search_assets) or (output / 'search.js').is_file())
    runtime = '../../' if search_assets else ''

    def download(database):
        descriptor = emit_download(database)
        parent = database.parent.relative_to(output).as_posix()
        if parent != '.':
            descriptor['url'] = parent + '/' + descriptor['url']
            if descriptor.get('facets'):
                descriptor['facets']['url'] = parent + '/' + descriptor['facets']['url']
        return descriptor

    downloads = {scope: {sha: download(path) for sha, path in value.items()}
                 if isinstance(value, dict) else download(value)
                 for scope, value in (databases or {}).items()}
    if databases is not None:
        (output / 'SEARCH.json').write_bytes(encoded({
            'schema': 'guavajam.search-routing.v1',
            'versions': downloads['versions'], 'history': downloads['history']}))
        for revision, _, _, _ in editions:
            (output / 'editions' / revision / 'search' / 'SEARCH.json').write_bytes(encoded({
                'schema': 'guavajam.search-routing.v1',
                **{scope: downloads[scope][revision] for scope in ['documents', 'passages']}}))
    title = (json.loads((output / 'editions' / editions[-1][0] / 'BIBLIOGRAPHY.json').read_text())['facts']['title']
             if editions else 'Unpublished work')
    _write_work(output, editions, title, collection=collection, runtime=runtime,
                download=downloads['versions'] if interactive else None,
                database_href='versions.sqlite' if databases is not None else None, site_origin=site_origin, provisional=provisional)
    _write_documents(output, editions, collection=collection, runtime=runtime,
                     downloads=downloads['documents'] if interactive else {}, native=databases is not None,
                     site_origin=site_origin, provisional=provisional)
    _write_contents(output, editions, collection=collection, site_origin=site_origin, provisional=provisional)
    _write_search(output, editions, collection=collection, runtime=runtime,
                  downloads=downloads['passages'] if interactive else {}, native=databases is not None,
                  site_origin=site_origin, provisional=provisional)
