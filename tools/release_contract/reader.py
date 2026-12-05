"""Independently verify an ordinary reader against accepted signed source objects."""
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.parse import unquote,urlsplit

from guavajam.contracts.encoding import canonical,digest
from guavajam.publication_commit import citation,verify
from guavajam.publication_protocol import blob,discover,run
from .authentication import regular
from .scope import safe_path

MAX_FILE_BYTES=256*1024*1024
MAX_JSON_BYTES=64*1024*1024
MAX_FILES=100000


def owned(root,name):
    safe_path(name)
    path=root/name
    if path.resolve()!=path or not path.is_relative_to(root):
        raise ValueError("reader output escaped canonical custody")
    return path


def read_json(path):
    _,raw=regular(path,MAX_JSON_BYTES)
    try:
        value=json.loads(raw)
        canonical(value)
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise ValueError("reader output contains unsupported JSON") from exc
    if type(value) is not dict:
        raise ValueError("reader output requires a JSON object")
    return value


def inventory(root,*,exclude=()):
    result={}
    for number,path in enumerate(sorted(root.rglob("*")),1):
        if number>MAX_FILES or path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError("reader inventory is unbounded or contains a nonregular path")
        if path.is_file() and path.name not in exclude:
            if path.stat().st_size>MAX_FILE_BYTES:
                raise ValueError("reader file exceeds its qualification byte budget")
            with path.open("rb") as stream:
                result[path.relative_to(root).as_posix()]=hashlib.file_digest(stream,"sha256").hexdigest()
    return result


class Page(HTMLParser):
    def __init__(self,raw):
        super().__init__(convert_charrefs=True)
        self.ids=set()
        self.links=[]
        self.feed(raw.decode("utf-8"))
        self.close()

    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if identity:=attrs.get("id"):
            if identity in self.ids:
                raise ValueError("reader contains duplicate fragment targets")
            self.ids.add(identity)
        if tag=="a" and "href" in attrs:
            self.links.append(attrs)

    handle_startendtag=handle_starttag


def local_links(site,path,cache):
    def page(selected):
        if selected not in cache:
            _,raw=regular(selected,MAX_JSON_BYTES)
            cache[selected]=Page(raw)
        return cache[selected]
    result=[]
    for attrs in page(path).links:
        parsed=urlsplit(attrs["href"])
        if parsed.scheme or parsed.netloc:
            continue
        if parsed.query:
            raise ValueError("qualified static reader links cannot depend on a query")
        target=(path.parent/unquote(parsed.path)).resolve() if parsed.path else path
        if not target.is_relative_to(site) or not target.is_file():
            raise ValueError("reader navigation has a missing or escaping local target")
        fragment=unquote(parsed.fragment)
        if fragment and (target.suffix!=".html" or fragment not in page(target).ids):
            raise ValueError("reader navigation lost its exact source fragment")
        result.append((target,fragment,attrs))
    return result


def restored_source(repo,edition,bundle,policy,expected):
    with tempfile.TemporaryDirectory(prefix="guavajam-reader-restore-") as directory:
        restored=Path(directory)/"source.git"
        run(Path(directory),"clone","--bare","--no-hardlinks",str(bundle),str(restored))
        if run(restored,"rev-parse","HEAD").decode().strip()!=edition:
            raise ValueError("reader bundle restores another edition")
        if verify(restored,edition,allowed_signers=policy,online_media=False)!=expected:
            raise ValueError("reader bundle changed signed source or publisher identity")
        reachable={line.split()[0] for line in run(repo,"rev-list","--objects",edition).splitlines()}
        actual=set(run(restored,"cat-file","--batch-all-objects","--batch-check=%(objectname)").splitlines())
        if actual!=reachable:
            raise ValueError("reader bundle omitted source ancestry or retained unrelated objects")


