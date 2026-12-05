"""Bind selected native contracts to prepared artifacts, executed evidence and exact GFM."""
from pathlib import Path
import json
import re

from guavajam.contracts.encoding import PROFILE, canonical, digest
from guavajam.publication_protocol import oid
from native_test_evidence import source_inputs
from . import package
from .artifacts import discover_artifact_directory, reconcile_artifacts
from .authentication import regular, sha256
from .evidence import artifact_inventory, read_bundle, tool_inputs, verify_matrix
from .readable import verify_projection
from .scope import check_source, discover_packaging
from workspace import CONTRACT_RENDERER_NAME, component_test_roots

SCHEMA = "guavajam.contract-preparation.v1"
MAX_BYTES = 16 * 1024 * 1024


def validate(value):
    """Validate an inert binding, without treating its claimed evidence as authority."""
    required = {"schema","encoding","qualification_scope","software","artifacts","contract",
                "matrix_sha256","projections","generated_files","toolchain"}
    if (type(value) is not dict or value.keys() != required or value["schema"] != SCHEMA
            or value["encoding"] != PROFILE or value["qualification_scope"] != package.SCOPE):
        raise ValueError("unsupported preparation binding or qualification scope")
    origin = value["software"]
    if type(origin) is not dict or origin.keys() != {"kind","revision","tree"} or origin["kind"] != "clean-git":
        raise ValueError("preparation requires an exact clean software identity")
    oid(origin["revision"]); oid(origin["tree"])
    artifacts = value["artifacts"]
    if type(artifacts) is not dict or not 1 <= len(artifacts) <= 32:
        raise ValueError("preparation requires a bounded artifact inventory")
    for name,item in artifacts.items():
        if (type(name) is not str or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,254}",name) is None
                or type(item) is not dict or item.keys() != {"component","version","format","sha256"}
                or type(item["component"]) is not str or re.fullmatch(r"[a-z][a-z0-9-]*",item["component"]) is None
                or type(item["version"]) is not str
                or re.fullmatch(r"(?:0|[1-9][0-9]*)[.](?:0|[1-9][0-9]*)[.](?:0|[1-9][0-9]*)",item["version"]) is None
                or type(item["format"]) is not str or item["format"] not in {"wheel","sdist","zip"}):
            raise ValueError("invalid prepared artifact identity")
        sha256(item["sha256"])
    if type(value["contract"]) is not dict or value["contract"].keys() != {"native_payload","normative"}:
        raise ValueError("preparation requires distinct native and normative identities")
    for item in value["contract"].values():
        sha256(item)
    sha256(value["matrix_sha256"])
    projections = value["projections"]
    if type(projections) is not dict or not 1 <= len(projections) <= package.MAX_RECORDS:
        raise ValueError("preparation requires complete bounded projection evidence")
    for identity,item in projections.items():
        sha256(identity)
        if (type(item) is not dict or item.keys() != {"ledger_sha256","native_facts","documents"}
                or any(type(item[k]) is not int or item[k] <= 0 for k in ("native_facts","documents"))):
            raise ValueError("invalid readable projection observation")
        sha256(item["ledger_sha256"])
    generated = value["generated_files"]
    if type(generated) is not dict or not 1 <= len(generated) <= 10000:
        raise ValueError("preparation requires a complete bounded generated file set")
    for name,identity in generated.items():
        if (type(name) is not str or re.fullmatch(
                r"content/supporting/spec-(?:cli|json-schema|behavior)-[0-9a-f]{64}[.]md",name) is None):
            raise ValueError("unsupported generated document path")
        sha256(identity)
    tools = value["toolchain"]
    if (type(tools) is not dict or tools.keys() != {"python","uv","pandoc"}
            or any(type(v) is not str or re.fullmatch(r"[0-9]+(?:[.][0-9]+){1,3}",v) is None for v in tools.values())
            or len(canonical(value)) > MAX_BYTES):
        raise ValueError("unsupported preparation toolchain or byte profile")
    return value


def external_directory(path, source):
    result = Path(path).expanduser().absolute()
    if result.resolve() != result or not result.is_dir() or result.is_relative_to(source):
        raise ValueError("preparation custody requires external canonical directories")
    return result


