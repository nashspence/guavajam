"""Qualify a selected native contract in a disposable signed publication using prepared wheels."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def parser():
    value = argparse.ArgumentParser(description=__doc__)
    value.add_argument("--software-revision",required=True)
    value.add_argument("--artifacts",type=Path,required=True)
    value.add_argument("--evidence",type=Path,required=True)
    value.add_argument("--output",type=Path,required=True)
    value.add_argument("--installed",action="store_true",help=argparse.SUPPRESS)
    return value


def installed(args):
    import importlib.util
    import json
    import shutil
    sys.path.insert(0,str(ROOT/"tools"))
    import guavajam
    import a_guavajam_native_contract_gfm_renderer as renderer
    for module in (guavajam,renderer):
        if not Path(module.__file__).is_relative_to(Path(sys.prefix)):
            raise ValueError("publication qualification must use the exact installed prepared wheels")
    if importlib.util.find_spec("a_guavajam_static_website_generator") is not None:
        raise ValueError("this contract/publication qualification requires no generator authority")
    from guavajam.contracts.encoding import canonical,digest
    from release_contract import package,preparation,publication,installed as native_installed
    from release_contract.evidence import read_bundle
    from release_contract.scope import check_source
    from native_test_evidence import write_new
    from documentation_reference import source_identity
    from workspace import CONTRACT_RENDERER_NAME
    sys.path.insert(0,str(ROOT/"tests/support"))
    from guavajam_test_support.discovery_fixture import Publisher

    before = source_identity(ROOT)
    if before["revision"] != args.software_revision:
        raise ValueError("qualification requires the exact clean software revision")
    output = args.output.expanduser().absolute()
    if output.resolve() != output or output.is_relative_to(ROOT) or not output.parent.is_dir():
        raise ValueError("qualification requires a new external canonical output")
    output.mkdir(mode=0o700)
    _,native = read_bundle(args.evidence)
    if native is None:
        raise ValueError("qualification requires retained installed native observations")
    scope = check_source(ROOT)
    projections = {}
    with tempfile.TemporaryDirectory(prefix="guavajam-contract-inputs-") as directory:
        for number,value in enumerate(package.render_inputs(native,scope=scope)):
            source = Path(directory)/(str(number)+".json")
            source.write_bytes(canonical(value))
            identity = digest(canonical(value))
            generated = output/("projection-"+identity)
            subprocess.run([str(Path(sys.executable).with_name(CONTRACT_RENDERER_NAME)),
                            "--input",str(source),"--output",str(generated)],check=True)
            projections[identity] = generated
    prepared = preparation.prepare(ROOT,revision=args.software_revision,artifacts=args.artifacts,
                                   evidence=args.evidence,projections=projections,observed_contract=native_installed.current(scope=scope))
    with tempfile.TemporaryDirectory(prefix="guavajam-contract-publisher-") as directory:
        publisher = Publisher(Path(directory)/"publisher",branch="main")
        destination = output/"publication"
        publisher.repo.rename(destination)
        publisher.repo = destination
        policy = output/"PUBLISHER_ALLOWED_SIGNERS"
        shutil.copyfile(publisher.allowed_signers,policy)
        policy.chmod(0o600)
        publisher.allowed_signers = policy
        try:
            files = prepared["generated_files"]
            for generated in projections.values():
                ledger = json.loads((generated/"RENDERING.json").read_bytes())
                for name in ledger["files"]:
                    target = publisher.repo/name
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(generated/name,target)
            links = "\n".join("- [Native spec]("+name.removeprefix("content/")+")" for name in sorted(files))
            publisher.source("Prepared native contracts",links)
            (publisher.repo/publication.BINDING).write_bytes(canonical(publication.binding(prepared)))
            edition = publisher.publish("Bind prepared native contracts to this documentation edition")
            proof,catalog = publication.verify(prepared,publisher.repo,edition,ref="refs/heads/main",
                                              allowed_signers=publisher.allowed_signers)
            again = preparation.prepare(ROOT,revision=args.software_revision,artifacts=args.artifacts,
                                        evidence=args.evidence,projections=projections,observed_contract=native_installed.current(scope=scope))
            if canonical(again) != canonical(prepared) or source_identity(ROOT) != before:
                raise ValueError("selected preparation changed during publication qualification")
            for name,value in (("PREPARATION.json",prepared),("PUBLICATION.json",proof),("CATALOG.json",catalog)):
                write_new(output/name,value,source_root=ROOT)
            write_new(output/"QUALIFICATION.json",{"schema":"guavajam.contract-publication-qualification.v1",
                "qualification_scope":package.SCOPE,"passed":True,"preparation_sha256":digest(canonical(prepared)),
                "publication_sha256":digest(canonical(proof)),"edition":edition},source_root=ROOT)
        finally:
            # Retain signed objects and public trust, never the disposable signing key.
            publisher.key.unlink(missing_ok=True)
    print("Prepared native contract and exact generated file set verified in an accepted signed fixture edition.")


def main(argv=None):
    args = parser().parse_args(argv)
    sys.path.insert(0,str(ROOT/"tools"))
    if args.installed:
        installed(args)
        return
    from release_contract.artifacts import discover_artifact_directory
    from workspace import CONTRACT_RENDERER_NAME
    records,_ = discover_artifact_directory(args.artifacts)
    selected = [args.artifacts/item.filename for item in records
                if item.format=="wheel" and item.name in {"guavajam",CONTRACT_RENDERER_NAME}]
    if len(selected) != 2:
        raise ValueError("qualification requires exactly the prepared core and renderer wheels")
    environment = {key:value for key,value in os.environ.items()
                   if key not in {"PYTHONPATH","PYTHONHOME","VIRTUAL_ENV","UV_PROJECT_ENVIRONMENT"}
                   and not key.startswith(("AWS_","S3_","GUAVAJAM_PUBLISHER_"))}
    environment["UV_NO_PROGRESS"] = "1"
    with tempfile.TemporaryDirectory(prefix="guavajam-contract-publication-") as directory:
        virtual = Path(directory)/"environment"
        subprocess.run(["uv","venv","--python",sys.executable,str(virtual)],env=environment,check=True)
        python = virtual/"bin/python"
        subprocess.run(["uv","pip","install","--python",str(python),*map(str,selected)],env=environment,check=True)
        subprocess.run([str(python),"-I",str(Path(__file__).resolve()),
            "--software-revision",args.software_revision,"--artifacts",str(args.artifacts.resolve()),
            "--evidence",str(args.evidence.resolve()),"--output",str(args.output.absolute()),"--installed"],
            env=environment,check=True)


if __name__ == "__main__":
    main()
