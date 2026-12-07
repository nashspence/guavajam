"""Native source promises constrain real Git snapshots and passive source inputs."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import yaml

from guavajam import source_snapshot,validate_sources
from guavajam.asset_policy import AssetError
from guavajam.contracts.source import OBLIGATIONS
from test_source_contracts import altered,isolated
from test_validate_sources import METADATA,MANUSCRIPT

SVG=b'<svg xmlns="http://www.w3.org/2000/svg"><title>Plot</title></svg>'


class SourceBoundaryContractTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.git('init','-q','-b','main');self.git('config','user.name','Fixture')
        self.git('config','user.email','fixture@example.test')
        (self.root/'content').mkdir();(self.root/'content/manuscript.md').write_bytes(b'Selected source.\n')

    def git(self,*args):
        return subprocess.check_output(['git','-c','core.hooksPath=/dev/null','-c','commit.gpgsign=false',*args],
            cwd=self.root,stderr=subprocess.DEVNULL,text=True).strip()

    def commit(self):
        self.git('add','-A');self.git('commit','-qm','Source fixture');return self.git('rev-parse','HEAD')

    def work(self,tail):
        path=Path('content/manuscript.md')
        (self.root/path).write_text('---\n'+yaml.safe_dump(METADATA,sort_keys=False)+'---\n\n'+MANUSCRIPT+tail)
        return path

    def test_native_snapshot_directory_regular_modes_and_identity_are_consumed(self):
        script=self.root/'content/calculation.py';script.write_text('raise RuntimeError("passive data")\n');script.chmod(0o755)
        (self.root/'files').mkdir();(self.root/'files/other.txt').write_bytes(b'Other selected directory.\n')
        revision=self.commit()
        with source_snapshot.snapshot(self.root,revision) as (root,paths):
            self.assertEqual(script.read_bytes(),(root/'content/calculation.py').read_bytes())
            self.assertNotIn(Path('files/other.txt'),list(paths))
        changed=altered('source.snapshot-boundary',directory=('files',))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(source_snapshot)
            with reader.snapshot(self.root,revision) as (root,paths):
                self.assertEqual([Path('files/other.txt')],list(paths))
                self.assertEqual(b'Other selected directory.\n',(root/next(iter(paths))).read_bytes())
        for values in ({'regular_modes':('100644',)},{'object_identity_pattern':'0{40}'}):
            changed=altered('source.snapshot-boundary',**values)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaises(AssetError):
                with source_snapshot.snapshot(self.root,revision):pass
        with self.assertRaises(AssetError):
            with source_snapshot.snapshot(self.root,'main'):pass

    def test_native_snapshot_byte_file_and_deadline_defaults_are_consumed(self):
        (self.root/'content/data.txt').write_text('Data.\n');revision=self.commit()
        for values in ({'maximum_blob_bytes':1},{'default_total_bytes':1},{'default_files':1}):
            changed=altered('source.snapshot-budgets',**values)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                reader=isolated(source_snapshot)
                with self.assertRaises(AssetError):
                    with reader.snapshot(self.root,revision):pass
        changed=altered('source.snapshot-budgets',default_timeout_seconds=3,maximum_timeout_seconds=3)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(source_snapshot);original=reader._reader;remaining=[]
            @contextmanager
            def observe(repo,args,deadline,**kwargs):
                remaining.append(deadline-time.monotonic())
                with original(repo,args,deadline,**kwargs) as result:yield result
            with patch.object(reader,'_reader',side_effect=observe):
                with reader.snapshot(self.root,revision) as (root,paths):self.assertEqual(2,len(paths))
            self.assertTrue(remaining);self.assertTrue(all(0<value<=3 for value in remaining))
            with self.assertRaises(AssetError):
                with reader.snapshot(self.root,revision,timeout=4):pass

    def test_native_tree_and_batch_frame_limits_reject_actual_git_frames(self):
        revision=self.commit()
        for parameter in ('maximum_tree_frame_bytes','maximum_batch_header_bytes'):
            changed=altered('source.framed-reading',**{parameter:1})
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}),self.assertRaisesRegex(AssetError,'frame'):
                with source_snapshot.snapshot(self.root,revision):pass

    def test_pipe_chunk_and_diagnostic_threshold_are_consumed(self):
        changed=altered('source.framed-reading',io_bytes=2,maximum_diagnostic_bytes=3)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(source_snapshot)
            read,write=os.pipe();os.write(write,b'abcd\n');os.close(write)
            with os.fdopen(read,'rb') as stream,tempfile.TemporaryFile() as errors:
                pipe=reader._Pipe(stream,errors,time.monotonic()+3)
                self.assertTrue(pipe._more());self.assertEqual(b'ab',pipe.pending)
                self.assertEqual(b'abcd',pipe.frame(b'\n',8));self.assertIsNone(pipe.frame(b'\n',0))
                errors.write(b'1234');errors.flush()
                with self.assertRaisesRegex(AssetError,'diagnostic'):reader._Pipe(stream,errors,time.monotonic()+3)._more()

    def test_disk_inventory_cache_and_child_cleanup_use_native_parameters(self):
        revision=self.commit();original_connect=sqlite3.connect;databases=[]
        def connect(*args,**kwargs):
            database=original_connect(*args,**kwargs);databases.append(database);return database
        changed=altered('source.framed-reading',inventory_cache_kib=7,termination_grace_seconds=1)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}),patch.object(source_snapshot.sqlite3,'connect',side_effect=connect):
            with source_snapshot.snapshot(self.root,revision) as (root,paths):
                snapshot_root=root
                self.assertEqual(-7,databases[-1].execute('PRAGMA cache_size').fetchone()[0])
                self.assertEqual(1,len(paths))
            self.assertFalse(snapshot_root.exists())
            with self.assertRaises(sqlite3.ProgrammingError):databases[-1].execute('SELECT 1')
            original_start=subprocess.Popen;children=[];waits=[]
            def start(command,*args,**kwargs):
                probing=command[-1]=='--batch'
                if probing:
                    program='import signal,sys,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);sys.stdin.buffer.readline();sys.stdout.buffer.write(b"wrong blob 1\\n");sys.stdout.buffer.flush();time.sleep(60)'
                    command=[sys.executable,'-c',program]
                child=original_start(command,*args,**kwargs);children.append(child)
                if probing:
                    original_wait=child.wait
                    def wait(timeout=None):waits.append(timeout);return original_wait(timeout=timeout)
                    child.wait=wait
                return child
            with patch.object(source_snapshot.subprocess,'Popen',side_effect=start),self.assertRaises(AssetError):
                with source_snapshot.snapshot(self.root,revision):pass
            self.assertTrue(children);self.assertTrue(all(child.poll() is not None for child in children))
            self.assertEqual([1,1],waits)
            with self.assertRaises(sqlite3.ProgrammingError):databases[-1].execute('SELECT 1')

    def test_local_image_directory_names_and_shared_validation_are_consumed(self):
        image=Path('content/assets/figure.svg');(self.root/image.parent).mkdir();(self.root/image).write_bytes(SVG)
        manuscript=self.work('![Plot](assets/figure.svg)\n')
        self.assertEqual([],validate_sources.validate_repository(self.root,[manuscript,image]))
        selected=Path('content/illustrations/approved.svg');(self.root/selected.parent).mkdir();(self.root/selected).write_bytes(SVG)
        changed=altered('source.local-images',directory=('content','illustrations'),name_pattern=r'approved[.]svg')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            manuscript=self.work('![Plot](illustrations/approved.svg)\n')
            self.assertEqual([],validate_sources.validate_repository(self.root,[manuscript,selected]))
            rejected=selected.with_name('other.svg');(self.root/rejected).write_bytes(SVG)
            self.assertTrue(validate_sources.validate_assets(self.root,{rejected}))
        unsafe=self.root/'content/assets/active.svg';unsafe.write_bytes(SVG.replace(b'<title>Plot</title>',b'<script/>'))
        with self.assertRaises(AssetError):validate_sources.local_asset_size(unsafe)
        linked=self.root/'content/assets/linked.svg';linked.symlink_to(self.root/image)
        with self.assertRaises(AssetError):validate_sources.local_asset_size(linked)

    def test_passive_links_require_tracked_existing_contained_files(self):
        data=Path('content/data.csv');(self.root/data).write_bytes(b'value\n1\n')
        marker=self.root/'must-not-run'
        script=Path('content/calculation.py');(self.root/script).write_text('from pathlib import Path\nPath('+repr(str(marker))+').touch()\n')
        (self.root/'outside.csv').write_bytes(b'Outside source.\n')
        manuscript=self.work('[Data](data.csv) and [calculation](calculation.py).\n')
        self.assertEqual([],validate_sources.validate_repository(self.root,[manuscript,data,script]));self.assertFalse(marker.exists())
        manuscript=self.work('[Data](data%2Ecsv).\n')
        self.assertEqual([],validate_sources.validate_repository(self.root,[manuscript,data]))
        for target in ('missing.csv','../outside.csv','%2e%2e/outside.csv','data.csv?download=1','/outside.csv','..\\outside.csv'):
            manuscript=self.work('[Data]('+target+').\n')
            with self.subTest(target=target):self.assertTrue(validate_sources.validate_repository(self.root,[manuscript,data]))
        manuscript=self.work('[Data](data.csv).\n')
        self.assertTrue(validate_sources.validate_repository(self.root,[manuscript]))


if __name__=='__main__':unittest.main()