def verify_site(repo,site,*,catalog,generated_files,allowed_signers):
    """A website supplies no trust; Git, external policy and exact source define expectations."""
    repo=Path(repo).expanduser().resolve(strict=True)
    site=Path(site).expanduser().absolute()
    if site.resolve()!=site or not site.is_dir() or site.is_relative_to(repo):
        raise ValueError("reader requires independent canonical output custody")
    policy,_=regular(allowed_signers,65536)
    if policy.is_relative_to(repo) or policy.is_relative_to(site):
        raise ValueError("reader cannot supply its own publisher trust")
    from guavajam.catalog import validate
    validate(catalog)
    if not catalog["editions"]:
        raise ValueError("reader requires an accepted documentation edition")
    accepted,_=discover(repo,ref=catalog["tip"],allowed_signers=policy,previous=catalog)
    if accepted!=catalog or read_json(site/"CATALOG.json")!=catalog:
        raise ValueError("reader differs from independently accepted publication history")
    manifest=read_json(site/"SITE.json")
    revisions=[item["revision"] for item in catalog["editions"]]
    if (manifest.get("schema")!="guavajam.site.v1" or manifest.get("tip")!=catalog["tip"]
            or manifest.get("publications")!=revisions
            or manifest.get("files")!=inventory(site,exclude=("SITE.json",))):
        raise ValueError("reader site inventory or accepted edition sequence differs")
    if type(generated_files) is not dict or not generated_files:
        raise ValueError("reader requires an exact generated source selection")
    cache={}
    totals={"editions":0,"source_documents":0,"passages":0,"restored_bundles":0}
    for edition in revisions:
        proof=verify(repo,edition,allowed_signers=policy,online_media=False)
        directory=site/"editions"/edition
        reader=directory/"read"
        view=read_json(reader/"VIEW.json")
        documents=proof["documents"]
        if (view.get("schema")!="guavajam.view.v1" or view.get("preview") is not False
                or type(view.get("canonical")) is not dict
                or view["canonical"].get("revision")!=edition
                or view["canonical"].get("manuscript")!=proof["manuscript"]
                or type(view.get("documents")) is not dict or view["documents"].keys()!=documents.keys()
                or view.get("files")!=inventory(reader,exclude=("VIEW.json",))):
            raise ValueError("reader document inventory or exact edition identity differs")
        if (read_json(directory/"SOURCE.json")!=proof
                or read_json(directory/"CITATION.json")!=citation(proof)):
            raise ValueError("reader verification record or edition citation differs from Git")
        if edition==revisions[-1]:
            for name,identity in generated_files.items():
                safe_path(name)
                if name not in documents or digest(blob(repo,edition,name,maximum=8*1024*1024))!=identity:
                    raise ValueError("reader selection differs from exact prepared generated source")
        for name,anchors in documents.items():
            manuscript=name==proof["manuscript"]
            stem=Path(name).stem
            route="index.html" if manuscript else "supporting/"+stem+".html"
            html=owned(reader,route)
            links=local_links(site,html,cache)
            details=view["documents"][name]
            if type(details) is not dict or details.get("view")!=route or details.get("anchors")!=anchors or not set(anchors)<=cache[html].ids:
                raise ValueError("reader lost a signed source anchor or document route")
            download=reader/("source.gfm" if manuscript else "supporting/"+stem+".gfm")
            raw=blob(repo,edition,name,maximum=8*1024*1024)
            if regular(download,8*1024*1024)[1]!=raw or details.get("source_sha256")!=digest(raw):
                raise ValueError("reader GFM download changed exact committed source bytes")
            if read_json(download.with_suffix(".citation.json"))!=citation(proof,document=name):
                raise ValueError("reader document citation differs from its signed source")
            contents=reader/("contents.html" if manuscript else "supporting/"+stem+".contents.html")
            if not any(target==contents for target,_,_ in links):
                raise ValueError("reader lost document-local contents navigation")
            local_links(site,contents,cache)
            for artifact in ("SOURCE.json","source.bundle"):
                if not any(target==directory/artifact and "download" in attrs for target,_,attrs in links):
                    raise ValueError("reader lost a usable verification or source repository download")
            if manuscript and not any(target==reader/"documents.html" for target,_,_ in links):
                raise ValueError("reader lost supporting document navigation")
            for anchor in anchors:
                relative=("cite" if manuscript else "supporting/"+stem+".cite")+"/passage/"+anchor+".json"
                target=owned(reader,relative)
                if (read_json(target)!=citation(proof,anchor,name)
                        or not any(link==target and "download" in attrs for link,_,attrs in links)):
                    raise ValueError("reader passage citation is missing, wrong or unreachable")
            totals["source_documents"]+=1
            totals["passages"]+=len(anchors)
        listed=set()
        for page in [reader/"documents.html",*sorted((reader/"documents").rglob("*.html"))]:
            listed.update(target for target,_,_ in local_links(site,page,cache))
        expected={reader/"supporting"/(Path(name).stem+".html") for name in documents if name!=proof["manuscript"]}
        if not expected<=listed:
            raise ValueError("reader static listing cannot discover every supporting document")
        restored_source(repo,edition,directory/"source.bundle",policy,proof)
        totals["editions"]+=1
        totals["restored_bundles"]+=1
    return {"schema":"guavajam.contract-reader-qualification.v1",
            "qualification_scope":"installed-reader","site_inventory_sha256":digest(canonical(manifest["files"])),
            "catalog_sha256":digest(canonical(catalog)),**totals}
