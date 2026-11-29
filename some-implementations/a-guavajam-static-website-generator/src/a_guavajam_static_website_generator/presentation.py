"""Semantic HTML presentation of source headings, contents, overflow and code."""
from __future__ import annotations
from collections import Counter
from html import escape
from html.parser import HTMLParser
import re
from guavajam.asset_policy import AssetError
from guavajam.source_ast import walk,plain_text
from .navigation import manuscript_anchor as _anchor_from_block, contents_blocks, extract
from .icons import icon, inline_icon

FORMAL_LABEL = re.compile(
    r"^(Definition|Theorem|Proposition|Lemma|Corollary|Proof|Axiom|Remark|Example)"
    r"(?:\s+[0-9]+(?:\.[0-9]+)*)?(?:\s+—\s+.+)?$"
)

FORMAL_KINDS = frozenset({
    "definition", "theorem", "proposition", "lemma", "corollary",
    "proof", "axiom", "remark", "example",
})





def prepare_presentation_ast(ast: dict, navigation=None) -> dict:
    """Render explicit source anchors, formal headings and native contents navigation."""
    navigation = navigation if navigation is not None else extract(ast)
    old = ast.get("blocks", [])
    new: list[dict] = []
    ids: set[str] = set()
    i = 0
    while i < len(old):
        block = old[i]
        anchored = _anchor_from_block(block)
        if anchored is not None:
            if i + 1 >= len(old) or old[i + 1].get("t") != "Header":
                raise AssetError("stable anchor is not attached to a heading")
            heading = old[i + 1]
            if heading["c"][0] == 1:
                raise AssetError("H1 must not have a section anchor")
            if anchored in ids:
                raise AssetError("duplicate stable section IDs")
            heading["c"][1][0] = anchored
            i += 1
            block = heading
        if block.get("t") == "Header":
            level, attr, title = block["c"]
            if level > 1 and not anchored:
                raise AssetError("published section requires an explicit stable anchor")
            if level==1:attr[0]=""
            if attr[0] and attr[0] in ids:
                raise AssetError("duplicate published heading IDs")
            ids.add(attr[0])
            if level > 1:
                label = FORMAL_LABEL.fullmatch(plain_text(title))
                if label:
                    kind = label.group(1).lower()
                    if kind not in FORMAL_KINDS:
                        raise AssetError("unsupported formal block")
                    attr[1].append("guavajam-formal-heading")
                    attr[1].append("guavajam-" + kind)
                    attr[2].append(["data-guavajam-kind", kind])
                if anchored:
                    # Author-written #fragment links stay local in downloaded copies.
                    # Keep the permalink separate from any links in the heading text.
                    link_attr = ["", ["guavajam-permalink"], [
                        ["lang", "en"], ["aria-label", "Permalink to section " + anchored],
                    ]]
                    title.extend([{"t": "Space"}, {"t": "Link", "c": [
                        link_attr, [inline_icon("hash", "Permalink")], ["#" + anchored, ""],
                    ]}])
        new.append(block)
        i += 1

    contents = contents_blocks(navigation['anchors'], ids)
    if contents:
        # Supporting documents have source titles; manuscripts use metadata citations.
        title_index = next((j for j, block in enumerate(new) if block.get("t") == "Header"
                            and block["c"][0] == 1), None)
        contents_index = 0 if title_index is None else title_index + 1
        new[contents_index:contents_index] = contents
    if contents:
        ast.setdefault("meta", {})["guavajam_has_contents"] = {"t": "MetaBool", "c": True}
    ast["blocks"]=new
    return wrap_reading_blocks(ast)


