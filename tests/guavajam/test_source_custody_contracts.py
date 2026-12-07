"""Native private-input criteria and shared budgets govern real custody decisions."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from guavajam import source_custody,validate_sources
from guavajam.asset_policy import AssetError,verify_bytes
from guavajam.contracts.source import OBLIGATIONS
from guavajam.contracts.asset import OBLIGATIONS as ASSET_OBLIGATIONS
from test_source_contracts import altered,isolated
from test_asset_contracts import altered as altered_asset
from test_source_custody import archive,ORDINARY,NATIVE
from test_subject_metadata import frontmatter
from test_validate_sources import METADATA,MANUSCRIPT


class SourceCustodyContractTests(unittest.TestCase):
    def test_json_marker_and_graph_field_declarations_are_consumed(self):
        marker={'schema':'chatgpt.conversation-archive.v1'}
        graph={'mapping':{'node':{'message':{},'parent':None}},'current_node':'node'}
        cases=(('marker_field','profile',marker,{'profile':marker['schema']}),
               ('archive_schema','example.capture.v1',marker,{'schema':'example.capture.v1'}),
               ('mapping_field','nodes',graph,{'nodes':graph['mapping'],'current_node':'node'}),
               ('selection_fields',('selected',),graph,{'mapping':graph['mapping'],'selected':'node'}),
               ('node_fields',('payload','predecessor'),graph,
                {'mapping':{'node':{'payload':{},'predecessor':None}},'current_node':'node'}))
        for key,value,before,after in cases:
            self.assertTrue(source_custody.native_conversation(json.dumps(before).encode()))
            changed=altered('source.private-json',**{key:value})
            with self.subTest(parameter=key),patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                reader=isolated(source_custody)
                self.assertFalse(reader.native_conversation(json.dumps(before).encode()))
                self.assertTrue(reader.native_conversation(json.dumps(after).encode()))
        for encoding in ('utf-8','utf-16','utf-32'):
            self.assertTrue(source_custody.native_conversation(json.dumps([{},graph]).encode(encoding)))

    def test_archive_signature_and_compression_declarations_are_consumed(self):
        damaged=b'PK\x03\x04truncated'
        with self.assertRaises(AssetError):source_custody.native_conversation(damaged)
        changed=altered('source.private-archives',zip_signatures=())
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertFalse(isolated(source_custody).native_conversation(damaged))
        for method in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):
            output=io.BytesIO()
            with zipfile.ZipFile(output,'w',compression=method) as bundle:bundle.writestr('data',ORDINARY)
            raw=output.getvalue();self.assertFalse(source_custody.native_conversation(raw))
            changed=altered('source.private-archives',compression_methods=tuple(v for v in (0,8) if v!=method))
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaisesRegex(AssetError,'compression'):
                isolated(source_custody).native_conversation(raw)
        self.assertTrue(source_custody.native_conversation(b'executable stub\n'+archive(('renamed',NATIVE))))

    def test_nesting_declaration_is_consumed_with_one_shared_archive_budget(self):
        nested=archive(('inner',archive(('data',ORDINARY))))
        self.assertFalse(source_custody.native_conversation(nested))
        for maximum,valid in ((1,False),(2,True)):
            changed=altered('source.private-archives',maximum_depth=maximum)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                reader=isolated(source_custody)
                if valid:self.assertFalse(reader.native_conversation(nested))
                else:
                    with self.assertRaisesRegex(AssetError,'nesting'):reader.native_conversation(nested)
        changed=altered_asset('asset.source-budgets',maximum_references=2)
        with patch.dict(ASSET_OBLIGATIONS,{changed.identifier:changed}),self.assertRaisesRegex(AssetError,'member'):
            isolated(source_custody).native_conversation(archive(('inner',archive(('a',b''),('b',b'')))))

    def test_shared_native_asset_budgets_apply_before_member_decompression(self):
        cases=(('asset.bytes',{'maximum_bytes':4},archive(),'byte'),
               ('asset.source-budgets',{'maximum_references':1},archive(('a',b''),('b',b'')),'member'),
               ('asset.source-budgets',{'maximum_total_bytes':5},archive(('a',b'abc'),('b',b'def')),'expanded'))
        for identity,parameters,raw,message in cases:
            self.assertFalse(source_custody.native_conversation(raw))
            changed=altered_asset(identity,**parameters)
            with self.subTest(identity=identity,parameters=parameters),patch.dict(ASSET_OBLIGATIONS,{changed.identifier:changed}),self.assertRaisesRegex(AssetError,message):
                isolated(source_custody).native_conversation(raw)
        compressed=archive(('expanded',b'x'*1000));self.assertLess(len(compressed),300)
        changed=altered_asset('asset.bytes',maximum_bytes=300)
        with patch.dict(ASSET_OBLIGATIONS,{changed.identifier:changed}),patch.object(zipfile.ZipFile,'open') as opening,self.assertRaisesRegex(AssetError,'member'):
            isolated(source_custody).native_conversation(compressed)
        opening.assert_not_called()

    def test_oversized_json_prefixes_cannot_hide_behind_names_or_encoding(self):
        text=json.dumps({'schema':'chatgpt.conversation-archive.v1','padding':'x'*200})
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'data.bin'
            for encoding in ('utf-8','utf-8-sig','utf-16','utf-16-le','utf-16-be','utf-32','utf-32-le','utf-32-be'):
                for padding in ('',' '*128):
                    path.write_bytes((padding+text).encode(encoding))
                    with self.subTest(encoding=encoding,padded=bool(padding)),self.assertRaisesRegex(AssetError,'inspection byte limit'):
                        source_custody.native_path(path,32)
            path.write_bytes(b'x'*500)
            self.assertFalse(source_custody.native_path(path,32))

    def test_publication_source_and_opaque_asset_boundaries_share_recognition(self):
        with self.assertRaisesRegex(AssetError,'private import inputs'):
            verify_bytes(NATIVE,'bin','application/octet-stream')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'content').mkdir()
            manuscript=Path('content/manuscript.md');capture=Path('content/renamed.bin')
            (root/manuscript).write_text(frontmatter(METADATA)+MANUSCRIPT)
            (root/capture).write_bytes(NATIVE)
            errors=validate_sources.validate_repository(root,[manuscript,capture])
            self.assertTrue(any('native conversation JSON and archives must remain outside tracked publication sources' in error for error in errors))


if __name__=='__main__':unittest.main()
