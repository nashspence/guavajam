"""Native optional CLI inputs, selected from installed metadata and the owning grammar module."""
import importlib
from importlib.metadata import distribution
import inspect
from pathlib import Path
import re
import sys

from guavajam.contracts.behavior import Obligation,obligation_map
from .cli import ConverterAdapter,read_parser
from .behavior import read_obligations

INPUT_SCHEMA="guavajam.contract-render-input.v1"


def read_component(component,*,installed=False):
    """Observe one installed consumer; importing another optional authority is unnecessary."""
    if component=="guavajam":raise ValueError("core grammars have their own native dispatcher owner")
    dist=distribution(component)
    scripts=list(dist.entry_points.select(group="console_scripts"))
    if len(scripts)!=1 or scripts[0].name!=component:
        raise ValueError("optional native CLI profile requires one identically named console entry point")
    module=scripts[0].module.split(".")[0]
    if not re.fullmatch(r"[a-z][a-z0-9_]*",module):
        raise ValueError("unsupported optional CLI import namespace")
    owner=importlib.import_module(module+".contracts.cli")
    factories={name:value for name,value in inspect.getmembers(owner,inspect.isfunction)
               if value.__module__==owner.__name__}
    if not factories:raise ValueError("optional native CLI owner has no grammar factories")
    def require_installed(path):
        if not Path(path).resolve().is_relative_to(Path(sys.prefix).resolve()):
            raise ValueError("native CLI inputs must come from the installed prepared environment")
    if installed:
        require_installed(owner.__file__)
        for factory in factories.values():require_installed(factory.__code__.co_filename)
    commands=getattr(owner,"COMMANDS",{})
    if (type(commands) is not dict or any(type(name) is not str or not name or type(factory) is not str
                                         or factory not in factories for name,factory in commands.items())):
        raise ValueError("optional CLI dispatcher has an unresolved native factory")
    selected={}
    if commands:
        for name,factory in commands.items():
            selected[(component,name)]=factory
        for name in factories.keys()-set(commands.values()):
            selected[("python","-m",module+"."+name)]=name
    elif len(factories)==1:
        selected[(component,)]=next(iter(factories))
    else:
        raise ValueError("optional root CLI has ambiguous native factory ownership")
    if len(selected)!=len(factories) or len(set(selected.values()))!=len(factories):
        raise ValueError("optional CLI aliases require an explicit supported invocation profile")
    declarations=getattr(owner,"CONVERTERS",{})
    if (type(declarations) is not dict
            or any(not callable(function) or not isinstance(value,Obligation)
                   for function,value in declarations.items())):
        raise ValueError("unsupported native converter declaration")
    if installed:
        for function in declarations:
            if not inspect.isfunction(function):
                raise ValueError("installed native converter requires a qualified function implementation")
            require_installed(function.__code__.co_filename)
    adapters={function:ConverterAdapter(item.identifier,item.outcome,item.identifier)
              for function,item in declarations.items()}
    contracts=[];used=set()
    for command,name in sorted(selected.items()):
        factory=factories[name]
        parser=factory(prog=" ".join(command))
        for action in parser._actions:
            if action.type in adapters:used.add(action.type)
        contracts.append(read_parser(parser,command,adapters=adapters))
    if used!=declarations.keys():raise ValueError("unused native converter declarations cannot establish coverage")
    behavior=getattr(owner,"OBLIGATIONS",{})
    if (type(behavior) is not dict or any(not isinstance(item,Obligation) or name!=item.identifier
                                        for name,item in behavior.items())):
        raise ValueError("native behavioral obligation differs from its owner")
    obligations=obligation_map(*behavior.values(),*declarations.values())
    if obligations:contracts.append(read_obligations(obligations))
    return [{"schema":INPUT_SCHEMA,"component":component,"version":dist.version,"contract":contract}
            for contract in contracts]
