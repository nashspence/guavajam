"""One metadata introduction shared by portable, draft and published readers."""
from __future__ import annotations

from html import escape
from pathlib import PurePosixPath

from guavajam.bibliography import ordered_authors

from .citation_routes import relative_href, source_download
from .icons import disclosure_summary, download_icon, icon, link_icon, link_mime


SUBJECT_FIELDS = (
    ('subject_scheme', 'Scheme'), ('classification_code', 'Classification code'),
    ('scheme_uri', 'Scheme URI'), ('value_uri', 'Value URI'), ('language', 'Language'),
)


def _literal_value(value):
    """Display exact declared values, including the distinction between empties."""
    def empty(kind):
        return '<span class="guavajam-metadata-empty">(empty ' + kind + ')</span>'

    def text(item):
        return escape(item) if item else empty('string')

    if isinstance(value, list):
        if not value:
            return empty('list')
        return ('<ul class="guavajam-metadata-values" role="list">' +
                ''.join('<li>' + text(item) + '</li>' for item in value) + '</ul>')
    return text(value)


def _field(label, value, *, css='', heading=False, literal=False):
    content = _literal_value(value) if literal else escape(str(value))
    if heading:
        content = '<h1>' + content + '</h1>'
    return ('<div class="guavajam-metadata-field' + (' ' + css if css else '') + '">'
            '<dt>' + escape(label) + '</dt><dd>' + content + '</dd></div>')


def _metadata_link(label, href, *, download=False, format_name=''):
    """Purpose-only visible names; preserve exact destinations and file types."""
    mime = link_mime(href) if download else ''
    attrs = (' download type="' + escape(mime, quote=True) + '"' if download else '')
    accessible = label + (' (' + format_name + ')' if format_name else '')
    title = label + (' (' + mime + ')' if mime else '')
    # The whole label is the link, including in CSS-free clients. Do not let
    # generic prose decoration reintroduce a visible MIME suffix.
    return ('<li><a href="' + escape(href, quote=True) + '"' + attrs +
            ' data-guavajam-icon="" lang="en" aria-label="' + escape(accessible, quote=True) +
            '" title="' + escape(title, quote=True) + '">' +
            icon(download_icon(mime) if download else 'link') +
            '<span>' + escape(label) + '</span></a></li>')


def _links_field(links):
    return ('<div class="guavajam-metadata-field"><dt>Links</dt><dd>'
            '<ul class="guavajam-metadata-links" role="list">' +
            ''.join(links) + '</ul></dd></div>')


