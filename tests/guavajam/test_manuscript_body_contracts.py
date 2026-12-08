"""Native manuscript grammar constrains real source and Pandoc acceptance."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from guavajam import table_captions,validate_sources
from guavajam.contracts.source import OBLIGATIONS
from test_source_contracts import altered,isolated
from test_subject_metadata import frontmatter
from test_table_captions import TABLE
from test_validate_sources import METADATA,MANUSCRIPT

PATH=Path('content/manuscript.md')


class ManuscriptBodyContractTests(unittest.TestCase):
    def check(self,body,reader=validate_sources):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'content').mkdir()
            (root/PATH).write_text(frontmatter(METADATA)+body)
            return reader.validate_repository(root,[PATH])

    def test_outline_consumes_anchor_grammar_and_blank_line_bound(self):
        self.assertEqual([],self.check(MANUSCRIPT))
        changed=altered('source.manuscript-outline',anchor_pattern=r'<a id="(approved-[a-z0-9]+)"></a>\Z')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(validate_sources)
            self.assertTrue(self.check(MANUSCRIPT,reader))
            self.assertEqual([],self.check('<a id="approved-section"></a>\n## Section\n\nRead [the section](#approved-section).\n',reader))
        body='<a id="section"></a>\n\n## Section\n\nText.\n'
        self.assertEqual([],validate_sources.inspect_manuscript_syntax(PATH,body)[1])
        changed=altered('source.manuscript-outline',maximum_blank_lines_after_anchor=0)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertTrue(validate_sources.inspect_manuscript_syntax(PATH,body)[1])
            self.assertEqual([],validate_sources.inspect_manuscript_syntax(PATH,body.replace('</a>\n\n','</a>\n'))[1])

    def test_code_fence_grammar_is_consumed_with_literal_examples(self):
        body=MANUSCRIPT+'\n```text\n$ unmatched and <script>literal</script>\n# Literal heading\n```\n'
        self.assertEqual([],self.check(body))
        changed=altered('source.manuscript-code',fence_pattern=r'^ {0,3}(`{4,}|~{4,})')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertTrue(self.check(body,isolated(validate_sources)))
        for fence in ('```','~~~'):
            example=MANUSCRIPT+'\n'+fence+'\n[^unused]: Literal note.\n$\n'+fence+'\n'
            self.assertEqual([],self.check(example))

    def test_math_delimiter_and_equation_command_declarations_are_consumed(self):
        body=MANUSCRIPT+'\nAn ordinary ++ marker.\n'
        self.assertEqual([],self.check(body))
        changed=altered('source.manuscript-math',prohibited_inline_delimiters=('++',))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertTrue(self.check(body))
        fraction=MANUSCRIPT+'\nA ratio $\\frac{1}{2}$.\n'
        self.assertEqual([],self.check(fraction))
        commands=OBLIGATIONS['source.manuscript-math'].parameter('prohibited_equation_commands')
        changed=altered('source.manuscript-math',prohibited_equation_commands=commands+(r'\frac',))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):self.assertTrue(self.check(fraction))

    def test_note_reference_and_definition_grammars_are_consumed(self):
        body=MANUSCRIPT+'\nA note[^note].\n\n[^note]: Supporting detail.\n'
        self.assertEqual([],self.check(body))
        changes=({'reference_pattern':r'\[\^([a-z0-9]+-approved)\]'},
                 {'definition_pattern':r'^\[\^([a-z0-9]+-approved)\]:[ \t]+'})
        for parameters in changes:
            changed=altered('source.manuscript-notes',**parameters)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                reader=isolated(validate_sources)
                self.assertTrue(self.check(body,reader))
                self.assertEqual([],self.check(body.replace('[^note]','[^note-approved]'),reader))

    def test_raw_html_boundary_preserves_literal_code_examples(self):
        literal=MANUSCRIPT+'\n`<span title="literal">HTML</span>`\n\n```html\n<a id="example"></a>\n<script>literal</script>\n```\n'
        self.assertEqual([],self.check(literal))
        for html in ('<span title="extra">Text</span>','<script>active()</script>',
                     '<a id="extra" title="extra"></a>','Text <a id="inline"></a>',
                     '<a id="sec-1" data-extra="value"></a>'):
            with self.subTest(html=html):self.assertTrue(self.check(MANUSCRIPT+'\n'+html+'\n'))

    def test_caption_prefix_and_markup_declarations_are_consumed(self):
        def normalize(source,reader=table_captions):
            raw=validate_sources.parse_pandoc(source);original=deepcopy(raw)
            result,errors=reader.normalize_table_captions(raw,source,PATH,validate_sources.parse_pandoc)
            self.assertEqual(original,raw)
            return result,errors
        source=TABLE+'\n: Table An ordinary caption!\n'
        result,errors=normalize(source);self.assertEqual([],errors)
        self.assertTrue(result['blocks'][0]['c'][1][1])
        changed=altered('source.table-captions',prefix=': Label ')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(table_captions)
            self.assertTrue(normalize(source,reader)[1])
            result,errors=normalize(source.replace(': Table ',': Label '),reader)
            self.assertEqual([],errors);self.assertTrue(result['blocks'][0]['c'][1][1])
        pattern=OBLIGATIONS['source.table-captions'].parameter('markup_pattern')
        changed=altered('source.table-captions',markup_pattern=pattern+'|!')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertTrue(normalize(source,isolated(table_captions))[1])


if __name__=='__main__':unittest.main()
