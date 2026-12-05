"""Verify retained release inputs without rebuilding or rerendering historical promises."""
from dataclasses import dataclass
from pathlib import Path

from guavajam.contracts.encoding import canonical,decode,digest
from guavajam.publication_protocol import blob,oid,run
from . import package,preparation,publication
from .artifacts import discover_artifact_directory
from .authentication import regular,sha256
from .evidence import artifact_inventory,native_observation,read_bundle,verify_matrix
from .scope import safe_path


@dataclass(frozen=True)
class Custody:
    root: Path
    software: Path
    artifacts: Path
    evidence: Path
    repository: Path

    def roots(self):
        result=[]
        for value in (self.root,self.software,self.artifacts,self.evidence,self.repository):
            path=Path(value).expanduser().absolute()
            if path.resolve()!=path or not path.is_dir():
                raise ValueError("retained custody requires canonical existing directories")
            result.append(path)
        return tuple(result)


def policy(path,custody):
    path,_=regular(path,65536)
    if any(path.is_relative_to(root) for root in custody.roots()):
        raise ValueError("retained candidates cannot supply their own trust policy")
    return path


def read(path):
    _,raw=regular(path,16*1024*1024)
    return decode(raw,maximum=16*1024*1024)


def git_inputs(repo,revision,claimed):
    if type(claimed) is not dict or not 1<=len(claimed)<=10000:
        raise ValueError("retained evidence requires bounded source/tool identities")
    result={}
    for name,identity in claimed.items():
        safe_path(name)
        if any(ord(char)<32 for char in name):
            raise ValueError("unsafe retained source path")
        sha256(identity)
        result[name]=digest(blob(repo,revision,name,maximum=16*1024*1024))
    return result


def inspect(custody,*,scope,publisher_signers):
    """Check actual bytes and accepted objects, not mutable checkout state or current rendering."""
    root,software,artifacts,evidence,repository=custody.roots()
    publisher_signers=policy(publisher_signers,custody)
    prepared=preparation.validate(read(root/"PREPARATION.json"))
    proof=read(root/"PUBLICATION.json")
    checkpoint=read(root/"CATALOG.json")
    inventory=artifact_inventory(discover_artifact_directory(artifacts)[0])
    if inventory!=prepared["artifacts"]:
        raise ValueError("retained prepared artifacts are missing, changed or unowned")
    matrix,native=read_bundle(evidence)
    if native is None:
        raise ValueError("retained native payload is unavailable")
    package.validate(native,scope=scope)
    if (digest(canonical(native))!=prepared["contract"]["native_payload"]
            or digest(canonical(matrix))!=prepared["matrix_sha256"]):
        raise ValueError("retained native or execution bytes differ from the preparation")
    revision=oid(prepared["software"]["revision"])
    if run(software,"rev-parse","--verify",revision+"^{tree}").decode().strip()!=prepared["software"]["tree"]:
        raise ValueError("retained software tree differs from its accepted identity")
    run(software,"fsck","--strict","--no-reflogs","--no-dangling",revision)
    try:
        sources={name:git_inputs(software,revision,execution["test_execution"]["source_inputs"])
                 for name,execution in matrix["executions"].items()}
        tools=git_inputs(software,revision,matrix["tool_inputs"])
    except (KeyError,TypeError,AttributeError) as exc:
        raise ValueError("retained execution source closure is incomplete") from exc
    verify_matrix(matrix,inventory={name:item for name,item in inventory.items() if item["format"]!="zip"},
        required_components={item["component"] for item in inventory.values() if item["format"]=="wheel"},
        expected_sources=sources,expected_tools=tools,
        expected_observations=native_observation(prepared["contract"]["native_payload"],inventory))
    if type(proof) is not dict or not {"edition","accepted_tip"}<=proof.keys():
        raise ValueError("retained accepted publication proof is incomplete")
    actual,catalog=publication.verify(prepared,repository,proof["edition"],ref=proof["accepted_tip"],
                                      allowed_signers=publisher_signers)
    if actual!=proof or catalog!=checkpoint:
        raise ValueError("retained documentation or catalog differs from the accepted binding")
    # The signed preparation retains the historical normative digest. Do not
    # rerender old GFM or silently substitute today's normative projection.
    return {"preparation":prepared,"publication":proof,"catalog":catalog,"native":native}