def make_media(item, *, paired=False):
    kind = item['kind']
    attrs = f'controls playsinline preload="metadata" aria-label="{escape(item['title'], quote=True)}"' if kind == 'video' else f'controls crossorigin="anonymous" preload="none" aria-label="{escape(item['title'], quote=True)}"'
    if kind == 'video':
        attrs += ' crossorigin="anonymous" poster="' + escape(item['poster'], quote=True) + '"'
    source = escape(item['src'], quote=True)
    mime = 'video/mp4' if kind == 'video' else 'audio/mpeg'
    out = ['<figure class="guavajam-media">', f'<{kind} {attrs} tabindex="0">',
           f'<source src="{source}" type="{mime}">']
    if 'captions' in item:
        out.append('<track kind="captions" src="' + escape(item['captions'], quote=True) +
                   '" srclang="' + escape(item['language'], quote=True) +
                   '" label="' + escape(item['label'], quote=True) + '" default>')
    out += [f'</{kind}>']
    if kind == 'video':
        out.append('<img class="guavajam-media-poster" src="' + escape(item['poster'], quote=True) + '" alt="">')
    out.append(f'<figcaption><span class="guavajam-media-title">{escape(item["title"])}</span> ')
    if paired:
        out.append(_media_linkline(item, mime))
    else:
        out.append(f'<span class="guavajam-media-actions"><a href="{escape(item["transcript"], quote=True)}">Transcript</a> '
                   f'<a href="{source}" download type="{mime}">Download {kind}</a></span>')
    out.extend(['</figcaption>', '</figure>'])
    return '\n'.join(out)


def _media_linkline(item, mime):
    kind = item['kind']
    return media_action_list(kind, item['src'], mime,
                             [(kind, '#' + item['id']), ('transcript', item['transcript'])])


def media_action_list(kind, source, mime, targets, *, filename='', scope='av'):
    """The same wrapped, independently labeled apparatus for every medium."""
    def permalink(role, target):
        label = role.capitalize() + ' permalink'
        return (f'<li><a class="guavajam-permalink" data-guavajam-media-target="{role}" '
                f'data-guavajam-icon="" lang="en" href="{escape(target, quote=True)}" '
                f'aria-label="{label}">' + icon('hash') + f'<span>{label}</span></a></li>')
    label = f'Download {kind} ({mime})'
    download = (f'<li><a href="{escape(source, quote=True)}" download' +
                (f'="{escape(filename, quote=True)}"' if filename else '') +
                f' type="{mime}" data-guavajam-icon="" lang="en" aria-label="{label}" title="{label}">' +
                icon('file-' + kind) +
                f'<span>Download {kind} <span class="guavajam-link-mime">({mime})</span></span></a></li>') if source is not None else ''
    description = (' and transcript' if scope == 'av' else
                   ' and visual description' if scope == 'image-described' else '')
    scope_attr = '' if scope == 'av' else f' data-guavajam-media-scope="{scope}"'
    return (f'<ul class="guavajam-media-linkline" role="list" lang="en" aria-label="{kind.capitalize()}{description} links"{scope_attr}>' +
            ''.join(permalink(role, target) for role, target in targets) + download + '</ul>')

def _remove_heading_permalink(heading):
    # Only remove the precise generated suffix, never an author-written link.
    _, attr, title = heading['c']
    link = title[-1] if title else {}
    if (len(title) < 2 or title[-2] != {'t': 'Space'} or link.get('t') != 'Link'
            or 'guavajam-permalink' not in link['c'][0][1]
            or link['c'][2][0] != '#' + attr[0]):
        raise AssetError('media actions: expected a generated source permalink')
    del title[-2:]


def group_media_transcripts(ast, media_blocks):
    """Group only adjacent, unambiguous media/transcript pairs after heading preparation."""
    blocks = ast['blocks']
    references = Counter(item['transcript'] for item in media_blocks.values())
    media_ids = {item['id'] for item in media_blocks.values()}
    owners = {}
    owner = None
    for block in blocks:
        if block.get('t') == 'Header':
            owner = block
        if id(block) in media_blocks:
            owners[id(block)] = owner
    result = []
    i = 0
    while i < len(blocks):
        block = blocks[i]
        item = media_blocks.get(id(block))
        heading = blocks[i + 1] if i + 1 < len(blocks) else None
        if (item is None or references[item['transcript']] != 1 or heading is None
                or heading.get('t') != 'Header'
                or heading['c'][1][0] != item['transcript'][1:]):
            result.append(block)
            i += 1
            continue
        level = heading['c'][0]
        end = i + 2
        while end < len(blocks):
            following = blocks[end]
            if following.get('t') == 'Header' and following['c'][0] <= level:
                break
            end += 1
        if any(id(child) in media_blocks for child in blocks[i + 2:end]):
            result.append(block)
            i += 1
            continue
        # A media id names a source section, not a generated figure or a time
        # range. Move exactly one pair of controls only when that section
        # actually owns this declaration and neither anchor has another role.
        owner = owners[id(block)]
        if (owner is not None and owner['c'][1][0] == item['id']
                and references['#' + item['id']] == 0
                and item['transcript'][1:] not in media_ids):
            _remove_heading_permalink(owner)
            _remove_heading_permalink(heading)
            block['c'][1] = make_media(item, paired=True)
        # A Pandoc Div beginning with a Header can move the source ID onto a
        # generated section. Explicit, renderer-owned boundaries keep IDs
        # on the actual source headings even when their controls move.
        title = escape(item['title'], quote=True)
        anchor = escape(item['transcript'][1:], quote=True)
        kind = item['kind']
        result.extend([
            {'t': 'RawBlock', 'c': ['html', f'<div class="guavajam-media-unit guavajam-media-unit-{kind}" role="group" aria-label="{title}">']},
            block,
            {'t': 'RawBlock', 'c': ['html', f'<section class="guavajam-transcript" aria-labelledby="{anchor}">']},
            *blocks[i + 1:end],
            {'t': 'RawBlock', 'c': ['html', '</section></div>']},
        ])
        i = end
    ast['blocks'] = result
    return ast



