"""Private credential files share native S3 field ownership without implicit effects."""
import copy
from dataclasses import replace
from io import BytesIO
import os,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from guavajam import asset_storage
from guavajam.asset_policy import AssetError
from guavajam.contracts.s3 import STRUCTURE,OBLIGATIONS
from guavajam_test_support.storage_fixture import VALUES


def altered(**values):
    item=OBLIGATIONS['storage.s3-credentials'];assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


class StorageCredentialContractTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path=self.root/'.env.assets'

    def write(self,values=VALUES,*,path=None):
        path=path or self.path
        path.write_text(''.join(name+'='+repr(value)+'\n' for name,value in values.items()),encoding='utf-8')
        path.chmod(0o600);return path

    def test_native_environment_and_fallback_names_select_the_actual_file(self):
        self.assertEqual(VALUES,asset_storage.credentials(self.root,dict(VALUES)))
        fallback=self.write(path=self.root/'operator-input.env')
        item=altered(environment_variable='CONTROLLED_STORAGE_FILE',default_filename=fallback.name)
        explicit=self.write({**VALUES,'S3_BUCKET':'selected-bucket'},path=self.root/'selected.env')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertEqual(VALUES,asset_storage.credentials(self.root,{'S3_ENV':str(explicit)}))
            selected=asset_storage.credentials(self.root,{'CONTROLLED_STORAGE_FILE':str(explicit)})
            self.assertEqual('selected-bucket',selected['S3_BUCKET'])
            self.assertRaises(AssetError,asset_storage.credentials,self.root,{'CONTROLLED_STORAGE_FILE':str(self.root/'missing')})
        self.assertRaises(AssetError,asset_storage.credentials,self.root,{})
        with patch.dict(os.environ,{**VALUES,'S3_ENV':''},clear=True):
            self.assertEqual(VALUES,asset_storage.credentials(self.root))
            self.assertRaises(AssetError,asset_storage.credentials,self.root,{})

    def test_shared_schema_properties_and_required_keys_control_credential_selection(self):
        self.assertIs(STRUCTURE,asset_storage.STRUCTURE)
        changed=copy.deepcopy(STRUCTURE)
        changed['properties'].pop('S3_REGION');changed['required'].remove('S3_REGION')
        changed['properties']['S3_CONTROLLED_EXTRA']={'type':'string'}
        changed['required'].append('S3_CONTROLLED_EXTRA')
        with patch.object(asset_storage,'STRUCTURE',changed):
            self.assertRaises(AssetError,asset_storage.credentials,self.root,dict(VALUES))
            values={**VALUES,'S3_CONTROLLED_EXTRA':'reviewed','UNRELATED':'ignored'}
            original=dict(values);selected=asset_storage.credentials(self.root,values)
            self.assertNotIn('S3_REGION',selected);self.assertNotIn('UNRELATED',selected)
            self.assertEqual('reviewed',selected['S3_CONTROLLED_EXTRA']);self.assertEqual(original,values)
            self.write(values)
            self.assertRaises(AssetError,asset_storage.credentials,self.root,{})
            values.pop('S3_REGION');values.pop('UNRELATED');self.write(values)
            self.assertEqual(values,asset_storage.credentials(self.root,{}))

    def test_native_byte_bound_applies_to_observed_size_and_growth_during_read(self):
        self.write();raw=self.path.read_bytes();item=altered(maximum_file_bytes=len(raw))
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertEqual(VALUES,asset_storage.credentials(self.root,{}))
            self.path.write_bytes(raw+b' ');self.assertRaises(AssetError,asset_storage.credentials,self.root,{})
            self.path.write_bytes(b'# small\n');requests=[]
            class GrowingFile(BytesIO):
                def fileno(self):return 123
                def read(self,size=-1):requests.append(size);return super().read(size)
            info=self.path.stat()
            with patch.object(asset_storage.os,'open',return_value=123),\
                 patch.object(asset_storage.os,'fdopen',return_value=GrowingFile(raw+b' ')),\
                 patch.object(asset_storage.os,'fstat',return_value=info):
                self.assertRaises(AssetError,asset_storage.credentials,self.root,{})
            self.assertEqual([len(raw)+1],requests)

    def test_native_mode_bits_current_owner_and_regular_nofollow_files_are_required(self):
        self.write();self.path.chmod(0o640)
        self.assertRaises(AssetError,asset_storage.credentials,self.root,{})
        item=altered(forbidden_mode_bits=0o037)
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertEqual(VALUES,asset_storage.credentials(self.root,{}))
        self.path.chmod(0o600);info=self.path.stat()
        wrong=SimpleNamespace(st_mode=info.st_mode,st_uid=os.getuid()+1,st_size=info.st_size)
        with patch.object(asset_storage.os,'fstat',return_value=wrong):
            self.assertRaises(AssetError,asset_storage.credentials,self.root,{})
        alias=self.root/'alias';alias.symlink_to(self.path)
        fifo=self.root/'fifo';os.mkfifo(fifo,0o600)
        for path in (alias,fifo,self.root):
            self.assertRaises(AssetError,asset_storage.credentials,self.root,{'S3_ENV':str(path)})

    def test_literal_assignment_grammar_overrides_without_executing_or_mutating_inputs(self):
        values={**VALUES,'S3_SECRET_ACCESS_KEY':'$(touch forbidden)'}
        self.write(values)
        with self.path.open('a') as stream:
            stream.write('# ignored\n\nexport S3_BUCKET=first # comment\nS3_BUCKET="final bucket"\n')
        inherited={**VALUES,'S3_ENV':str(self.path),'UNRELATED':'untouched'};original=dict(inherited)
        with patch('subprocess.run',side_effect=AssertionError('credential input executed a process')):
            selected=asset_storage.credentials(self.root,inherited)
        self.assertEqual('$(touch forbidden)',selected['S3_SECRET_ACCESS_KEY'])
        self.assertEqual('final bucket',selected['S3_BUCKET']);self.assertEqual(original,inherited)
        self.assertFalse((self.root/'forbidden').exists());self.assertNotIn('S3_ENV',selected)

    def test_native_decoding_and_invalid_input_errors_never_expose_values_or_probe_storage(self):
        protected='synthetic-private-input'
        values={**VALUES,'S3_SECRET_ACCESS_KEY':protected}
        self.write(values);self.path.write_bytes(self.path.read_bytes()+b'# \xe9\n')
        self.assertRaises(AssetError,asset_storage.credentials,self.root,{})
        item=altered(encoding='latin-1')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertEqual(values,asset_storage.credentials(self.root,{}))
        for raw in ('S3_SECRET_ACCESS_KEY="'+protected+'\n',
                    'UNKNOWN='+protected+'\n','S3_SECRET_ACCESS_KEY=\n',
                    'S3_SECRET_ACCESS_KEY='+protected+' extra\n'):
            self.path.write_text(raw,encoding='utf-8')
            with patch.object(asset_storage,'response',side_effect=AssertionError('credential input probed storage')):
                with self.assertRaises(AssetError) as raised:asset_storage.credentials(self.root,{})
            self.assertNotIn(protected,str(raised.exception))


if __name__=='__main__':unittest.main()
