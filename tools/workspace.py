"""Workspace views derived from the one release ownership policy."""
from pathlib import Path
from release_contract.scope import load_scope

ROOT = Path(__file__).resolve().parents[1]
SCOPE = load_scope(ROOT)
GENERATOR_NAME = 'a-guavajam-static-website-generator'
EXTRACTOR_NAME = 'a-chatgpt-conversation-archive-gfm-extractor'
CONTRACT_RENDERER_NAME = 'a-guavajam-native-contract-gfm-renderer'
ARCHIVER_NAME = 'a-chatgpt-conversation-archiver-browser-extension'
PROJECTS = {component.name: ROOT / component.root for component in SCOPE.components}
PYTHON_PROJECTS = {component.name: PROJECTS[component.name]
                   for component in SCOPE.components if component.kind == 'python'}
MODULES = {name: name.replace('-', '_') for name in PYTHON_PROJECTS}
DEPENDENCIES = {component.name: set(component.allowed_dependencies) for component in SCOPE.components}
TESTS = {name: project / ('tests/guavajam' if name == 'guavajam' else 'tests')
         for name, project in PYTHON_PROJECTS.items()}
