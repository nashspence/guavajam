"""Inverse finite GFM recognizers, independent of optional rendering functions.

These parsers read actual inline Code/Link nodes and supported explanatory
clauses into typed facts. Hash/ledger custody is checked by readable.py; it
does not establish that a passage says what its native fact means.
"""
from decimal import Decimal
import json
import math
import re

from guavajam.contracts.encoding import canonical
from guavajam.source_ast import plain_text


class SemanticError(ValueError):
    pass


class Passage:
    def __init__(self, block):
        self.codes, self.links = [], []

        def inline(node):
            token = node['t']
            if token == 'Str':
                if '\0' in node['c']:
                    raise SemanticError('reserved semantic marker in source text')
                return node['c']
            if token in {'Space', 'SoftBreak'}:
                return ' '
            if token == 'Strong':
                return ''.join(inline(child) for child in node['c'])
            if token in {'Code', 'Link'}:
                values = self.codes if token == 'Code' else self.links
                if token == 'Link' and (node['c'][0] != ['', [], []] or node['c'][2][1]):
                    raise SemanticError('unowned link attributes or tooltip in semantic passage')
                value = node['c'][1] if token == 'Code' else (plain_text(node['c'][1]), node['c'][2][0])
                values.append(value)
                return '\0' + token[0] + str(len(values) - 1) + '\0'
            raise SemanticError('unsupported structure in a semantic passage')

        if block['t'] != 'Para':
            raise SemanticError('semantic passage must be a paragraph')
        self.text = ' '.join(''.join(inline(node) for node in block['c']).split())
        self.pos = 0

    def take(self, text):
        if self.text.startswith(text, self.pos):
            self.pos += len(text)
            return True
        return False

    def need(self, text):
        if not self.take(text):
            raise SemanticError('unsupported or misleading semantic clause')

    def token(self, kind):
        match = re.match('\0' + kind + r'(\d+)' + '\0', self.text[self.pos:])
        if not match:
            raise SemanticError('required parsed literal or link is missing')
        self.pos += match.end()
        values = self.codes if kind == 'C' else self.links
        return values[int(match[1])]

    def code(self):
        return self.token('C')

    def string(self):
        value = json.loads(self.code())
        if type(value) is not str:
            raise SemanticError('expected a JSON-quoted text code span')
        return value

    def choice(self, phrases):
        for text, meaning in phrases.items():
            if self.take(text):
                return meaning
        raise SemanticError('unrecognized finite semantic clause')

    def end(self):
        if self.pos != len(self.text):
            raise SemanticError('unowned semantic text remains')


def typed_literal(p, depth=0):
    if depth > 32:
        raise SemanticError('literal nesting exceeds the supported profile')
    if p.take('no value (Python None)'):
        return {'kind': 'null'}
    if p.take('the omission sentinel (special value '):
        if p.code() != '==SUPPRESS==':
            raise SemanticError('wrong omission sentinel')
        p.need(')')
        return {'kind': 'suppressed'}
    for kind in ('text', 'path'):
        if p.take('the ' + kind + ' '):
            return {'kind': kind, 'value': p.string()}
    for kind in ('list', 'tuple'):
        if p.take('an empty ' + kind):
            return {'kind': kind, 'items': []}
        if p.take('the ordered ' + kind + ' ['):
            items = [typed_literal(p, depth + 1)]
            while p.take('; '):
                items.append(typed_literal(p, depth + 1))
            p.need(']')
            return {'kind': kind, 'items': items}
    if p.take('an empty mapping'):
        return {'kind': 'mapping', 'items': {}}
    if p.take('the mapping {'):
        items = {}
        while True:
            key = p.string()
            if key in items:
                raise SemanticError('duplicate literal mapping key')
            p.need(' → ')
            items[key] = typed_literal(p, depth + 1)
            if not p.take('; '):
                break
        p.need('}')
        return {'kind': 'mapping', 'items': items}
    raw = p.code()
    if p.take(' (exact hexadecimal value '):
        hexadecimal = p.code()
        number = float.fromhex(hexadecimal)
        if not math.isfinite(number) or number.hex() != hexadecimal or str(number) != raw:
            raise SemanticError('floating-point spelling and exact value disagree')
        p.need(')')
        return {'kind': 'float', 'hex': hexadecimal}
    value = json.loads(raw)
    if type(value) not in {bool, int}:
        raise SemanticError('scalar literal has no declared type')
    return {'kind': 'boolean' if type(value) is bool else 'integer', 'value': value}


