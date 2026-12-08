"""Operator network authority is native, bounded and external to publisher source."""
from dataclasses import replace
from io import BytesIO
import json,os,unittest
from pathlib import Path
from unittest.mock import patch

from guavajam.asset_network import allowed_networks
from guavajam.asset_policy import AssetError
from guavajam.contracts.asset import OBLIGATIONS
import test_asset_network as network_fixture


def altered(**values):
    item=OBLIGATIONS['asset.network-policy'];assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


class NativeAssetNetworkTests(unittest.TestCase):
    def authority(self):
        fixture=network_fixture.PrivateAssetNetworkTests('test_public_default_and_independent_policy_boundary')
        self.addCleanup(fixture.doCleanups);fixture.setUp();return fixture

    def test_environment_and_closed_field_names_follow_the_native_declaration(self):
        fixture=self.authority()
        item=altered(environment_variable='CONTROLLED_ASSET_NETWORK_POLICY',fields=('endpoint','cidrs'))
        original=fixture.policy.read_text()
        fixture.policy.write_text(json.dumps({'endpoint':'https://assets.publisher.test','cidrs':['192.168.50.10/32']}))
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertEqual((),allowed_networks('assets.publisher.test'))
            with patch.dict(os.environ,{'CONTROLLED_ASSET_NETWORK_POLICY':str(fixture.policy)}):
                self.assertEqual('192.168.50.10/32',str(allowed_networks('assets.publisher.test')[0]))
                fixture.policy.write_text(original)
                self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
                fixture.policy.write_text(json.dumps({'endpoint':'https://assets.publisher.test','cidrs':['192.168.50.10/32'],'extra':True}))
                self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
        with patch.dict(os.environ,{'GUAVAJAM_ASSET_NETWORK_POLICY':''}):
            self.assertEqual((),allowed_networks('assets.publisher.test'))

    def test_file_size_and_actual_read_are_bounded_by_the_native_byte_limit(self):
        fixture=self.authority();raw=fixture.policy.read_bytes()
        item=altered(maximum_policy_bytes=len(raw))
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertEqual(1,len(allowed_networks('assets.publisher.test')))
            fixture.policy.write_bytes(raw+b' ')
            self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
            # Simulate growth after the file-size observation, retaining valid JSON.
            fixture.policy.write_bytes(b'{}')
            requests=[]
            class GrowingFile(BytesIO):
                def read(self,size=-1):
                    requests.append(size);return super().read(size)
            with patch.object(Path,'open',return_value=GrowingFile(raw+b' ')):
                self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
            self.assertEqual([len(raw)+1],requests)

    def test_network_count_bounds_and_string_entries_are_enforced(self):
        fixture=self.authority()
        def policy(values):
            fixture.policy.write_text(json.dumps({'origin':'https://assets.publisher.test','networks':values}))
        item=altered(network_count_bounds=(2,2))
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
            policy(['192.168.50.10/32','192.168.50.11/32'])
            self.assertEqual(2,len(allowed_networks('assets.publisher.test')))
            policy(['192.168.50.10/32','192.168.50.11/32','192.168.50.12/32'])
            self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
        for values in ([1],[True],[None],['192.168.50.10/32',1],[],['192.168.50.10/32']*33):
            policy(values);self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')

    def test_mode_bits_and_independent_file_boundary_are_enforced(self):
        fixture=self.authority();fixture.policy.chmod(0o640)
        self.assertEqual(1,len(allowed_networks('assets.publisher.test')))
        item=altered(forbidden_mode_bits=0o062)
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
        fixture.policy.chmod(0o600)
        inside=fixture.source/'network.json';inside.write_bytes(fixture.policy.read_bytes())
        link=fixture.root/'alias.json';link.symlink_to(fixture.policy)
        nested=fixture.source/'nested';nested.mkdir();os.chdir(nested)
        for path in (inside,link,fixture.root,fixture.root/'missing',Path('network.json'),
                     fixture.root/'source'/'..'/'network.json'):
            with patch.dict(os.environ,{'GUAVAJAM_ASSET_NETWORK_POLICY':str(path)}):
                self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
        for mode in (0o620,0o602):
            fixture.policy.chmod(mode);self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')

    def test_canonical_origins_and_strict_private_ranges_fail_closed(self):
        fixture=self.authority()
        for origin in ('http://assets.publisher.test','https://ASSETS.publisher.test',
                       'https://assets.publisher.test/','https://assets.publisher.test:443',
                       'https://user@assets.publisher.test','https://127.0.0.1'):
            fixture.policy.write_text(json.dumps({'origin':origin,'networks':['192.168.50.10/32']}))
            self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
        for network in ('0.0.0.0/0','::/0','224.0.0.0/24','169.254.0.0/16',
                        'fe80::/64','93.184.216.0/24','192.168.50.10/24'):
            fixture.policy.write_text(json.dumps({'origin':'https://other.publisher.test','networks':[network]}))
            self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
        for raw in (b'[]',b'null',b'{"origin":',b'\xff'):
            fixture.policy.write_bytes(raw);self.assertRaises(AssetError,allowed_networks,'assets.publisher.test')
        fixture.policy.write_text(json.dumps({'origin':'https://assets.publisher.test','networks':['fd00::/64']}))
        self.assertEqual('fd00::/64',str(allowed_networks('assets.publisher.test')[0]))

    def test_every_dns_answer_requires_the_exact_operator_origin(self):
        fixture=self.authority()
        self.assertEqual(['192.168.50.10'],fixture.resolve('assets.publisher.test',['192.168.50.10']))
        self.assertEqual((),allowed_networks('other.publisher.test'))
        for host,addresses in (
            ('other.publisher.test',['192.168.50.10']),
            ('assets.publisher.test',['192.168.50.10','192.168.50.11']),
            ('assets.publisher.test',['93.184.216.34','169.254.169.254'])):
            self.assertRaises(AssetError,fixture.resolve,host,addresses)
        self.assertEqual(['93.184.216.34'],fixture.resolve('assets.publisher.test',['93.184.216.34']))


if __name__=='__main__':unittest.main()
