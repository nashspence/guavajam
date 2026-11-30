"""Verified passage citation downloads, independent of search."""
from __future__ import annotations

from html import escape
from html.parser import HTMLParser

from guavajam.catalog import CatalogError
from .citation_routes import passage_json, relative_href
from .icons import icon, link_icon


def add_passage_links(html, view, anchors):
    """Add Cite links from verified source permalinks, never renderer IDs.

    Ordinary links stay beside their permalink; a media action list puts its
    two explicit Cite links first. Preserve every other HTML byte and cache.
    """
    routes = {record['anchor']: relative_href(view, passage_json(view, record['anchor']))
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
                                  '" download type="application/json" data-guavajam-icon="" '
                                  'aria-label="Download passage citation (JSON): ' + escape(anchor, quote=True) +
                                  '" title="Download passage citation (JSON)">' + link_icon('file-json', 'Cite') + '</a>'))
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
                                 escape(routes[anchor], quote=True) + '" download type="application/json" data-guavajam-icon="" ' +
                                 f'aria-label="{label} (download JSON)" title="{description} (download JSON)">' +
                                 icon('file-json') + f'<span>{label}</span></a></li>')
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