def prepare(source, *, revision, artifacts, evidence, projections, observed_contract):
    """Independently check physical inputs before producing a compact inert binding."""
    from documentation_reference import source_identity, verified_tools
    source = Path(source).expanduser().resolve(strict=True)
    origin = source_identity(source)
    if origin["revision"] != oid(revision):
        raise ValueError("preparation selected another software revision")
    scope = check_source(source)
    artifacts = external_directory(artifacts,source)
    evidence = external_directory(evidence,source)
    records,_ = discover_artifact_directory(artifacts)
    reconcile_artifacts(scope,discover_packaging(source),records)
    inventory = artifact_inventory(records)
    matrix,contract = read_bundle(evidence)
    if contract is None:
        raise ValueError("preparation requires the retained installed native payload")
    package.validate(contract,scope=scope)
    identities = package.digests(contract,scope=scope)
    if contract["components"].keys() != {"guavajam"}:
        raise ValueError("installed native observation does not cover these component owners")
    for name,component in contract["components"].items():
        versions = {item["version"] for item in inventory.values() if item["component"] == name}
        if versions != {component["version"]}:
            raise ValueError("native applicability differs from prepared artifact versions")
    if canonical(package.validate(observed_contract,scope=scope)) != canonical(contract):
        raise ValueError("retained contract differs from a fresh installed native observation")
    observed_bytes = canonical(observed_contract)
    wheels = {item["component"]:name for name,item in inventory.items() if item["format"] == "wheel"}
    if not {"guavajam",CONTRACT_RENDERER_NAME} <= wheels.keys():
        raise ValueError("preparation requires the core and native observer prepared wheels")
    installed = [wheels["guavajam"],wheels[CONTRACT_RENDERER_NAME]]
    observed = {"guavajam":{"sha256":identities["native_payload"],
                           "observer":CONTRACT_RENDERER_NAME,"installed":installed}}
    roots = component_test_roots(source,scope)
    verify_matrix(matrix,inventory={name:item for name,item in inventory.items() if item["format"] != "zip"},
        required_components=set(roots),expected_sources={name:source_inputs(source,root,[]) for name,root in roots.items()},
        expected_tools=tool_inputs(source),expected_observations=observed)
    inputs = {digest(canonical(value)):value for value in package.render_inputs(contract,scope=scope)}
    if type(projections) is not dict or projections.keys() != inputs.keys():
        raise ValueError("preparation has missing, stale or unowned native projections")
    generated,readouts = {},{}
    for identity,value in inputs.items():
        output = external_directory(projections[identity],source)
        check = verify_projection(value,output)
        _,raw = regular(output/"RENDERING.json",MAX_BYTES)
        ledger = json.loads(raw)
        if generated.keys() & ledger["files"].keys():
            raise ValueError("native projections claim duplicate generated document ownership")
        generated.update(ledger["files"])
        readouts[identity] = {k:check[k] for k in ("ledger_sha256","native_facts","documents")}
    value = validate({"schema":SCHEMA,"encoding":PROFILE,"qualification_scope":package.SCOPE,
        "software":origin,"artifacts":inventory,"contract":identities,
        "matrix_sha256":digest(canonical(matrix)),"projections":readouts,
        "generated_files":generated,"toolchain":verified_tools(source)})
    # Never retain a successful binding after mutable inputs drift during verification.
    if source_identity(source) != origin or artifact_inventory(discover_artifact_directory(artifacts)[0]) != inventory:
        raise ValueError("source or prepared artifacts changed during binding")
    if canonical(observed_contract) != observed_bytes:
        raise ValueError("fresh native observation changed during binding")
    final_matrix,final_contract = read_bundle(evidence)
    if canonical([matrix,contract]) != canonical([final_matrix,final_contract]):
        raise ValueError("retained installed evidence changed during binding")
    for identity,output in projections.items():
        output = Path(output)
        _,raw = regular(output/"RENDERING.json",MAX_BYTES)
        if digest(raw) != readouts[identity]["ledger_sha256"]:
            raise ValueError("projection ledger changed during binding")
        for name,expected in json.loads(raw)["files"].items():
            _,raw_file = regular(output/name,8*1024*1024)
            if digest(raw_file) != expected:
                raise ValueError("generated source changed during binding")
    return value