def arity(p):
    if p.take('Consume exactly '):
        match = re.match(r'(0|[1-9][0-9]*) argument values[.]', p.text[p.pos:])
        if not match:
            raise SemanticError('invalid fixed argument arity')
        p.pos += match.end()
        return {'kind': 'fixed', 'count': int(match[1])}
    return {'kind': p.choice({
        'Consume one argument value.': 'single',
        'Consume zero or one argument value.': 'optional',
        'Consume zero or more argument values.': 'zero-or-more',
        'Consume one or more argument values.': 'one-or-more',
        'Consume all remaining argument values.': 'remainder',
        'Consume a subcommand followed by the arguments passed to it.': 'parser',
    })}


def conversion(p):
    meanings = {
        'Use the implicit text conversion.': {'kind': 'implicit'},
        'Conversion is explicitly disabled; retain the input text.': {'kind': 'none'},
        'Interpret the input as text.': {'kind': 'builtin', 'identity': 'text'},
        'Convert the input to an integer.': {'kind': 'builtin', 'identity': 'integer'},
        'Convert the input to a floating-point number.': {'kind': 'builtin', 'identity': 'float'},
        'Represent the input as a filesystem path; this conversion does not open it.': {'kind': 'builtin', 'identity': 'path'},
    }
    for phrase, value in meanings.items():
        if p.take(phrase):
            return value
    # Adapter prose is explicitly declared native data, not a converter inferred
    # from a Python callable. The last delimiter is outside all Code nodes.
    marker = ' Adapter identity: '
    end = p.text.rfind(marker, p.pos)
    if end < p.pos:
        raise SemanticError('unknown input conversion')
    description = p.text[p.pos:end]
    p.pos = end + len(marker)
    identity = p.string()
    p.need('. Behavioral obligation: ')
    obligation = p.string()
    p.need('.')
    return {'kind': 'adapter', 'identity': identity, 'description': description, 'obligation': obligation}


def described_literal(p, purpose):
    suppressed = p.take("When omitted, do not create this argument's namespace entry. This behavior is ")
    if suppressed:
        if purpose != 'default':
            raise SemanticError('omission semantics used for the wrong field')
        value = {'kind': 'suppressed'}
    else:
        p.need('The ' + purpose + ' is ')
        value = typed_literal(p)
        p.need('; it is ')
    declared = p.choice({'explicitly declared.': True, 'inherited from the parser/action default.': False})
    return {'declared': declared, 'value': value}


def prose(p, absent):
    if p.take('The declared text is '):
        value = {'kind': 'text', 'value': p.string()}
        p.need('.')
        return value
    return {'kind': p.choice({absent: 'null', 'This text is omitted from help.': 'suppressed'})}


def text_list(p):
    result = [p.string()]
    while p.take(', '):
        result.append(p.string())
    p.need('.')
    return result


def cli_roles(record):
    """Label native positions without consulting the renderer's field selection."""
    roles = {}

    def visit(value):
        command = tuple(value['command'])
        for field in ('description', 'context', 'usage', 'subcommand_selection', 'positional_order'):
            roles[(*command, 'command', field)] = 'command'
        for field in value['settings']:
            roles[(*command, 'setting', field)] = 'setting'
        for parameter in value['parameters']:
            for field in parameter.keys() - {'identity'}:
                roles[(*command, 'parameter', parameter['identity'], field)] = 'parameter'
        for group in value['groups']:
            for field in ('members', 'required'):
                roles[(*command, 'alternatives', *sorted(group['members']), field)] = 'group'
        for child in value['subcommands']:
            roles[(*command, 'subcommand', child['name'], 'aliases')] = 'aliases'
            visit(child['parser'])

    visit(record)
    return roles


