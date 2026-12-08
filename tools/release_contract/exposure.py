"""Static Python exposure candidates, discovered before consulting native promise owners."""
import ast
from collections import defaultdict
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re

from .scope import AccountingError,discover_packaging,safe_path,tracked_paths

PROFILE="guavajam.python-exposure-audit.v1"
FORMAT=re.compile(r"guavajam[.][a-z0-9_.-]+[.]v[0-9]+")
MAX_SOURCE_BYTES=4*1024*1024
MAX_CANDIDATES=100000


@dataclass(frozen=True)
class Disposition:
    component: str
    mechanism: str
    identity: tuple[str,...]
    kind: str
    authority: str
    reason: str=""


class Collector(ast.NodeVisitor):
    def __init__(self,component,module,path,packages,emit,*,input_path):
        self.component,self.module,self.path=component,module,path
        self.input_path=input_path
        self.packages,self.emit=packages,emit
        self.aliases={name:name for name in ("getattr","__import__","exec","eval","compile","globals","locals","vars")}
        self.constants={}
        self.uncertain={}
        self.context=[]
        self.parents=[]

    def visit(self,node):
        self.parents.append(node)
        try:return super().visit(node)
        finally:self.parents.pop()

    def environment_reference(self,node):
        if self.symbol(node)!="os.environ" or len(self.parents)<2:return
        parent=self.parents[-2]
        if isinstance(parent,ast.Subscript) and parent.value is node:return
        if isinstance(parent,ast.Attribute) and parent.value is node and parent.attr in {
                "get","setdefault","pop","copy","items","keys","values","update","clear"}:return
        if isinstance(parent,(ast.Assign,ast.AnnAssign)) and parent.value is node:
            targets=parent.targets if isinstance(parent,ast.Assign) else [parent.target]
            if all(isinstance(target,ast.Name) for target in targets):return
        self.opaque(node,"environment-enumeration")

    def visit_Name(self,node):
        if isinstance(node.ctx,ast.Load) and node.id in self.uncertain:
            self.opaque(self.uncertain[node.id],"conditional-symbol-binding",
                        symbol=node.id,use_line=node.lineno)
        self.environment_reference(node)

    def visit_Attribute(self,node):
        self.environment_reference(node)
        self.generic_visit(node)

    def symbol(self,node):
        if isinstance(node,ast.Name):
            return self.aliases.get(node.id)
        if isinstance(node,ast.Attribute):
            parent=self.symbol(node.value)
            return parent+"."+node.attr if parent else None
        if (isinstance(node,ast.Call) and self.symbol(node.func)=="getattr" and len(node.args)==2
                and self.text(node.args[1]) is not None):
            parent=self.symbol(node.args[0])
            return parent+"."+self.text(node.args[1]) if parent else None
        return None

    def text(self,node):
        if isinstance(node,ast.Constant) and type(node.value) is str:
            return node.value
        if isinstance(node,ast.Name):
            return self.constants.get(node.id)
        return None

    def add(self,node,mechanism,identity,**details):
        self.emit(self.component,mechanism,tuple(identity),{
            "path":self.path,"input":self.input_path,"line":getattr(node,"lineno",1),"context":".".join(self.context),**details})

    def opaque(self,node,mechanism,**details):
        self.add(node,"unsupported",("python",mechanism,self.input_path,*self.context,str(node.lineno)),**details)

    def import_member(self,node,module,member=""):
        target=self.packages.get(module.split(".")[0])
        if target is not None and target!=self.component:
            self.add(node,"python-coupling",(module,member),target_component=target)
        if self.path.endswith("/__init__.py"):
            self.add(node,"python-reexport",(module,member))

    def visit_Import(self,node):
        for item in node.names:
            name=item.asname or item.name.split(".")[0]
            self.uncertain.pop(name,None);self.constants.pop(name,None)
            self.aliases[name]=item.name if item.asname else item.name.split(".")[0]
            self.import_member(node,item.name)

    def visit_ImportFrom(self,node):
        module=node.module or ""
        if node.level:
            base=self.module.split(".") if self.path.endswith("/__init__.py") else self.module.split(".")[:-1]
            if node.level>len(base):
                self.opaque(node,"relative-import")
                return
            module=".".join([*base[:len(base)-node.level+1],*([module] if module else [])])
        for item in node.names:
            if item.name=="*":
                self.opaque(node,"wildcard-import",module=module)
            else:
                name=item.asname or item.name
                self.uncertain.pop(name,None);self.constants.pop(name,None)
                self.aliases[name]=module+"."+item.name
                self.import_member(node,module,item.name)

    @staticmethod
    def sensitive_symbol(symbol):
        return (symbol in {"os","os.getenv","os.putenv","os.unsetenv","os.environ",
                           "argparse","argparse.ArgumentParser","importlib","importlib.import_module",
                           "__import__","exec","eval","compile","globals","locals","vars"}
                or bool(symbol and symbol.startswith("os.environ.")))

    def sensitive_reference(self,node):
        """Recognize retained boundary objects, not ordinary results of calls.

        This is an explicit conservative transfer boundary, not Python value
        inference. Calls are observed separately; passing/returning a boundary
        object or hiding it in a larger expression remains unresolved.
        """
        if node is None:return False
        if isinstance(node,ast.Call):
            if self.sensitive_symbol(self.symbol(node)):return True
            arguments=[*node.args,*[value.value for value in node.keywords]]
            if self.symbol(node.func) is None:arguments.append(node.func)
            return any(self.sensitive_reference(item) for item in arguments)
        if isinstance(node,ast.Subscript) and self.symbol(node.value)=="os.environ":
            return False  # A direct value read, already observed by visit_Subscript.
        if isinstance(node,(ast.Name,ast.Attribute)):
            symbol=self.symbol(node)
            if symbol is not None:return self.sensitive_symbol(symbol)
        return any(self.sensitive_reference(child) for child in ast.iter_child_nodes(node))

    def unsupported_flow(self,node):
        """Observe interiors, but never treat one traversal as a flow result."""
        aliases,constants,uncertain=dict(self.aliases),dict(self.constants),dict(self.uncertain)
        stores={item.id for item in ast.walk(node) if isinstance(item,ast.Name) and isinstance(item.ctx,ast.Store)}
        stores.update(item.name for item in ast.walk(node) if isinstance(item,ast.ExceptHandler) and item.name)
        stores.update(item.name for item in ast.walk(node)
                      if isinstance(item,(ast.MatchAs,ast.MatchStar)) and item.name)
        stores.update(item.rest for item in ast.walk(node) if isinstance(item,ast.MatchMapping) and item.rest)
        imported_boundary=any(
            isinstance(item,ast.Import) and any(alias.name.split(".")[0] in {"os","argparse","importlib"} for alias in item.names)
            or isinstance(item,ast.ImportFrom) and (item.module or "").split(".")[0] in {"os","argparse","importlib"}
            for item in ast.walk(node))
        possible=(self.sensitive_reference(node) or imported_boundary or
                  any(self.sensitive_symbol(aliases.get(name)) or name in uncertain for name in stores))
        self.generic_visit(node)
        if possible:
            self.opaque(node,"unsupported-control-flow",statement=type(node).__name__)
            changed=stores|{name for name in aliases.keys()|self.aliases.keys()
                            if aliases.get(name)!=self.aliases.get(name)}
            changed.update(name for name in constants.keys()|self.constants.keys()
                           if constants.get(name)!=self.constants.get(name))
            # No post-flow alias/constant can be justified by visiting its body
            # once: loops may run zero times; handlers/finalizers may diverge.
            self.aliases,self.constants,self.uncertain=aliases,constants,uncertain
            for name in changed:
                self.aliases.pop(name,None);self.constants.pop(name,None);self.uncertain[name]=node

    visit_Try=unsupported_flow
    visit_TryStar=unsupported_flow
    visit_For=unsupported_flow
    visit_AsyncFor=unsupported_flow
    visit_While=unsupported_flow
    visit_With=unsupported_flow
    visit_AsyncWith=unsupported_flow
    visit_Match=unsupported_flow

    def escaped(self,node):
        if self.sensitive_reference(node.value):
            self.opaque(node,"sensitive-symbol-escape",statement=type(node).__name__)
        self.generic_visit(node)

    visit_Return=escaped
    visit_Yield=escaped
    visit_YieldFrom=escaped

    def visit_NamedExpr(self,node):
        if self.sensitive_reference(node.value):
            self.opaque(node,"unsupported-symbol-transfer",statement="NamedExpr")
            self.visit(node.value)
            if isinstance(node.target,ast.Name):
                self.aliases.pop(node.target.id,None);self.constants.pop(node.target.id,None)
                self.uncertain[node.target.id]=node
        else:self.assigned(node,[node.target],node.value)

    def assigned(self,node,targets,value):
        symbol=self.symbol(value)
        text=self.text(value)
        self.visit(value)
        unresolved=self.sensitive_reference(value) and (
            symbol is None or any(not isinstance(target,ast.Name) for target in targets))
        if unresolved:self.opaque(node,"unsupported-symbol-transfer",statement=type(node).__name__)
        for target in targets:
            if isinstance(target,ast.Name):
                self.uncertain.pop(target.id,None)
                if target.id=="__all__":
                    try:
                        exported=ast.literal_eval(value)
                    except (ValueError,TypeError,SyntaxError,RecursionError):
                        exported=None
                    if (type(exported) not in {list,tuple}
                            or any(type(name) is not str or not name.isidentifier() for name in exported)
                            or len(set(exported))!=len(exported)):
                        self.opaque(node,"dynamic-exports")
                    else:
                        self.add(node,"python-export-policy",(self.module,),names=sorted(exported))
                        for name in exported:
                            self.add(node,"python-export",(self.module,name))
                            if name in self.uncertain:
                                self.opaque(self.uncertain[name],"conditional-symbol-binding",
                                            symbol=name,use_line=node.lineno)
                if symbol:self.aliases[target.id]=symbol
                else:self.aliases.pop(target.id,None)
                if text is not None:self.constants[target.id]=text
                else:self.constants.pop(target.id,None)
            elif isinstance(target,ast.Subscript) and self.symbol(target.value)=="os.environ":
                self.environment(target,target.slice,"write")
            if unresolved:
                for name in ast.walk(target):
                    if isinstance(name,ast.Name) and isinstance(name.ctx,ast.Store):
                        self.aliases.pop(name.id,None);self.constants.pop(name.id,None);self.uncertain[name.id]=node

    def visit_Assign(self,node):
        self.assigned(node,node.targets,node.value)

    def visit_AnnAssign(self,node):
        if node.value is not None:self.assigned(node,[node.target],node.value)

    def environment(self,node,key,operation):
        name=self.text(key)
        if name is None:
            self.opaque(node,"dynamic-environment",operation=operation)
        else:
            self.add(node,"environment",(name,),operation=operation)

    def visit_Subscript(self,node):
        if self.symbol(node.value)=="os.environ" and isinstance(node.ctx,ast.Load):
            self.environment(node,node.slice,"read")
        self.generic_visit(node)

    def visit_Call(self,node):
        symbol=self.symbol(node.func)
        if symbol is None and self.sensitive_reference(node.func):
            self.opaque(node,"unsupported-symbol-transfer",statement="Call")
        if (symbol!="getattr" and any(self.sensitive_reference(item) for item in
                [*node.args,*[value.value for value in node.keywords]])):
            self.opaque(node,"sensitive-symbol-escape",statement="Call")
        if symbol in {"os.getenv","os.putenv","os.unsetenv","os.environ.get","os.environ.setdefault","os.environ.pop"}:
            if node.args:
                operation="read" if symbol in {"os.getenv","os.environ.get"} else "read-write"
                self.environment(node,node.args[0],operation)
            else:self.opaque(node,"indirect-environment-call")
        if symbol in {"os.environ.copy","os.environ.items","os.environ.keys","os.environ.values","os.environ.update","os.environ.clear"}:
            self.opaque(node,"bulk-environment",operation=symbol)
        if symbol=="getattr" and len(node.args)>=2 and self.text(node.args[1]) is None:
            self.opaque(node,"dynamic-attribute")
        if symbol in {"exec","eval","compile","globals","locals","vars"}:
            self.opaque(node,"dynamic-python-boundary",operation=symbol)
        self.environment_reference(node)
        if symbol in {"__import__","importlib.import_module"}:
            target=self.text(node.args[0]) if node.args else None
            if target is None:self.opaque(node,"dynamic-import")
            else:self.add(node,"python-runtime-import",(target,))
        spelling=node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else ""
        if (spelling in {"startswith","endswith"} and isinstance(node.func,ast.Attribute)
                and isinstance(node.func.value,ast.Attribute) and node.func.value.attr in {"path","route"}):
            method=next((name[3:] for name in reversed(self.context) if name.startswith("do_")),"unknown")
            for argument in node.args:
                if (route:=self.text(argument)) is not None and route.startswith("/"):
                    self.add(node,"http-route",(method,spelling,route))
        if spelling=="ArgumentParser" or (symbol and symbol.endswith(".ArgumentParser")):
            self.add(node,"cli-parser",(self.module,".".join(self.context)),constructor=symbol or "unresolved")
        self.generic_visit(node)

    def visit_Dict(self,node):
        fields={self.text(key):value for key,value in zip(node.keys,node.values) if key is not None}
        if "schema" in fields:
            identity=self.text(fields["schema"])
            if identity is not None and FORMAT.fullmatch(identity):
                if any(key is None for key in node.keys) or None in fields:
                    self.opaque(node,"dynamic-message-fields",schema=identity)
                self.add(node,"message-fields",(identity,),fields=sorted(key for key in fields if key is not None))
            elif identity is None:
                self.opaque(node,"indirect-message-schema")
        self.generic_visit(node)

    def visit_Constant(self,node):
        if type(node.value) is str and FORMAT.fullmatch(node.value):
            self.add(node,"format-identifier",(node.value,))

    def visit_Compare(self,node):
        parts=[node.left,*node.comparators]
        if any(isinstance(part,ast.Attribute) and part.attr in {"path","route"} for part in parts):
            for part in parts:
                if (value:=self.text(part)) is not None and value.startswith("/"):
                    method=next((name[3:] for name in reversed(self.context) if name.startswith("do_")),"unknown")
                    self.add(node,"http-route",(method,"exact",value))
        if any(isinstance(part,ast.Name) and part.id=="__name__" for part in parts) and any(self.text(part)=="__main__" for part in parts):
            self.add(node,"python-module-entry",(self.module,))
        self.generic_visit(node)

    def visit_If(self,node):
        self.visit(node.test)
        aliases,constants,uncertain=dict(self.aliases),dict(self.constants),dict(self.uncertain)
        for statement in node.body:self.visit(statement)
        first_aliases,first_constants,first_uncertain=self.aliases,self.constants,self.uncertain
        self.aliases,self.constants,self.uncertain=dict(aliases),dict(constants),dict(uncertain)
        for statement in node.orelse:self.visit(statement)
        second_aliases,second_constants,second_uncertain=self.aliases,self.constants,self.uncertain
        changed={name for name in first_aliases.keys()|second_aliases.keys()
                 if first_aliases.get(name)!=second_aliases.get(name)}
        changed.update(name for name in first_constants.keys()|second_constants.keys()
                       if first_constants.get(name)!=second_constants.get(name))
        # Both branches are independently observed. A branch-local import is
        # resolved there; a merged ambiguous name must fail if later consumed.
        self.aliases={name:value for name,value in first_aliases.items() if second_aliases.get(name)==value}
        self.constants={name:value for name,value in first_constants.items() if second_constants.get(name)==value}
        self.uncertain={}
        for name in changed|first_uncertain.keys()|second_uncertain.keys():
            before=first_uncertain.get(name)
            self.uncertain[name]=before if before is not None and second_uncertain.get(name) is before else node

    def function(self,node):
        aliases,constants,uncertain=self.aliases,self.constants,self.uncertain
        self.aliases,self.constants,self.uncertain=dict(aliases),dict(constants),dict(uncertain)
        self.context.append(node.name)
        if node.name.startswith("do_") and node.name[3:].isupper():
            self.add(node,"http-handler",(self.module,".".join(self.context),node.name[3:]))
        for decorator in node.decorator_list:self.visit(decorator)
        for value in [*node.args.defaults,*[v for v in node.args.kw_defaults if v is not None]]:
            if self.sensitive_reference(value):
                self.opaque(value,"sensitive-symbol-escape",statement="FunctionDefault")
            self.visit(value)
        for argument in [*node.args.posonlyargs,*node.args.args,*node.args.kwonlyargs,
                         *([node.args.vararg] if node.args.vararg else []),*([node.args.kwarg] if node.args.kwarg else [])]:
            self.aliases.pop(argument.arg,None);self.constants.pop(argument.arg,None);self.uncertain.pop(argument.arg,None)
        for statement in node.body:self.visit(statement)
        self.context.pop();self.aliases,self.constants,self.uncertain=aliases,constants,uncertain

    visit_FunctionDef=function
    visit_AsyncFunctionDef=function

    def visit_ClassDef(self,node):
        for base in node.bases:
            if (symbol:=self.symbol(base)) and symbol.endswith(".ArgumentParser"):
                self.add(node,"cli-parser-subclass",(self.module,node.name),base=symbol)
        self.context.append(node.name)
        aliases,constants,uncertain=self.aliases,self.constants,self.uncertain
        self.aliases,self.constants,self.uncertain=dict(aliases),dict(constants),dict(uncertain)
        for statement in node.body:self.visit(statement)
        self.aliases,self.constants,self.uncertain=aliases,constants,uncertain
        self.context.pop()


