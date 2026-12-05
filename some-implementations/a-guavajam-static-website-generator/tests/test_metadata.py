"""Reader introductions retain verified facts, source identities and inheritance."""
from html.parser import HTMLParser
import re
import unittest

from a_guavajam_static_website_generator.icons import finish_html
from a_guavajam_static_website_generator.metadata import reader_metadata


class MetadataTests(unittest.TestCase):
    def render(self, facts, *, supporting=False, publication=None, fields=(), used=(), issued=True):
        source = 'content/supporting/note.md' if supporting else 'content/manuscript.md'
        view = 'supporting/note.html' if supporting else 'index.html'
        return finish_html('<html><body>' + reader_metadata(
            facts=facts, publication=publication or facts, source=source, revision='a'*40,
            source_sha256='b'*64, view=view, fields=fields,
            metadata_anchor='metadata' if fields else None, used=used,
            issued={'published':'2026-11-21','message':'Amend <evidence>\n\nDetails',
                    'committer':{'name':'Morgan & Lee','email':'morgan@example.org'},
                    'repository':'https://example.org/work.git'} if issued else None) + '</body></html>')

    def test_reader_contains_bibliography_provenance_rights_and_locators(self):
        html = self.render({'title':'Shoreline <research>','author':'Mara & Lee','language':'en',
            'rights':'CC-BY-4.0','abstract':'Precise <claims> & interpretation.',
            'identifiers':{'doi':'10.1234/example'}, 'subjects':[
                {'subject':'Coast & sea','subject_scheme':'Fields <international>',
                 'scheme_uri':'https://example.invalid/schema?x=1&y=2',
                 'value_uri':'urn:example:coast','classification_code':'D4','language':'en'},
                {'subject':'Coast & sea','subject_scheme':'Local taxonomy'}],
            'keywords':['Sediments','Hydrology & marine']})
        for section in ('Provenance','Rights','Locators'):
            self.assertIn(f'<h2 id="{section.lower()}-heading">{section}</h2>',html)
        self.assertIn('<dt>Title</dt><dd><h1>Shoreline &lt;research&gt;</h1></dd>',html)
        for value in ['Mara &amp; Lee','Precise &lt;claims&gt; &amp; interpretation.',
                      '10.1234/example','CC-BY-4.0','a'*40,'b'*64,'Amend &lt;evidence&gt;',
                      'Fields &lt;international&gt;','Hydrology &amp; marine']:
            self.assertIn(value,html)
        for target in ['../SOURCE.json','../CITATION.json','../source.bundle','source.gfm']:
            self.assertIn('href="'+target+'" download',html)
        self.assertEqual(2,html.count('guavajam-icon-file-json'))
        self.assertIn('guavajam-icon-mail',html)
        self.assertIn('aria-label="Morgan &amp; Lee"',html)
        self.assertEqual(4,html.count('<li class="guavajam-metadata-leaf">'))
        self.assertIn('<dt>Classification code</dt><dd>D4</dd>',html)
        self.assertEqual(1,html.count('<h1>'))
        self.assertNotIn('>Publication</h2>',html)
        self.assertNotIn('>Document</h2>',html)
        self.assertNotIn('<script',html)

    def test_supporting_facts_inherit_rights_and_locators_with_declared_fields_first(self):
        publication={'title':'Manuscript','author':'Author','rights':'CC-BY-4.0',
                     'keywords':['observations'],'subjects':[{'subject':'Evidence'}]}
        html=self.render({'title':'Evidence note','abstract':'Independent observations.'},
            supporting=True, publication=publication,
            fields=[('Scope','<script>literal</script>'),('Stations',['North & South','Estuary'])])
        for value in ['Evidence note','Independent observations.','CC-BY-4.0','observations','Evidence',
                      '&lt;script&gt;literal&lt;/script&gt;','North &amp; South','Estuary']:
            self.assertIn(value,html)
        self.assertIn('id="metadata"',html)
        self.assertIn('href="#metadata"',html)
        self.assertIn('href="../../SOURCE.json" download',html)
        self.assertIn('href="../../source.bundle" download',html)
        self.assertIn('href="note.citation.json" download',html)
        self.assertIn('href="note.gfm" download',html)
        self.assertLess(html.index('>Provenance</h2>'),html.index('>Rights</h2>'))
        self.assertLess(html.index('>Rights</h2>'),html.index('>Locators</h2>'))
        self.assertLess(html.index('guavajam-declared-metadata'),html.index('>Provenance</h2>'))
        self.assertNotIn('>Declared metadata',html)
        self.assertIn('<ul class="guavajam-metadata-values" role="list"><li>North &amp; South</li><li>Estuary</li></ul>',html)
        self.assertNotIn('>Document</h2>',html)
        self.assertNotIn('<script>',html)

    def test_publication_metadata_is_one_closed_native_disclosure(self):
        for supporting in (False, True):
            for issued in (False, True):
                for fields in ([], [('Platform', 'Linux')]) if supporting else ([],):
                    with self.subTest(supporting=supporting, issued=issued, fields=fields):
                        html = self.render({'title':'Evidence','author':'Author',
                                            'abstract':'An abstract.'},
                                           supporting=supporting, issued=issued, fields=fields)
                        before, reveal = html.split('<details class="guavajam-metadata-disclosure">')
                        context, after = reveal.split('</details>')
                        self.assertIn('<dt>Title</dt>', before)
                        self.assertIn('<dt>Abstract</dt>', before)
                        self.assertIn('>Publication metadata</span></summary>', context)
                        self.assertEqual(1, context.count('<summary '))
                        self.assertIn('guavajam-icon-chevron-right', context)
                        self.assertEqual(['Provenance', 'Rights', 'Locators'],
                                         re.findall(r'<h2[^>]*>([^<]+)</h2>', context))
                        self.assertTrue(after.startswith('</header>'))
                        self.assertNotIn('<script', html)
                        self.assertNotIn('>Declared metadata', html)
                        self.assertNotIn('No document metadata declared.', html)
                        if supporting and fields:
                            self.assertIn('class="guavajam-declared-metadata" id="metadata" role="group" aria-label="Declared metadata"', before)
                            self.assertLess(before.index('<dt>Abstract</dt>'), before.index('guavajam-declared-metadata'))
                            self.assertEqual(1, before.count('href="#metadata"'))
                            self.assertNotIn('id="metadata"', context)
                            self.assertNotIn('<h2', before)
                        else:
                            self.assertNotIn('guavajam-declared-metadata', before)
                            self.assertNotIn('guavajam-metadata-passage-controls', before)

    def test_provenance_ends_in_one_purpose_only_link_list_for_each_reader(self):
        class Links(HTMLParser):
            def __init__(self, html):
                super().__init__()
                self.items, self.active = [], None
                self.feed(html)
            def handle_starttag(self, tag, attrs):
                if tag == 'a':
                    self.active = [dict(attrs), '']
            def handle_data(self, data):
                if self.active is not None:
                    self.active[1] += data
            def handle_endtag(self, tag):
                if tag == 'a':
                    self.items.append(self.active)
                    self.active = None
        for supporting in (False, True):
            for issued in (False, True):
                with self.subTest(supporting=supporting, issued=issued):
                    html = self.render({'title':'Evidence','author':'Author'},
                                       supporting=supporting, issued=issued)
                    provenance = re.search(r'<section class="guavajam-metadata-branch" id="provenance".*?</section>',html,re.S)[0]
                    self.assertEqual(1, provenance.count('<dt>Links</dt>'))
                    for name in ('Source document','Canonical citation','Verification record','Source repository','Manuscript'):
                        self.assertNotIn('<dt>' + name + '</dt>', provenance)
                    self.assertTrue(provenance.endswith('</ul></dd></div></dl></section>'))
                    row = re.search(r'<ul class="guavajam-metadata-links" role="list">(.*?)</ul>',provenance,re.S)[1]
                    labels = ['Source document','Canonical citation']
                    targets = ['note.gfm','note.citation.json'] if supporting else [
                        'source.gfm','../CITATION.json' if issued else 'source.citation.json']
                    types = ['text/markdown','application/json']
                    formats = ['GFM','JSON']
                    icons = ['file-text','file-json']
                    if issued:
                        prefix = '../../' if supporting else '../'
                        labels += ['Verification record','Source repository']
                        targets += [prefix+'SOURCE.json',prefix+'source.bundle']
                        types += ['application/json','application/octet-stream']
                        formats += ['JSON','Git bundle']
                        icons += ['file-json','file-down']
                        if supporting:
                            labels.append('Manuscript')
                            targets.append('../index.html')
                            types.append(None)
                            formats.append(None)
                            icons.append('link')
                    items = Links(row).items
                    self.assertEqual(labels,[value for _,value in items])
                    self.assertEqual(targets,[attrs['href'] for attrs,_ in items])
                    self.assertEqual(types,[attrs.get('type') for attrs,_ in items])
                    self.assertEqual([bool(mime) for mime in types],
                                     ['download' in attrs for attrs,_ in items])
                    self.assertEqual([label + (' (' + fmt + ')' if fmt else '')
                                      for label,fmt in zip(labels,formats)],
                                     [attrs['aria-label'] for attrs,_ in items])
                    for name in icons:
                        self.assertIn('guavajam-icon-' + name,row)
                    self.assertNotIn('guavajam-link-mime',row)
                    self.assertNotIn('guavajam-text-link',row)
                    self.assertNotIn('guavajam-icon-fallback',row)
                    if not supporting and issued:
                        self.assertLess(provenance.index('<dt>Committer</dt>'),provenance.index('<dt>Links</dt>'))
                        self.assertLess(provenance.index('<dt>Repository location</dt>'),provenance.index('<dt>Links</dt>'))
                    self.assertIn('<dt>Source path</dt>',provenance)
                    self.assertIn('<dt>Source SHA-256</dt>',provenance)
                    self.assertEqual(html,finish_html(html))

    def test_generated_metadata_ids_avoid_source_ids(self):
        used={'provenance','provenance-2','provenance-3-heading','rights','locators','locators-heading','metadata',
              'publication-language','publication-language-2-heading','locator-subjects-heading','locator-tags-heading'}
        html=self.render({'title':'Evidence','language':'en','subjects':[{'subject':'Topic'}],'keywords':['Label']},
                         supporting=True,fields=[('Field','value')],used=used)
        class IDs(HTMLParser):
            def __init__(self):super().__init__();self.ids=[]
            def handle_starttag(self,tag,attrs):
                if identifier:=dict(attrs).get('id'):self.ids.append(identifier)
        parsed=IDs();parsed.feed(html)
        self.assertEqual(len(parsed.ids),len(set(parsed.ids)))
        self.assertEqual({'metadata'},set(parsed.ids)&used)
        self.assertEqual(1,html.count('href="#metadata"'))

    def test_locator_groups_keep_all_values_and_their_details_in_source_order(self):
        html=self.render({'title':'Evidence','author':'Someone','subjects':[
            {'subject':f'Field-{i:02d}','value_uri':f'urn:field:{i}'} for i in range(35)],
            'keywords':[f'Label-{i:02d}' for i in range(18)]})
        groups=re.findall(r'<section class="guavajam-metadata-locator-group"[^>]*>(.*?)</section>',html,re.S)
        self.assertEqual(['Subjects','Tags'],[re.search(r'<h3[^>]*>(.*?)</h3>',group)[1] for group in groups])
        self.assertEqual(53,html.count('<li class="guavajam-metadata-leaf">'))
        for group, count, prefix in zip(groups,[35,18],['Field','Label']):
            self.assertEqual(1,group.count('<ul class="guavajam-metadata-locators" role="list">'))
            values=re.findall(r'<p class="guavajam-metadata-value">([^<]+)</p>',group)
            self.assertEqual([f'{prefix}-{i:02d}' for i in range(count)],values)
            self.assertNotRegex(group.split('<ul',1)[1],r'<h[1-6]\b')
        self.assertEqual(35,groups[0].count('<dt>Value URI</dt>'))
        self.assertNotIn('<dl',groups[1])

    def test_publication_language_is_shared_context_and_subject_language_stays_local(self):
        publication={'language':'en-GB','subjects':[
            {'subject':'Côte & mer','language':'fr','subject_scheme':'Local taxonomy'}],
            'keywords':['Shoreline <notes>','Tides']}
        for supporting in (False,True):
            for issued in (False,True):
                with self.subTest(supporting=supporting,issued=issued):
                    html=self.render({'title':'Evidence','author':'Author','language':'en-GB'},
                                     publication=publication,supporting=supporting,issued=issued)
                    introduction,context=html.split('<details class="guavajam-metadata-disclosure">')
                    self.assertNotIn('Language',introduction)
                    language=re.search(r'<section class="guavajam-metadata-branch" id="publication-language".*?</section>',context,re.S)[0]
                    self.assertIn('>Language</h2>',language)
                    self.assertIn('<p class="guavajam-metadata-value">en-GB</p>',language)
                    self.assertNotIn('<dt>',language)
                    subjects=re.search(r'<section class="guavajam-metadata-locator-group"[^>]*>.*?</section>',context,re.S)[0]
                    self.assertIn('>Subjects</h3>',subjects)
                    self.assertIn('Côte &amp; mer',subjects)
                    self.assertIn('<dt>Language</dt><dd>fr</dd>',subjects)
                    self.assertIn('<dt>Scheme</dt><dd>Local taxonomy</dd>',subjects)
                    self.assertIn('Shoreline &lt;notes&gt;',context)
                    self.assertEqual(1,context.count('>Subjects</h3>'))
                    self.assertEqual(1,context.count('>Tags</h3>'))

    def test_empty_values_have_meaningful_text(self):
        html=self.render({'title':'Evidence'},supporting=True)
        for text in ['No subjects or tags declared.','No rights statement declared']:
            self.assertIn(text,html)
        self.assertNotIn('No document metadata declared.',html)

    def test_declared_values_remain_literal_ordered_and_distinguishable(self):
        values = ['North & South', '01', '001', 'North & South', '', 'Café',
                  'first line\nsecond line', '<literal> & text']
        html = self.render({'title':'Evidence'}, supporting=True, fields=[
            ('Values', values), ('Empty sequence', []), ('Empty text', ''),
            ('Singleton', ['one']), ('Literal placeholder', '(empty list)')])
        group = html.split('class="guavajam-declared-metadata"',1)[1].split('</details>',1)[0]
        self.assertEqual(2, group.count('<ul class="guavajam-metadata-values" role="list">'))
        self.assertIn('<li>North &amp; South</li><li>01</li><li>001</li><li>North &amp; South</li>',group)
        self.assertIn('<li><span class="guavajam-metadata-empty">(empty string)</span></li><li>Café</li>',group)
        self.assertIn('<li>first line\nsecond line</li><li>&lt;literal&gt; &amp; text</li>',group)
        self.assertIn('<dt>Empty sequence</dt><dd><span class="guavajam-metadata-empty">(empty list)</span></dd>',group)
        self.assertIn('<dt>Empty text</dt><dd><span class="guavajam-metadata-empty">(empty string)</span></dd>',group)
        self.assertIn('<dt>Singleton</dt><dd><ul class="guavajam-metadata-values" role="list"><li>one</li></ul></dd>',group)
        self.assertIn('<dt>Literal placeholder</dt><dd>(empty list)</dd>',group)
        self.assertEqual(html,finish_html(html))

    def test_declared_anchor_can_collide_with_a_generated_branch_name(self):
        html = reader_metadata(facts={'title':'Evidence'}, publication={}, source='content/supporting/note.md',
                               revision='a'*40, source_sha256='b'*64, view='supporting/note.html',
                               fields=[('Field','value')], metadata_anchor='provenance')
        self.assertIn('class="guavajam-declared-metadata" id="provenance"',html)
        self.assertIn('class="guavajam-metadata-branch" id="provenance-2"',html)
        self.assertEqual(1,html.count('id="provenance"'))
        self.assertEqual(1,html.count('href="#provenance"'))


if __name__=='__main__':unittest.main()
