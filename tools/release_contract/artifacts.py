"""Read distribution bytes without installing, importing or executing their code."""
import configparser
from dataclasses import dataclass
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
import tomllib
import zipfile
from .scope import AccountingError, reconcile_source

MAX_METADATA_BYTES = 1024 * 1024
MAX_MEMBERS = 100_000


def distribution_name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
        raise AccountingError("invalid distribution name")
    return re.sub(r"[-_.]+", "-", value).lower()


def metadata_bytes(raw):
    if len(raw) > MAX_METADATA_BYTES:
        raise AccountingError("distribution metadata exceeds the supported profile")
    return raw


def python_range(value):
    # This profile covers the project's numeric Python bounds. Comma clauses
    # are a conjunction; backend reordering does not change their meaning.
    if not isinstance(value, str):
        raise AccountingError("unsupported Python requirement range")
    clauses = [c.strip() for c in value.split(",")]
    if any(not re.fullmatch(r"(?:>=|<=|>|<)(?:0|[1-9][0-9]*)(?:[.](?:0|[1-9][0-9]*)){1,2}", c)
           for c in clauses) or len(set(clauses)) != len(clauses):
        raise AccountingError("unsupported Python requirement range")
    return ",".join(sorted(clauses))


def python_promises(project):
    # Entry points and dependencies come from native owners, never a copied registry.
    required = {"name", "version", "description", "requires-python", "license", "dependencies", "scripts"}
    supported = required | {"license-files"}
    if not isinstance(project, dict) or required - project.keys() or project.keys() - supported:
        raise AccountingError("unsupported or missing static Python packaging fields")
    if (any(not isinstance(project[k], str) or not project[k] for k in
            ("name", "version", "description", "requires-python", "license"))
            or not isinstance(project["dependencies"], list)
            or any(not isinstance(v, str) for v in project["dependencies"])
            or not isinstance(project.get("license-files", []), list)
            or any(not isinstance(v, str) for v in project.get("license-files", []))
            or not isinstance(project["scripts"], dict)
            or any(not isinstance(k, str) or not isinstance(v, str) for k, v in project["scripts"].items())):
        raise AccountingError("unsupported static Python packaging values")
    return {"description": project["description"],
            "requires-python": python_range(project["requires-python"]),
            "license": project["license"],
            "dependencies": sorted(project["dependencies"]),
            "license-files": sorted(project.get("license-files", [])), "scripts": project["scripts"]}


def one_header(message, name, *, optional=False):
    values = message.get_all(name, [])
    if optional and not values:
        return None
    if len(values) != 1 or not values[0]:
        raise AccountingError("missing or duplicate distribution header: " + name)
    return str(values[0])


def python_headers(raw):
    message = BytesParser().parsebytes(metadata_bytes(raw))
    return (distribution_name(one_header(message, "Name")), one_header(message, "Version"),
            {"description": one_header(message, "Summary"),
             "requires-python": python_range(one_header(message, "Requires-Python")),
             "license": one_header(message, "License-Expression"),
             "dependencies": sorted(str(v) for v in message.get_all("Requires-Dist", [])),
             "license-files": sorted(str(v) for v in message.get_all("License-File", []))})


def entry_points(raw):
    parser = configparser.ConfigParser(interpolation=None, strict=True, delimiters=("=",))
    parser.optionxform = str
    try:
        parser.read_string(metadata_bytes(raw).decode("utf-8"))
    except (configparser.Error, UnicodeDecodeError) as exc:
        raise AccountingError("invalid installed entry points") from exc
    if set(parser.sections()) - {"console_scripts"} or parser.defaults():
        raise AccountingError("unsupported installed entry-point group")
    return dict(parser.items("console_scripts")) if parser.has_section("console_scripts") else {}


@dataclass(frozen=True)
class Artifact:
    name: str
    kind: str
    format: str
    version: str
    promises: dict
    sha256: str
    filename: str


def archive_names(names):
    if len(names) > MAX_MEMBERS or len(names) != len(set(names)):
        raise AccountingError("duplicate or excessive distribution members")
    for name in names:
        path = PurePosixPath(name)
        if (not name or "\\" in name or path.is_absolute() or ".." in path.parts
                or path.as_posix() != name.rstrip("/")):
            raise AccountingError("unsafe distribution member")


def zip_metadata(archive, name):
    if archive.getinfo(name).file_size > MAX_METADATA_BYTES:
        raise AccountingError("distribution metadata exceeds the supported profile")
    return metadata_bytes(archive.read(name))


