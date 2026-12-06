"""Observe prepared runtime members without importing code or selecting a release-policy root."""
from dataclasses import asdict
import hashlib
from pathlib import Path
import re
import stat
import zipfile

from .artifacts import archive_names,discover_artifact_directory
from .exposure import CandidateSet,package_owners,scan_python,MAX_SOURCE_BYTES
from .scope import AccountingError,safe_path

PROFILE="guavajam.prepared-exposure-audit.v1"
MAX_MEMBER_BYTES=64*1024*1024
MAX_ARCHIVE_BYTES=256*1024*1024
WHEEL_CONTROL={"METADATA","WHEEL","RECORD","entry_points.txt","top_level.txt"}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def members(archive):
    """Only canonical, bounded regular members can supply exposure observations."""
    archive_names(archive.namelist())
    total=0
    files=[]
    for item in archive.infolist():
        mode=stat.S_IFMT(item.external_attr>>16)
        if item.flag_bits&1 or mode not in {0,stat.S_IFDIR if item.is_dir() else stat.S_IFREG}:
            raise AccountingError("prepared exposure archive contains an encrypted or special member")
        if item.is_dir():continue
        if item.file_size>MAX_MEMBER_BYTES:
            raise AccountingError("prepared exposure member exceeds its byte budget")
        total+=item.file_size
        if total>MAX_ARCHIVE_BYTES:
            raise AccountingError("prepared exposure archive exceeds its byte budget")
        files.append(item.filename)
    names=set(files)
    if any("/".join(name.split("/")[:index]) in names
           for name in files for index in range(1,len(name.split("/")))):
        raise AccountingError("prepared exposure archive has overlapping file and directory paths")
    return sorted(files)


def wheel_controls(record,names):
    metadata=[name for name in names if re.fullmatch(r"[^/]+[.]dist-info/METADATA",name)]
    if len(metadata)!=1:raise AccountingError("prepared wheel needs one native metadata directory")
    prefix=metadata[0].rsplit("/",1)[0]+"/"
    controls={prefix+name:"wheel-metadata" for name in WHEEL_CONTROL if prefix+name in names}
    for name in record.promises["license-files"]:
        safe_path(name)
        path=prefix+"licenses/"+name
        if path not in names:raise AccountingError("prepared wheel is missing a declared legal artifact")
        controls[path]="native-legal-artifact"
    return controls


def discover(directory):
    """Source distributions remain explicit; their rebuilt-wheel parity belongs to the executed matrix."""
    directory=Path(directory).expanduser().resolve(strict=True)
    artifacts,markers=discover_artifact_directory(directory)
    inventory={}
    runtime={}
    controls={}
    selected={}
    source_distributions=[]
    unhandled_roots=[]
    for record in artifacts:
        key=(record.name,record.format)
        if key in inventory:raise AccountingError("duplicate prepared exposure artifact identity")
        inventory[key]=record
        if record.format=="sdist":
            source_distributions.append(record.filename)
            continue
        if record.name in runtime:raise AccountingError("ambiguous prepared runtime component")
        runtime[record.name]={}
        controls[record.filename]={}
        if record.kind!="python":
            unhandled_roots.append({"artifact":record.filename,"kind":record.kind})
        path=directory/record.filename
        try:
            with zipfile.ZipFile(path) as archive:
                names=members(archive)
                excluded=wheel_controls(record,names) if record.format=="wheel" else {
                    name:"reuse-legal-artifact" for name in names
                    if name=="REUSE.toml" or re.fullmatch(r"LICENSES/[^/]+[.]txt",name)}
                for name in names:
                    with archive.open(name) as stream:
                        identity=hashlib.file_digest(stream,"sha256").hexdigest()
                    if name in excluded:
                        controls[record.filename][name]={"sha256":identity,"role":excluded[name]}
                    else:
                        runtime[record.name][name]=identity
                selected[record.name]=(record,sorted(set(names)-set(excluded)))
        except (zipfile.BadZipFile,RuntimeError,EOFError,OSError) as exc:
            raise AccountingError("unreadable prepared exposure archive") from exc
        if sha256(path)!=record.sha256:
            raise AccountingError("prepared artifact changed during exposure discovery")
    packages=package_owners(runtime)
    observed=CandidateSet()
    unhandled=[]
    for component,(record,names) in sorted(selected.items()):
        with zipfile.ZipFile(directory/record.filename) as archive:
            for name in names:
                path=record.filename+"!"+name
                if not name.endswith(".py"):
                    unhandled.append({"component":component,"path":path,"input":name,
                                      "kind":Path(name).suffix or "untyped"})
                    continue
                if archive.getinfo(name).file_size>MAX_SOURCE_BYTES:
                    raise AccountingError("Python exposure input exceeds its byte budget")
                with archive.open(name) as stream:raw=stream.read(MAX_SOURCE_BYTES+1)
                if hashlib.sha256(raw).hexdigest()!=runtime[component][name]:
                    raise AccountingError("prepared runtime input changed during exposure discovery")
                scan_python(component,name,path,raw,packages,observed.emit)
        if record.kind=="python":
            for name,target in record.promises["scripts"].items():
                observed.emit(component,"console-script",(name,target),
                              {"path":record.filename,"line":0,"context":""})
        if sha256(directory/record.filename)!=record.sha256:
            raise AccountingError("prepared artifact changed during exposure discovery")
    current,current_markers=discover_artifact_directory(directory)
    if current!=artifacts or current_markers!=markers:
        raise AccountingError("prepared artifact directory changed during exposure discovery")
    return {"schema":PROFILE,"qualification_scope":"prepared-runtime-python-static-candidates",
            "artifacts":{item.filename:asdict(item) for item in artifacts},"build_markers":markers,
            "source_distributions":sorted(source_distributions),
            "runtime_inputs":runtime,"control_inputs":controls,"unhandled_roots":unhandled_roots,
            "unhandled_sources":unhandled,"candidates":observed.records()}


def candidate_projection(audit):
    """Physical custody paths differ; import coordinates, line/context and observed facts must agree."""
    result=[]
    for item in audit["candidates"]:
        observations=[]
        for value in item["observations"]:
            observations.append({key:value for key,value in value.items() if key!="path"})
        result.append({"component":item["component"],"mechanism":item["mechanism"],
                       "identity":item["identity"],"observations":observations})
    return result


def reconcile_runtime(source,prepared):
    """Agreement is necessary evidence, never a disposition of unresolved native ownership."""
    expected={item["name"] for item in source["roots"] if item["kind"] in {"python","webextension"}}
    if (set(source["runtime_inputs"])!=expected or set(prepared["runtime_inputs"])!=expected
            or source["runtime_inputs"]!=prepared["runtime_inputs"]):
        raise AccountingError("prepared runtime membership or bytes differ from independent source discovery")
    if candidate_projection(source)!=candidate_projection(prepared):
        raise AccountingError("prepared exposure candidates differ from independent source discovery")
    return {"components":len(expected),"runtime_inputs":sum(map(len,prepared["runtime_inputs"].values())),
            "candidates":len(prepared["candidates"])}
