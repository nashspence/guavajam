"""Independent static discovery exposes new roots, aliases and unowned Python mechanisms."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from release_contract.exposure import Disposition,discover,reconcile
from release_contract.scope import AccountingError


class ExposureDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        subprocess.run(["git","init","-q","-b","main",str(self.root)],check=True,capture_output=True)
        self.project("library","example-library","example")
        self.track()

    def write(self,name,source):
        path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(source)

    def project(self,directory,name,module):
        self.write(directory+"/pyproject.toml",'[project]\nname = '+json.dumps(name)+
                   '\nversion = "0.1.0"\n[project.scripts]\n'+module+' = "'+module+'.command:main"\n')
        self.write(directory+"/src/"+module+"/__init__.py",'"""Original inert package."""\n')

    def track(self):
        subprocess.run(["git","add","."],cwd=self.root,check=True,capture_output=True)

    def audit(self,source=None):
        if source is not None:self.write("library/src/example/command.py",source)
        self.track()
        return discover(self.root)

    def identities(self,audit,mechanism):
        return {tuple(item["identity"]) for item in audit["candidates"] if item["mechanism"]==mechanism}

    def test_new_packaging_and_console_roots_are_discovered_without_release_policy(self):
        before=self.audit()
        self.project("new-product","new-library","new_library")
        after=self.audit()
        self.assertEqual(1,len(before["roots"]))
        self.assertEqual(2,len(after["roots"]))
        self.assertIn(("new_library","new_library.command:main"),self.identities(after,"console-script"))
        self.assertFalse((self.root/"release/contract.toml").exists())

    def test_aliased_parser_construction_and_module_entry_are_discovered_without_executing_source(self):
        audit=self.audit('import argparse as grammar\nConstructor=grammar.ArgumentParser\n'
                         'raise AssertionError("This candidate must never execute")\n'
                         'def main():\n    return Constructor()\n'
                         'if __name__ == "__main__":\n    main()\n')
        self.assertIn(("example.command","main"),self.identities(audit,"cli-parser"))
        self.assertIn(("example.command",),self.identities(audit,"python-module-entry"))

    def test_environment_import_assignment_and_getattr_spellings_are_equivalent_candidates(self):
        source='''import os as platform
from os import getenv as lookup
from os import environ as settings
reader=platform.getenv
key="FIFTH"
attribute="getenv"
read_again=getattr(platform,attribute)
def configured():
    lookup("FIRST")
    reader("SECOND")
    settings["THIRD"]
    getattr(platform,"getenv")("FOURTH")
    read_again(key)
'''
        audit=self.audit(source)
        self.assertEqual({(name,) for name in ("FIRST","SECOND","THIRD","FOURTH","FIFTH")},
                         self.identities(audit,"environment"))
        self.assertFalse(self.identities(audit,"unsupported"))

    def test_shadowed_imports_do_not_invent_environment_authority(self):
        audit=self.audit('import os\nos.getenv("REAL")\n'
                         'def local(os):\n    return os.getenv("LOCAL_OBJECT")\n'
                         'def another():\n    os = object()\n    return os.getenv("OTHER_OBJECT")\n')
        self.assertEqual({("REAL",)},self.identities(audit,"environment"))

    def test_dynamic_environment_introspection_bulk_reads_and_conditional_aliases_remain_unresolved(self):
        audit=self.audit('''import os
def runtime(key,condition):
    os.environ[key]
    dict(os.environ)
    getattr(os,key)("VALUE")
    if condition:
        read=os.getenv
    else:
        read=os.putenv
    read("AMBIGUOUS")
    eval(key)
''')
        kinds={identity[1] for identity in self.identities(audit,"unsupported")}
        self.assertTrue({"dynamic-environment","environment-enumeration","dynamic-attribute",
                         "conditional-symbol-binding","dynamic-python-boundary"}<=kinds)

    def test_branch_local_imports_remain_visible_without_an_unconsumed_join_error(self):
        self.project("consumer","example-consumer","consumer")
        self.write("consumer/src/consumer/command.py",'''def main(condition):
    if condition:
        from example.command import inspect as coupled
        import os as platform
        import argparse as grammar
        platform.getenv("BRANCH_INPUT")
        grammar.ArgumentParser()
        coupled()
    raise AssertionError("Discovery must not execute candidate code")
''')
        audit=self.audit()
        self.assertIn(("example.command","inspect"),self.identities(audit,"python-coupling"))
        self.assertIn(("BRANCH_INPUT",),self.identities(audit,"environment"))
        self.assertIn(("consumer.command","main"),self.identities(audit,"cli-parser"))
        self.assertFalse(self.identities(audit,"unsupported"))

    def test_a_definite_rebinding_clears_unused_conditional_ambiguity(self):
        audit=self.audit('''import os
if condition:
    read=os.getenv
else:
    read=os.putenv
from os import getenv as read
read("DEFINITE")
''')
        self.assertEqual({("DEFINITE",)},self.identities(audit,"environment"))
        self.assertFalse(self.identities(audit,"unsupported"))

    def test_unresolved_binding_reads_in_nested_scopes_remain_explicit(self):
        audit=self.audit('''import os
if condition:
    read=os.getenv
else:
    read=os.putenv
def nested():
    read("AMBIGUOUS")
''')
        unresolved=[item for item in audit["candidates"] if item["mechanism"]=="unsupported"]
        self.assertEqual(1,len(unresolved))
        self.assertEqual("conditional-symbol-binding",unresolved[0]["identity"][1])
        self.assertEqual("nested",unresolved[0]["observations"][0]["context"])
        self.assertEqual(7,unresolved[0]["observations"][0]["use_line"])
        self.assertFalse(self.identities(audit,"environment"))

    def test_parameters_and_separate_functions_do_not_inherit_conditional_alias_claims(self):
        audit=self.audit('''import os
if condition:
    read=os.getenv
else:
    read=os.putenv
def parameter(read):
    read("PARAMETER")
def branch(condition):
    if condition:
        import os as platform
        platform.getenv("INSIDE")
def unrelated(platform):
    platform.getenv("LOCAL_OBJECT")
''')
        self.assertEqual({("INSIDE",)},self.identities(audit,"environment"))
        self.assertFalse(self.identities(audit,"unsupported"))

    def test_equal_bindings_in_both_branches_resolve_and_constants_fail_on_use(self):
        known=self.audit('''import os
if condition:
    read=os.getenv
else:
    from os import getenv as read
read("SAME")
''')
        self.assertEqual({("SAME",)},self.identities(known,"environment"))
        self.assertFalse(self.identities(known,"unsupported"))
        ambiguous=self.audit('''import os
if condition:
    key="ONE"
else:
    key="TWO"
os.getenv(key)
''')
        kinds={item[1] for item in self.identities(ambiguous,"unsupported")}
        self.assertTrue({"conditional-symbol-binding","dynamic-environment"}<=kinds)

    def test_assignment_reads_the_previous_binding_before_replacing_it(self):
        known=self.audit('import os\nos=os.getenv("REAL")\nos.getenv("LOCAL_OBJECT")\n')
        self.assertEqual({("REAL",)},self.identities(known,"environment"))
        self.assertFalse(self.identities(known,"unsupported"))
        for use in ('read=read', '__all__=["read"]'):
            with self.subTest(use=use):
                audit=self.audit('import os\nif condition:\n    read=os.getenv\nelse:\n    read=os.putenv\n'+use+'\n')
                self.assertIn("conditional-symbol-binding",
                              {item[1] for item in self.identities(audit,"unsupported")})

    def test_sensitive_alias_transfers_cannot_hide_behind_console_only_ownership(self):
        bodies={
            "try-except":'    try:\n        read=os.getenv\n    except ImportError:\n        read=lambda key: None\n    return read("HIDDEN_INPUT")\n',
            "zero-iteration-for":'    read=os.getenv\n    for item in ():\n        read=lambda key: None\n    return read("HIDDEN_INPUT")\n',
            "zero-iteration-while":'    read=os.getenv\n    while False:\n        read=lambda key: None\n    return read("HIDDEN_INPUT")\n',
            "unpacking":'    read,other=(os.getenv,None)\n    return read("HIDDEN_INPUT")\n',
            "conditional-expression":'    read=os.getenv if enabled else fallback\n    return read("HIDDEN_INPUT")\n',
            "attribute-escape":'    holder.read=os.getenv\n    return holder.read("HIDDEN_INPUT")\n',
            "container-escape":'    readers=[os.getenv]\n    return readers[0]("HIDDEN_INPUT")\n',
            "argument-escape":'    read=identity(os.getenv)\n    return read("HIDDEN_INPUT")\n',
            "container-callee":'    read={"read":os.getenv}.get("read")\n    return read("HIDDEN_INPUT")\n',
            "conditional-callee":'    return (os.getenv if enabled else fallback)("HIDDEN_INPUT")\n',
            "returned-alias":'    return os.getenv\n',
            "named-expression":'    if (read:=os.getenv):\n        return read("HIDDEN_INPUT")\n',
        }
        dispositions=[Disposition("example-library","console-script",("example","example.command:main"),
                                  "contractual","native.command")]
        for label,body in bodies.items():
            with self.subTest(transfer=label):
                audit=self.audit("import os\ndef main():\n"+body)
                self.assertTrue(("HIDDEN_INPUT",) in self.identities(audit,"environment") or
                                self.identities(audit,"unsupported"))
                with self.assertRaises(AccountingError):
                    reconcile(audit,dispositions,authorities={("example-library","native.command")})

    def test_sensitive_default_arguments_do_not_disappear_when_parameter_names_shadow_aliases(self):
        audit=self.audit('import os\ndef main(read=os.getenv):\n    return read("HIDDEN_INPUT")\n')
        self.assertIn("sensitive-symbol-escape",{identity[1] for identity in self.identities(audit,"unsupported")})

    def test_direct_sensitive_assignment_stays_supported_and_data_results_do_not_become_aliases(self):
        audit=self.audit('import os\nread=os.getenv\nvalue=read("DIRECT")\nvalues=[os.getenv("OTHER")]\n')
        self.assertEqual({("DIRECT",),("OTHER",)},self.identities(audit,"environment"))
        self.assertFalse(self.identities(audit,"unsupported"))

    def test_import_rebinding_retires_a_previous_string_constant(self):
        audit=self.audit('SCHEMA="guavajam.original-message.v1"\nimport os as SCHEMA\n'
                         'record={"schema":SCHEMA,"value":1}\n')
        self.assertFalse(self.identities(audit,"message-fields"))
        self.assertIn("indirect-message-schema",
                      {item[1] for item in self.identities(audit,"unsupported")})

    def test_new_message_fields_and_indirect_schema_or_field_shapes_are_not_silently_omitted(self):
        source='SCHEMA="guavajam.original-message.v1"\nvalue={"schema":SCHEMA,"mode":"brief"}\n'
        before=self.audit(source)
        after=self.audit(source.replace('"mode":"brief"','"mode":"brief","payload":[]'))
        def fields(audit):
            return next(item["observations"][0]["fields"] for item in audit["candidates"] if item["mechanism"]=="message-fields")
        self.assertEqual(["mode","schema"],fields(before))
        self.assertEqual(["mode","payload","schema"],fields(after))
        self.assertIn(("guavajam.original-message.v1",),self.identities(after,"format-identifier"))
        ambiguous=self.audit(source+'unknown={"schema":some_schema,"value":1}\n'
                                   'expanded={"schema":SCHEMA,**extras}\n')
        kinds={identity[1] for identity in self.identities(ambiguous,"unsupported")}
        self.assertTrue({"indirect-message-schema","dynamic-message-fields"}<=kinds)

    def test_routes_exports_and_official_cross_component_imports_are_independently_visible(self):
        self.project("consumer","example-consumer","consumer")
        self.write("consumer/src/consumer/__init__.py","from example.command import main as public_main\n")
        audit=self.audit('''__all__=["main"]
class Handler:
    def do_GET(self):
        if self.path == "/status":
            return True
        if self.path.startswith("/read/"):
            return False
def main():
    return None
''')
        self.assertIn(("example.command","main"),self.identities(audit,"python-export"))
        self.assertIn(("GET","exact","/status"),self.identities(audit,"http-route"))
        self.assertIn(("GET","startswith","/read/"),self.identities(audit,"http-route"))
        self.assertIn(("example.command","main"),self.identities(audit,"python-coupling"))
        self.assertIn(("example.command","main"),self.identities(audit,"python-reexport"))

    def test_unhandled_nonpython_roots_and_python_layouts_cannot_disappear_from_the_audit(self):
        self.write("browser/src/manifest.json",'{"manifest_version":3,"name":"example-browser","version":"0.1.0"}')
        self.write("private/package.json",'{"name":"original-tools","private":true}')
        self.write("unknown/pyproject.toml",'[project]\nname="unknown-layout"\nversion="0.1.0"\n')
        audit=self.audit()
        self.assertEqual({"webextension","node","unsupported-python-layout"},
                         {item["kind"] for item in audit["unhandled_roots"]})

    def test_nonpython_runtime_sources_remain_explicit_even_inside_a_python_component(self):
        self.write("library/src/example/worker.js",'const route = "/new-operation";\n')
        self.write("library/src/example/message.json",'{"schema":"guavajam.original.v1","new_field":true}')
        audit=self.audit()
        self.assertEqual({"library/src/example/worker.js","library/src/example/message.json"},
                         {item["path"] for item in audit["unhandled_sources"]})
        authority="example.contracts.commands"
        claims=[Disposition(item["component"],item["mechanism"],tuple(item["identity"]),"contractual",authority)
                for item in audit["candidates"]]
        with self.assertRaises(AccountingError):
            reconcile(audit,claims,authorities={("example-library",authority)})

    def test_empty_export_policy_is_explicit_and_dynamic_export_lists_cannot_hide_members(self):
        audit=self.audit("__all__=[]\n")
        self.assertIn(("example.command",),self.identities(audit,"python-export-policy"))
        self.assertFalse(self.identities(audit,"python-export"))
        self.assertFalse(self.identities(audit,"unsupported"))
        dynamic=self.audit("__all__=configured_names\n")
        self.assertIn("dynamic-exports",{item[1] for item in self.identities(dynamic,"unsupported")})

    def test_nonregular_and_oversized_sources_fail_before_parsing(self):
        self.write("outside.py","raise AssertionError('Never execute or follow this file')\n")
        selected=self.root/"library/src/example/command.py"
        selected.symlink_to(self.root/"outside.py")
        self.track()
        with self.assertRaises(AccountingError):discover(self.root)
        selected.unlink()
        self.write("library/src/example/command.py","#"+("x"*(4*1024*1024)))
        self.track()
        with self.assertRaises(AccountingError):discover(self.root)

    def test_missing_duplicate_stale_unresolved_authority_and_unsupported_claims_fail_closed(self):
        audit=self.audit()
        authority="example.contracts.commands"
        authorities={("example-library",authority)}
        candidate=audit["candidates"][0]
        claim=Disposition(candidate["component"],candidate["mechanism"],tuple(candidate["identity"]),"contractual",authority)
        self.assertEqual(1,reconcile(audit,[claim],authorities=authorities))
        with self.assertRaises(AccountingError):reconcile(audit,[],authorities=authorities)
        with self.assertRaises(AccountingError):reconcile(audit,[claim,claim],authorities=authorities)
        with self.assertRaises(AccountingError):reconcile(audit,[claim],authorities=set())
        stale=Disposition("example-library","console-script",("gone","gone:main"),"contractual",authority)
        with self.assertRaises(AccountingError):reconcile(audit,[claim,stale],authorities=authorities)
        extra=self.audit('import os\nos.getenv("NEW_EXPOSURE")\n')
        with self.assertRaises(AccountingError):reconcile(extra,[claim],authorities=authorities)
        dynamic=self.audit('import os\nos.environ[key]\n')
        claims=[Disposition(item["component"],item["mechanism"],tuple(item["identity"]),"contractual",authority)
                for item in dynamic["candidates"]]
        with self.assertRaises(AccountingError):reconcile(dynamic,claims,authorities=authorities)


if __name__=="__main__":
    unittest.main()
