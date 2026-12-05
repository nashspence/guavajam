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
