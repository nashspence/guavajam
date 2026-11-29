"""One bounded Passages index per signed version, across all its documents.

NAV determines source order; GuavaJam verifies canonical source citations. This
index remains traversable through ordinary HTML links without JavaScript.
"""
from __future__ import annotations

import hashlib
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath

from guavajam.bibliography import author_text, ordered_authors
from guavajam.catalog import CatalogError, encoded
from guavajam.publication_commit import citation

from .citation_routes import (citation_fragment, citation_href, citation_page,
                              passage_json, passage_target, relative_href)
from .pagination import PAGE_SIZE, iter_pages, _static_pager
from .site import citation_control, page
from .icons import icon, link_icon


def add_passage_links(html, view, source, anchors, start):
    """Add Cite links from verified source permalinks, never renderer IDs.

    Ordinary links stay beside their permalink; a media action list puts its
    two explicit Cite links first. Preserve every other HTML byte and cache.
    """
    # Reader Cite links target only the central index; canonical identity
    # remains (revision, source, anchor), not a presentation URL.
    routes = {record['anchor']: relative_href(
        view, citation_href(source, start + record['position'], record['anchor']))
        for record in anchors}
    offsets = [0, *(index + 1 for index, char in enumerate(html) if char == '\n')]
    edits, stack, found = [], [], set()
    void = set('area base br col embed hr img input link meta param source track wbr'.split())

    class Passages(HTMLParser):
        media = None

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            classes = attrs.get('class', '').split()
            target = attrs.get('href', '')
            anchor = target[1:] if target.startswith('#') else None
            cited = (tag == 'a' and 'guavajam-permalink' in classes and anchor in routes)
            media_list = tag == 'ul' and 'guavajam-media-linkline' in classes
            if media_list:
                if self.media is not None:
                    raise CatalogError('citations: nested media action lists')
                line, column = self.getpos()
                scope = attrs.get('data-guavajam-media-scope', 'av')
                if scope not in {'av', 'image-unanchored', 'image-only', 'image-described', 'code-only'}:
                    raise CatalogError('citations: invalid media action scope')
                self.media = (offsets[line - 1] + column + len(self.get_starttag_text()), [], scope)
            role = attrs.get('data-guavajam-media-target')
            if role is not None and (not cited or self.media is None
                                     or role not in {'video', 'audio', 'transcript', 'image', 'description', 'code'}):
                raise CatalogError('citations: invalid media permalink')
            if tag not in void:
                stack.append((tag, anchor if cited else None, role, media_list))

        def handle_endtag(self, tag):
            if tag in void:
                return
            if not stack or stack[-1][0] != tag:
                raise CatalogError('citations: unbalanced generated reading HTML')
            _, anchor, role, media_list = stack.pop()
            if anchor is not None:
                if anchor in found:
                    raise CatalogError('citations: duplicate generated source permalink')
                found.add(anchor)
                if role is not None:
                    self.media[1].append((anchor, role))
                else:
                    if self.media is not None:
                        raise CatalogError('citations: unlabeled media permalink')
                    line, column = self.getpos()
                    end = html.index('>', offsets[line - 1] + column) + 1
                    edits.append((end, '<a class="guavajam-passage-cite" lang="en" href="' +
                                  escape(routes[anchor], quote=True) +
                                  '" aria-label="Cite committed source passage ' + escape(anchor, quote=True) +
                                  '">' + link_icon('quote', 'Cite') + '</a>'))
            if media_list:
                offset, targets, scope = self.media
                expected = {'av': {('video', 'transcript'), ('audio', 'transcript')},
                            'image-unanchored': {()}, 'image-only': {('image',)},
                            'image-described': {('image', 'description')}, 'code-only': {('code',)}}
                if tuple(role for _, role in targets) not in expected[scope]:
                    raise CatalogError('citations: media action list lost its verified permalink targets')
                links = []
                for anchor, role in targets:
                    label = 'Cite ' + role
                    description = {'transcript': 'Cite the committed transcript section',
                                   'description': 'Cite the committed visual description section',
                                   'image': 'Cite the committed source section containing the image',
                                   'code': 'Cite the committed source section containing the code listing'}.get(
                                       role, 'Cite the committed source section declaring the ' + role)
                    links.append('<li><a class="guavajam-passage-cite" lang="en" href="' +
                                 escape(routes[anchor], quote=True) + f'" aria-label="{label}" title="{description}">' +
                                 icon('quote') + f'<span>{label}</span></a></li>')
                if links:
                    edits.append((offset, ''.join(links)))
                self.media = None

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)
            if tag not in void:
                self.handle_endtag(tag)

    parser = Passages(convert_charrefs=True)
    parser.feed(html)
    parser.close()
    if stack or found != set(routes):
        raise CatalogError('citations: generated reading HTML lost a declared source permalink')
    parts, previous = [], 0
    for offset, extra in sorted(edits):
        parts.extend((html[previous:offset], extra))
        previous = offset
    return ''.join(parts) + html[previous:]


