"""Native archive boundaries protect real saved bytes and independent recovery."""
import contextlib,hashlib,io,json,subprocess,unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from guavajam import source_archive
from guavajam.asset_policy import AssetError
from guavajam.contracts.publication import OBLIGATIONS
from guavajam.contracts.media import OBLIGATIONS as MEDIA_OBLIGATIONS
import test_source_archive as archive_fixture


def altered(owner,identity,**values):
    item=owner[identity];assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


class SourceArchiveContractTests(unittest.TestCase):
    def archive(self):
        fixture=archive_fixture.ArchiveTests('test_archive_restores_without_origin_and_deduplicates_references')
        self.addCleanup(fixture.doCleanups);fixture.setUp();return fixture

    def test_native_names_and_schema_drive_real_export_and_independent_recovery(self):
        fixture=self.archive()
        item=altered(OBLIGATIONS,'publication.archive-layout',schema='controlled-archive',
            inventory_name='INVENTORY.json',bundle_name='saved.bundle',objects_directory='saved-objects')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertEqual(1,fixture.save())
            self.assertEqual(1,source_archive.check(fixture.archive,fixture.signed,**fixture.trust))
        self.assertTrue((fixture.archive/'saved.bundle').is_file())
        manifest=json.loads((fixture.archive/'INVENTORY.json').read_text())
        self.assertEqual('controlled-archive',manifest['schema'])
        self.assertEqual(set(item.parameter('inventory_fields')),set(manifest))
        self.assertEqual(set(item.parameter('object_fields')),set(next(iter(manifest['objects'].values()))))
        self.assertTrue((fixture.archive/'saved-objects'/next(iter(manifest['objects']))).is_file())

    def test_manifest_byte_bound_and_declared_field_sets_are_consumed(self):
        fixture=self.archive();fixture.save();manifest=fixture.archive/'ARCHIVE.json';raw=manifest.read_bytes()
        item=altered(OBLIGATIONS,'publication.archive-layout',maximum_inventory_bytes=len(raw))
        with patch.dict(OBLIGATIONS,{item.identifier:item}):self.assertEqual(1,source_archive.check(fixture.archive,fixture.signed,**fixture.trust))
        item=altered(OBLIGATIONS,'publication.archive-layout',maximum_inventory_bytes=len(raw)-1)
        with patch.dict(OBLIGATIONS,{item.identifier:item}),self.assertRaisesRegex(AssetError,'inventory'):
            source_archive.check(fixture.archive,fixture.signed,**fixture.trust)
        data=json.loads(raw);data['extra']='declared only in this controlled policy';manifest.write_text(json.dumps(data))
        with self.assertRaises(AssetError):source_archive.check(fixture.archive,fixture.signed,**fixture.trust)
        fields=OBLIGATIONS['publication.archive-layout'].parameter('inventory_fields')+('extra',)
        item=altered(OBLIGATIONS,'publication.archive-layout',inventory_fields=fields)
        with patch.dict(OBLIGATIONS,{item.identifier:item}):self.assertEqual(1,source_archive.check(fixture.archive,fixture.signed,**fixture.trust))

    def test_saved_dependency_types_closed_fields_and_mime_cannot_be_forged(self):
        fixture=self.archive();fixture.save();manifest=fixture.archive/'ARCHIVE.json';raw=manifest.read_text()
        data=json.loads(raw);key=next(iter(data['objects']))
        original=data['objects'][key]
        cases=[{**original,'content_type':'application/octet-stream'},
            {**original,'byte_count':True},{**original,'byte_count':-1},
            {**original,'extra':'unreviewed'}, {k:v for k,v in original.items() if k!='content_type'},[]]
        for value in cases:
            data['objects'][key]=value;manifest.write_text(json.dumps(data))
            with self.subTest(shape=type(value).__name__),self.assertRaises(AssetError):
                source_archive.check(fixture.archive,fixture.signed,**fixture.trust)
        data['objects'][key]={**original,'extra':'declared'};manifest.write_text(json.dumps(data))
        fields=OBLIGATIONS['publication.archive-layout'].parameter('object_fields')+('extra',)
        item=altered(OBLIGATIONS,'publication.archive-layout',object_fields=fields)
        with patch.dict(OBLIGATIONS,{item.identifier:item}):self.assertEqual(1,source_archive.check(fixture.archive,fixture.signed,**fixture.trust))

    def test_shared_native_delivery_status_deadline_and_recording_byte_limit_apply(self):
        fixture=self.archive();calls=[];raw=fixture.raw
        @contextlib.contextmanager
        def received(url,mime,*,timeout):
            calls.append((mime,timeout))
            class Response(io.BytesIO):
                status=201
                def getheader(self,name,default=None):return {'Content-Type':'audio/mpeg','Content-Length':str(len(raw))}.get(name,default)
            with Response(raw) as response:yield response
        item=altered(MEDIA_OBLIGATIONS,'media.delivery',success_status=201,timeout_seconds=9)
        with patch.dict(MEDIA_OBLIGATIONS,{item.identifier:item}):
            self.assertEqual(1,source_archive.export(fixture.repo,fixture.signed,fixture.archive,**fixture.trust,response_factory=received))
        self.assertEqual([('audio/mpeg',9)],calls)
        item=altered(MEDIA_OBLIGATIONS,'media.budgets',maximum_media_bytes=len(raw)-1)
        with patch.dict(MEDIA_OBLIGATIONS,{item.identifier:item}),self.assertRaisesRegex(AssetError,'byte budget'):
            source_archive.check(fixture.archive,fixture.signed,**fixture.trust)

    def test_restore_uses_external_trust_offline_and_the_native_clone_deadline(self):
        fixture=self.archive();fixture.save();original_run=subprocess.run;seen=[]
        def run(args,**kwargs):
            if args[:2]==['git','clone']:seen.append(kwargs['timeout'])
            return original_run(args,**kwargs)
        item=altered(OBLIGATIONS,'publication.archive-recovery',restore_timeout_seconds=5)
        with patch.dict(OBLIGATIONS,{item.identifier:item}),patch.object(source_archive.subprocess,'run',side_effect=run),\
             patch('guavajam.verify_source_assets.verify_source_assets',side_effect=AssertionError('offline recovery fetched assets')):
            self.assertEqual(1,source_archive.check(fixture.archive,fixture.signed,**fixture.trust))
        self.assertEqual([5],seen)
        policy=fixture.archive/'allowed-signers';policy.write_bytes(fixture.allowed_signers.read_bytes())
        with self.assertRaisesRegex(AssetError,'signing authority'):source_archive.check(fixture.archive,fixture.signed,allowed_signers=policy)
        with patch.object(source_archive.subprocess,'run',side_effect=subprocess.TimeoutExpired(['git','clone'],1)),self.assertRaisesRegex(AssetError,'restore'):
            source_archive.check(fixture.archive,fixture.signed,**fixture.trust)

    def test_hash_chunk_size_is_native_and_failed_exports_do_not_publish(self):
        fixture=self.archive();file=Path(fixture.temporary.name)/'hash-input';raw=b'finite original data';file.write_bytes(raw)
        digest=hashlib.sha256(raw).hexdigest();original_hash=hashlib.sha256;updates=[]
        class Hash:
            def __init__(self):self.inner=original_hash()
            def update(self,chunk):updates.append(len(chunk));self.inner.update(chunk)
            def hexdigest(self):return self.inner.hexdigest()
        item=altered(OBLIGATIONS,'publication.archive-layout',hash_chunk_bytes=3)
        with patch.dict(OBLIGATIONS,{item.identifier:item}),patch.object(source_archive.hashlib,'sha256',side_effect=Hash):
            self.assertEqual(digest,source_archive.file_hash(file))
        self.assertGreater(len(updates),1);self.assertLessEqual(max(updates),3)
        @contextlib.contextmanager
        def failed(*args,**kwargs):
            raise AssetError('controlled transport failure');yield
        with self.assertRaisesRegex(AssetError,'controlled transport failure'):
            source_archive.export(fixture.repo,fixture.signed,fixture.archive,**fixture.trust,response_factory=failed)
        self.assertFalse(fixture.archive.exists())
        self.assertFalse(list(fixture.archive.parent.glob('.guavajam-archive-*')))


if __name__=='__main__':unittest.main()
