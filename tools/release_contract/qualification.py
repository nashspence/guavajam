"""Exact prepared wheel environments shared by developer qualification drivers."""
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from .artifacts import discover_artifact_directory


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



def fresh_native_observation(source,artifacts):
    """Select owners from source policy, then observe each exact isolated wheel pair."""
    from guavajam.contracts.encoding import decode
    from .scope import check_source
    from workspace import CONTRACT_RENDERER_NAME
    source=Path(source).resolve(strict=True)
    scope=check_source(source)
    components={component.name for component in scope.components if component.kind=="python"}
    with tempfile.TemporaryDirectory(prefix="guavajam-fresh-native-") as directory:
        root=Path(directory)
        inputs={}
        for component in sorted(components):
            observer=CONTRACT_RENDERER_NAME if component=="guavajam" else component
            output=root/(component+".json")
            with installed_environment(artifacts,{"guavajam",observer}) as (python,environment):
                subprocess.run([str(python),"-I",str(source/"tools/observe_native_inputs.py"),
                                "--component",component,"--output",str(output)],env=environment,check=True)
            inputs[component]=output
        output=root/"CONTRACT.json"
        with installed_environment(artifacts,{"guavajam",CONTRACT_RENDERER_NAME}) as (python,environment):
            command=[str(python),"-I",str(source/"tools/join_native_inputs.py")]
            for name,path in sorted(inputs.items()):command.extend(("--input",name,str(path)))
            subprocess.run([*command,"--output",str(output)],env=environment,check=True)
        with output.open("rb") as stream:raw=stream.read(16*1024*1024+1)
        return decode(raw,maximum=16*1024*1024)