def read_artifact(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise AccountingError("artifact is not a regular file")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if path.name.endswith(".whl"):
        with zipfile.ZipFile(path) as archive:
            archive_names(archive.namelist())
            names = [n for n in archive.namelist() if re.fullmatch(r"[^/]+\.dist-info/METADATA", n)]
            if len(names) != 1:
                raise AccountingError("wheel must contain one native distribution")
            info = names[0].rsplit("/", 1)[0] + "/"
            name, version, promises = python_headers(zip_metadata(archive, names[0]))
            promises["scripts"] = entry_points(zip_metadata(archive, info + "entry_points.txt")) if info + "entry_points.txt" in archive.namelist() else {}
            return Artifact(name, "python", "wheel", version, promises, digest, path.name)
    if path.name.endswith(".tar.gz"):
        with tarfile.open(path, "r:gz") as archive:
            members = archive.getmembers()
            archive_names([m.name for m in members])
            if any(not m.isfile() and not m.isdir() for m in members):
                raise AccountingError("source distribution contains a special member")
            names = {m.name: m for m in members}
            metadata = [n for n in names if re.fullmatch(r"[^/]+/PKG-INFO", n)]
            if len(metadata) != 1:
                raise AccountingError("sdist must contain one native distribution")
            prefix = metadata[0].rsplit("/", 1)[0] + "/"
            def read(name):
                member = names.get(name)
                if member is None or not member.isfile() or member.size > MAX_METADATA_BYTES:
                    raise AccountingError("missing or excessive sdist metadata")
                return metadata_bytes(archive.extractfile(member).read())
            name, version, promises = python_headers(read(metadata[0]))
            native = tomllib.loads(read(prefix + "pyproject.toml").decode("utf-8")).get("project")
            source = python_promises(native)
            promises["scripts"] = source["scripts"]
            if (distribution_name(native["name"]) != name or native["version"] != version
                    or source != promises):
                raise AccountingError("sdist native metadata disagrees")
            return Artifact(name, "python", "sdist", version, promises, digest, path.name)
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            archive_names(archive.namelist())
            if "manifest.json" not in archive.namelist():
                raise AccountingError("ZIP is not a supported WebExtension")
            manifest = json.loads(zip_metadata(archive, "manifest.json"))
            if not isinstance(manifest, dict) or manifest.get("manifest_version") != 3:
                raise AccountingError("unsupported installed WebExtension")
            name = manifest.get("name")
            distribution_name(name)
            if not isinstance(manifest.get("version"), str):
                raise AccountingError("invalid installed WebExtension version")
            return Artifact(name, "webextension", "zip", manifest["version"], manifest, digest, path.name)
    raise AccountingError("unsupported release artifact: " + path.name)


def reconcile_artifacts(scope, candidates, artifacts):
    discovered = reconcile_source(scope, candidates)
    expected = {}
    for component in scope.components:
        native = discovered[component.manifest].payload
        promises = python_promises(native) if component.kind == "python" else native
        version = native.get("version")
        for kind in (("wheel", "sdist") if component.kind == "python" else ("zip",)):
            expected[(component.name, kind)] = (component.kind, version, promises)
    actual = {}
    filenames = set()
    for artifact in artifacts:
        key = (artifact.name, artifact.format)
        if key in actual or artifact.filename in filenames:
            raise AccountingError("duplicate release artifact: " + artifact.name)
        actual[key] = artifact
        filenames.add(artifact.filename)
        values = (artifact.kind, artifact.version, artifact.promises)
        if key not in expected:
            raise AccountingError("unowned release artifact: " + artifact.name)
        if values != expected[key]:
            raise AccountingError("installed packaging differs from native owner: " + artifact.name)
    if set(expected) != set(actual):
        missing = sorted(name + ":" + kind for name, kind in set(expected) - set(actual))
        raise AccountingError("missing release artifacts: " + ", ".join(missing))
    return actual


def discover_artifact_directory(directory):
    records, markers = [], []
    for path in sorted(Path(directory).iterdir()):
        if path.is_symlink() or not path.is_file():
            raise AccountingError("artifact directory must contain regular files only")
        # Pinned uv writes this control file into its output directory. It is
        # explicitly accounted as build-only, never treated as a distribution.
        if path.name == ".gitignore":
            if path.read_bytes() != b"*":
                raise AccountingError("unrecognized artifact-directory control file")
            markers.append({"path": path.name, "disposition": "build-only",
                            "profile": "uv-output-ignore-v1",
                            "sha256": hashlib.sha256(b"*").hexdigest()})
        else:
            records.append(read_artifact(path))
    return records, markers