def read_cli(p, role, field, coordinate):
    if role == 'parameter':
        labels = {'names': 'Spelling.', 'destination': 'Parsed destination.', 'required': 'Requirement.',
                  'action': 'Action.', 'arity': 'Number of values.', 'converter': 'Input conversion.',
                  'default': 'When omitted.', 'constant': 'Constant.', 'choices': 'Choices.',
                  'metavar': 'Help display label.', 'help': 'Help description.', 'version': 'Version output.'}
        p.need(labels[field] + ' ')
        if field == 'names':
            return text_list(p)
        if field == 'destination':
            p.need("Store this action's value under ")
            value = p.string(); p.need('.')
            return value
        if field == 'required':
            return p.choice({'This argument is required.': True,
                             'This argument is not individually required; alternative-group constraints still apply.': False})
        if field == 'action':
            return p.choice({
                'Store the parsed value in the namespace destination.': 'store',
                'When supplied, store the declared constant in the namespace destination.': 'store-constant',
                'When supplied, store true in the namespace destination.': 'store-true',
                'When supplied, store false in the namespace destination.': 'store-false',
                'Append each parsed occurrence to the destination list.': 'append',
                'Append the declared constant for each occurrence.': 'append-constant',
                'Count occurrences in the namespace destination.': 'count',
                'Extend the destination list with the values from each occurrence.': 'extend',
                'Display command help and exit successfully.': 'help',
                'Display the declared version text and exit successfully.': 'version',
            })
        if field == 'arity':
            return arity(p)
        if field == 'converter':
            return conversion(p)
        if field in {'default', 'constant', 'metavar'}:
            return described_literal(p, 'display label' if field == 'metavar' else field)
        if field == 'choices':
            if p.take('No choices restriction is explicitly configured.'):
                return {'kind': 'none'}
            if p.take('No choices restriction is declared; conversion and other constraints still apply.'):
                return {'kind': 'absent'}
            values = []
            if not p.take('The allowed choice set is empty.'):
                p.need('Accept one of these declared choices: ')
                values.append(typed_literal(p))
                while p.take('; '):
                    values.append(typed_literal(p))
                p.need('.')
            return {'kind': 'restricted', 'values': values}
        if field == 'help':
            return prose(p, 'No help description is declared.')
        if field == 'version':
            value = typed_literal(p); p.need('.')
            return value
    if role == 'group':
        if field == 'members':
            p.need('Members. ')
            return text_list(p)
        p.need('Selection. ')
        return p.choice({'Choose exactly one member.': True, 'Choose at most one member.': False})
    if role == 'aliases':
        p.need('Subcommand aliases for ' + coordinate[-2] + '. ')
        return [] if p.take('No aliases are declared.') else text_list(p)
    if role == 'setting':
        if field == 'allow_abbrev':
            p.need('Long-option abbreviation. ')
            return p.choice({'Accept an unambiguous abbreviation.': True, 'Require a complete declared spelling.': False})
        if field == 'exit_on_error':
            p.need('Parse-error handling. ')
            return p.choice({"Use argparse's ordinary exit-on-error handling.": True,
                             "Disable argparse's exit-on-error handling for argument conversion errors.": False})
        if field == 'prefix_chars':
            p.need('Option prefix characters. ')
            value = p.string(); p.need('.')
            return value
        p.need({'argument_default': 'Parser-wide argument default. ', 'namespace_defaults': 'Namespace defaults. '}[field])
        value = typed_literal(p); p.need('.')
        return value
    if role == 'command':
        if field in {'description', 'context'}:
            p.need({'description': 'Purpose. ', 'context': 'Operating context. '}[field])
            return prose(p, {'description': 'No command description is declared.', 'context': 'No additional context is declared.'}[field])
        if field == 'usage':
            p.need('Invocation display. ')
            if p.take('Use parser-derived usage.'):
                return {'kind': 'null'}
            value = typed_literal(p); p.need('.')
            return value
        if field == 'subcommand_selection':
            p.need('Subcommand selection. ')
            if p.take('This grammar has no subcommand selector.'):
                return None
            p.need('Select a subcommand ')
            required = p.choice({'as required': True, 'optionally': False})
            p.need('; store its name under ')
            destination = p.string(); p.need('. ')
            count = arity(p); p.need(' Help description: ')
            help_text = typed_literal(p); p.need('. Display label: ')
            metavar = typed_literal(p); p.need('.')
            return {'destination': destination, 'required': required, 'arity': count, 'help': help_text, 'metavar': metavar}
        if field == 'positional_order':
            p.need('Positional argument order. ')
            if p.take('This parser has no positional argument slots.'):
                return []
            p.need('Consume positional slots in this order: ')
            result = []
            while True:
                result.append({'kind': 'subcommand'} if p.take('the subcommand selector')
                              else {'kind': 'parameter', 'identity': p.string()})
                if not p.take(' → '):
                    break
            p.need('.')
            return result
    raise SemanticError('unsupported CLI semantic position')


