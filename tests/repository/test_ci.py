"""One shared suite per exact event, with package isolation and failure propagation."""
from pathlib import Path
import re
import subprocess
import unittest
import yaml

ROOT=Path(__file__).resolve().parents[2]


def workflow(name):
    return yaml.load((ROOT/'.github/workflows'/name).read_text(),Loader=yaml.BaseLoader)


class ContinuousIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.ci=workflow('ci.yml')
        self.jobs=self.ci['jobs']

    def test_shared_repository_suite_runs_once_in_its_own_candidate_job(self):
        invocations=[(name,step['run']) for name,job in self.jobs.items() for step in job['steps']
                     if 'test-repository' in step.get('run','')]
        self.assertEqual([('repository','mise exec -- make test-repository REPOSITORY_PYTHON=.venv/bin/python')],invocations)
        self.assertEqual('Verify repository contracts',self.jobs['repository']['name'])
        installs=[step['run'] for step in self.jobs['repository']['steps'] if 'uv sync' in step.get('run','')]
        self.assertEqual(['mise exec -- uv sync --locked --package guavajam --group dev'],installs)

    def test_package_matrix_remains_selected_by_independent_source_ownership(self):
        package=self.jobs['packages']
        self.assertEqual({'scope','repository'},set(package['needs']))
        self.assertEqual('${{ fromJSON(needs.scope.outputs.python-packages) }}',package['strategy']['matrix']['package'])
        self.assertEqual('false',package['strategy']['fail-fast'])
        self.assertEqual('Verify ${{ matrix.package }} distribution',package['name'])
        self.assertIn('--python-matrix',self.jobs['scope']['steps'][-1]['run'])

    def test_required_package_jobs_explicitly_fail_when_shared_qualification_did_not_succeed(self):
        package=self.jobs['packages']
        self.assertEqual('${{ !cancelled() }}',package['if'])
        gate=package['steps'][0]
        self.assertEqual({'REPOSITORY_RESULT':'${{ needs.repository.result }}'},gate['env'])
        for status in ('success','failure','cancelled','skipped','','success ; exit 0'):
            with self.subTest(status=status):
                result=subprocess.run(['/bin/sh','-eu','-c',gate['run']],env={'REPOSITORY_RESULT':status},capture_output=True)
                self.assertEqual(status=='success',result.returncode==0)
                self.assertEqual(b'',result.stdout+result.stderr)

    def test_shared_and_package_jobs_select_the_same_immutable_object_without_git_credentials(self):
        for name in ('repository','packages'):
            checkouts=[step for step in self.jobs[name]['steps'] if step.get('uses','').startswith('actions/checkout@')]
            self.assertEqual(1,len(checkouts))
            self.assertEqual({'ref':'${{ github.sha }}','fetch-depth':'0','persist-credentials':'false'},checkouts[0]['with'])

    def test_package_specific_source_build_installed_and_browser_contracts_remain(self):
        steps=self.jobs['packages']['steps'];commands=[step.get('run','').strip() for step in steps]
        for command in (
            'mise exec -- uv sync --locked --package guavajam --package "${{ matrix.package }}" --group dev',
            '.venv/bin/python tools/check_boundaries.py','.venv/bin/python tools/version.py',
            'mise exec -- make test-${{ matrix.package }} PYTHON=.venv/bin/python',
            'mise exec -- .venv/bin/python tools/check_artifacts.py --package ${{ matrix.package }}',
            'mise exec -- make test-browser PYTHON=.venv/bin/python'):
            self.assertIn(command,commands)
        self.assertTrue(any('uv build --package guavajam' in command and '--package "${{ matrix.package }}"' in command for command in commands))
        browser=next(step for step in steps if step.get('run')=='mise exec -- make test-browser PYTHON=.venv/bin/python')
        self.assertEqual("matrix.package == 'a-guavajam-static-website-generator'",browser['if'])

    def test_superseded_run_cancellation_keeps_push_and_pr_candidate_guarantees_separate(self):
        for filename in ('ci.yml','guided-workflows.yml'):
            with self.subTest(workflow=filename):
                data=workflow(filename)
                self.assertEqual({'push','pull_request'},set(data['on']))
                self.assertEqual('true',data['concurrency']['cancel-in-progress'])
                group=data['concurrency']['group']
                self.assertEqual(['workflow','event_name','ref'],re.findall(r'github[.]([a-z_]+)',group))
                def key(event,ref):
                    return group.replace('${{ github.workflow }}',data['name']).replace('${{ github.event_name }}',event).replace('${{ github.ref }}',ref)
                self.assertNotEqual(key('push','refs/heads/example'),key('pull_request','refs/pull/1/merge'))
                self.assertNotEqual(key('push','refs/heads/example'),key('push','refs/heads/another'))
                for job in data['jobs'].values():
                    for step in job['steps']:
                        if step.get('uses','').startswith('actions/checkout@'):
                            self.assertEqual('${{ github.sha }}',step['with']['ref'])
