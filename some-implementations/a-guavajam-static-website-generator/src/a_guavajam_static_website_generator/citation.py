"""Readable metadata and exact Git identities, shared by every generated surface."""
from html import escape
from guavajam.bibliography import citation_parts
from .icons import link_icon


def edition_label(position):
    """The verified first-parent sequence, not a publisher-claimed timestamp."""
    return 'v' + str(position)


def citation_presentation(record, href, *, title='', authors='', published='', edition_number=None,
                          document_title='', provisional=False):
    """Use the core plain-text parts for the remaining static HTML presentation."""
    description, source = citation_parts(record, title=title, authors=authors,
        published=published, edition_label=edition_label(edition_number) if edition_number is not None else '',
        document_title=document_title, provisional=provisional)
    return {'description': description, 'source': source, 'href': href,
            'label': 'Download draft source identity JSON' if provisional else 'Download official citation JSON'}


def citation_control(record, href, *, heading=False, **options):
    """Readable Git citation, optionally carrying the document's real title."""
    if record is None:
        return ''
    data = citation_presentation(record, href, **options)

    def inline(parts, *, title_heading=False):
        rendered = []
        for kind, value in parts:
            item = escape(value) if kind == 'text' else '<' + kind + '>' + escape(value) + '</' + kind + '>'
            if title_heading and kind == 'cite':
                item = '<h1 class="guavajam-citation-title">' + item + '</h1>'
                title_heading = False
            rendered.append(item)
        return ''.join(rendered)

    # A bibliography describes a source; it is not a quotation from that source.
    # The description is flow content so its title can be a native heading.
    return ('<div class="guavajam-citation" role="group" aria-label="Git source citation">'
            + ('<div class="guavajam-citation-description">' +
               inline(data['description'], title_heading=heading) + '</div>' if data['description'] else '') +
            '<p class="guavajam-citation-source">' + inline(data['source']) + '</p>' +
            '<a href="' + escape(data['href'], quote=True) + '" download type="application/json" '
            'data-guavajam-icon="" aria-label="' + data['label'] + '" '
            'title="Download citation JSON (application/json)">' + link_icon('file-json', 'Download JSON') + '</a></div>')