def _standalone_image(block):
    # Only a native, unlinked, top-level Markdown image is a display object.
    if block.get('t') in {'Para', 'Plain'} and len(block['c']) == 1:
        image = block['c'][0]
        if image.get('t') == 'Image' and plain_text(image['c'][1]):
            return image
    return None


def _description_link(block):
    # An explicit, visible ordinary GFM link opts in. Never infer a relationship
    # from the wording or proximity of a heading alone.
    if block.get('t') in {'Para', 'Plain'} and len(block['c']) == 1:
        node = block['c'][0]
        if node.get('t') == 'Link' and plain_text(node['c'][1]) == 'Visual description':
            target, title = node['c'][2]
            if target.startswith('#') and not title:
                return target[1:]
    return None


def media_unit_indices(blocks):
    """Existing objects own their bodies, including description code/images."""
    indices = set()
    inside = False
    for index, block in enumerate(blocks):
        if block.get('t') == 'RawBlock' and block['c'][0] == 'html':
            html = block['c'][1]
            if html.startswith('<div class="guavajam-media-unit '):
                inside = True
            if inside and html in {'</section></div>', '</div>', '</div></div>'}:
                indices.add(index)
                inside = False
                continue
        if inside:
            indices.add(index)
    return indices


def present_manuscript_images(ast, media_items, download_for):
    """Wrap standalone GFM images without inventing citation identities.

    A dedicated anchored section contains only its image, optionally followed
    by the explicit Visual description link to the immediately following
    distinct anchored prose section. Ambiguous relationships stay ordinary.
    """
    blocks = ast['blocks']
    reserved = {value for item in media_items
                for value in (item['id'], item['transcript'][1:])}
    references = Counter(target for block in blocks
                         if (target := _description_link(block)))
    inside_media = media_unit_indices(blocks)

    def heading_at(index):
        if 0 <= index < len(blocks) and blocks[index].get('t') == 'Header':
            return blocks[index]
        return None

    def section_end(index):
        level = blocks[index]['c'][0]
        end = index + 1
        while end < len(blocks):
            next_heading = heading_at(end)
            if next_heading is not None and next_heading['c'][0] <= level:
                break
            end += 1
        return end

    def raw(html):
        return {'t': 'RawBlock', 'c': ['html', html]}

    result = []
    i = 0
    while i < len(blocks):
        block = blocks[i]
        image = None if i in inside_media else _standalone_image(block)
        if image is None:
            result.append(block)
            i += 1
            continue
        owner = heading_at(i - 1)
        owner_id = owner['c'][1][0] if owner is not None else ''
        owned = bool(owner_id and owner_id not in reserved
                     and owner_id not in references and i - 1 not in inside_media)
        target = _description_link(blocks[i + 1]) if i + 1 < len(blocks) else None
        description = heading_at(i + 2) if target else None
        paired = False
        end = i + 1
        if (owned and target and references[target] == 1 and target not in reserved
                and description is not None and description['c'][1][0] == target
                and description['c'][0] >= 2 and target != owner_id):
            candidate_end = section_end(i + 2)
            contents = blocks[i + 3:candidate_end]
            # Avoid nested media units, a second image, or a conflicting anchor.
            paired = (any(child.get('t') in {'Para', 'Plain'} and plain_text(child) for child in contents)
                      and not any(child.get('t') == 'RawBlock'
                                  or child.get('t') == 'Header' and child['c'][1][0] in reserved
                                  or any(node['t'] == 'Image' for node in walk(child))
                                  for child in contents)
                      and not any(index in inside_media for index in range(i + 2, candidate_end)))
            if paired:
                end = candidate_end
        dedicated = owned and (paired or i + 1 == len(blocks) or heading_at(i + 1) is not None)
        targets = []
        if dedicated:
            _remove_heading_permalink(owner)
            targets.append(('image', '#' + owner_id))
        if paired:
            _remove_heading_permalink(description)
            targets.append(('description', '#' + target))
        scope = 'image-described' if paired else 'image-only' if dedicated else 'image-unanchored'
        source, mime, filename = download_for(image)
        # GFM's optional image title can identify the figure visibly; alt text
        # stays on the actual native image, not copied into a second paragraph.
        caption = image['c'][2][1]
        title = f'<span class="guavajam-media-title">{escape(caption)}</span>' if caption else ''
        actions = media_action_list('image', source, mime, targets, filename=filename, scope=scope)
        result.extend([raw('<div class="guavajam-media-unit guavajam-media-unit-image">'),
                       raw('<figure class="guavajam-media guavajam-image">'),
                       block, raw('<figcaption>' + title + actions + '</figcaption></figure>')])
        if paired:
            result.extend([raw(f'<section class="guavajam-media-description" aria-labelledby="{escape(target, quote=True)}">'),
                           *blocks[i + 2:end], raw('</section>')])
        result.append(raw('</div>'))
        i = end
    ast['blocks'] = result
    return ast