class CandidateSet:
    """One bounded grouping mechanism for source and prepared-byte observations."""
    def __init__(self):
        self.observed=defaultdict(list)
        self.count=0

    def emit(self,component,mechanism,identity,observation):
        self.count+=1
        if self.count>MAX_CANDIDATES:
            raise AccountingError("exposure audit exceeds its finite candidate budget")
        self.observed[(component,mechanism,identity)].append(observation)

    def records(self):
        return [{"component":component,"mechanism":mechanism,"identity":list(identity),
                 "observations":sorted(values,key=lambda item:(item["path"],item["line"],item["context"]))}
                for (component,mechanism,identity),values in sorted(self.observed.items())]


def package_owners(inputs):
    packages={}
    for component,members in inputs.items():
        for name in members:
            if not name.endswith(".py"):continue
            first=name.split("/")[0].removesuffix(".py")
            if first.isidentifier():
                previous=packages.setdefault(first,component)
                if previous!=component:raise AccountingError("ambiguous import package ownership")
    return packages


def scan_python(component,input_path,path,raw,packages,emit):
    """The same inert AST observer sees import-relative coordinates in both custodians."""
    if len(raw)>MAX_SOURCE_BYTES:raise AccountingError("Python exposure input exceeds its byte budget")
    module=input_path[:-3].replace("/",".").removesuffix(".__init__")
    try:tree=ast.parse(raw,filename=path)
    except (SyntaxError,ValueError,RecursionError) as exc:
        raise AccountingError("unsupported Python exposure syntax") from exc
    collector=Collector(component,module,path,packages,emit,input_path=input_path)
    if input_path.endswith("/__main__.py"):
        collector.add(tree.body[0] if tree.body else tree,"python-module-entry",(module,))
    collector.visit(tree)


