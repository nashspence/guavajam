"""Native release authority and private preparation preserve distinct observable claims."""
from dataclasses import replace
import os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch

from guavajam import asset_release
from guavajam.asset_policy import AssetError
from guavajam.asset_versions import pin_key
from guavajam.gateway_index import Index
from guavajam.prepare_publication import prepare
from guavajam.contracts.asset import OBLIGATIONS
from guavajam_test_support.storage_fixture import MemoryStore,KEY,VALUES
import test_asset_release as release_fixture


def altered(identity,**values):
    item=OBLIGATIONS[identity];assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


class AssetAuthorizationContractTests(unittest.TestCase):
    def authority(self):
        fixture=release_fixture.ReleaseAuthorityTests('test_plan_reads_privately_then_release_and_retry_do_not_duplicate')
        self.addCleanup(fixture.doCleanups);fixture.setUp();return fixture

    def test_native_operator_remote_grammar_and_exact_tracking_ref_drive_real_fetch(self):
        fixture=self.authority();fixture.merge()
        fixture.publisher.git('remote','add','local',str(fixture.remote))
        target='refs/guavajam/controlled-asset-issuance/publication'
        item=altered('asset.release-authorization',tracking_ref=target,remote_name_pattern='local')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertRaises(AssetError,asset_release.remote_publication,fixture.publisher.repo,fixture.tip,'origin')
            self.assertEqual(fixture.tip,asset_release.remote_publication(fixture.publisher.repo,fixture.tip,'local'))
        self.assertEqual(fixture.tip,fixture.publisher.git('rev-parse',target))
        self.assertEqual(fixture.tip,fixture.publisher.git('rev-parse','refs/heads/main'))

    def test_native_result_schema_and_selected_fields_apply_to_plan_success_and_retry(self):
        fixture=self.authority();fixture.merge()
        fields=tuple(name for name in OBLIGATIONS['asset.release-authorization'].parameter('fields') if name!='publication_tip')
        item=altered('asset.release-authorization',schema='controlled-issuance-result',fields=fields)
        before=list(fixture.store.uploads)
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            plan=fixture.run_release()
            self.assertEqual(set(fields),set(plan));self.assertEqual('controlled-issuance-result',plan['schema'])
            self.assertFalse(plan['applied']);self.assertFalse(plan['public_delivery_verified'])
            self.assertEqual(0,fixture.public_calls);self.assertEqual(before,fixture.store.uploads)
            result=fixture.run_release(apply=True)
            self.assertEqual(set(fields),set(result));self.assertTrue(result['applied']);self.assertTrue(result['public_delivery_verified'])
            self.assertEqual(fixture.revision,result['revision']);self.assertEqual(1,result['assets'])
            writes=len(fixture.store.uploads)
            self.assertTrue(fixture.run_release(apply=True)['public_delivery_verified'])
            self.assertEqual(writes,len(fixture.store.uploads))

    def test_native_credential_operations_and_matching_storage_attributes_are_consumed(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            def config(name,values):
                path=root/name;path.write_text(''.join(k+'='+v+'\n' for k,v in values.items()));path.chmod(0o600);return path
            read=config('private-read.env',VALUES)
            values={**VALUES,'S3_ACCESS_KEY_ID':'controlled-release-id','S3_SECRET_ACCESS_KEY':'controlled-release-value','S3_BUCKET':'another-bucket'}
            writer=config('release.env',values)
            fields=tuple(name for name in OBLIGATIONS['asset.release-authorization'].parameter('storage_fields') if name!='bucket')
            item=altered('asset.release-authorization',storage_fields=fields,inspection_operation='release',issuance_operation='inspect')
            with patch.dict(os.environ,{'S3_ENV':str(read),'S3_ACCESS_KEY_ID':'inherited-unused'}):
                self.assertRaises(AssetError,asset_release.release_stores,root,writer,apply=True)
                with patch.dict(OBLIGATIONS,{item.identifier:item}):
                    private,public=asset_release.release_stores(root,writer,apply=True)
                    self.assertEqual('release',private.operation);self.assertEqual('inspect',public.operation)
                    self.assertEqual('release',asset_release.release_stores(root,writer)[1].operation)
                    config('release.env',{**VALUES,'S3_BUCKET':'another-bucket'})
                    self.assertRaises(AssetError,asset_release.release_stores,root,writer,apply=True)

    def test_unsigned_private_preparation_uses_native_schema_fields_and_exact_source(self):
        fixture=self.authority();publisher=fixture.publisher
        publisher.source('Private working notes','![Reviewed figure](https://assets.example.org/'+KEY+')')
        publisher.git('add','content');publisher.git('-c','commit.gpgsign=false','commit','-qm','Unissued working candidate')
        revision=publisher.git('rev-parse','HEAD')
        self.assertNotIn('\ngpgsig ',publisher.git('cat-file','commit',revision))
        fields=tuple(name for name in OBLIGATIONS['asset.private-preparation'].parameter('fields') if name!='content_tree')
        item=altered('asset.private-preparation',schema='controlled-private-preparation',fields=fields)
        with patch.dict(OBLIGATIONS,{item.identifier:item}),\
             patch('guavajam.asset_policy.public_addresses',side_effect=AssertionError('private preparation requested anonymous delivery')):
            result=prepare(publisher.repo,revision,store=fixture.store)
        self.assertEqual(set(fields),set(result));self.assertEqual('controlled-private-preparation',result['schema'])
        self.assertEqual(revision,result['revision']);self.assertEqual(publisher.git('rev-parse',revision+'^{tree}'),result['source_tree'])
        self.assertEqual('content/manuscript.md',result['manuscript']);self.assertTrue(result['assets_verified'])
        self.assertFalse(result['public_delivery_verified']);self.assertFalse(result['retention_verified'])
        self.assertEqual([{'key':KEY,**fixture.mapping}],result['assets'])
        self.assertEqual('https://assets.example.org',result['asset_origin'])

    def test_retention_result_tracks_actual_private_commitments_and_observation_time(self):
        fixture=self.authority();store=MemoryStore(seed=True,object_lock=True);until=int(time.time()*1000)+100000
        pin_key(store,Index(store),KEY,retain_until=until,mode='compliance')
        with patch('guavajam.asset_policy.public_addresses',side_effect=AssertionError('private qualification requested public delivery')):
            self.assertTrue(prepare(fixture.publisher.repo,fixture.revision,store=store,require_retention=True)['retention_verified'])
            with patch('guavajam.prepare_publication.time.time',return_value=until/1000+1):
                self.assertFalse(prepare(fixture.publisher.repo,fixture.revision,store=store)['retention_verified'])
                self.assertRaises(AssetError,prepare,fixture.publisher.repo,fixture.revision,store=store,require_retention=True)

    def test_empty_source_preparation_has_no_origin_retention_or_storage_authority_claim(self):
        fixture=self.authority();fixture.publisher.source('No remote files','This draft needs no external objects.')
        revision=fixture.publisher.publish('Prepare an ordinary source without remote assets')
        with patch('guavajam.qualify_assets.credentials',side_effect=AssertionError('empty source requested storage credentials')),\
             patch('guavajam.asset_policy.public_addresses',side_effect=AssertionError('empty source requested public delivery')):
            result=prepare(fixture.publisher.repo,revision)
        self.assertEqual(set(OBLIGATIONS['asset.private-preparation'].parameter('fields')),set(result))
        self.assertEqual('guavajam.publication-preparation.v1',result['schema'])
        self.assertEqual([],result['assets']);self.assertIsNone(result['asset_origin'])
        self.assertTrue(result['assets_verified']);self.assertFalse(result['public_delivery_verified']);self.assertFalse(result['retention_verified'])


if __name__=='__main__':unittest.main()
