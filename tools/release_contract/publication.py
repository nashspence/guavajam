"""Verify compact preparation bindings in independently accepted signed documentation."""
from pathlib import Path
import hashlib

from guavajam.contracts.encoding import PROFILE,canonical,decode,digest
from guavajam.publication_protocol import discover,oid
from guavajam.source_snapshot import snapshot
from guavajam.supporting_gfm import record_path
from guavajam.supporting_metadata import split_frontmatter
from .authentication import regular
from . import preparation

BINDING_SCHEMA = "guavajam.contract-publication-binding.v1"
PROOF_SCHEMA = "guavajam.contract-publication.v1"
BINDING = "content/contract-binding.json"


def binding(prepared):
    preparation.validate(prepared)
    return {"schema":BINDING_SCHEMA,"encoding":PROFILE,"preparation_sha256":digest(canonical(prepared))}


def verify(prepared,repo,edition,*,ref,allowed_signers,previous=None):
    """Accept exact source bytes; never execute candidate files or regenerate old promises."""
    preparation.validate(prepared)
    repo = Path(repo).expanduser().resolve(strict=True)
    policy,_ = regular(allowed_signers,65536)
    software = Path(__file__).resolve().parents[2]
    if policy.is_relative_to(repo) or policy.is_relative_to(software):
        raise ValueError("publication trust must be independent of publication and software candidates")
    edition = oid(edition)
    catalog,_ = discover(repo,ref=ref,allowed_signers=policy,previous=previous)
    if not catalog["editions"] or catalog["editions"][-1]["revision"] != edition:
        raise ValueError("documentation must be the latest accepted content-changing edition")
    generated,source_files = {},{}
    with snapshot(repo,edition) as (root,files):
        expected = binding(prepared)
        _,raw = regular(root/BINDING,4096)
        if decode(raw,maximum=4096) != expected:
            raise ValueError("documentation binds another exact preparation")
        for relative in files:
            name = relative.as_posix()
            path = root/relative
            if name != BINDING:
                with path.open("rb") as stream:
                    source_files[name] = hashlib.file_digest(stream,"sha256").hexdigest()
            if relative.parent == Path("content/supporting") and record_path(relative):
                _,fields,_ = split_frontmatter(path.read_text(encoding="utf-8"))
                fields = dict(fields)
                if fields.get("type") == "spec" and fields.get("basis") != "generated":
                    raise ValueError("release specs require generated native authority")
                if fields.get("basis") == "generated":
                    generated[name] = source_files[name]
        if generated != prepared["generated_files"]:
            raise ValueError("documentation differs from the complete prepared generated file set")
    proof = {"schema":PROOF_SCHEMA,"encoding":PROFILE,"qualification_scope":prepared["qualification_scope"],
        "preparation_sha256":expected["preparation_sha256"],"edition":edition,
        "tree":catalog["editions"][-1]["tree"],"accepted_tip":catalog["tip"],"ref":ref,
        "catalog_sha256":digest(canonical(catalog)),"source_files":source_files}
    return proof,catalog