def discover(root):
    """No release-policy or native-declaration selection determines which Python files are scanned."""
    root=Path(root).expanduser().resolve(strict=True)
    paths=tracked_paths(root)
    candidates=discover_packaging(root,paths)
    owners={}
    runtime={}
    roots=[]
    unhandled=[]
    for item in candidates:
        name=item.payload.get("name")
        if type(name) is not str or not name:
            raise AccountingError("exposure discovery requires an independently identified packaging root")
        roots.append({"manifest":item.path,"kind":item.kind,"name":name})
        if item.kind!="python":
            unhandled.append({"manifest":item.path,"kind":item.kind})
            if item.kind!="webextension":continue
        runtime.setdefault(name,{})
        directory=Path(item.path).parent/"src" if item.kind=="python" else Path(item.path).parent
        prefix=directory.as_posix()+"/"
        selected=[path for path in paths if path.startswith(prefix)]
        if item.kind=="python" and not any(path.endswith(".py") for path in selected):
            unhandled.append({"manifest":item.path,"kind":"unsupported-python-layout"})
        for path in selected:
            if path in owners:raise AccountingError("ambiguous Python source ownership")
            owners[path]=(name,prefix)
            runtime[name][path[len(prefix):]]=None
    packages=package_owners(runtime)
    observed=CandidateSet()
    inputs={}
    unhandled_sources=[]
    for path,(component,prefix) in sorted(owners.items()):
        safe_path(path)
        selected=root/path
        if selected.resolve()!=selected or selected.is_symlink() or not selected.is_file():
            raise AccountingError("Python exposure input is not a canonical regular source")
        if selected.suffix!=".py":
            with selected.open("rb") as stream:
                inputs[path]=hashlib.file_digest(stream,"sha256").hexdigest()
            runtime[component][path[len(prefix):]]=inputs[path]
            unhandled_sources.append({"component":component,"path":path,"input":path[len(prefix):],"kind":selected.suffix or "untyped"})
            continue
        with selected.open("rb") as stream:raw=stream.read(MAX_SOURCE_BYTES+1)
        inputs[path]=hashlib.sha256(raw).hexdigest()
        runtime[component][path[len(prefix):]]=inputs[path]
        scan_python(component,path[len(prefix):],path,raw,packages,observed.emit)
    for item in candidates:
        if item.kind!="python":continue
        scripts=item.payload.get("scripts",{})
        if type(scripts) is not dict:raise AccountingError("unsupported console entry point metadata")
        for name,target in scripts.items():
            if type(name) is not str or type(target) is not str:
                raise AccountingError("unsupported console entry point")
            observed.emit(item.payload["name"],"console-script",(name,target),{"path":item.path,"line":0,"context":""})
    return {"schema":PROFILE,"qualification_scope":"python-static-exposure-candidates",
            "roots":roots,"unhandled_roots":unhandled,"unhandled_sources":unhandled_sources,"source_inputs":inputs,"runtime_inputs":runtime,"candidates":observed.records()}


