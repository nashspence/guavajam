"""Dedicated source identities and exact fenced payloads, never rendered exports."""
import json
import unittest

from a_guavajam_static_website_generator.code_listings import fenced_payloads, present_code_listings
from a_guavajam_static_website_generator.presentation import prepare_presentation_ast, media_unit_indices
from a_guavajam_static_website_generator.renderer import pandoc


class CodeListingTests(unittest.TestCase):
    def prepare(self, source, exports):
        ast = prepare_presentation_ast(json.loads(pandoc(source.encode())))
        def download(raw):
            exports.append(raw)
            return 'downloads/fixture.bin', 'fixture.txt'
        return present_code_listings(ast, source, download)

    def test_exact_crlf_unicode_and_trailing_whitespace_are_exported_from_owned_section(self):
        payload = 'def café(value):\r\n    return value  \r\n\r\n'.encode()
        source = '<a id="listing"></a>\r\n## Listing\r\n\r\n~~~~python\r\n' + payload.decode() + '~~~~~\r\n'
        exports = []
        ast = self.prepare(source, exports)
        self.assertEqual([payload], exports)
        html = pandoc(json.dumps(ast).encode(), reader='json', writer='html5').decode()
        self.assertIn('data-guavajam-media-target="code"', html)
        self.assertIn('Code permalink', html)
        self.assertIn('download="fixture.txt" type="text/plain"', html)
        heading=next(b for b in ast['blocks'] if b['t']=='Header')
        self.assertFalse(any(n.get('t')=='Link' and 'guavajam-permalink' in n['c'][0][1] for n in heading['c'][2]))
        self.assertNotIn('Cite code', html, 'portable drafts cannot invent issued citation routes')

    def test_ordinary_nested_and_media_description_code_do_not_gain_controls(self):
        source = ('<a id="examples"></a>\n## Examples\n\nAn ordinary example:\n\n'
                  '```python\nprint("hello")\n```\n\n> ```\n> quoted\n> ```\n\n'
                  '- item\n\n  ```\n  listed\n  ```\n')
        exports=[];ast=self.prepare(source,exports)
        html=pandoc(json.dumps(ast).encode(),reader='json',writer='html5').decode()
        self.assertEqual([],exports)
        self.assertNotIn('data-guavajam-media-scope="code-only"',html)
        self.assertEqual(1,html.count('class="guavajam-media-unit guavajam-media-unit-code"'))
        blocks=[{'t':'RawBlock','c':['html','<div class="guavajam-media-unit guavajam-media-unit-image">']},
                {'t':'CodeBlock','c':[['',[],[]],'description example']},
                {'t':'RawBlock','c':['html','</div>']},
                {'t':'CodeBlock','c':[['',[],[]],'outside example']}]
        self.assertEqual({0,1,2},media_unit_indices(blocks))
        result=present_code_listings({'blocks':blocks},'',lambda _: self.fail('no export'))
        self.assertEqual(1,sum('guavajam-media-unit-code' in b['c'][1] for b in result['blocks'] if b['t']=='RawBlock'))

    def test_indented_or_normalized_payloads_keep_identity_without_download(self):
        for body in ('   ```python\n   print(1)\n   ```\n', '    indented example\n', '```\n\tvalue\n```\n'):
            with self.subTest(body=body):
                source='<a id="code"></a>\n## Code\n\n'+body
                exports=[];ast=self.prepare(source,exports)
                html=pandoc(json.dumps(ast).encode(),reader='json',writer='html5').decode()
                self.assertIn('data-guavajam-media-target="code"',html)
                # A literal tab may survive the pinned reader. When it does,
                # its exact bytes are safe to export; no spaces are substituted.
                if exports:
                    self.assertEqual([b'\tvalue\n'],exports)
                else:
                    self.assertNotIn('Download code',html)

    def test_source_like_anchors_in_fences_never_supply_download_provenance(self):
        source=('```html\n<a id="fake"></a>\n## Fake\n```\n\n'
                '<a id="real"></a>\n## Real\n\n```python\nsame()\n```\n')
        self.assertEqual({'real':b'same()\n'},fenced_payloads(source))
        # Changing the parsed payload cannot borrow another section's fence.
        fresh=prepare_presentation_ast(json.loads(pandoc(source.encode())))
        next(b for b in fresh['blocks'] if b['t']=='CodeBlock' and b['c'][1]=='same()')['c'][1]='different()'
        exports=[];present_code_listings(fresh,source,lambda raw: exports.append(raw))
        self.assertEqual([],exports)
