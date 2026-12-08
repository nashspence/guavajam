"""Native private pin and separate public authorization boundaries use real stored bytes."""
from contextlib import contextmanager
from dataclasses import replace
import hashlib,json,time,unittest
from unittest.mock import patch

from guavajam import object_store
from guavajam.asset_policy import AssetError,dependency_profile,key_identity
from guavajam.asset_versions import pin_key
from guavajam.gateway_index import Index,validate
from guavajam.asset_release import Releases
from guavajam.contracts.asset import OBLIGATIONS
from guavajam.contracts.media import OBLIGATIONS as MEDIA_OBLIGATIONS
from guavajam_test_support.storage_fixture import MemoryStore,Response,RAW,KEY


def altered(owner,identity,**values):
    item=owner[identity];assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


class AssetCustodyContractTests(unittest.TestCase):
    def test_opaque_version_etag_and_replaceable_profiles_are_native(self):
        self.assertTrue(object_store.valid_version('é'))
        self.assertFalse(object_store.valid_version('\ud800'))
        item=altered(OBLIGATIONS,'asset.object-identity',maximum_version_bytes=1,
            forbidden_version_pattern='z',etag_pattern=r'"controlled"',replaceable_versions=('void',))
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertFalse(object_store.valid_version('é'))
            self.assertTrue(object_store.valid_version('x'))
            self.assertFalse(object_store.valid_version('z'))
            self.assertTrue(object_store.valid_etag('"controlled"'))
            self.assertFalse(object_store.valid_etag('"other"'))
            self.assertFalse(object_store.immutable_version('void'))
            self.assertTrue(object_store.immutable_version('null'))
            self.assertTrue(object_store.same_version(None,'void'))
            self.assertFalse(object_store.same_version(None,'null'))

    def test_native_pin_schema_fields_mime_and_directory_drive_real_roundtrip(self):
        item=altered(OBLIGATIONS,'asset.pin-record',schema='controlled-pin',directory='.saved/',
            record_mime='application/vnd.controlled+json')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            store=MemoryStore(seed=True);value=pin_key(store,Index(store),KEY)
            self.assertEqual('controlled-pin',value['schema'])
            self.assertEqual(value,Index(store).get(KEY))
            self.assertIn('/.saved/',Index.path(KEY))
            self.assertEqual('application/vnd.controlled+json',store.current(Index.path(KEY)).content_type)
            self.assertEqual(set(item.parameter('fields')),set(value))
            self.assertRaises(AssetError,validate,{**value,'extra':'unreviewed'},KEY)
            fields=altered(OBLIGATIONS,item.identifier,fields=item.parameter('fields')+('extra',))
            with patch.dict(OBLIGATIONS,{fields.identifier:fields}):validate({**value,'extra':'declared'},KEY)

    def test_shared_key_mime_and_recording_or_ordinary_budgets_are_consumed(self):
        locator=altered(OBLIGATIONS,'asset.locator',path_prefix='/objects/')
        key='objects/'+KEY.partition('/')[2]
        with patch.dict(OBLIGATIONS,{locator.identifier:locator}):
            store=MemoryStore();store.upload(key,RAW,'image/svg+xml')
            value=pin_key(store,Index(store),key)
            self.assertEqual(hashlib.sha256(RAW).hexdigest(),key_identity(key)[0])
            self.assertEqual(value,Index(store).get(key))
            self.assertTrue(Index.path(key).startswith('objects/.pins/'))
            self.assertTrue(Releases.path(key).startswith('released/objects/'))
            self.assertRaises(AssetError,key_identity,KEY)
        store=MemoryStore(seed=True)
        bound=altered(OBLIGATIONS,'asset.bytes',maximum_bytes=len(RAW)-1)
        with patch.dict(OBLIGATIONS,{bound.identifier:bound}),self.assertRaisesRegex(AssetError,'byte budget'):
            pin_key(store,Index(store),KEY)
        value=pin_key(store,Index(store),KEY)
        media=altered(MEDIA_OBLIGATIONS,'media.budgets',maximum_media_bytes=1)
        with patch.dict(MEDIA_OBLIGATIONS,{media.identifier:media}):
            candidate={**value,'extension':'mp3','content_type':'audio/mpeg','byte_count':2}
            self.assertRaisesRegex(AssetError,'byte count',validate,candidate,KEY.removesuffix('svg')+'mp3')
        self.assertRaises(AssetError,validate,{**value,'byte_count':True},KEY)
        row=store.current(KEY);store.records[store.records.index(row)]=replace(row,byte_count=True)
        self.assertRaisesRegex(AssetError,'byte budget',pin_key,store,Index(store),KEY)
        empty=MemoryStore();empty_key='sha256/'+hashlib.sha256(b'').hexdigest()+'.bin'
        empty.upload(empty_key,b'','application/octet-stream')
        self.assertEqual(0,pin_key(empty,Index(empty),empty_key)['byte_count'])
        self.assertEqual('audio/mpeg',dependency_profile()[0]['mp3'])

    def test_retention_mode_time_and_private_cache_policy_are_consumed_before_writes(self):
        now=int(time.time()*1000);until=now+100000
        declaration=altered(OBLIGATIONS,'asset.pin-record',retention_modes=('compliance',),maximum_retain_until=until)
        custody=altered(OBLIGATIONS,'asset.pin-custody',cache_control='private, no-store')
        with patch.dict(OBLIGATIONS,{declaration.identifier:declaration,custody.identifier:custody}):
            store=MemoryStore(seed=True,object_lock=True);before=list(store.uploads)
            for mode,deadline in (('governance',until),('compliance',until+1)):
                with self.subTest(mode=mode),self.assertRaises(AssetError):
                    pin_key(store,Index(store),KEY,retain_until=deadline,mode=mode)
                self.assertEqual(before,store.uploads);self.assertEqual([],store.retentions)
            value=pin_key(store,Index(store),KEY,retain_until=until,mode='compliance')
            self.assertEqual(until,value['retain_until'])
            self.assertEqual('private, no-store',store.uploads[-1][3]['cache_control'])
            record=Releases(store);self.assertTrue(record.put(KEY,value,'a'*40,'https://assets.example.org'))
            self.assertEqual('private, no-store',store.uploads[-1][3]['cache_control'])
            self.assertRaises(AssetError,Index(store).put,KEY,{**value,'retain_until':None,'retention_mode':None})

    def test_record_byte_bound_prevents_writes_and_complete_reads_are_required(self):
        source=MemoryStore(seed=True);value=pin_key(source,Index(source),KEY)
        bound=altered(OBLIGATIONS,'asset.pin-record',maximum_record_bytes=1)
        with patch.dict(OBLIGATIONS,{bound.identifier:bound}):
            for writer in (lambda s:Index(s).put(KEY,value),lambda s:Releases(s).put(KEY,value,'a'*40,'https://assets.example.org')):
                store=MemoryStore(seed=True);before=list(store.uploads)
                with self.assertRaisesRegex(AssetError,'byte bound'):writer(store)
                self.assertEqual(before,store.uploads)
        release=Releases(source);release.put(KEY,value,'a'*40,'https://assets.example.org')
        original=source.read
        @contextmanager
        def truncated(stored,**kwargs):
            with original(stored,**kwargs) as received:
                raw=received.read();self.assertTrue(raw.endswith(b'\n'))
                with Response(raw[:-1],status=received.status,headers=received.headers) as short:yield short
        with patch.object(source,'read',side_effect=truncated):
            self.assertRaisesRegex(AssetError,'truncated',Index(source).get,KEY)
            self.assertRaisesRegex(AssetError,'truncated',release.get,KEY)

    def test_release_native_schema_fields_directory_and_original_authority_are_consumed(self):
        store=MemoryStore(seed=True,object_lock=True);until=int(time.time()*1000)+100000
        pin=pin_key(store,Index(store),KEY,retain_until=until,mode='compliance')
        item=altered(OBLIGATIONS,'asset.release-record',schema='controlled-release',directory='public/')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            releases=Releases(store);self.assertIsNone(releases.get(KEY))
            self.assertTrue(releases.put(KEY,pin,'a'*40,'https://assets.example.org'))
            value=releases.get(KEY)
            self.assertEqual('controlled-release',value['schema']);self.assertEqual(set(item.parameter('fields')),set(value))
            self.assertTrue(releases.path(KEY).startswith('public/sha256/'))
            renewed=pin_key(store,Index(store),KEY,retain_until=until+100000,mode='compliance')
            self.assertTrue(releases.put(KEY,renewed,'b'*40,'https://assets.example.org'))
            self.assertEqual('a'*40,releases.get(KEY)['publication'])
            self.assertFalse(releases.put(KEY,renewed,'b'*40,'https://assets.example.org'))
            name=releases.path(KEY);value=releases.get(KEY);value['extra']='unreviewed'
            store.upload(name,json.dumps(value).encode(),'application/json',retain_until=until+100000,retention_mode='compliance')
            self.assertRaises(AssetError,releases.get,KEY)
            fields=altered(OBLIGATIONS,item.identifier,fields=item.parameter('fields')+('extra',))
            with patch.dict(OBLIGATIONS,{fields.identifier:fields}):self.assertEqual(value,releases.get(KEY))


if __name__=='__main__':unittest.main()