# The recognized phrase determines the operator; the fact's coordinate does not
# supply it. A maxItems paragraph saying "at least" decodes as minItems and fails.
SCHEMA_OPERATORS = {
    'The declared dialect identity is ': '$schema',
    'The static identity of this resource is ': '$id',
    'The presentation title annotation is ': 'title',
    'The presentation description annotation is ': 'description',
    'A valid instance has one of the declared JSON types ': 'type',
    'A valid instance equals the literal value ': 'const',
    'A valid instance equals at least one literal in this array; an empty array permits no instances: ': 'enum',
    'The suggested default annotation is shown below; runtime insertion is not implied: ': 'default',
    'These literal examples annotate the schema without asserting validity or inserting values: ': 'examples',
    'For an object, each property in this array must be present: ': 'required',
    'When a listed object property is present, the names in its corresponding array are also required: ': 'dependentRequired',
    'This format name is an annotation under the declared format policy, not an assertion: ': 'format',
    'For a string, this ECMA-262 regular expression must find a match; matching is not implicitly anchored: ': 'pattern',
    'A numeric instance must be greater than or equal to ': 'minimum',
    'A numeric instance must be less than or equal to ': 'maximum',
    'A numeric instance must be strictly greater than ': 'exclusiveMinimum',
    'A numeric instance must be strictly less than ': 'exclusiveMaximum',
    'A numeric instance must be an integer multiple of ': 'multipleOf',
    'For arrays, require pairwise distinct items when this flag is true: ': 'uniqueItems',
    'This annotation marks the described use as deprecated when true: ': 'deprecated',
    'This annotation identifies data intended for reading rather than writing when true: ': 'readOnly',
    'This annotation identifies data intended for writing rather than reading when true: ': 'writeOnly',
    'This annotation names the string content encoding; automatic decoding is not implied: ': 'contentEncoding',
    'This annotation names the decoded content media type; automatic validation is not implied: ': 'contentMediaType',
}
for lower, upper, unit in (('minLength', 'maxLength', 'string characters'),
                            ('minItems', 'maxItems', 'array items'),
                            ('minProperties', 'maxProperties', 'object properties')):
    for operator, key in (('at least', lower), ('at most', upper)):
        SCHEMA_OPERATORS['For the applicable instance type, the number of ' + unit + ' is ' + operator + ' '] = key
SCHEMA_OPERATORS.update({
    'When contains is declared, the number of matching array members is at least ': 'minContains',
    'When contains is declared, the number of matching array members is at most ': 'maxContains',
})

SCHEMA_RELATIONSHIPS = {
    'Reusable named schemas are declared here; their presence alone does not apply them to an instance.': '$defs',
    'Apply each named schema when the corresponding object property is present.': 'properties',
    'Apply each schema to object properties whose names match its regular expression.': 'patternProperties',
    'When a named object property is present, apply its schema to the entire object.': 'dependentSchemas',
    'Every listed subschema must match.': 'allOf',
    'At least one listed subschema must match.': 'anyOf',
    'Exactly one listed subschema must match.': 'oneOf',
    'Apply the ordered subschemas to the corresponding array positions, starting at zero.': 'prefixItems',
    'Apply this subschema to array items after the declared prefixItems positions.': 'items',
    'Test array members against this schema; contains, minContains and maxContains determine the required matching count.': 'contains',
    "Apply this schema to object properties not named by this object's properties or matched by its patternProperties.": 'additionalProperties',
    "Apply this schema to each object property's name as text.": 'propertyNames',
    'Reject an instance that satisfies this subschema.': 'not',
    'This condition selects the then or else branch; the condition does not itself require the instance to match.': 'if',
    "When this object's if schema matches, apply this subschema; without if this keyword has no effect.": 'then',
    "When this object's if schema does not match, apply this subschema; without if this keyword has no effect.": 'else',
    "Apply this schema to array items not already evaluated under the dialect's evaluation rules.": 'unevaluatedItems',
    "Apply this schema to object properties not already evaluated under the dialect's evaluation rules.": 'unevaluatedProperties',
    'This annotation describes decoded string content; it does not itself require decoding or validation of that content.': 'contentSchema',
}


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SemanticError('ambiguous duplicate key in readable JSON literal')
        result[key] = value
    return result