def build_citation_pages(output, editions, *, collection, runtime, downloads, site_origin=None):
    """Emit one bounded human citation listing per version, plus exact JSON records.

    No parallel per-document citation HTML is generated. Both static and SQLite
    links use the same source-order offsets and one set of citation identities.
    """
    from .directory_pages import _sqlite_controls, search_listing_open, search_listing_close

    for position, (revision, _, published, _) in enumerate(editions, 1):
        read = Path(output) / 'editions' / revision / 'read'
        download = downloads.get(revision)
        view_path = read / 'VIEW.json'
        view = json.loads(view_path.read_text('utf-8'))
        from .navigation_manifest import load_navigation
        navigation = load_navigation(read, view)
        proof = json.loads((read.parent / 'SOURCE.json').read_text('utf-8'))
        # GuavaJam verifies source membership; do not substitute HTML IDs as proof.
        proof['documents'] = {source: frozenset(anchors) for source, anchors in proof['documents'].items()}
        title = view['facts']['title']
        authors = author_text(ordered_authors(view['facts']), identifiers=False)

        def write(relative, raw):
            target = read / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            view['files'][relative] = hashlib.sha256(raw).hexdigest()

        total = sum(len(document['anchors']) for document in view['documents'].values())
        pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)

        def records():
            for source in sorted(navigation['documents']):
                document = navigation['documents'][source]
                for anchor in document['anchors']:
                    yield source, view['documents'][source], {'anchor': anchor['anchor'], 'title': anchor['title']}

        for number, chunk in enumerate(iter_pages(records()), 1):
            filename = citation_page((number - 1) * PAGE_SIZE)

            def relative(target):
                return relative_href(filename, target)

            root = relative('../../../') + '/'
            ancestors = (((relative('../../../../../index.html'), 'GuavaJam'),) if collection else ()) + (
                (relative('../../../index.html'), title),
                (relative('index.html'), 'v' + str(position)),)
            controls = ''
            if download is not None:
                controls = _sqlite_controls(kind='citations', edition=revision,
                                         root=root, runtime=runtime, download=download)
            body = search_listing_open('Passages', total, controls=controls, result_class='guavajam-citation-list')
            body += '<section id="guavajam-static-section" class="guavajam-directory">'
            pager = _static_pager(number, pages, first_href=relative(citation_page()),
                                  page_prefix=relative('passages/page') + '/')
            if chunk:
                body += '<ol class="guavajam-citation-list guavajam-record-list">'
                for source, document, record in chunk:
                    anchor = record['anchor']
                    reader = document['view']
                    document_title = document['title'] if source != proof['manuscript'] else ''
                    cited = citation(proof, anchor=anchor, document=source)
                    json_file = passage_json(reader, anchor)
                    write(json_file, encoded(cited))
                    body += ('<li class="guavajam-citation-entry" id="' +
                             citation_fragment(source, anchor) + '" tabindex="-1">'
                             '<article><h3><a href="' + escape(relative(passage_target(document, anchor)), quote=True) + '">' +
                             escape(record['title'] or '#' + anchor) + '</a></h3>' +
                             citation_control(cited, relative(json_file), title=title, authors=authors,
                                              published=published, edition_number=position,
                                              document_title=document_title) + '</article></li>')
                body += '</ol>'
            else:
                body += '<p>No individually citable passages were declared.</p>'
            body += pager + '</section>' + search_listing_close(interactive=download is not None)
            html = page(title + ' — Passages' + (f' — page {number}' if number > 1 else ''),
                        body, search=download is not None, ancestors=ancestors,
                        breadcrumb_current='Passages', site_origin=site_origin)
            write(filename, html.encode('utf-8'))
        view_path.write_bytes(encoded(view))
