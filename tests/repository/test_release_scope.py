"""Independent source and actual artifact mutations must break packaging accounting."""
from dataclasses import replace
from pathlib import Path
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from release_contract.scope import (AccountingError, load_scope, discover_packaging,
                                   reconcile_source, check_source)
from release_contract.artifacts import read_artifact, reconcile_artifacts, discover_artifact_directory, python_range


POLICY = """profile = "guavajam.release-scope.v1"
[[components]]
name = "example-library"
root = "library"
kind = "python"
allowed-dependencies = []
[[components]]
name = "example-extension"
root = "extension"
kind = "webextension"
allowed-dependencies = []
[[tooling]]
path = "package.json"
owner = "example-library"
reason = "Private browser qualification toolchain."
"""
PROJECT = """[project]
name = "example-library"
version = "0.1.0"
description = "Example library"
requires-python = ">=3.12,<3.13"
license = "Apache-2.0"
dependencies = []
[project.scripts]
example = "example_library.cli:main"
"""
HEADERS = b'Metadata-Version: 2.4\nName: example-library\nVersion: 0.1.0\nSummary: Example library\nRequires-Python: >=3.12,<3.13\nLicense-Expression: Apache-2.0\n\n'


class ReleaseScopeTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name) / "source"
        self.root.mkdir()
        self.artifacts = Path(scratch.name) / "artifacts"
        self.artifacts.mkdir()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.write("release/contract.toml", POLICY)
        self.write("library/pyproject.toml", PROJECT)
        self.extension = {"manifest_version": 3, "name": "example-extension",
                          "version": "0.1.0", "permissions": ["activeTab"]}
        self.write("extension/src/manifest.json", json.dumps(self.extension))
        self.write("package.json", '{"name":"private-tools","private":true}')
        self.track()

    def write(self, path, value):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)

    def track(self):
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)

    def reconcile(self):
        return reconcile_source(load_scope(self.root), discover_packaging(self.root))

    def build(self, *, script="example = example_library.cli:main", headers=HEADERS):
        wheel = self.artifacts / "example_library-0.1.0-py3-none-any.whl"
        with zipfile.ZipFile(wheel, "w") as archive:
            prefix = "example_library-0.1.0.dist-info/"
            archive.writestr(prefix + "METADATA", headers)
            archive.writestr(prefix + "entry_points.txt", "[console_scripts]\n" + script + "\n")
        sdist = self.artifacts / "example_library-0.1.0.tar.gz"
        with tarfile.open(sdist, "w:gz") as archive:
            for name, value in {"PKG-INFO": HEADERS, "pyproject.toml": PROJECT.encode()}.items():
                member = tarfile.TarInfo("example_library-0.1.0/" + name)
                member.size = len(value)
                archive.addfile(member, io.BytesIO(value))
        extension = self.artifacts / "example-extension-0.1.0.zip"
        with zipfile.ZipFile(extension, "w") as archive:
            archive.writestr("manifest.json", json.dumps(self.extension))
        return [wheel, sdist, extension]

    def qualify(self, paths):
        return reconcile_artifacts(load_scope(self.root), discover_packaging(self.root),
                                   [read_artifact(p) for p in paths])

    def test_current_repository_packaging_has_one_owner_per_discovered_manifest(self):
        scope = check_source(ROOT)
        self.assertEqual({c.manifest for c in scope.components} | {t.path for t in scope.tooling},
                         {c.path for c in discover_packaging(ROOT)})

    def test_independent_discovery_finds_omitted_packaging_roots_of_each_kind(self):
        cases = [("unknown/pyproject.toml", PROJECT),
                 ("unknown/package.json", '{"name":"unknown","private":true}'),
                 ("unknown/src/manifest.json", json.dumps(self.extension))]
        for path, raw in cases:
            with self.subTest(path=path):
                self.write(path, raw)
                self.track()
                with self.assertRaisesRegex(AccountingError, "unowned packaging: " + path):
                    self.reconcile()
                (self.root / path).unlink()
                self.track()

    def test_duplicate_component_or_manifest_dispositions_are_rejected(self):
        for extra in [POLICY.split("[[components]]", 1)[1].split("[[tooling]]")[0],
                      '[[tooling]]\npath="package.json"\nowner="example-library"\nreason="Second owner."\n']:
            self.write("release/contract.toml", POLICY + ("[[components]]" if not extra.startswith("[[") else "") + extra)
            with self.assertRaises(AccountingError):
                load_scope(self.root)

    def test_removed_source_or_stale_policy_is_not_ignored(self):
        (self.root / "package.json").unlink()
        self.track()
        with self.assertRaisesRegex(AccountingError, "stale ownership: package.json"):
            self.reconcile()

    def test_tooling_requires_private_native_package_and_current_owner(self):
        for data in ['{"name":"tools","private":false}', '{"name":"tools"}']:
            self.write("package.json", data)
            with self.assertRaisesRegex(AccountingError, "private Node"):
                self.reconcile()
        self.write("release/contract.toml", POLICY.replace('owner = "example-library"', 'owner = "missing"'))
        with self.assertRaisesRegex(AccountingError, "existing owner"):
            load_scope(self.root)

    def test_native_name_and_manifest_profile_are_checked(self):
        self.write("library/pyproject.toml", PROJECT.replace("example-library", "other-library"))
        with self.assertRaisesRegex(AccountingError, "native component identity"):
            self.reconcile()
        self.write("extension/src/manifest.json", json.dumps({**self.extension, "manifest_version": 2}))
        with self.assertRaisesRegex(AccountingError, "unsupported WebExtension"):
            self.reconcile()

    def test_packaging_scan_does_not_follow_symlinks(self):
        path = self.root / "library/pyproject.toml"
        path.unlink()
        path.symlink_to(self.root / "package.json")
        with self.assertRaisesRegex(AccountingError, "regular owned file"):
            self.reconcile()

    def test_unsupported_policy_and_unknown_manifest_do_not_get_fallbacks(self):
        for change in [POLICY.replace('kind = "python"', 'kind = "other"'),
                       POLICY + '\nunrecognized = "ignored"\n',
                       POLICY.replace('root = "library"', 'root = "../escape"')]:
            self.write("release/contract.toml", change)
            with self.assertRaises(AccountingError):
                load_scope(self.root)
        self.write("release/contract.toml", POLICY)
        self.write("other/manifest.json", '{"application":"unknown"}')
        self.track()
        with self.assertRaisesRegex(AccountingError, "unclassified manifest"):
            self.reconcile()

    def test_actual_artifact_set_matches_all_native_packaging(self):
        paths = self.build()
        actual = self.qualify(paths)
        self.assertEqual({("example-library", "wheel"), ("example-library", "sdist"),
                          ("example-extension", "zip")}, set(actual))
        self.assertTrue(all(len(a.sha256) == 64 for a in actual.values()))

    def test_injected_wheel_console_script_is_detected_from_actual_bytes(self):
        paths = self.build(script="example = example_library.cli:main\nextra = other:main")
        with self.assertRaisesRegex(AccountingError, "installed packaging differs"):
            self.qualify(paths)

    def test_changed_wheel_dependency_and_duplicate_header_are_detected(self):
        paths = self.build(headers=HEADERS.replace(b"\n\n", b"\nRequires-Dist: unknown==1\n\n"))
        with self.assertRaisesRegex(AccountingError, "installed packaging differs"):
            self.qualify(paths)
        paths = self.build()
        with zipfile.ZipFile(paths[0], "w") as archive:
            archive.writestr("example.dist-info/METADATA", HEADERS.replace(b"\n\n", b"\nName: duplicate\n\n"))
        with self.assertRaisesRegex(AccountingError, "duplicate distribution header"):
            self.qualify(paths)

    def test_missing_duplicate_and_unowned_artifacts_fail(self):
        paths = self.build()
        for case, message in [(paths[:-1], "missing release"), (paths + paths[:1], "duplicate release")]:
            with self.subTest(message=message), self.assertRaisesRegex(AccountingError, message):
                self.qualify(case)
        records = [read_artifact(p) for p in paths]
        records[0] = replace(records[0], name="unowned")
        with self.assertRaisesRegex(AccountingError, "unowned release"):
            reconcile_artifacts(load_scope(self.root), discover_packaging(self.root), records)

    def test_sdist_internal_owner_and_extension_authority_cannot_diverge(self):
        paths = self.build()
        with zipfile.ZipFile(paths[2], "w") as archive:
            archive.writestr("manifest.json", json.dumps({**self.extension, "permissions": ["tabs"]}))
        with self.assertRaisesRegex(AccountingError, "installed packaging differs"):
            self.qualify(paths)
        # Sdist pyproject is read from its bytes, not the convenient source checkout.
        with tarfile.open(paths[1], "w:gz") as archive:
            for name, value in {"PKG-INFO": HEADERS, "pyproject.toml": PROJECT.replace("example_library.cli:main", "other:main").encode()}.items():
                member = tarfile.TarInfo("example_library-0.1.0/" + name)
                member.size = len(value)
                archive.addfile(member, io.BytesIO(value))
        records = [read_artifact(p) for p in paths[:2]]
        with self.assertRaisesRegex(AccountingError, "installed packaging differs"):
            reconcile_artifacts(load_scope(self.root), discover_packaging(self.root), records)

    def test_output_control_marker_is_explicitly_accounted_and_unknown_files_fail(self):
        self.build()
        marker = self.artifacts / ".gitignore"
        marker.write_bytes(b"*")
        records, markers = discover_artifact_directory(self.artifacts)
        self.assertEqual(3, len(records))
        self.assertEqual([(".gitignore", "build-only")],
                         [(m["path"], m["disposition"]) for m in markers])
        marker.write_bytes(b"unknown")
        with self.assertRaisesRegex(AccountingError, "unrecognized.*control"):
            discover_artifact_directory(self.artifacts)
        marker.unlink()
        (self.artifacts / "unknown.bin").write_bytes(b"unowned")
        with self.assertRaisesRegex(AccountingError, "unsupported release artifact"):
            discover_artifact_directory(self.artifacts)

    def test_supported_python_bounds_ignore_clause_order_and_reject_unknown_grammar(self):
        self.assertEqual(python_range(">=3.12,<3.13"), python_range("<3.13, >=3.12"))
        for value in ("~=3.12", "==3.*", ">=3.12rc1", ">=3.12,>=3.12", ""):
            with self.subTest(value=value), self.assertRaisesRegex(AccountingError, "unsupported Python"):
                python_range(value)