def reader_metadata(*, facts, publication, source, revision, source_sha256, view,
                    fields=(), metadata_anchor=None, used=(), issued=None, provisional=False, source_bundle=False):
    """Present only supplied verified facts; draft readers invent no issuance record.

    Generated section IDs avoid source IDs. The declared-metadata source anchor
    remains on its own group with exactly one source permalink for citation tools.
    """
    if provisional and issued is not None:
        raise ValueError('provisional metadata cannot contain issuance')
    used = set(used)
    if metadata_anchor:
        used.add(metadata_anchor)

    def fresh(base):
        identifier, number = base, 1
        while identifier in used:
            number += 1
            identifier = base + '-' + str(number)
        used.add(identifier)
        return identifier

    def group(name, identifier, content, *, fields=True):
        identifier = fresh(identifier)
        heading = fresh(identifier + '-heading')
        if fields:
            content = '<dl class="guavajam-metadata-fields">' + content + '</dl>'
        return ('<section class="guavajam-metadata-branch" id="' + escape(identifier, quote=True) +
                '" aria-labelledby="' + heading + '"><h2 id="' + heading + '">' +
                escape(name) + '</h2>' + content + '</section>')

    manuscript = source == 'content/manuscript.md'
    introduction = _field('Title', facts['title'], heading=True)
    if manuscript:
        authors = ordered_authors(facts)
        for number, author in enumerate(authors, 1):
            introduction += _field('Author' if len(authors) == 1 else f'Author {number}', author['name'])
            if author.get('orcid'):
                introduction += _field('ORCID', author['orcid'])
        if facts.get('schema_type'):
            introduction += _field('Type', facts['schema_type'])
    if facts.get('abstract'):
        introduction += _field('Abstract', facts['abstract'])
    if manuscript:
        for kind, value in sorted(facts.get('identifiers', {}).items()):
            introduction += _field(kind.upper(), value)

    provenance = _field('Git commit', revision, css='guavajam-metadata-identity')
    if manuscript and issued:
        date = issued['published']
        provenance += ('<div class="guavajam-metadata-field"><dt>Publication date</dt>'
                       '<dd><time datetime="' + escape(date, quote=True) + '">' + escape(date) + '</time></dd></div>' +
                       _field('Commit message', issued['message'], css='guavajam-message'))
    download = relative_href(view, source_download(view))
    cited = str(PurePosixPath(download).with_suffix('.citation.json'))
    if manuscript and issued:
        cited = relative_href(view, '../CITATION.json')
    provenance += _field('Source path', source) + _field('Source SHA-256', source_sha256)
    links = [_metadata_link('Source document', download, download=True, format_name='GFM'),
             _metadata_link('Draft source identity' if provisional else 'Canonical citation', cited, download=True, format_name='JSON')]
    if issued:
        links.append(_metadata_link('Verification record', relative_href(view, '../SOURCE.json'),
                                    download=True, format_name='JSON'))
        if manuscript:
            committer = issued['committer']
            if committer['name']:
                identity = escape(committer['name'])
                if committer['email']:
                    identity = '<a href="mailto:' + escape(committer['email'], quote=True) + '">' + identity + '</a>'
                provenance += '<div class="guavajam-metadata-field"><dt>Committer</dt><dd>' + identity + '</dd></div>'
        links.append(_metadata_link('Source repository', relative_href(view, '../source.bundle'),
                                    download=True, format_name='Git bundle'))
        if manuscript and issued['repository']:
            provenance += _field('Repository location', issued['repository'])
        if not manuscript:
            links.append(_metadata_link('Manuscript', relative_href(view, 'index.html')))
    if provisional and source_bundle:
        links.append(_metadata_link('Source repository', relative_href(view, '../source.bundle'),
                                    download=True, format_name='Git bundle'))
    provenance += _links_field(links)

    rights = _field('Rights', publication.get('rights') or 'No rights statement declared')
    locator_body = ''
    for kind, items in [('Subjects', publication.get('subjects', ())),
                        ('Tags', publication.get('keywords', ()))]:
        if not items:
            continue
        heading = fresh('locator-' + kind.lower() + '-heading')
        locator_body += ('<section class="guavajam-metadata-locator-group" aria-labelledby="' +
                         heading + '"><h3 id="' + heading + '">' + kind + '</h3>'
                         '<ul class="guavajam-metadata-locators" role="list">')
        for item in items:
            name = item['subject'] if kind == 'Subjects' else item
            locator_body += ('<li class="guavajam-metadata-leaf">'
                             '<p class="guavajam-metadata-value">' + escape(name) + '</p>')
            if kind == 'Subjects':
                details = ''.join(_field(label, item[key]) for key, label in SUBJECT_FIELDS if item.get(key))
                if details:
                    locator_body += '<dl class="guavajam-metadata-fields">' + details + '</dl>'
            locator_body += '</li>'
        locator_body += '</ul></section>'
    if not locator_body:
        locator_body = '<p>No subjects or tags declared.</p>'

    body = '<dl class="guavajam-metadata-fields">' + introduction + '</dl>'
    context = ''
    if publication.get('language'):
        context += group('Language', 'publication-language',
                         '<p class="guavajam-metadata-value">' + escape(publication['language']) + '</p>',
                         fields=False)
    context += group('Provenance', 'provenance', provenance) + group('Rights', 'rights', rights)
    context += group('Locators', 'locators', locator_body, fields=False)
    if not manuscript and fields:
        if not metadata_anchor:
            raise ValueError('declared document metadata requires its verified source anchor')
        anchor = escape(metadata_anchor, quote=True)
        declared = ''.join(_field(label, value, literal=True) for label, value in fields)
        # The adjacent lists read as one introduction, but only the committed
        # declared values own this passage identity and its citation controls.
        body += ('<div class="guavajam-declared-metadata" id="' + anchor +
                 '" role="group" aria-label="Declared metadata">'
                 '<div class="guavajam-metadata-passage-controls">'
                 '<a class="guavajam-permalink" lang="en" href="#' + anchor +
                 '" aria-label="Permalink to declared metadata">' + link_icon('hash', 'Permalink') +
                 '</a></div><dl class="guavajam-metadata-fields">' + declared + '</dl></div>')
    # Publication context is always present in the HTML, but opens only
    # at the reader's request.
    body += ('<details class="guavajam-metadata-disclosure">' +
             disclosure_summary('Publication metadata') + context + '</details>')
    return '<header class="guavajam-reader-metadata">' + body + '</header>'
