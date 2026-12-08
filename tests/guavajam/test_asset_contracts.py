"""Native asset promises drive real source and byte-validation boundaries."""
from contextlib import nullcontext
from dataclasses import replace
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import ssl
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

from guavajam import asset_policy,verify_source_assets
from guavajam.contracts.asset import OBLIGATIONS

ORIGIN='https://assets.example.test'
SVG=b'<svg xmlns="http://www.w3.org/2000/svg"><title>Example</title></svg>'


def altered(identity,**values):
    item=OBLIGATIONS[identity]
    assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


def url(raw,extension='svg',prefix='/sha256/'):
    return ORIGIN+prefix+hashlib.sha256(raw).hexdigest()+'.'+extension


def response(raw,*,status=200,headers=None):
    selected={'Content-Type':'image/svg+xml','Content-Length':str(len(raw)),**(headers or {})}
    stream=io.BytesIO(raw)
    return SimpleNamespace(status=status,getheader=lambda name,default=None:selected.get(name,default),
                           read1=stream.read1)


class NativeAssetContractTests(unittest.TestCase):
    def isolated(self,module):
        name='guavajam._native_asset_'+module.__name__.split('.')[-1]
        spec=importlib.util.spec_from_file_location(name,module.__file__)
        value=importlib.util.module_from_spec(spec)
        self.enterContext(patch.dict(sys.modules,{name:value}))
        spec.loader.exec_module(value)
        return value

    def test_origin_policy_fields_and_host_grammar_are_owned_and_consumed(self):
        self.assertIs(OBLIGATIONS,asset_policy.OBLIGATIONS)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'content').mkdir()
            path=root/'content/asset-policy.json'
            self.assertIsNone(asset_policy.load_policy(root))
            for value in ([],{'origin':ORIGIN,'credentials':'untrusted'}, {'origin':12}):
                path.write_text(json.dumps(value))
                with self.subTest(value=value),self.assertRaises(asset_policy.AssetError):
                    asset_policy.load_policy(root)
            path.write_text(json.dumps({'origin':ORIGIN}))
            self.assertEqual(ORIGIN,asset_policy.load_policy(root).origin)
            actual=root/'policy.json';path.rename(actual);path.symlink_to(actual)
            with self.assertRaises(asset_policy.AssetError):asset_policy.load_policy(root)
        changed=altered('asset.origin',host_pattern=r'assets[.]example[.]org\Z')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(asset_policy)
            self.assertEqual('https://assets.example.org',reader.AssetPolicy('https://assets.example.org').origin)
            with self.assertRaises(reader.AssetError):reader.AssetPolicy(ORIGIN)

    def test_exact_locator_and_inline_type_boundaries_consume_native_declarations(self):
        policy=asset_policy.AssetPolicy(ORIGIN)
        digest=hashlib.sha256(SVG).hexdigest()
        for extension in OBLIGATIONS['asset.locator'].parameter('extensions'):
            self.assertEqual((digest,extension),policy.parse(url(SVG,extension)))
            if extension not in asset_policy.MIME:
                with self.assertRaises(asset_policy.AssetError):policy.parse_image(url(SVG,extension))
        changed=altered('asset.locator',path_prefix='/objects/',extensions=('svg','data'))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(asset_policy);selected=reader.AssetPolicy(ORIGIN)
            self.assertEqual((digest,'data'),selected.parse(url(SVG,'data','/objects/')))
            with self.assertRaises(reader.AssetError):selected.parse(url(SVG))
            with self.assertRaises(reader.AssetError):selected.parse(url(SVG,'png','/objects/'))
            with self.assertRaises(reader.AssetError):selected.parse_image(url(SVG,'data','/objects/'))

    def test_source_reference_and_aggregate_byte_budgets_follow_native_limits(self):
        second=SVG.replace(b'Example',b'Second example')
        values={url(SVG):SVG,url(second):second}
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'content').mkdir()
            (root/'content/asset-policy.json').write_text(json.dumps({'origin':ORIGIN}))
            source=Path('content/manuscript.md')
            prefix=('---\nschema: guavajam.work.v1\ntitle: Example\nauthor: Example Author\n'
                    'language: en\nrights: CC-BY-4.0\n---\n\n<a id="opening"></a>\n## Opening\n\n')
            def write(targets):
                (root/source).write_text(prefix+'\n\n'.join('![Example]('+target+')' for target in targets)+'\n')
            fetch=Mock(side_effect=lambda policy,target:(values[target],'image/svg+xml'))
            write([url(SVG),url(SVG)])
            changed=altered('asset.source-budgets',maximum_references=1,maximum_total_bytes=len(SVG))
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                owner=self.isolated(asset_policy)
                with patch.dict(sys.modules,{'guavajam.asset_policy':owner}):
                    reader=self.isolated(verify_source_assets)
                self.assertEqual(1,reader.verify_source_assets(root,paths=[source],fetcher=fetch))
                self.assertEqual(1,fetch.call_count)
                write(list(values))
                with self.assertRaisesRegex(owner.AssetError,'distinct asset limit'):
                    reader.verify_source_assets(root,paths=[source],fetcher=fetch)
            changed=altered('asset.source-budgets',maximum_references=2,
                            maximum_total_bytes=sum(map(len,values.values()))-1)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                owner=self.isolated(asset_policy)
                with patch.dict(sys.modules,{'guavajam.asset_policy':owner}):
                    reader=self.isolated(verify_source_assets)
                with self.assertRaisesRegex(owner.AssetError,'total unique asset byte limit'):
                    reader.verify_source_assets(root,paths=[source],fetcher=fetch)

    def test_individual_byte_bound_applies_to_images_and_empty_opaque_downloads(self):
        changed=altered('asset.bytes',maximum_bytes=4)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(asset_policy)
            self.assertEqual(4,reader.MAX_BYTES)
            self.assertEqual('application/octet-stream',reader.verify_bytes(b'','bin',''))
            self.assertEqual('application/octet-stream',reader.verify_bytes(b'abcd','bin',''))
            for raw,extension,mime in ((b'abcde','bin',''),(b'','svg','image/svg+xml'),
                                       (SVG,'svg','image/svg+xml')):
                with self.subTest(extension=extension),self.assertRaises(reader.AssetError):
                    reader.verify_bytes(raw,extension,mime)
        self.assertEqual(10*1024*1024,asset_policy.MAX_BYTES)

    def test_image_mapping_pixel_and_frame_bounds_are_native_runtime_inputs(self):
        from PIL import Image
        self.assertEqual(dict(OBLIGATIONS['asset.image-types'].parameter('mime_types')),asset_policy.MIME)
        def png(size):
            stream=io.BytesIO();Image.new('RGB',size).save(stream,'PNG');return stream.getvalue()
        changed=altered('asset.image-types',maximum_pixels=4)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertEqual('image/png',asset_policy.verify_bytes(png((2,2)),'png','IMAGE/PNG; charset=ignored'))
            with self.assertRaises(asset_policy.AssetError):asset_policy.verify_bytes(png((3,2)),'png','image/png')
        stream=io.BytesIO()
        Image.new('RGB',(2,2),'red').save(stream,'PNG',save_all=True,
            append_images=[Image.new('RGB',(2,2),'blue')],duration=10,loop=0)
        animated=stream.getvalue()
        with self.assertRaises(asset_policy.AssetError):asset_policy.verify_bytes(animated,'png','image/png')
        changed=altered('asset.image-types',frames=2)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertEqual('image/png',asset_policy.verify_bytes(animated,'png','image/png'))
            with self.assertRaises(asset_policy.AssetError):asset_policy.verify_bytes(png((2,2)),'png','image/png')

    def test_passive_svg_namespace_and_element_profile_are_consumed(self):
        self.assertEqual([],asset_policy.svg_errors(SVG))
        self.assertTrue(asset_policy.svg_errors(SVG.replace(b'www.w3.org/2000/svg',b'example.test/svg')))
        changed=altered('asset.passive-svg',elements=('svg',))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertTrue(asset_policy.svg_errors(SVG))
            self.assertEqual([],asset_policy.svg_errors(b'<svg xmlns="http://www.w3.org/2000/svg"/>'))
        raw=b'<svg xmlns="http://www.w3.org/2000/svg"><path fill="red"/></svg>'
        self.assertEqual([],asset_policy.svg_errors(raw))
        changed=altered('asset.passive-svg',forbidden_attributes=('style','href','src','base','fill'))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):self.assertTrue(asset_policy.svg_errors(raw))

    def test_opaque_delivery_headers_and_original_bytes_are_required(self):
        raw=b'Example opaque dataset'
        headers={'Content-Type':'application/octet-stream','Content-Disposition':'attachment',
                 'X-Content-Type-Options':'nosniff'}
        policy=asset_policy.AssetPolicy(ORIGIN)
        def fetch(selected):
            return asset_policy.fetch_asset(policy,url(raw,'bin'),
                response_factory=lambda *_:nullcontext(response(raw,headers=selected)))
        self.assertEqual((raw,'application/octet-stream'),fetch(headers))
        for key,value in (('Content-Type','text/html'),('Content-Disposition','inline'),
                          ('X-Content-Type-Options','')):
            with self.subTest(header=key),self.assertRaises(asset_policy.AssetError):
                fetch({**headers,key:value})

    def test_delivery_status_encoding_chunk_and_deadline_parameters_are_consumed(self):
        changed=altered('asset.delivery',timeout_seconds=3,success_status=201,maximum_chunk_bytes=2)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(asset_policy)
            self.assertEqual(3,reader.TIMEOUT)
            received=response(SVG,status=201)
            reads=[];original=received.read1
            def read(size):reads.append(size);return original(size)
            received.read1=read
            connection=Mock();connection.getresponse.return_value=received
            with patch.object(reader,'public_addresses',return_value=['93.184.216.34']), \
                 patch.object(reader,'PinnedHTTPSConnection',return_value=connection) as opened, \
                 patch.object(reader.threading,'Timer') as timer:
                self.assertEqual((SVG,'image/svg+xml'),reader.fetch_asset(reader.AssetPolicy(ORIGIN),url(SVG)))
            self.assertEqual(('assets.example.test',['93.184.216.34']),opened.call_args.args[:2])
            self.assertGreater(opened.call_args.args[2],0);self.assertLessEqual(opened.call_args.args[2],3)
            self.assertTrue(reads);self.assertLessEqual(max(reads),2)
            sent=connection.request.call_args.kwargs['headers']
            self.assertEqual({'Accept','Accept-Encoding','User-Agent'},set(sent))
            self.assertEqual('identity',sent['Accept-Encoding'])
            timer.return_value.start.assert_called_once();timer.return_value.cancel.assert_called_once()
            connection.close.assert_called_once()
            with self.assertRaises(reader.AssetError):
                list(reader.response_chunks(response(SVG,headers={'Content-Encoding':'gzip'}),len(SVG)))

    def test_pinned_connection_uses_validated_addresses_and_hostname_verified_tls(self):
        raw=Mock();secured=Mock()
        with patch.object(asset_policy.socket,'create_connection',return_value=raw) as tcp, \
             patch('ssl.SSLContext.wrap_socket',autospec=True,return_value=secured) as wrap:
            connection=asset_policy.PinnedHTTPSConnection('assets.example.test',['93.184.216.34'],3)
            connection.connect()
            self.assertEqual(('93.184.216.34',443),tcp.call_args.args[0])
            self.assertTrue(wrap.call_args.args[0].check_hostname)
            self.assertEqual(ssl.CERT_REQUIRED,wrap.call_args.args[0].verify_mode)
            self.assertEqual('assets.example.test',wrap.call_args.kwargs['server_hostname'])
            self.assertIs(secured,connection.sock)
            connection.close();secured.close.assert_called_once()


if __name__=='__main__':unittest.main()