def reconcile(audit,dispositions,*,authorities):
    """Each observed candidate needs one real owner; an audit alone authorizes nothing."""
    observed={(item["component"],item["mechanism"],tuple(item["identity"])) for item in audit["candidates"]}
    if len(observed)!=len(audit["candidates"]):raise AccountingError("duplicate discovered exposure identity")
    claimed={}
    for item in dispositions:
        if (type(item) is not Disposition or item.kind not in {"contractual","coordinated-internal","noncontractual"}
                or type(item.identity) is not tuple or any(type(part) is not str for part in item.identity)
                or type(item.authority) is not str or not item.authority.strip()
                or (item.component,item.authority) not in authorities
                or type(item.reason) is not str or (item.kind!="contractual" and not item.reason.strip())):
            raise AccountingError("an exposure disposition needs native authority or an exact justified exception")
        key=item.component,item.mechanism,item.identity
        if key in claimed:raise AccountingError("duplicate exposure ownership")
        if item.mechanism=="unsupported":raise AccountingError("unsupported exposure mechanisms cannot be approved by a disposition")
        claimed[key]=item
    if set(claimed)!=observed or audit["unhandled_roots"] or audit["unhandled_sources"]:
        raise AccountingError("exposure accounting remains incomplete: missing "+str(len(observed-set(claimed)))+
                              ", stale "+str(len(set(claimed)-observed))+", unhandled roots "+str(len(audit["unhandled_roots"]))+
                              ", unhandled sources "+str(len(audit["unhandled_sources"])))
    return len(observed)