def read_schema(p, coordinate):
    key = coordinate[-1]
    if coordinate[1] == 'profile':
        if key == 'dialect':
            p.need('Schema dialect. Interpret schema keywords under ')
            value = p.code(); p.need('.')
            return value
        if key == 'root':
            p.need('Entry schema. Begin validation at ')
            label, _ = p.token('L'); p.need('.')
            return label
        if key == 'format_policy':
            p.need('Format policy. Format names are annotations; this profile does not assert their validity.')
            return 'annotation'
        p.need('Citation coordinates. Schema locations use JSON Pointers. Anonymous array positions are positional; reordering those positions can change citation identities.')
        return 'json-pointer-with-positional-anonymous-arrays'
    if key == 'schema':
        p.need('Schema form. ')
        return p.choice({
            'This Boolean schema permits every JSON instance.': {'kind': 'boolean', 'value': True},
            'No JSON instance satisfies this Boolean schema.': {'kind': 'boolean', 'value': False},
            'This object declares schema keywords; every applicable assertion must hold, including constraints reached through references.': {'kind': 'object'},
        })
    if key == '$ref':
        p.need('Referenced schema. Apply ')
        spelling, _ = p.token('L')
        p.need('; sibling keywords still apply. The target comes only from the pinned resource graph.')
        # Link URLs are reconciled independently against the pinned native graph.
        return {'kind': 'reference', 'spelling': spelling}
    p.need(key + '. ')
    if key in set(SCHEMA_RELATIONSHIPS.values()):
        if p.choice(SCHEMA_RELATIONSHIPS) != key:
            raise SemanticError('schema relationship operator differs from native keyword')
        labels = []
        if not p.take(' No subschemas are declared.'):
            p.need(' Subschemas: ')
            labels.append(p.token('L')[0])
            while p.take('; '):
                labels.append(p.token('L')[0])
            p.need('.')
        if key in {'$defs', 'properties', 'patternProperties', 'dependentSchemas'}:
            return {'kind': 'named-schemas', 'members': labels}
        if key in {'allOf', 'anyOf', 'oneOf', 'prefixItems'}:
            if labels != ['position ' + str(i) for i in range(len(labels))]:
                raise SemanticError('ordered subschema labels differ from positions')
            return {'kind': 'ordered-schemas', 'count': len(labels)}
        if labels != [key]:
            raise SemanticError('single subschema label differs from keyword')
        return {'kind': 'subschema'}
    if p.choice(SCHEMA_OPERATORS) != key:
        raise SemanticError('schema assertion or annotation operator differs from native keyword')
    from a_guavajam_native_contract_gfm_renderer.schema_profile import literal
    # This shared function is a typed JSON codec, never a readable renderer.
    decoded = json.loads(p.code(), parse_float=Decimal, object_pairs_hook=unique_json_object)
    p.need('.')
    return literal(decoded)


def verify_semantics(kind, coordinate, expected, block, roles):
    p = Passage(block)
    if kind == 'cli':
        actual = read_cli(p, roles[coordinate], coordinate[-1], coordinate)
    elif kind == 'json-schema':
        actual = read_schema(p, coordinate)
        if type(expected) is dict and expected.get('kind') == 'reference':
            expected = {key: value for key, value in expected.items() if key != 'target'}
    elif kind == 'behavior':
        if coordinate[-2] == 'parameter':
            p.need('Parameter ' + coordinate[-1] + '. ')
            actual = typed_literal(p); p.need('.')
        else:
            label = {'subject': 'Subject. ', 'conditions': 'Applies when. ', 'outcome': 'Expected outcome. '}[coordinate[-1]]
            p.need(label)
            text = ' '.join(expected if type(expected) is list else [expected])
            # Prose is declared prose; inline syntax cannot turn into code or links.
            actual = p.text[p.pos:]
            if '\0' in actual:
                raise SemanticError('behavioral prose contains unowned inline structure')
            expected = ' '.join(text.split())
            p.pos = len(p.text)
    else:
        raise SemanticError('unsupported readable semantics profile')
    p.end()
    if canonical(actual) != canonical(expected):
        raise SemanticError('parsed readable meaning differs from its typed native fact')
