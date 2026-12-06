"""Qualify a selected native contract in a disposable signed publication using prepared wheels."""
from pathlib import Path
import argparse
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
    value.add_argument("--trust-output",type=Path,required=True,help="New independent directory retaining only fixture public signer policies")
    value.add_argument("--reader-output",type=Path,required=True,help="New independent ordinary-reader qualification output")
    value.add_argument("--installed",action="store_true",help=argparse.SUPPRESS)
    value.add_argument("--observed-contract",type=Path,help=argparse.SUPPRESS)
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
    from release_contract import package,preparation,publication,record
    from release_contract.installed import qualification_usage
    from release_contract.custody import Custody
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
    trust = args.trust_output.expanduser().absolute()
    if (trust.resolve()!=trust or not trust.parent.is_dir() or trust.is_relative_to(ROOT)
            or any(trust.is_relative_to(path) for path in (output,args.artifacts.resolve(),args.evidence.resolve()))):
        raise ValueError("fixture trust requires a new independent canonical directory")
    trust.mkdir(mode=0o700)
    output.mkdir(mode=0o700)
    _,native = read_bundle(args.evidence)
    if native is None:
        raise ValueError("qualification requires retained installed native observations")
    scope = check_source(ROOT)
    from release_contract.authentication import regular
    if args.observed_contract is None:
        raise ValueError("publication qualification requires the independently observed joined contract")
    fresh=package.decode(regular(args.observed_contract,16*1024*1024)[1],scope=scope)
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
                                   evidence=args.evidence,projections=projections,observed_contract=fresh)
    with tempfile.TemporaryDirectory(prefix="guavajam-contract-publisher-") as directory:
        publisher = Publisher(Path(directory)/"publisher",branch="main")
        destination = output/"publication"
        publisher.repo.rename(destination)
        publisher.repo = destination
        policy = trust/"PUBLISHER_ALLOWED_SIGNERS"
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
                                        evidence=args.evidence,projections=projections,observed_contract=fresh)
            if canonical(again) != canonical(prepared) or source_identity(ROOT) != before:
                raise ValueError("selected preparation changed during publication qualification")
            for name,value in (("PREPARATION.json",prepared),("PUBLICATION.json",proof),("CATALOG.json",catalog)):
                write_new(output/name,value,source_root=ROOT)
            release_key = Path(directory)/"release-key"
            subprocess.run(["ssh-keygen","-q","-t","ed25519","-N","","-C","Original release fixture",
                            "-f",str(release_key)],check=True,capture_output=True)
            release_policy = trust/"RELEASE_ALLOWED_SIGNERS"
            from release_contract.authentication import NAMESPACE
            release_policy.write_text('release namespaces="'+NAMESPACE+'" '+release_key.with_suffix(".pub").read_text())
            release_policy.chmod(0o600)
            selected = Custody(output,ROOT,args.artifacts.resolve(),args.evidence.resolve(),publisher.repo)
            baseline = record.Initial("Original disposable selected-native fixture; this is not a real release.")
            final = record.assemble(selected,scope=scope,baseline=baseline,
                schema_usage=qualification_usage(),reviews={},
                release_signers=release_policy,principal="release",publisher_signers=policy)
            write_new(output/"RECORD.json",final,source_root=ROOT)
            subprocess.run(["ssh-keygen","-Y","sign","-f",str(release_key),"-n",NAMESPACE,
                            str(output/"RECORD.json")],check=True,capture_output=True)
            final_identity = digest(canonical(final))
            record.verify(selected,expected_sha256=final_identity,scope=scope,baseline=baseline,
                          release_signers=release_policy,principal="release",publisher_signers=policy)
            write_new(output/"QUALIFICATION.json",{"schema":"guavajam.contract-publication-qualification.v1",
                    "qualification_scope":package.SCOPE,"passed":True,"preparation_sha256":digest(canonical(prepared)),
                    "publication_sha256":digest(canonical(proof)),"record_sha256":final_identity,"edition":edition},source_root=ROOT)
        finally:
            # Retain signed objects and public trust, never the disposable signing key.
            publisher.key.unlink(missing_ok=True)
    print("Prepared native contract, accepted signed source and externally authenticated fixture record verified.")


def main(argv=None):
    args = parser().parse_args(argv)
    sys.path.insert(0,str(ROOT/"tools"))
    if args.installed:
        installed(args)
        return
    from release_contract.qualification import installed_environment,fresh_native_observation
    from release_contract.authentication import regular
    from guavajam.contracts.encoding import canonical,digest
    from documentation_reference import source_identity
    from workspace import CONTRACT_RENDERER_NAME,GENERATOR_NAME
    before=source_identity(ROOT)
    if before["revision"]!=args.software_revision:
        raise ValueError("qualification requires the exact clean software revision")
    if args.observed_contract is not None:
        raise ValueError("fresh observations are selected by the qualification driver")
    fresh=fresh_native_observation(ROOT,args.artifacts)
    with tempfile.TemporaryDirectory(prefix="guavajam-fresh-publication-") as directory:
        selected=Path(directory)/"CONTRACT.json"
        selected.write_bytes(canonical(fresh))
        selected.chmod(0o600)
        with installed_environment(args.artifacts,{"guavajam",CONTRACT_RENDERER_NAME}) as (python,environment):
            subprocess.run([str(python),"-I",str(Path(__file__).resolve()),
                "--software-revision",args.software_revision,"--artifacts",str(args.artifacts.resolve()),
                "--evidence",str(args.evidence.resolve()),"--output",str(args.output.absolute()),
                "--trust-output",str(args.trust_output.absolute()),"--reader-output",str(args.reader_output.absolute()),
                "--observed-contract",str(selected),"--installed"],env=environment,check=True)
    if canonical(fresh_native_observation(ROOT,args.artifacts))!=canonical(fresh):
        raise ValueError("installed native inputs changed during publication qualification")
    # The trusted fresh invocation observes these bytes independently; candidate
    # QUALIFICATION.json does not select the authenticated record identity.
    selected=digest(regular(args.output/"RECORD.json",16*1024*1024)[1])
    with installed_environment(args.artifacts,{"guavajam",GENERATOR_NAME}) as (python,environment):
        subprocess.run([str(python),"-I",str(ROOT/"tools/qualify_contract_reader.py"),
            "--publication",str(args.output.absolute()),"--artifacts",str(args.artifacts.resolve()),
            "--trust",str(args.trust_output.absolute()),"--record-sha256",selected,
            "--output",str(args.reader_output.absolute())],env=environment,check=True)
    if source_identity(ROOT)!=before:
        raise ValueError("software source changed during the installed reader qualification")


if __name__ == "__main__":
    main()
