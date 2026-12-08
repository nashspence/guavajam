"""Native collection rules consume real Git roots and preserve destructive boundaries."""
import contextlib
from dataclasses import replace
import io,os,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import xml.etree.ElementTree as ET

from guavajam import manage_assets as manage
from guavajam.asset_policy import AssetError
from guavajam.asset_storage import S3
from guavajam.contracts.asset import OBLIGATIONS
from guavajam.object_store import LEASE_PREFIX,PREFIX,RELEASE_PREFIX
from guavajam_test_support.storage_fixture import VALUES
import test_asset_storage as storage_fixture


def altered(identity,**values):
    item=OBLIGATIONS[identity];assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


class AssetCollectionContractTests(unittest.TestCase):
    def git_fixture(self):
        fixture=storage_fixture.GitRetentionTests('test_remote_drift_and_shallow_history_fail_closed')
        self.addCleanup(fixture.doCleanups);fixture.setUp();return fixture

    def test_native_remote_endpoints_and_root_cardinality_are_consumed(self):
        calls=[]
        def page(repo,endpoint):
            calls.append(endpoint)
            if endpoint=='controlled-branches':
                return [{'name':'main','commit':{'sha':'a'*40}},{'name':'draft','commit':{'sha':'b'*40}}]
            self.assertEqual('controlled-pulls',endpoint)
            return [{'number':1,'state':'open','head':{'sha':'c'*40}}]
        item=altered('asset.retention-roots',branch_endpoint='controlled-branches',pull_endpoint='controlled-pulls',maximum_remote_roots=3)
        with patch.dict(OBLIGATIONS,{item.identifier:item}),patch.object(manage,'pages',side_effect=page):
            self.assertEqual({'branch:main':'a'*40,'branch:draft':'b'*40,'pr:1':'c'*40},manage.remote_roots('publisher/publications'))
            narrower=altered(item.identifier,maximum_remote_roots=2)
            with patch.dict(OBLIGATIONS,{item.identifier:narrower}):
                self.assertRaises(AssetError,manage.remote_roots,'publisher/publications')
        self.assertEqual(['controlled-branches','controlled-pulls']*2,calls)

    def test_real_git_blob_and_local_scan_budgets_follow_native_limits(self):
        fixture=self.git_fixture();raw=('a'*64+'\n').encode()
        (fixture.root/'evidence.md').write_bytes(raw);fixture.commit('Preserve exact digest evidence')
        blob=fixture.g('rev-parse','HEAD:evidence.md')
        self.assertEqual({'a'*64},manage.scan_blobs(fixture.root,{blob}))
        for values in ({'maximum_git_objects':0},{'maximum_scan_bytes':len(raw)-1}):
            item=altered('asset.retention-roots',**values)
            with patch.dict(OBLIGATIONS,{item.identifier:item}):
                self.assertRaises(AssetError,manage.scan_blobs,fixture.root,{blob})
        fixture.g('push','-q','origin','main');tip=fixture.g('rev-parse','HEAD')
        item=altered('asset.retention-roots',maximum_scan_bytes=len(raw)-1)
        with patch.dict(OBLIGATIONS,{item.identifier:item}),\
             patch.object(manage,'remote_roots',return_value={'branch:main':tip}),\
             patch.object(manage,'scan_blobs',return_value=set()):
            self.assertRaisesRegex(AssetError,'local retention inventory exceeds',manage.retained_assets,fixture.root,'publisher/publications')

    def test_native_digest_recognition_preserves_encoded_reference_roots(self):
        digest='a'*64
        for raw in (digest,digest.replace('a','&#97;'),digest.replace('a','%61'),digest.replace('a','\\u0061')):
            self.assertEqual({digest},manage.fingerprints(raw.encode()))
        self.assertEqual(set(),manage.fingerprints(('a'*65).encode()))
        item=altered('asset.retention-roots',fingerprint_pattern=r'evidence-[0-9]+')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertEqual({'evidence-7'},manage.fingerprints(b'evidence-7'))
            self.assertEqual(set(),manage.fingerprints(digest.encode()))

    def test_native_inventory_bound_is_shared_by_collection_and_s3_listing(self):
        records=[storage_fixture.version(),storage_fixture.version(LEASE_PREFIX+storage_fixture.KEY[len(PREFIX):],file_id='lease')]
        self.assertEqual(2,len(manage.asset_inventory(storage_fixture.Store(records))))
        item=altered('asset.collection-plan',maximum_objects=1)
        page=ET.fromstring('<ListBucketResult><Name>'+VALUES['S3_BUCKET']+'</Name><Prefix>'+PREFIX+'</Prefix><Contents/><Contents/><IsTruncated>false</IsTruncated></ListBucketResult>')
        store=S3(VALUES,operation='inspect')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertRaisesRegex(AssetError,'asset inventory exceeds',manage.asset_inventory,storage_fixture.Store(records))
            with patch.object(store,'_xml',return_value=(page,None)),patch.object(store,'head') as head:
                self.assertRaisesRegex(AssetError,'S3 inventory exceeds its bounded limit',store.inventory)
                head.assert_not_called()

    def test_native_grace_retention_and_permanent_release_groups_remain_conservative(self):
        item=storage_fixture.version();now=storage_fixture.NOW
        self.assertIn(storage_fixture.KEY,manage.candidates([item],set(),now))
        declaration=altered('asset.collection-plan',grace_days=60)
        with patch.dict(OBLIGATIONS,{declaration.identifier:declaration}):
            self.assertEqual({},manage.candidates([item],set(),now))
        for records,retained in (
            ([item],{storage_fixture.DIGEST}),([replace(item,legal_hold=True)],set()),
            ([replace(item,retain_until=int(now*1000)+1)],set()),
            ([item,replace(item,key=LEASE_PREFIX+item.key[len(PREFIX):],modified_ms=int(now*1000))],set()),
            ([item,replace(item,key=RELEASE_PREFIX+item.key[len(PREFIX):]+'.json')],set())):
            self.assertEqual({},manage.candidates(records,retained,now))
        cutoff=int((now-30*86400)*1000)
        self.assertEqual({},manage.candidates([replace(item,modified_ms=cutoff)],set(),now))

    def test_apply_rechecks_complete_groups_and_never_deletes_in_plan_mode(self):
        item=storage_fixture.version();store=storage_fixture.Store([item]);root=Path('.')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0,manage.collect(root,'publisher/publications',store,now=storage_fixture.NOW,scan=lambda *args:set()))
            self.assertEqual([],store.deleted)
            changed=replace(item,byte_count=item.byte_count+1)
            with patch.object(manage,'asset_inventory',side_effect=[[item],[changed]]):
                self.assertRaises(AssetError,manage.collect,root,'publisher/publications',store,apply=True,now=storage_fixture.NOW,scan=lambda *args:set())
            self.assertEqual([],store.deleted)
            marker=replace(item,version_id='marker',delete_marker=True,etag=None,modified_ms=item.modified_ms+1)
            store=storage_fixture.Store([marker,item])
            self.assertEqual(2,manage.collect(root,'publisher/publications',store,apply=True,now=storage_fixture.NOW,scan=lambda *args:set()))
        self.assertEqual([False,True],[item.delete_marker for item in store.deleted])

    def test_native_dispatch_fields_gate_real_cli_client_selection(self):
        fields=tuple((key,'CONTROLLED_'+name) for key,name in OBLIGATIONS['asset.collection-authorization'].parameter('environment_fields'))
        declaration=altered('asset.collection-authorization',environment_fields=fields,actions_value='enabled',dispatch_event='reviewed-dispatch',workflow_path='.github/workflows/controlled-maintenance.yml')
        names=dict(fields);repo='publisher/publications'
        env={names['actions']:'enabled',names['ref']:manage.PUBLICATION_REF,names['repository']:repo,
             names['workflow']:repo+'/.github/workflows/controlled-maintenance.yml@'+manage.PUBLICATION_REF,names['event']:'reviewed-dispatch'}
        args=SimpleNamespace(command='gc',apply=True);parser=Mock();parser.parse_args.return_value=args
        with patch.dict(OBLIGATIONS,{declaration.identifier:declaration}),\
             patch.object(manage,'argument_parser',return_value=parser),\
             patch.object(manage,'repository_root',return_value=Path('.')),\
             patch.object(manage,'operator_lock',return_value=contextlib.nullcontext()),\
             patch.object(manage,'repository',return_value=repo),\
             patch.object(manage,'credentials',return_value={}),patch.object(manage,'S3') as factory,\
             patch.object(manage,'collect',return_value=0),\
             contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            with patch.dict(os.environ,{},clear=True):
                self.assertEqual(1,manage.main());factory.assert_not_called()
            with patch.dict(os.environ,env,clear=True):
                self.assertEqual(0,manage.main());self.assertEqual('delete',factory.call_args.kwargs['operation'])
            for field in env:
                with patch.dict(os.environ,{**env,field:'untrusted'},clear=True):
                    self.assertRaises(AssetError,manage.require_action,repo)
            args.apply=False
            with patch.dict(os.environ,{},clear=True):
                self.assertEqual(0,manage.main());self.assertEqual('preview',factory.call_args.kwargs['operation'])


if __name__=='__main__':unittest.main()
