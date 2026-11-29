"""Native code presentation and conservative committed-fence retrieval."""
from __future__ import annotations

import re

from guavajam.validate_sources import visible_lines

from .presentation import _remove_heading_permalink, media_action_list, media_unit_indices


def fenced_payloads(source):
    """Locate unindented source fences under genuine manuscript anchors.

    The source validator hides code, math and nested HTML before exposing
    anchors. Do not search rendered text or a different section for a match.
    Indented fences and indented code remain readable but are not exported.
    """
    lines = source.splitlines(keepends=True)
    visible, _ = visible_lines(source)
    payloads = {}
    for number, text in visible:
        anchor = re.fullmatch(r'<a id="([a-z0-9]+(?:-[a-z0-9]+)*)"></a>', text)
        if anchor is None:
            continue
        cursor = number
        while cursor < len(lines) and not lines[cursor].strip():
            cursor += 1
        if cursor == len(lines) or not re.match(r'#{2,5}[ \t]+', lines[cursor]):
            continue
        cursor += 1
        while cursor < len(lines) and not lines[cursor].strip():
            cursor += 1
        if cursor == len(lines):
            continue
        opening = re.fullmatch(r'(`{3,}|~{3,})([^\r\n]*)\r?\n', lines[cursor])
        if opening is None:
            continue
        fence = opening[1]
        closing = re.compile(re.escape(fence[0]) + '{' + str(len(fence)) + r',}[ \t]*(?:\r?\n)?\Z')
        start = cursor + 1
        for end in range(start, len(lines)):
            if closing.fullmatch(lines[end]):
                payloads[anchor[1]] = ''.join(lines[start:end]).encode('utf-8')
                break
    return payloads


def present_code_listings(ast, source, download_for):
    """Keep native blocks; only dedicated existing sections gain apparatus."""
    blocks = ast['blocks']
    inside_media = media_unit_indices(blocks)
    payloads = fenced_payloads(source)
    result = []
    for index, block in enumerate(blocks):
        if block.get('t') != 'CodeBlock' or index in inside_media:
            result.append(block)
            continue
        owner = blocks[index - 1] if index else {}
        following = blocks[index + 1] if index + 1 < len(blocks) else None
        dedicated = (owner.get('t') == 'Header' and owner['c'][0] > 1
                     and owner['c'][1][0] and index - 1 not in inside_media
                     and (following is None or following.get('t') == 'Header'))
        actions = ''
        if dedicated:
            anchor = owner['c'][1][0]
            _remove_heading_permalink(owner)
            raw = payloads.get(anchor)
            # Pandoc's displayed string omits the last newline and normalizes
            # CRLF. Equality proves which payload is shown; export the original
            # UTF-8 bytes, including its actual line endings and final newline.
            faithful = (raw is not None and
                        raw.decode('utf-8').replace('\r\n', '\n').removesuffix('\n') == block['c'][1])
            source_url, filename = download_for(raw) if faithful else (None, '')
            actions = media_action_list('code', source_url, 'text/plain',
                                        [('code', '#' + anchor)], filename=filename, scope='code-only')
        def raw_html(html):
            return {'t': 'RawBlock', 'c': ['html', html]}
        result.extend([raw_html('<div class="guavajam-media-unit guavajam-media-unit-code">'),
                       raw_html('<div class="guavajam-media guavajam-code">'), block])
        if actions:
            result.append(raw_html(actions))
        result.append(raw_html('</div></div>'))
    ast['blocks'] = result
    return ast
