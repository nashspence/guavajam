"""Maintenance contracts share native selectors and preserve exact compare-and-delete."""
import contextlib,html,io,json,os,subprocess,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock,patch

from guavajam import asset_workflow as workflow
from guavajam.asset_policy import AssetError
from guavajam.contracts.asset import OBLIGATIONS
import test_asset_storage as storage_fixture


def altered(identity,**values):
    item=OBLIGATIONS[identity];assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


class AssetRetirementContractTests(unittest.TestCase):
    def git_fixture(self):
        fixture=storage_fixture.GitRetentionTests('test_remote_drift_and_shallow_history_fail_closed')
        self.addCleanup(fixture.doCleanups);fixture.setUp();return fixture

    def test_native_request_fields_choices_operations_and_shared_workflow_are_consumed(self):
        declaration=altered('asset.maintenance-request',environment_fields=(('apply','CONTROLLED_APPLY'),('branch','CONTROLLED_BRANCH'),('head','CONTROLLED_HEAD')),
                            apply_values=('','reviewed'),apply_value='reviewed',operations=(('preview','plan'),('apply','execute'),('retire','remove-branch')))
        target=altered('asset.collection-authorization',workflow_path='.github/workflows/controlled-maintenance.yml')
        with patch.dict(OBLIGATIONS,{declaration.identifier:declaration,target.identifier:target}),\
             patch.object(workflow,'repository',return_value='publisher/publications'),\
             patch.object(workflow.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'','')) as run,\
             contextlib.redirect_stdout(io.StringIO()):
            workflow.request(Path('.'),'request-gc',{'APPLY':'1'})
            self.assertEqual({'ref':workflow.PUBLICATION_BRANCH,'inputs':{'operation':'plan'}},json.loads(run.call_args.kwargs['input']))
            workflow.request(Path('.'),'request-gc',{'CONTROLLED_APPLY':'reviewed'})
            self.assertEqual('execute',json.loads(run.call_args.kwargs['input'])['inputs']['operation'])
            self.assertIn('repos/publisher/publications/actions/workflows/controlled-maintenance.yml/dispatches',run.call_args.args[0])
            self.assertRaises(AssetError,workflow.request,Path('.'),'request-gc',{'CONTROLLED_APPLY':'1'})
        with patch.object(workflow,'repository',return_value='publisher/publications'),\
             patch.object(workflow.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'synthetic-provider-output','synthetic-private-error')):
            with self.assertRaises(AssetError) as raised:workflow.request(Path('.'),'request-gc',{})
            self.assertNotIn('synthetic-provider-output',str(raised.exception));self.assertNotIn('synthetic-private-error',str(raised.exception))

    def test_retirement_request_uses_real_git_branch_validation_and_json_stdin(self):
        fixture=self.git_fixture();head=fixture.g('rev-parse','HEAD');original=subprocess.run;requests=[]
        def execute(args,**kwargs):
            if args[:2]==['gh','api']:
                requests.append((args,kwargs));return subprocess.CompletedProcess(args,0,'','')
            return original(args,**kwargs)
        declaration=altered('asset.maintenance-request',environment_fields=(('apply','APPLY'),('branch','CONTROLLED_BRANCH'),('head','CONTROLLED_HEAD')))
        with patch.dict(OBLIGATIONS,{declaration.identifier:declaration}),\
             patch.object(workflow,'repository',return_value='publisher/publications'),\
             patch.object(workflow.subprocess,'run',side_effect=execute),contextlib.redirect_stdout(io.StringIO()):
            workflow.request(fixture.root,'request-retire',{'CONTROLLED_BRANCH':'feature/review','CONTROLLED_HEAD':head})
            self.assertEqual({'operation':'retire','branch':'feature/review','head_sha':head},json.loads(requests[0][1]['input'])['inputs'])
            self.assertNotIn('feature/review',requests[0][0]);self.assertNotIn(head,requests[0][0])
            for branch,sha in (('main',head),('bad branch',head),('feature','a'*39),('feature','A'*40)):
                self.assertRaises(AssetError,workflow.request,fixture.root,'request-retire',{'CONTROLLED_BRANCH':branch,'CONTROLLED_HEAD':sha})

    def test_native_tracking_credential_options_and_token_environment_drive_real_compare_delete(self):
        fixture=self.git_fixture();head=fixture.signed_branch('A draft without retirement trailers')
        declaration=altered('asset.branch-retirement',tracking_prefix='refs/guavajam/controlled-retirement/',
                            credential_options=('-c','credential.helper=controlled-unused'),token_environment='CONTROLLED_GIT_TOKEN')
        observed=[]
        with fixture.retirement(head) as pushes:
            original=workflow.git
            def selected(root,*args,**kwargs):
                if 'push' in args:observed.append((args,kwargs['env']['CONTROLLED_GIT_TOKEN']))
                return original(root,*args,**kwargs)
            with patch.dict(OBLIGATIONS,{declaration.identifier:declaration}),patch.object(workflow,'git',side_effect=selected):
                workflow.retire(fixture.root,'publisher/publications','retire-me',head,'synthetic-scoped-app-token')
        self.assertEqual(1,len(pushes));args,token=observed[0]
        self.assertEqual('synthetic-scoped-app-token',token)
        self.assertEqual(('-c','credential.helper=controlled-unused'),args[:2])
        self.assertIn('--force-with-lease=refs/heads/retire-me:'+head,args)
        self.assertNotIn(token,' '.join(args))
        self.assertEqual(fixture.g('rev-parse','main'),fixture.g('rev-parse','refs/guavajam/controlled-retirement/main'))
        result=subprocess.run(['git','--git-dir',str(fixture.origin),'show-ref','--verify','refs/heads/retire-me'],capture_output=True)
        self.assertNotEqual(0,result.returncode)

    def test_native_missing_ref_and_summary_projection_preserve_literal_escaped_output(self):
        fixture=self.git_fixture();head=fixture.g('rev-parse','HEAD');target=fixture.temp/'summary.html';output=io.StringIO()
        retirement=altered('asset.branch-retirement',missing_ref_pattern='CONTROLLED_MISSING')
        reporting=altered('asset.maintenance-summary',fields=('branch','retirement'),absent_label='controlled absent',deleted_label='controlled deleted',summary_environment='CONTROLLED_SUMMARY_FILE')
        original=subprocess.run
        def missing(args,**kwargs):
            if args[:2]==['gh','api']:return subprocess.CompletedProcess(args,1,'','CONTROLLED_MISSING')
            return original(args,**kwargs)
        with patch.dict(OBLIGATIONS,{retirement.identifier:retirement,reporting.identifier:reporting}),\
             patch.dict(os.environ,{'CONTROLLED_SUMMARY_FILE':str(target)}),\
             patch.object(workflow,'gh',return_value=json.dumps({'default_branch':'main'})),\
             patch.object(workflow,'pages',return_value=[]),patch.object(workflow,'git') as git,\
             patch.object(workflow.subprocess,'run',side_effect=missing),contextlib.redirect_stdout(output):
            workflow.retire(fixture.root,'publisher/publications','retire-me',head,'synthetic-app')
            git.assert_not_called()
            self.assertEqual({'branch':'retire-me','retirement':'controlled absent'},json.loads(output.getvalue()))
            self.assertEqual({'branch':'retire-me','retirement':'controlled deleted'},workflow.retirement_record('retire-me',head,True))
            workflow.summary({'branch':'</pre><script>synthetic</script>```'})
        text=target.read_text();self.assertNotIn('<script>',text)
        self.assertIn(html.escape('</pre><script>synthetic</script>```'),text)

    def test_default_pr_tip_and_lookup_failures_never_authorize_deletion(self):
        fixture=self.git_fixture();head=fixture.g('rev-parse','HEAD')
        with patch.object(workflow,'gh',return_value=json.dumps({'default_branch':'retire-me'})),\
             patch.object(workflow,'pages',return_value=[]),patch.object(workflow,'git') as git:
            self.assertRaises(AssetError,workflow.retire,fixture.root,'publisher/publications','retire-me',head,'synthetic-app')
            git.assert_not_called()
        pr={'head':{'repo':{'full_name':'different/publisher'},'ref':'other'},'base':{'ref':'retire-me'}}
        with patch.object(workflow,'gh',return_value=json.dumps({'default_branch':'main'})),\
             patch.object(workflow,'pages',return_value=[pr]),patch.object(workflow,'git') as git:
            self.assertRaises(AssetError,workflow.retire,fixture.root,'publisher/publications','retire-me',head,'synthetic-app');git.assert_not_called()
        original=subprocess.run
        for response in (subprocess.CompletedProcess([],1,'','HTTP 403'),
                         subprocess.CompletedProcess([],0,json.dumps({'ref':'refs/heads/retire-me','object':{'sha':'f'*40}}),'')):
            def lookup(args,**kwargs):return response if args[:2]==['gh','api'] else original(args,**kwargs)
            with patch.object(workflow,'gh',return_value=json.dumps({'default_branch':'main'})),\
                 patch.object(workflow,'pages',return_value=[]),patch.object(workflow,'git') as git,\
                 patch.object(workflow.subprocess,'run',side_effect=lookup):
                self.assertRaises(AssetError,workflow.retire,fixture.root,'publisher/publications','retire-me',head,'synthetic-app');git.assert_not_called()

    def test_cli_uses_native_retirement_fields_after_the_shared_dispatch_gate(self):
        fields=tuple((key,'CONTROLLED_'+name) for key,name in OBLIGATIONS['asset.branch-retirement'].parameter('environment_fields'))
        declaration=altered('asset.branch-retirement',environment_fields=fields);names=dict(fields);head='a'*40;repo='publisher/publications'
        env={'GITHUB_ACTIONS':'true','GITHUB_REF':workflow.PUBLICATION_REF,'GITHUB_REPOSITORY':repo,
             'GITHUB_WORKFLOW_REF':repo+'/.github/workflows/maintain-assets.yml@'+workflow.PUBLICATION_REF,'GITHUB_EVENT_NAME':'workflow_dispatch',
             names['branch']:'feature/review',names['head']:head,names['token']:'synthetic-app-token'}
        with patch.dict(OBLIGATIONS,{declaration.identifier:declaration}),patch.dict(os.environ,env,clear=True),\
             patch('sys.argv',['asset-workflow','retire']),patch.object(workflow,'repository_root',return_value=Path('.')),\
             patch.object(workflow,'repository',return_value=repo),patch.object(workflow,'retire') as retire:
            self.assertEqual(0,workflow.main());retire.assert_called_once_with(Path('.'),repo,'feature/review',head,'synthetic-app-token')
            retire.reset_mock()
            with patch.dict(os.environ,{'GITHUB_EVENT_NAME':'untrusted'}),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(1,workflow.main());retire.assert_not_called()


if __name__=='__main__':unittest.main()
