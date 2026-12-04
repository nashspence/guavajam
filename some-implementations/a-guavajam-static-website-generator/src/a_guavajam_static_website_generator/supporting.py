from guavajam.source_ast import walk, plain_text
from guavajam.supporting_gfm import timestamp_label
from .icons import link_icon, inline_icon

def metadata_anchor(ast, positions):
    """The core's verified metadata identity belongs to the metadata surface."""
    return next((anchor for anchor, index in positions.items()
                 if ast['blocks'][index]['t'] == 'Div'
                 and 'guavajam-document-metadata' in ast['blocks'][index]['c'][0][1]), None)


def _simple_numbered_item(block):
    """Only a single, ordinary decimal prose item can carry inline controls."""
    if block['t'] != 'OrderedList':
        return None
    (number, style, delimiter), items = block['c']
    if (style['t'] != 'Decimal' or delimiter['t'] not in {'Period', 'OneParen'}
            or not 0 <= number <= 999_999_999 or len(items) != 1 or len(items[0]) != 1):
        return None
    item = items[0][0]
    return item if item['t'] in {'Plain', 'Para'} and item['c'] else None


def _numbered_passage_widths(blocks, indexed):
    """Adjacent consecutive passages share the widest native decimal marker."""
    widths, run, previous = {}, [], None
    for index, block in enumerate(blocks):
        item = _simple_numbered_item(block) if index in indexed else None
        counter = (block['c'][0][0], block['c'][0][2]['t']) if item is not None else None
        if run and (counter is None or counter != (previous[0] + 1, previous[1])):
            widths.update(dict.fromkeys(run, str(len(str(previous[0])))))
            run = []
        if counter is not None:
            run.append(index)
        previous = counter
    if run:
        widths.update(dict.fromkeys(run, str(len(str(previous[0])))))
    return widths


def present(ast, positions, navigation=None):
    """Put source anchors on their own semantic elements, preserving quoted turns."""
    from html import escape
    from .navigation import contents_blocks, extract
    navigation = navigation if navigation is not None else extract(ast, positions)
    indexed={position:key for key,position in positions.items()}
    numbered_widths = _numbered_passage_widths(ast['blocks'], indexed)
    result=[];turn=None
    for index,block in enumerate(ast['blocks']):
        if index == 0 or (block['t'] == 'Div' and 'guavajam-document-metadata' in block['c'][0][1]):
            continue  # The reader introduction owns the title and declared fields.
        anchor=indexed.get(index)
        if block['t']=='Div' and 'guavajam-reviewed-turn-start' in block['c'][0][1]:
            turn=dict(block['c'][0][2]);turn['anchor']=anchor
            result.extend([{'t':'RawBlock','c':['html','<figure class="guavajam-turn" id="'+escape(anchor)+'" data-guavajam-speaker="'+turn['data-guavajam-speaker']+'">']},
                           {'t':'RawBlock','c':['html','<blockquote class="guavajam-turn-quotation">']}]);continue
        if block['t']=='Div' and 'guavajam-reviewed-turn-end' in block['c'][0][1]:
            result.append({'t':'RawBlock','c':['html','</blockquote><figcaption class="guavajam-turn-attribution">'+escape('— '+turn['data-guavajam-attribution'])+' <a class="guavajam-permalink" aria-label="Permalink to attributed turn" href="#'+escape(turn['anchor'])+'">'+link_icon('hash', 'Permalink')+'</a></figcaption></figure>']});turn=None;continue
        if anchor:
            link={'t':'Link','c':[['',['guavajam-permalink'],[['aria-label','Permalink to passage '+anchor],['lang','en']]],[inline_icon('hash', 'Permalink')],['#'+anchor,'']]}
            if block['t']=='Header':
                block['c'][1][0]=anchor;block['c'][2].extend([{'t':'Space'},link])
            else:
                metadata=block['t']=='Para' and len(block['c'])==1 and block['c'][0]['t']=='Emph' and (
                    any(n.get('t')=='Span' and 'data-guavajam-datetime' in dict(n['c'][0][2]) for n in walk(block))
                    or plain_text(block).startswith(('Model: ','Thinking effort: ')))
                if metadata:block['c']=block['c'][0]['c']
                cls='guavajam-passage-datetime' if metadata else 'guavajam-supporting-element'
                attrs = []
                if index in numbered_widths:
                    # The list and its source anchor remain independent. Use the
                    # ordinary paragraph presentation for its inline permalink;
                    # the verified reader adds its citation alongside that link.
                    item = _simple_numbered_item(block)
                    item['t'] = 'Para'
                    item['c'].extend([{'t':'Space'},link])
                    children = [block]
                    attrs = [['data-guavajam-number-width', numbered_widths[index]]]
                elif block['t'] in {'Para','Plain'}:block['c'].extend([{'t':'Space'},link]);children=[block]
                else:children=[block,{'t':'Para','c':[link]}]
                block={'t':'Div','c':[[anchor,[cls],attrs],children]}
        result.append(block)
    contents = contents_blocks(navigation['anchors'], positions)
    if contents:
        result[:0] = contents
    ast['blocks']=result
    for node in walk(ast['blocks']):
        if node['t']=='Span' and 'data-guavajam-datetime' in dict(node['c'][0][2]):
            instant=dict(node['c'][0][2])['data-guavajam-datetime'];node.clear();node.update(t='RawInline',c=['html','<time datetime="'+escape(instant,quote=True)+'">'+escape(timestamp_label(instant))+'</time>'])
    from .presentation import wrap_reading_blocks
    return wrap_reading_blocks(ast)
