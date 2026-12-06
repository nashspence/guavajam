"""Discover native packaging inputs independently of the release root policy."""
from dataclasses import dataclass
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tomllib

PROFILE = "guavajam.release-scope.v1"
KINDS = {"python": "pyproject.toml", "webextension": "src/manifest.json"}
MANIFESTS = {"pyproject.toml", "package.json", "manifest.json"}


class AccountingError(ValueError):
    """A discovered release boundary lacks one current, supported owner."""


def safe_path(value, *, root=False):
    if not isinstance(value, str) or not value or "\\" in value:
        raise AccountingError("invalid repository-relative path")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != value:
        raise AccountingError("noncanonical repository-relative path")
    if value == "." and not root:
        raise AccountingError("a file path is required")
    return value


def fields(record, required):
    if not isinstance(record, dict) or record.keys() != required:
        raise AccountingError("unsupported or missing release-scope fields")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


@dataclass(frozen=True)
class Component:
    name: str
    root: str
    kind: str
    allowed_dependencies: frozenset[str]

    @property
    def manifest(self):
        return (PurePosixPath(self.root) / KINDS[self.kind]).as_posix()


@dataclass(frozen=True)
class Tooling:
    path: str
    owner: str
    reason: str


@dataclass(frozen=True)
class Scope:
    components: tuple[Component, ...]
    tooling: tuple[Tooling, ...]


@dataclass(frozen=True)
class Candidate:
    path: str
    kind: str
    payload: dict


def load_scope(root):
    return parse_scope((Path(root) / "release/contract.toml").read_text())


def parse_scope(text):
    """Decode retained policy data without executing historical software."""
    data = tomllib.loads(text)
    fields(data, {"profile", "components", "tooling"})
    if data["profile"] != PROFILE or not isinstance(data["components"], list) or not data["components"]:
        raise AccountingError("unsupported or empty release scope")
    if not isinstance(data["tooling"], list):
        raise AccountingError("invalid tooling dispositions")
    components = []
    for record in data["components"]:
        fields(record, {"name", "root", "kind", "allowed-dependencies"})
        name, kind = record["name"], record["kind"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", name):
            raise AccountingError("invalid component identity")
        if kind not in KINDS:
            raise AccountingError("unsupported component kind: " + str(kind))
        dependencies = record["allowed-dependencies"]
        if (not isinstance(dependencies, list) or any(not nonempty(d) for d in dependencies)
                or len(set(dependencies)) != len(dependencies)):
            raise AccountingError("invalid component dependency policy")
        components.append(Component(name, safe_path(record["root"], root=True), kind, frozenset(dependencies)))
    names = {c.name for c in components}
    if len(names) != len(components) or len({c.root for c in components}) != len(components):
        raise AccountingError("duplicate component identity or root")
    for component in components:
        if component.name in component.allowed_dependencies or not component.allowed_dependencies <= names:
            raise AccountingError("unknown or reflexive component dependency")
    tooling = []
    for record in data["tooling"]:
        fields(record, {"path", "owner", "reason"})
        if record["owner"] not in names or not nonempty(record["reason"]):
            raise AccountingError("tooling disposition needs an existing owner and rationale")
        tooling.append(Tooling(safe_path(record["path"]), record["owner"], record["reason"]))
    paths = [c.manifest for c in components] + [t.path for t in tooling]
    if len(set(paths)) != len(paths):
        raise AccountingError("duplicate packaging ownership")
    return Scope(tuple(components), tuple(tooling))


def tracked_paths(root):
    result = subprocess.run(["git", "ls-files", "-z", "--cached"], cwd=root,
                            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return tuple(sorted(set(p.decode("utf-8") for p in result.stdout.split(b"\0") if p)))


def native_candidate(root, relative):
    relative = safe_path(relative)
    path = Path(root) / relative
    # A symlinked directory can otherwise make a safe-looking manifest escape its source.
    if path.is_symlink() or not path.is_file() or path.resolve() != Path(root).resolve() / relative:
        raise AccountingError("packaging input is not a regular owned file: " + relative)
    if path.name == "pyproject.toml":
        data = tomllib.loads(path.read_text())
        if "project" not in data:
            raise AccountingError("unsupported Python packaging manifest: " + relative)
        if not isinstance(data["project"], dict):
            raise AccountingError("invalid Python project metadata: " + relative)
        return Candidate(relative, "python", data["project"])
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise AccountingError("packaging input must be an object: " + relative)
    if path.name == "package.json":
        return Candidate(relative, "node", data)
    if "manifest_version" not in data:
        raise AccountingError("unclassified manifest.json input: " + relative)
    if data["manifest_version"] != 3:
        raise AccountingError("unsupported WebExtension manifest: " + relative)
    return Candidate(relative, "webextension", data)


def discover_packaging(root, paths=None):
    # Do not enumerate roots from Scope: an omitted new root must still be observed.
    paths = tracked_paths(root) if paths is None else tuple(paths)
    if len(set(paths)) != len(paths):
        raise AccountingError("duplicate tracked input")
    return tuple(native_candidate(root, p) for p in sorted(paths)
                 if PurePosixPath(p).name in MANIFESTS)


def reconcile_source(scope, candidates):
    decisions = {c.manifest: ("component", c) for c in scope.components}
    decisions.update({t.path: ("tooling", t) for t in scope.tooling})
    discovered = {}
    for candidate in candidates:
        if candidate.path in discovered:
            raise AccountingError("duplicate discovered manifest: " + candidate.path)
        discovered[candidate.path] = candidate
    missing, stale = set(discovered) - set(decisions), set(decisions) - set(discovered)
    if missing or stale:
        raise AccountingError("unowned packaging: " + ", ".join(sorted(missing))
                              + "; stale ownership: " + ", ".join(sorted(stale)))
    for path, (disposition, owner) in decisions.items():
        candidate = discovered[path]
        if disposition == "tooling":
            if candidate.kind != "node" or candidate.payload.get("private") is not True:
                raise AccountingError("tooling disposition is not a private Node package: " + path)
        elif candidate.kind != owner.kind or candidate.payload.get("name") != owner.name:
            raise AccountingError("native component identity differs: " + path)
    return discovered


def check_source(root):
    scope = load_scope(root)
    reconcile_source(scope, discover_packaging(root))
    return scope