def prepare_code_focus(rendered: str) -> str:
    """Attach focus to native pre tags after pinned Pandoc syntax highlighting.

    Pandoc puts CodeBlock attributes on a surrounding div when highlighting,
    so an AST tabindex would focus the wrong box. Source HTML remains forbidden.
    """
    offsets = [0] + [match.end() for match in re.finditer("\n", rendered)]
    edits = []
    class CodeFocus(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag != "pre":
                return
            if any(key in {"tabindex", "role", "aria-label"} for key, _ in attrs):
                raise AssetError("unexpected native pre focus attribute from the pinned writer")
            raw = self.get_starttag_text()
            line, column = self.getpos()
            edits.append((offsets[line - 1] + column, len(raw), raw[:-1] +
                          ' tabindex="0" role="group" aria-label="Code block">'))
    parser = CodeFocus()
    parser.feed(rendered)
    parser.close()
    for start, size, replacement in reversed(edits):
        rendered = rendered[:start] + replacement + rendered[start + size:]
    return rendered


def wrap_reading_blocks(ast):
    # Give wide tables and display mathematics an actual scroll container.
    # Pandoc Div blocks preserve table semantics, and the explicit tab stop lets
    # keyboard users pan overflow without relying on browser-specific defaults.
    def wrap(block):
        kind = block.get("t")
        if kind == 'Div':
            block['c'][1] = [wrap(child) for child in block['c'][1]]
        elif kind == 'BlockQuote':
            block['c'] = [wrap(child) for child in block['c']]
        elif kind == 'BulletList':
            block['c'] = [[wrap(child) for child in item] for item in block['c']]
        elif kind == 'OrderedList':
            block['c'][1] = [[wrap(child) for child in item] for item in block['c'][1]]
        display_math = (kind in {"Para", "Plain"} and any(
            node.get("t") == "Math" and isinstance(node.get("c"), list)
            and node["c"][:1] == [{"t": "DisplayMath"}]
            for node in walk(block)
        ))
        if kind == "Table" or display_math:
            label = "Table" if kind == "Table" else "Displayed mathematics"
            cls = "guavajam-table-scroll" if kind == "Table" else "guavajam-math-scroll"
            return {"t": "Div", "c": [
                ["", ["guavajam-scroll", cls], [["role", "group"], ["aria-label", label], ["tabindex", "0"]]], [block],
            ]}
        return block
    ast["blocks"] = [wrap(block) for block in ast["blocks"]]
    return ast

