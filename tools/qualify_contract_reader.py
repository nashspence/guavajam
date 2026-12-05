"""Observe a selected authenticated fixture with only prepared core and generator wheels."""
from pathlib import Path
import argparse
import importlib.util
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publication",required=True,type=Path)
    parser.add_argument("--artifacts",required=True,type=Path)
    parser.add_argument("--trust",required=True,type=Path)
    parser.add_argument("--record-sha256",required=True)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args(argv)
    import guavajam
    import a_guavajam_static_website_generator as generator
    for module in (guavajam,generator):
        if not Path(module.__file__).is_relative_to(Path(sys.prefix)):
            raise ValueError("reader qualification requires exact installed prepared wheels")
    for module in ("a_guavajam_native_contract_gfm_renderer","a_chatgpt_conversation_archive_gfm_extractor","guavajam_test_support"):
        if importlib.util.find_spec(module) is not None:
            raise ValueError("an unrelated optional authority leaked into reader qualification")
    sys.path.insert(0,str(ROOT/"tools"))
    from guavajam.contracts.encoding import decode,canonical,digest
    from release_contract.authentication import regular,verify
    from release_contract.artifacts import discover_artifact_directory
    from release_contract.evidence import artifact_inventory
    from release_contract.reader import read_json,verify_site
    from native_test_evidence import write_new
    from a_guavajam_static_website_generator.site import build_site
    source=args.publication.expanduser().absolute()
    artifacts=args.artifacts.expanduser().absolute()
    site=args.output.expanduser().absolute()
    trust=args.trust.expanduser().absolute()
    roots=(source,artifacts,ROOT,source/"publication")
    if any(path.resolve()!=path or not path.is_dir() for path in roots):
        raise ValueError("reader qualification requires canonical retained input roots")
    if (site.resolve()!=site or site.exists() or not site.parent.is_dir()
            or any(site.is_relative_to(root) for root in roots)):
        raise ValueError("reader qualification requires new independent output")
    release=trust/"RELEASE_ALLOWED_SIGNERS"
    publisher=trust/"PUBLISHER_ALLOWED_SIGNERS"
    if any(publisher.resolve().is_relative_to(root) for root in roots) or publisher.is_relative_to(site):
        raise ValueError("candidate input cannot supply reader publisher trust")
    statement=verify(source/"RECORD.json",source/"RECORD.json.sig",expected_sha256=args.record_sha256,
        allowed_signers=release,principal="release",candidate_root=source,excluded_roots=list(roots[1:])).value()
    prepared=decode(regular(source/"PREPARATION.json",16*1024*1024)[1],maximum=16*1024*1024)
    proof=decode(regular(source/"PUBLICATION.json",16*1024*1024)[1],maximum=16*1024*1024)
    catalog=decode(regular(source/"CATALOG.json",16*1024*1024)[1],maximum=16*1024*1024)
    records,_=discover_artifact_directory(artifacts)
    inventory=artifact_inventory(records)
    if (statement.get("schema")!="guavajam.contract-release-record.v1"
            or statement.get("qualification_scope")!="selected-native-subjects"
            or statement.get("preparation_sha256")!=digest(canonical(prepared))
            or statement.get("publication_sha256")!=digest(canonical(proof))
            or proof.get("catalog_sha256")!=digest(canonical(catalog))
            or prepared.get("artifacts")!=inventory):
        raise ValueError("reader inputs differ from the independently selected authenticated fixture")
    refs=subprocess.check_output(["git","show-ref"],cwd=source/"publication")
    build_site(source/"publication",site,ref=proof["accepted_tip"],allowed_signers=publisher,previous=catalog)
    result=verify_site(source/"publication",site,catalog=catalog,
                       generated_files=prepared["generated_files"],allowed_signers=publisher)
    if (subprocess.check_output(["git","show-ref"],cwd=source/"publication")!=refs
            or artifact_inventory(discover_artifact_directory(artifacts)[0])!=inventory):
        raise ValueError("reader qualification changed retained inputs")
    result.update(record_sha256=args.record_sha256,preparation_sha256=digest(canonical(prepared)),
        installed={name:item for name,item in inventory.items() if item["format"]=="wheel"
                   and item["component"] in {"guavajam","a-guavajam-static-website-generator"}})
    if len(result["installed"])!=2:
        raise ValueError("reader qualification lacks the exact prepared consumer matrix")
    write_new(source/"READER.json",result,source_root=ROOT)
    print("Installed core/generator reader, signed source downloads and exact citations verified.")


if __name__=="__main__":
    main()
