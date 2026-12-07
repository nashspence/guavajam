"""Exact prepared wheel environments shared by developer qualification drivers."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

from .artifacts import discover_artifact_directory

_MAX_ENVIRONMENT_BYTES=256*1024*1024
_MAX_ENVIRONMENT_ENTRIES=100_000


@contextmanager
def installed_environment(artifacts,components):
    records,_=discover_artifact_directory(artifacts)
    selected=[Path(artifacts)/item.filename for item in records
              if item.format=="wheel" and item.name in components]
    if len(selected)!=len(components) or {item.name for item in records
            if item.format=="wheel" and item.name in components}!=set(components):
        raise ValueError("qualification requires exactly the selected prepared component wheels")
    prefixes=("AWS_","S3_","BACKBLAZE_","CLOUDFLARE_","GUAVAJAM_PUBLISHER_","GH_","GITHUB_","PIP_","UV_")
    env={key:value for key,value in os.environ.items() if not key.startswith(prefixes)
         and key not in {"PYTHONPATH","PYTHONHOME","VIRTUAL_ENV"}}
    env.update(UV_NO_PROGRESS="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_SYSTEM=os.devnull,GIT_TERMINAL_PROMPT="0")
    with tempfile.TemporaryDirectory(prefix="guavajam-prepared-environment-") as directory:
        virtual=Path(directory)/"environment"
        subprocess.run(["uv","venv","--python",sys.executable,str(virtual)],env=env,check=True)
        python=virtual/"bin/python"
        subprocess.run(["uv","pip","install","--python",str(python),*map(str,selected)],env=env,check=True)
        yield python,env


def _artifact_identity(artifacts):
    records,markers=discover_artifact_directory(artifacts)
    return tuple((item.filename,item.sha256) for item in records),markers


def _environment_identity(root):
    """Bounded installed-file identity, including executable symlink targets."""
    root=Path(root)
    pending=[root];result={};remaining=_MAX_ENVIRONMENT_BYTES
    def digest(path):
        nonlocal remaining
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValueError("unsupported installed environment link target")
        value=hashlib.sha256()
        with path.open("rb") as stream:
            while block:=stream.read(min(1024*1024,remaining+1)):
                remaining-=len(block)
                if remaining<0:raise ValueError("installed environment exceeds the finite byte profile")
                value.update(block)
        return value.hexdigest()
    while pending:
        path=pending.pop();mode=path.lstat().st_mode
        if len(result)>=_MAX_ENVIRONMENT_ENTRIES:raise ValueError("installed environment exceeds the finite entry profile")
        if stat.S_ISLNK(mode):
            target=path.resolve(strict=True)
            # Venvs may alias their own lib directory, or an external Python
            # executable. Never traverse an external directory through a link.
            if target.is_dir():
                if not target.is_relative_to(root):
                    raise ValueError("unsupported external installed environment directory")
                value=("link-directory",os.readlink(path))
            else:value=("link-file",os.readlink(path),stat.S_IMODE(target.stat().st_mode),digest(target))
        elif stat.S_ISDIR(mode):
            value=("directory",)
            with os.scandir(path) as entries:
                for entry in entries:
                    pending.append(Path(entry.path))
                    if len(pending)+len(result)>_MAX_ENVIRONMENT_ENTRIES:
                        raise ValueError("installed environment exceeds the finite entry profile")
        elif stat.S_ISREG(mode):value=("file",digest(path))
        else:raise ValueError("unsupported installed environment member")
        result[path.relative_to(root).as_posix()]=(stat.S_IMODE(mode),value)
    return result


def _native_command(python,environment,installation,artifacts,artifact_identity,arguments):
    def unchanged():
        if _artifact_identity(artifacts)!=artifact_identity:
            raise ValueError("prepared artifacts changed during native observation")
        if _environment_identity(python.parent.parent)!=installation:
            raise ValueError("installed inputs changed during native observation")
    unchanged()
    # -I ignores Python environment variables; -B explicitly prevents incidental
    # bytecode writes, so bytecode changes remain part of the mutation boundary.
    subprocess.run([str(python),"-I","-B",*map(str,arguments)],env=environment,check=True)
    unchanged()


def fresh_native_observation(source,artifacts):
    """Reuse exact wheel pairs only inside this fresh observation phase."""
    from guavajam.contracts.encoding import decode
    from .scope import check_source
    from workspace import CONTRACT_RENDERER_NAME
    source=Path(source).resolve(strict=True)
    scope=check_source(source)
    components={component.name for component in scope.components if component.kind=="python"}
    shared={"guavajam",CONTRACT_RENDERER_NAME}
    if not shared<=components:raise ValueError("native observation requires the core and renderer owners")
    artifact_identity=_artifact_identity(artifacts)
    with tempfile.TemporaryDirectory(prefix="guavajam-fresh-native-") as directory:
        root=Path(directory);inputs={}
        def observe(component,python,environment,installation):
            output=root/(component+".json")
            _native_command(python,environment,installation,artifacts,artifact_identity,
                [source/"tools/observe_native_inputs.py","--component",component,"--output",output])
            inputs[component]=output
        # Unrelated optional owners retain separate isolated pairs. No optional
        # owner is installed merely to share another owner's environment.
        for component in sorted(components-shared):
            with installed_environment(artifacts,{"guavajam",component}) as (python,environment):
                installation=_environment_identity(python.parent.parent)
                observe(component,python,environment,installation)
        with installed_environment(artifacts,shared) as (python,environment):
            installation=_environment_identity(python.parent.parent)
            for component in sorted(shared):observe(component,python,environment,installation)
            output=root/"CONTRACT.json"
            command=[source/"tools/join_native_inputs.py"]
            for name,path in sorted(inputs.items()):command.extend(("--input",name,path))
            _native_command(python,environment,installation,artifacts,artifact_identity,
                            [*command,"--output",output])
        with output.open("rb") as stream:raw=stream.read(16*1024*1024+1)
        return decode(raw,maximum=16*1024*1024)
