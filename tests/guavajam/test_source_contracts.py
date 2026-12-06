"""Native source promises drive parser boundaries without presentation dependencies."""
from dataclasses import replace
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from guavajam import bibliography,supporting_gfm,supporting_metadata,validate_sources
from guavajam.asset_policy import AssetError
from guavajam.contracts.source import OBLIGATIONS


def altered(identity,**values):
    item=OBLIGATIONS[identity]
    assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


def isolated(module):
    spec=importlib.util.spec_from_file_location("guavajam._controlled_"+module.__name__.split(".")[-1],module.__file__)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value


def source(body,*,metadata=""):
    return "---\ntitle: Evidence\n"+metadata+"---\n\n"+body.rstrip()+"\n"


class NativeSourceContractTests(unittest.TestCase):
    def test_shared_abstract_byte_bound_is_consumed_without_character_count_substitution(self):
        self.assertIs(OBLIGATIONS,bibliography.OBLIGATIONS)
        changed=altered("source.abstract",maximum_bytes=4)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(bibliography)
            self.assertEqual(4,reader.MAX_ABSTRACT_BYTES)
            reader.check_optional_bibliography({"abstract":"éé"})
            with self.assertRaises(AssetError):reader.check_optional_bibliography({"abstract":"ééé"})
        self.assertEqual(4096,bibliography.MAX_ABSTRACT_BYTES)

    def test_frontmatter_consumes_permitted_fields_and_utf8_title_bound(self):
        changed=altered("supporting.frontmatter",maximum_title_bytes=4)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            supporting_metadata.split_frontmatter("---\ntitle: éé\n---\n")
            with self.assertRaises(AssetError):supporting_metadata.split_frontmatter("---\ntitle: ééé\n---\n")
        changed=altered("supporting.frontmatter",permitted_fields=("title","metadata"))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaises(AssetError):
            supporting_metadata.split_frontmatter("---\ntitle: Evidence\nabstract: Summary\n---\n")

    def test_literal_metadata_consumes_cardinality_and_input_byte_bounds(self):
        changed=altered("supporting.literal-metadata",maximum_fields=1,maximum_bytes=16)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(supporting_metadata)
            self.assertEqual([("number","001")],reader.parse_metadata("number: 001\n"))
            for text in ("a: x\nb: y\n","a: "+"é"*8+"\n"):
                with self.subTest(text=text),self.assertRaises(AssetError):reader.parse_metadata(text)
        self.assertEqual(64,supporting_metadata.MAX_METADATA_FIELDS)

    def test_shared_markdown_byte_bound_is_used_by_source_and_supporting_reads(self):
        changed=altered("source.markdown-bytes",maximum_bytes=4)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"note.md";path.write_bytes(b"abc\n")
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                self.assertEqual(("abc\n",[]),validate_sources.read_text(path,Path(path.name)))
                path.write_bytes(b"abcd\n")
                self.assertIn("individual limit",str(validate_sources.read_text(path,Path(path.name))[1]))
                reader=isolated(supporting_gfm)
                self.assertEqual(4,reader.MAX_RECORD_BYTES)
                with self.assertRaises(AssetError):reader.load_gfm_record(path)

    def test_source_encoding_rejects_noncanonical_text_and_consumes_prohibited_codepoints(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"note.md"
            for raw in (b"\xff\n",b"\xef\xbb\xbfx\n",b"x\r\n",b"x",b"x\n\n",
                        "e\u0301\n".encode(),b"x\x01\n",b"x \n","x\u202e\n".encode()):
                with self.subTest(raw=raw):
                    self.assertTrue(validate_sources.read_text(path,Path(path.name),raw=raw)[1])
            snowman="☃\n".encode()
            self.assertFalse(validate_sources.read_text(path,Path(path.name),raw=snowman)[1])
            changed=altered("source.text-encoding",prohibited_codepoints=(0x2603,))
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                self.assertTrue(validate_sources.read_text(path,Path(path.name),raw=snowman)[1])

    def test_flat_addresses_and_same_edition_references_consume_their_native_parameters(self):
        self.assertTrue(supporting_gfm.record_path(Path("content/supporting/note.md")))
        self.assertTrue(supporting_gfm.document_link("../manuscript.md#arrival"))
        for target in ("note.md?version=1","%6eote.md","nested/note.md","note.md#Bad_ID","note.md#"):
            self.assertFalse(supporting_gfm.document_link(target))
        changed=altered("supporting.paths",directory=("content","evidence"),suffix=".gfm",manuscript_reference="../main.md")
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertTrue(supporting_gfm.record_path(Path("content/evidence/note.gfm")))
            self.assertFalse(supporting_gfm.record_path(Path("content/supporting/note.md")))
            self.assertTrue(supporting_gfm.document_link("note.gfm#claim"))
            self.assertTrue(supporting_gfm.document_link("../main.md"))
            self.assertFalse(supporting_gfm.document_link("note.md"))
            self.assertFalse(supporting_gfm.document_link("../manuscript.md"))

    def test_link_targets_preserve_empty_self_links_and_reject_missing_or_implicit_fragments(self):
        for target in ("","note.md#claim","../manuscript.md#arrival","https://example.test/","mailto:author@example.test"):
            supporting_gfm.parse_gfm_record(source('<a name="claim"></a>\n\n[Text]('+target+').'))
        for target in ("#missing","#evidence","../outside.md","javascript:alert(1)","http://example.test/"):
            with self.subTest(target=target),self.assertRaises(AssetError):
                supporting_gfm.parse_gfm_record(source('<a name="claim"></a>\n\n[Text]('+target+').'))

    def test_outline_bound_is_consumed_and_headingless_body_remains_valid(self):
        body="\n\n".join('<a name="level-'+str(level)+'"></a>\n\n'+'#'*level+' Section' for level in range(2,6))
        supporting_gfm.parse_gfm_record(source(body))
        supporting_gfm.parse_gfm_record(source('<a name="claim"></a>\n\nOrdinary prose.'))
        changed=altered("supporting.outline",maximum_level=4)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaises(AssetError):
            supporting_gfm.parse_gfm_record(source(body))

    def test_tooltip_character_bound_is_consumed_without_allowing_extra_markup(self):
        def text(label):return source('<a name="claim"></a>\n\n<span title="'+label+'">Text</span>')
        changed=altered("supporting.raw-forms",maximum_tooltip_characters=2)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            supporting_gfm.parse_gfm_record(text("éé"))
            with self.assertRaises(AssetError):supporting_gfm.parse_gfm_record(text("ééé"))
            with self.assertRaises(AssetError):
                supporting_gfm.parse_gfm_record(text("x").replace('title="x"','title="x" id="injected"'))

    def test_semantic_time_offset_bounds_are_consumed_while_unknown_zones_remain_invalid(self):
        instant="2026-11-05T14:37:00+01:00"
        self.assertTrue(supporting_gfm.valid_timestamp(instant))
        changed=altered("supporting.semantic-time",minimum_offset_seconds=0,maximum_offset_seconds=0)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertFalse(supporting_gfm.valid_timestamp(instant))
            self.assertFalse(supporting_gfm.valid_timestamp("2026-11-05T14:37:00-01:00"))
            self.assertTrue(supporting_gfm.valid_timestamp("2026-11-05T14:37:00Z"))
            self.assertFalse(supporting_gfm.valid_timestamp("2026-11-05T14:37:00-00:00"))

    def test_external_credit_line_and_label_bounds_are_both_consumed(self):
        body=('<a name="reply" data-guavajam-speaker="responder"></a>\n\n'
              '> <a name="claim"></a>\n>\n> Quoted text.\n\n— Peer')
        supporting_gfm.parse_gfm_record(source(body))
        for values in ({"maximum_caption_characters":5},{"maximum_label_characters":3}):
            changed=altered("supporting.quoted-responders",**values)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaises(AssetError):
                supporting_gfm.parse_gfm_record(source(body))
        changed=altered("supporting.quoted-responders",maximum_caption_characters=6,maximum_label_characters=4)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            supporting_gfm.parse_gfm_record(source(body))


if __name__=="__main__":unittest.main()
