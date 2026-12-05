"""Fresh exact-source native-reference fixture; no historical applicability approval."""
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "src"), str(ROOT / "tests/support")]
import documentation_reference as reference
from workflow_session import software, save, digest
from guavajam_test_support.discovery_fixture import Publisher
from guavajam.publication_commit import verify, citation
from guavajam.source_snapshot import snapshot


def verify_exact_reference(source, selected):
    manifest = reference.check_generated(source)
    origin = manifest["origin"]
    if (origin["kind"] != "clean-git" or origin["revision"] != selected["revision"]
            or origin["tree"] != selected["tree"]):
        raise ValueError("native-reference fixture requires the exact selected software revision and tree")
    return manifest


def exercise(output, selected):
    if software(ROOT) != selected:
        raise ValueError("source selection differs from the exact clean software checkout")
    output = Path(output).absolute()
    if output.exists() or output.is_symlink() or output.resolve() != output:
        raise ValueError("fresh source-selection evidence requires a new canonical directory")
    output.mkdir(mode=0o700, parents=True)
    generated = output / "generated"
    manifest = reference.generate(generated, revision=selected["revision"])
    verify_exact_reference(generated, selected)
    # Independent fixture signing authority is external to this disposable work.
    publisher = Publisher(output / "publication", branch="main")
    shutil.rmtree(publisher.repo / "content")
    shutil.copytree(generated / "content", publisher.repo / "content")
    files = manifest["files"]
    links = "".join("- [Native reference](" + name.removeprefix("content/") + "#metadata)\n"
                    for name in sorted(files))
    (publisher.repo / "content/manuscript.md").write_text(
        "---\nschema: guavajam.work.v1\ntitle: Exact-source native references\n"
        "author: Example Author\nlanguage: en\nrights: Apache-2.0\n---\n\n"
        '<a id="references"></a>\n## Native references\n\n' + links)
    edition = publisher.publish("Qualify exact-source native references")
    record = verify(publisher.repo, edition, allowed_signers=publisher.allowed_signers, online_media=False)
    with snapshot(publisher.repo, edition) as (source, _):
        committed = verify_exact_reference(source, selected)
        if committed != manifest:
            raise ValueError("signed fixture changed native reference custody")
    citations = {name:citation(record, "metadata", name) for name in sorted(files)}
    if set(record["documents"]) != set(files) | {"content/manuscript.md"}:
        raise ValueError("signed fixture document inventory differs from native references")
    if software(ROOT) != selected:
        raise ValueError("software changed during exact-source fixture qualification")
    observation = {
        "scope":"fresh-native-reference-fixture",
        "software":selected,
        "origin":manifest["origin"],
        "fixture_edition":edition,
        "fixture_tree":record["tree"],
        "manifest_sha256":digest(generated / reference.MANIFEST),
        "generated_files":files,
        "citations":citations,
        "components":sorted(manifest["facts"]["distributions"]),
        "qualification":"Native declaration/source custody only; release contracts and behavioral suitability require separate qualification.",
    }
    save(output / "receipt.json", observation)
    return observation


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = exercise(args.output, software(ROOT))
    print(json.dumps({"passed":True,"scope":result["scope"],"documents":len(result["generated_files"])}))
