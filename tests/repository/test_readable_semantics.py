"""Fresh ledgers and rehashed passages cannot authorize false native semantics."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from workspace import PROJECTS, CONTRACT_RENDERER_NAME
sys.path.insert(0, str(PROJECTS[CONTRACT_RENDERER_NAME] / 'src'))

from guavajam.contracts.argparse import ArgumentParser
from guavajam.contracts.behavior import Obligation
from guavajam.contracts.cli import asset_versions, check_publications
from guavajam.source_ast import walk
from guavajam.supporting_gfm import load_gfm_record
from release_contract.behavior import read_obligations
from release_contract.cli import read_parser, ConverterAdapter
from release_contract.readable import verify_projection, ProjectionError
from release_contract.schema import read_resources
from a_guavajam_native_contract_gfm_renderer import cli, behavior, schema
from a_guavajam_native_contract_gfm_renderer.common import canonical, digest, Fact
from a_guavajam_native_contract_gfm_renderer.render import write_output


def envelope(contract):
    return {'schema': 'guavajam.contract-render-input.v1', 'component': 'guavajam',
            'version': '0.1.0', 'contract': contract}


class ReadableSemanticsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.sequence = 0

    def output(self, value):
        self.sequence += 1
        output = self.root / str(self.sequence)
        return output, write_output(value, output)

    def rehash(self, output, ledger):
        for name in ledger['files']:
            raw = (output / name).read_bytes()
            ledger['files'][name] = digest(raw)
            for fact in ledger['facts']:
                if fact['document'] == name:
                    match = re.search('<a name="' + fact['anchor'] + '"></a>\n\n([^\n]+)\n', raw.decode())
                    self.assertIsNotNone(match)
                    fact['passage_sha256'] = digest((match[1] + '\n').encode())
        (output / 'RENDERING.json').write_bytes(canonical(ledger))

    def mutate(self, value, field, before, after, *, identity=None):
        output, ledger = self.output(value)
        verify_projection(value, output)
        fact = next(f for f in ledger['facts'] if f['coordinate'][-1] == field
                    and (identity is None or f['coordinate'][-2] == identity))
        path = output / fact['document']
        raw = path.read_text()
        anchor = '<a name="' + fact['anchor'] + '"></a>\n\n'
        head, tail = raw.split(anchor)
        statement, remainder = tail.split('\n', 1)
        self.assertIn(before, statement)
        path.write_text(head + anchor + statement.replace(before, after, 1) + '\n' + remainder)
        self.rehash(output, ledger)
        with self.assertRaises(ProjectionError):
            verify_projection(value, output)

    def test_fresh_actual_integer_converter_lie_is_rejected(self):
        value = envelope(read_parser(asset_versions(), ['guavajam', 'asset-pin']))
        original = cli.conversion
        def misleading(converter):
            return ('Convert the input to a floating-point number.'
                    if converter == {'kind': 'builtin', 'identity': 'integer'} else original(converter))
        with patch.object(cli, 'conversion', misleading):
            output, _ = self.output(value)
        with self.assertRaises(ProjectionError):
            verify_projection(value, output)

    def test_fresh_required_argument_lie_is_rejected(self):
        parser = ArgumentParser()
        parser.add_argument('--required', required=True)
        value = envelope(read_parser(parser, ['example']))
        original = cli.parameter_fields
        def misleading(parameter):
            result = original(parameter)
            result['required'] = '**Requirement.** This argument is not individually required; alternative-group constraints still apply.'
            return result
        with patch.object(cli, 'parameter_fields', misleading):
            output, _ = self.output(value)
        with self.assertRaises(ProjectionError):
            verify_projection(value, output)

    def test_defaults_choices_actions_arities_and_groups_have_independent_semantics(self):
        parser = ArgumentParser()
        parser.add_argument('--count', type=int, nargs=2, default=0, choices=[0, 1])
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--first', action='store_true')
        group.add_argument('--second', action='store_true')
        value = envelope(read_parser(parser, ['example']))
        cases = [
            ('arity', 'exactly 2', 'exactly 3', '--count'),
            ('action', 'Store the parsed value in the namespace destination.', 'Count occurrences in the namespace destination.', '--count'),
            ('default', 'explicitly declared', 'inherited from the parser/action default', '--count'),
            ('choices', chr(96) + '1' + chr(96), chr(96) + '2' + chr(96), '--count'),
            ('required', 'exactly one', 'at most one', None),
        ]
        for field, before, after, identity in cases:
            with self.subTest(field=field):
                if field == 'required':
                    # Select a group-only clause rather than a parameter requirement.
                    output, ledger = self.output(value)
                    fact = next(f for f in ledger['facts'] if 'alternatives' in f['coordinate'] and f['coordinate'][-1] == field)
                    path = output / fact['document']
                    path.write_text(path.read_text().replace(before, after))
                    self.rehash(output, ledger)
                    with self.assertRaises(ProjectionError): verify_projection(value, output)
                else:
                    self.mutate(value, field, before, after, identity=identity)

    def test_all_typed_literals_and_empty_help_round_trip_through_actual_code_nodes(self):
        parser = ArgumentParser(description='', epilog='No additional context is declared.')
        values = ['', ' ', '\n', '\\n', '`quoted`', None, argparse.SUPPRESS, True, 0, -2,
                  0.0, -0.0, 0.1, Path(''), [], (), {}, [None, False, ''],
                  {'': ('x', 2), 'nested': {'list': [1.0, Path('a b')]}}]
        for index, value in enumerate(values):
            parser.add_argument('--literal-' + str(index), default=value, help='')
        value = envelope(read_parser(parser, ['example']))
        output, ledger = self.output(value)
        verify_projection(value, output)
        empty = next(f for f in ledger['facts'] if f['coordinate'][-2:] == ['--literal-0', 'default'])
        ast, anchors, _, _ = load_gfm_record(output / empty['document'], root=output)
        codes = [n['c'][1] for n in walk(ast['blocks'][anchors[empty['anchor']]]) if n['t'] == 'Code']
        self.assertEqual(['""'], codes)

    def test_actual_check_publications_empty_base_has_a_real_empty_literal(self):
        value = envelope(read_parser(check_publications(), ['guavajam', 'check-publications']))
        output, ledger = self.output(value)
        verify_projection(value, output)
        fact = next(f for f in ledger['facts'] if f['coordinate'][-2:] == ['--base', 'default'])
        ast, anchors, _, _ = load_gfm_record(output / fact['document'], root=output)
        self.assertEqual(['""'], [n['c'][1] for n in walk(ast['blocks'][anchors[fact['anchor']]]) if n['t'] == 'Code'])

    def test_absent_none_and_restricted_choices_are_distinct(self):
        parser = ArgumentParser()
        parser.add_argument('--absent')
        value = envelope(read_parser(parser, ['example']))
        self.mutate(value, 'choices', 'No choices restriction is declared; conversion and other constraints still apply.',
                    'No choices restriction is explicitly configured.', identity='--absent')

    def test_all_arity_kinds_and_declared_converter_adapter_are_recognized(self):
        parser = ArgumentParser()
        for name, nargs in [('single', None), ('optional', '?'), ('zero', '*'), ('one', '+'),
                            ('fixed', 3), ('remainder', argparse.REMAINDER), ('parser', argparse.PARSER)]:
            parser.add_argument('--' + name, nargs=nargs)
        def converter(value):
            return value
        parser.add_argument('--adapter', type=converter)
        parser.add_argument('--path', type=Path)
        parser.add_argument('--text', type=str)
        parser.add_argument('--disabled', type=None)
        value = envelope(read_parser(parser, ['example'], adapters={converter: ConverterAdapter('fixture.converter', 'Keep the fixture input.', 'fixture.conversion')}))
        output, _ = self.output(value)
        verify_projection(value, output)

    def test_fresh_schema_operator_lie_is_rejected_with_correct_operand(self):
        uri = 'urn:example:semantic:v1'
        value = envelope(read_resources({uri: '{"maxItems":10}'}, uri))
        original = schema.keyword_text
        with patch.object(schema, 'keyword_text', lambda key, value: original(key, value).replace('at most', 'at least')):
            output, _ = self.output(value)
        with self.assertRaises(ProjectionError): verify_projection(value, output)

    def test_fresh_false_boolean_schema_lie_is_rejected(self):
        uri = 'urn:example:semantic:v1'
        value = envelope(read_resources({uri: 'false'}, uri))
        original = schema.document
        def misleading(component, version, kind, subject, title, facts):
            return original(component, version, kind, subject, title, [
                replace(f, text='**Schema form.** This Boolean schema permits every JSON instance.')
                if isinstance(f,Fact) and f.coordinate[-1] == 'schema' else f for f in facts])
        with patch.object(schema, 'document', misleading):
            output, ledger = self.output(value)
        self.assertIn('This Boolean schema permits every JSON instance.',
                      '\n'.join((output/name).read_text() for name in ledger['files']))
        with self.assertRaises(ProjectionError): verify_projection(value, output)

    def test_fresh_behavioral_parameter_lie_is_rejected(self):
        obligation = Obligation('fixture.bound', 'Fixture bound.', ('During the fixture.',),
                                'Retain the declared bound.', (('limit', 10),))
        value = envelope(read_obligations({'fixture.bound': obligation}))
        original = behavior.literal
        with patch.object(behavior, 'literal', lambda value: chr(96) + '20' + chr(96) if value == {'kind': 'integer', 'value': 10} else original(value)):
            output, _ = self.output(value)
        with self.assertRaises(ProjectionError): verify_projection(value, output)

    def test_rehashed_literals_cannot_change_type_or_omission_presence(self):
        parser = ArgumentParser()
        parser.add_argument('--empty', default='')
        parser.add_argument('--zero', default=0)
        parser.add_argument('--omitted', default=argparse.SUPPRESS)
        value = envelope(read_parser(parser, ['example']))
        ticks = chr(96)
        for identity, before, after in [
            ('--empty', 'the text ' + ticks + '""' + ticks, 'no value (Python None)'),
            ('--zero', ticks + '0' + ticks, ticks + 'false' + ticks),
            ('--omitted', "When omitted, do not create this argument's namespace entry. This behavior is explicitly declared.",
             'The default is no value (Python None); it is explicitly declared.'),
        ]:
            with self.subTest(identity=identity):
                self.mutate(value, 'default', before, after, identity=identity)

    def test_rehashed_schema_relationship_cannot_change_its_combinator(self):
        uri = 'urn:example:semantic:v1'
        value = envelope(read_resources({uri: '{"allOf":[true]}'}, uri))
        self.mutate(value, 'allOf', 'Every listed subschema must match.',
                    'At least one listed subschema must match.')

    def test_ambiguous_rehashed_json_literal_is_rejected(self):
        uri = 'urn:example:semantic:v1'
        value = envelope(read_resources({uri: '{"default":{"limit":10}}'}, uri))
        self.mutate(value, 'default', '{"limit": 10}', '{"limit": 20, "limit": 10}')

    def test_verification_never_calls_readable_renderers(self):
        parser = ArgumentParser()
        parser.add_argument('--count', type=int, default=1)
        value = envelope(read_parser(parser, ['example']))
        output, _ = self.output(value)
        with patch.object(cli, 'parameter_fields', side_effect=AssertionError('renderer reused')), patch.object(cli, 'command_fields', side_effect=AssertionError('renderer reused')):
            verify_projection(value, output)
