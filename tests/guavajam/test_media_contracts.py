"""Native media promises constrain actual declarations, codecs, delivery and range reads."""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from guavajam import media,media_formats,media_ranges,verify_media_sources,asset_policy
from guavajam.contracts.media import OBLIGATIONS
from guavajam.contracts.asset import OBLIGATIONS as ASSET_OBLIGATIONS
from guavajam.validate_sources import parse_pandoc
from guavajam_test_support.media_fixture import audio,video

ORIGIN='https://assets.example.org'
VTT=b'WEBVTT\n\n00:00:00.000 --> 00:00:01.500\nA real caption.\n'
SVG=b'<svg xmlns="http://www.w3.org/2000/svg"><title>Poster</title></svg>'


def altered(identity,**values):
    item=OBLIGATIONS[identity]
    assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


def url(raw=b'example',extension='mp3'):
    return ORIGIN+'/sha256/'+hashlib.sha256(raw).hexdigest()+'.'+extension


def declaration(**values):
    return {'kind':'audio','id':'recording','src':url(),'title':'Example recording',
            'transcript':'#transcript',**values}


@contextmanager
def response_factory(raw,mime,*,status=200,headers=None,calls=None):
    class Response(io.BytesIO):
        def getheader(self,key,default=None):
            return {'Content-Type':mime,'Content-Length':str(len(raw)),**(headers or {})}.get(key,default)
        def read1(self,count):return self.read(count)
    def receive(target,accept,**options):
        if calls is not None:calls.append((target,accept,options))
        response=Response(raw);response.status=status
        return response
    yield receive


class NativeMediaContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory=tempfile.TemporaryDirectory();cls.addClassCleanup(directory.cleanup)
        root=Path(directory.name)
        cls.mp3=audio(root/'actual.mp3')
        cls.mp4=video(root/'actual.mp4')

    def isolated(self,module):
        name='guavajam._native_media_'+module.__name__.rsplit('.',1)[-1]
        spec=importlib.util.spec_from_file_location(name,module.__file__)
        selected=importlib.util.module_from_spec(spec)
        self.enterContext(patch.dict(sys.modules,{name:selected}));spec.loader.exec_module(selected)
        return selected

    def test_strict_json_fields_and_declaration_byte_title_bounds_are_consumed(self):
        good=declaration(title='Example recording é');raw=json.dumps(good,ensure_ascii=False)
        self.assertEqual(good,media.decode(raw,ORIGIN))
        for text in (raw[:-1]+',"title":"duplicate"}',raw.replace(json.dumps(good['title'],ensure_ascii=False),'NaN'),
                     json.dumps({**good,'schema':'invented'}),json.dumps({**good,'title':' padded '}),
                     json.dumps({**good,'title':'line\nline'}),json.dumps({**good,'title':'<markup'}),
                     json.dumps({**good,'kind':'image'}),json.dumps({**good,'id':'Bad Slug'})):
            with self.subTest(text=text[:35]),self.assertRaises(media.MediaError):media.decode(text,ORIGIN)
        changed=altered('media.declaration',maximum_bytes=len(raw.encode()),maximum_title_characters=len(good['title']))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):self.assertEqual(good,media.decode(raw,ORIGIN))
        for values in ({'maximum_bytes':len(raw.encode())-1},{'maximum_title_characters':len(good['title'])-1}):
            changed=altered('media.declaration',**values)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaises(media.MediaError):media.decode(raw,ORIGIN)
        changed=altered('media.declaration',slug_pattern=r'new-[a-z]+\Z')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(media)
            with self.assertRaises(reader.MediaError):reader.decode(raw,ORIGIN)
            self.assertEqual('new-audio',reader.decode(json.dumps(declaration(id='new-audio',transcript='#new-text')),ORIGIN)['id'])

    def test_media_locator_roles_use_native_bounds_and_shared_asset_prefix(self):
        for extension in OBLIGATIONS['media.locators'].parameter('extensions'):
            self.assertEqual(extension,media.asset(url(extension=extension),ORIGIN,{extension})[1])
        target=url()
        for bad in (target+'?x=1',target+'#x',target.replace('/sha256/','/sha256/../sha256/'),
                    target.replace('https://','https://name:password@'),target.replace('.org','.net')):
            with self.subTest(target=bad),self.assertRaises(media.MediaError):media.asset(bad,ORIGIN,{'mp3'})
        changed=altered('media.locators',maximum_url_characters=len(target)-1)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaises(media.MediaError):media.asset(target,ORIGIN,{'mp3'})
        asset=ASSET_OBLIGATIONS['asset.locator']
        asset=replace(asset,parameters=tuple((key,'/objects/' if key=='path_prefix' else value) for key,value in asset.parameters))
        with patch.dict(ASSET_OBLIGATIONS,{asset.identifier:asset}):
            reader=self.isolated(media)
            self.assertEqual('mp3',reader.asset(target.replace('/sha256/','/objects/'),ORIGIN,{'mp3'})[1])
            with self.assertRaises(reader.MediaError):reader.asset(target,ORIGIN,{'mp3'})

    def test_audio_video_profiles_and_caption_field_rules_are_consumed(self):
        for key in OBLIGATIONS['media.declaration'].parameter('video_fields'):
            with self.subTest(field=key),self.assertRaises(media.MediaError):media.decode(json.dumps(declaration(**{key:'extra'})),ORIGIN)
        silent=declaration(kind='video',src=url(extension='mp4'),poster=url(extension='png'),sound='none')
        self.assertEqual(silent,media.decode(json.dumps(silent),ORIGIN))
        audible={**silent,'sound':'present','captions':url(extension='vtt'),'language':'en-US','label':'English'}
        self.assertEqual(audible,media.decode(json.dumps(audible),ORIGIN))
        for value in ({**silent,'captions':url(extension='vtt')},{**audible,'poster':url(extension='svg')},
                      {**audible,'label':'x'*81},{key:value for key,value in audible.items() if key!='language'}):
            with self.subTest(value=value),self.assertRaises(media.MediaError):media.decode(json.dumps(value),ORIGIN)
        changed=altered('media.video',default_sound='none',maximum_label_characters=6)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            unspecified={key:value for key,value in silent.items() if key!='sound'}
            self.assertEqual('none',media.decode(json.dumps(unspecified),ORIGIN)['sound'])
            with self.assertRaises(media.MediaError):media.decode(json.dumps(audible),ORIGIN)
        changed=altered('media.audio',source_extensions=('mp4',))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertEqual('audio',media.decode(json.dumps(declaration(src=url(extension='mp4'))),ORIGIN)['kind'])
            with self.assertRaises(media.MediaError):media.decode(json.dumps(declaration()),ORIGIN)

    def test_exact_fences_distinct_anchors_visible_transcripts_and_count_bound(self):
        def source(items,body='Readable transcript.'):
            return '\n\n'.join('<a id="'+item['id']+'"></a>\n\n```guavajam-media\n'+json.dumps(item)+'\n```' for item in items)+'\n\n<a id="transcript"></a>\n\n## Transcript\n\n'+body+'\n'
        good=declaration();second=declaration(id='other-recording')
        ast=parse_pandoc(source([good,second]));anchors={'recording','other-recording','transcript'}
        self.assertEqual([good,second],media.declarations(ast,ORIGIN,anchors))
        changed=altered('media.passages',maximum_declarations=1)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(media)
            with self.assertRaises(reader.MediaError):reader.declarations(ast,ORIGIN,anchors)
        invalid=[source([good,good]),source([declaration(id='transcript')]),source([good],body='```text\ncode only\n```'),
                 '> ```guavajam-media\n> '+json.dumps(good)+'\n> ```\n']
        for text in invalid:
            with self.subTest(text=text[:45]),self.assertRaises(media.MediaError):media.declarations(parse_pandoc(text),ORIGIN,anchors)
        for attributes in (['decorated',['guavajam-media'],[]],['',['guavajam-media','extra'],[]],
                           ['',['guavajam-media'],[['extra','value']]]):
            selected=deepcopy(ast);node,_=next(media.candidates(selected['blocks']));node['c'][0]=attributes
            with self.subTest(attributes=attributes),self.assertRaises(media.MediaError):media.declarations(selected,ORIGIN,anchors)

    def test_real_container_codecs_and_restricted_decoder_options_are_native(self):
        self.assertTrue(media_formats.inspect(io.BytesIO(self.mp3),'mp3')['codecs'][0] in {'mp3','mp3float'})
        self.assertEqual({'h264','aac'},set(media_formats.inspect(io.BytesIO(self.mp4),'mp4',sound='present')['codecs']))
        for values,raw,extension in (({'mp3_codecs':('not-mpeg',)},self.mp3,'mp3'),
                                     ({'video_codec':'mpeg4'},self.mp4,'mp4'),({'audio_codec':'mp3'},self.mp4,'mp4')):
            changed=altered('media.containers',**values)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaises(asset_policy.AssetError):media_formats.inspect(io.BytesIO(raw),extension)
        import av
        options=(('enable_drefs','0'),('use_absolute_path','0'),('protocol_whitelist','file,pipe'),('probesize','65536'))
        changed=altered('media.containers',decoder_options=options)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}),patch.object(av,'open',wraps=av.open) as opened:
            media_formats.inspect(io.BytesIO(self.mp3),'mp3')
        self.assertEqual(dict(options),opened.call_args.kwargs['options'])

    def test_real_decoded_frame_rate_and_channel_bounds_are_consumed(self):
        for values,raw,extension in (({'maximum_frame_pixels':1023},self.mp4,'mp4'),
                                     ({'maximum_sample_rate':44099},self.mp3,'mp3'),
                                     ({'maximum_channels':0},self.mp3,'mp3')):
            changed=altered('media.decode-bounds',**values)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaises(asset_policy.AssetError):media_formats.inspect(io.BytesIO(raw),extension)
        self.assertTrue(media_formats.inspect(io.BytesIO(self.mp4),'mp4'))

    def test_caption_header_timestamps_plain_text_and_overlapping_cues(self):
        overlap=VTT+b'\nsecond-cue\n00:00:01.000 --> 00:00:02.000\nOverlapping readable text.\n'
        self.assertEqual(2,media_formats.captions(overlap))
        for raw in (VTT.replace(b'\n',b'\r\n'),VTT.replace(b'caption.',b'<b>caption.</b>'),
                    VTT.replace(b'01.500',b'00.000'),
                    VTT.replace(b'00:00:00.000',b'00:00:01.000')+b'\n'+VTT[8:]):
            with self.subTest(raw=raw[:30]),self.assertRaises(asset_policy.AssetError):media_formats.captions(raw)
        changed=altered('media.captions',header='WEBVTT source\n\n')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertEqual(1,media_formats.captions(VTT.replace(b'WEBVTT\n\n',b'WEBVTT source\n\n')))
            with self.assertRaises(asset_policy.AssetError):media_formats.captions(VTT)
        pattern=OBLIGATIONS['media.captions'].parameter('timestamp_pattern').replace(r'(\d{2,})',r'(01)',1)
        changed=altered('media.captions',timestamp_pattern=pattern)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            with self.assertRaises(asset_policy.AssetError):media_formats.captions(VTT)
            self.assertEqual(1,media_formats.captions(VTT.replace(b'00:00:',b'01:00:')))

    def test_unique_reference_sizes_and_conflicting_sound_profiles_obey_native_budget(self):
        first,second=url(),url(extension='vtt');items=[{'src':first,'captions':second},{'src':first}]
        changed=altered('media.budgets',maximum_total_bytes=10)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(verify_media_sources);calls=[]
            def verify(target,origin):calls.append(target);return 5
            self.assertEqual({first:5,second:5},reader.verify_items(items,ORIGIN,verifier=verify))
            self.assertEqual([first,second],calls)
            for size in (0,-1,True,1.5):
                with self.subTest(size=size),self.assertRaises(asset_policy.AssetError):reader.verify_items(items,ORIGIN,verifier=lambda *_:size)
        changed=altered('media.budgets',maximum_total_bytes=9)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(verify_media_sources)
            with self.assertRaises(asset_policy.AssetError):reader.verify_items(items,ORIGIN,verifier=lambda *_:5)
        conflicting=[{'kind':'video','src':url(extension='mp4'),'sound':sound} for sound in ('present','none')]
        with self.assertRaises(asset_policy.AssetError):verify_media_sources.verify_items(conflicting,ORIGIN,verifier=lambda *_:self.fail('conflicting profiles reached delivery'))

    def test_small_caption_and_image_inspection_reads_the_native_bound(self):
        class Stream(io.BytesIO):
            def read(self,size):self.requested=size;return super().read(size)
        for raw,extension in ((VTT,'vtt'),(SVG,'svg')):
            changed=altered('media.budgets',maximum_small_bytes=len(raw))
            stream=Stream(raw)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):media_formats.inspect(stream,extension)
            self.assertEqual(len(raw)+1,stream.requested)

    def test_full_object_delivery_hash_mime_status_and_byte_bound(self):
        changed=altered('media.delivery',success_status=201,timeout_seconds=3)
        changed_budget=altered('media.budgets',maximum_small_bytes=len(VTT))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed,changed_budget.identifier:changed_budget}):
            reader=self.isolated(verify_media_sources);calls=[]
            with response_factory(VTT,'TEXT/VTT; charset=utf-8',status=201,calls=calls) as receive:
                self.assertEqual(len(VTT),reader.verify_one(url(VTT,'vtt'),ORIGIN,response_factory=receive))
            self.assertEqual(3,calls[0][2]['timeout'])
            for raw,mime,status,target in ((VTT,'text/plain',201,url(VTT,'vtt')),
                                           (VTT,'text/vtt',200,url(VTT,'vtt')),
                                           (VTT,'text/vtt',201,url(b'different','vtt')),
                                           (VTT+b'x','text/vtt',201,url(VTT+b'x','vtt'))):
                with self.subTest(mime=mime,status=status),response_factory(raw,mime,status=status) as receive,self.assertRaises(asset_policy.AssetError):reader.verify_one(target,ORIGIN,response_factory=receive)
        self.assertEqual({key:asset_policy.MIME[key] for key in OBLIGATIONS['media.video'].parameter('poster_extensions')},
                         {key:verify_media_sources.MIME[key] for key in OBLIGATIONS['media.video'].parameter('poster_extensions')})
        changed=altered('media.budgets',maximum_media_bytes=len(self.mp3)-1)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(verify_media_sources)
            with response_factory(self.mp3,'audio/mpeg',headers={'Accept-Ranges':'bytes','ETag':'"one"'}) as receive,self.assertRaises(asset_policy.AssetError):reader.verify_one(url(self.mp3),ORIGIN,response_factory=receive)

    def test_pinned_ranges_enforce_exact_representation_lru_and_cumulative_bound(self):
        changed=altered('media.probe',block_bytes=2,cache_blocks=1,maximum_probe_bytes=8,timeout_seconds=3,success_status=207)
        raw=b'abcdefgh';calls=[];overrides={}
        @contextmanager
        def receive(target,mime,*,timeout,range_value):
            calls.append((timeout,range_value))
            start,end=map(int,range_value.removeprefix('bytes=').split('-'))
            headers={'Content-Type':mime,'Content-Range':f'bytes {start}-{end}/{len(raw)}','ETag':'"one"',**overrides}
            with response_factory(raw[start:end+1],mime,status=207,headers=headers) as factory:
                yield factory(target,mime)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=self.isolated(media_ranges)
            with reader.VerifiedRangeFile(url(extension='mp4'),'video/mp4',len(raw),'"one"',receive) as stream:
                self.assertEqual(b'ab',stream.read(2));stream.seek(2);self.assertEqual(b'cd',stream.read(2))
                stream.seek(0);self.assertEqual(b'ab',stream.read(2));stream.seek(4);self.assertEqual(b'ef',stream.read(2))
                self.assertEqual([2],list(stream.cache));self.assertEqual(8,stream.fetched)
                stream.seek(6)
                with self.assertRaises(asset_policy.AssetError):stream.read(2)
                with self.assertRaises(asset_policy.AssetError):stream.read()
                with self.assertRaises(asset_policy.AssetError):stream.seek(-1)
                stream.seek(len(raw));self.assertEqual(b'',stream.read(2))
            self.assertTrue(all(timeout==3 for timeout,_ in calls))
            with self.assertRaises(asset_policy.AssetError):reader.VerifiedRangeFile(url(),'video/mp4',8,'W/"one"',receive)
            for header,value in (('ETag','"other"'),('Content-Range','bytes 0-1/100'),('Content-Type','audio/mpeg')):
                overrides.clear();overrides[header]=value
                with self.subTest(header=header),reader.VerifiedRangeFile(url(),'video/mp4',8,'"one"',receive) as stream,self.assertRaises(asset_policy.AssetError):stream.read(2)


if __name__=='__main__':unittest.main()
