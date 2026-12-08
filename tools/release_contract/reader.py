"""Independently verify an ordinary reader against accepted signed source objects."""
from functools import lru_cache
from html.parser import HTMLParser
import hashlib
import json
import shutil
import sqlite3
from pathlib import Path
import tempfile
from urllib.parse import quote,unquote,urlsplit

from guavajam.contracts.encoding import canonical,decode,digest
from guavajam.publication_commit import citation,verify
from guavajam.publication_protocol import blob,_discover_verified,run
from guavajam.supporting_metadata import split_frontmatter
from .authentication import regular
from .scope import safe_path

MAX_FILE_BYTES=256*1024*1024
MAX_JSON_BYTES=64*1024*1024
MAX_FILES=100000
MAX_CACHED_PAGES=64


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
        self.text=[]
        self.regions={}
        self.stack=[]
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
        if tag not in {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}:
            self.stack.append((tag,attrs.get("id"),len(self.text)))

    def handle_endtag(self,tag):
        for index in range(len(self.stack)-1,-1,-1):
            if self.stack[index][0]==tag:
                for _,identity,start in self.stack[index:]:
                    if identity:self.regions[identity]=(start,len(self.text))
                del self.stack[index:]
                break

    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        self.handle_endtag(tag)

    def handle_data(self,data):
        if not any(tag in {"style","script"} for tag,_,_ in self.stack):
            self.text.append(data)

    def text_within(self,identity):
        if identity not in self.regions:
            raise ValueError("reader lost declared metadata presentation")
        start,end=self.regions[identity]
        return " ".join(" ".join(self.text[start:end]).split())


def pages():
    """A bounded reader-owned cache, discarded at each accepted edition."""
    @lru_cache(maxsize=MAX_CACHED_PAGES)
    def page(selected):
        _,raw=regular(selected,MAX_JSON_BYTES)
        return Page(raw)
    return page


def local_links(site,path,page):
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


def supporting_source(raw):
    """Derive title, literal fields and heading targets from signed bytes, never NAV.json."""
    from guavajam.supporting_gfm import anchor_details
    from guavajam.validate_sources import FORMAT,parse_pandoc
    facts,fields,body=split_frontmatter(raw.decode("utf-8"))
    ast=parse_pandoc(body,reader=FORMAT.replace("+yaml_metadata_block","-yaml_metadata_block"))
    headings=set()
    def visit(blocks):
        pending=None
        for block in blocks:
            if details:=anchor_details(block):
                pending=details[0]
                continue
            if block["t"]=="Header" and pending:
                headings.add(pending)
            if block["t"]=="BlockQuote":visit(block["c"])
            pending=None
    visit(ast["blocks"])
    metadata=anchor_details(ast["blocks"][0])[0] if fields else None
    return {"facts":facts,"fields":[[key,value] for key,value in fields],
            "headings":headings,"metadata_anchor":metadata,"sha256":digest(raw)}


def verify_document_search(site,directory,edition,sources):
    """Read the physical title/abstract corpus and categorical facets independently."""
    database=owned(site,(directory/"search/documents.sqlite").relative_to(site).as_posix())
    regular(database,MAX_FILE_BYTES)
    connection=sqlite3.connect(database.as_uri()+"?mode=ro&immutable=1",uri=True)
    try:
        connection.execute("PRAGMA trusted_schema=OFF")
        connection.execute("PRAGMA query_only=ON")
        remaining=100000
        def budget():
            nonlocal remaining
            remaining-=1
            return remaining<0
        connection.set_progress_handler(budget,1000)
        def rows(sql,parameters=()):
            found=connection.execute(sql,parameters).fetchmany(MAX_FILES+1)
            if len(found)>MAX_FILES:raise ValueError("reader search corpus exceeds its qualification row budget")
            return found
        metadata=dict(rows("SELECT key,value FROM metadata"))
        if any(metadata.get(key)!=value for key,value in
               (("schema","guavajam.search.v1"),("scope","documents"),("revision",edition),("preview","false"))):
            raise ValueError("reader document search selected another source scope")
        selected=rows("SELECT revision FROM editions")
        if selected!=[(edition,)]:
            raise ValueError("reader document search lost its exact edition scope")
        documents=rows("SELECT id,title,path,url,source_sha256,abstract,fields_json FROM documents")
        if len(documents)!=len(sources) or {row[2] for row in documents}!=set(sources):
            raise ValueError("reader document search cannot discover every supporting document")
        known={row[0] for row in documents}
        for table in ("document_fields","document_facets"):
            if any(row[0] not in known for row in rows("SELECT DISTINCT document_id FROM "+table)):
                raise ValueError("reader document search contains unowned metadata")
        for identifier,title,name,url,identity,abstract,fields_json in documents:
            source=sources[name]
            facts=source["facts"];fields=source["fields"]
            expected=quote("editions/"+edition+"/read/supporting/"+Path(name).stem+".html",safe="/")
            if (title!=facts["title"] or abstract!=facts.get("abstract","") or identity!=source["sha256"]
                    or url!=expected or json.loads(fields_json)!=fields):
                raise ValueError("reader document search differs from signed source fields")
            expected_fields=[(key,"list" if isinstance(value,list) else "text",position)
                             for position,(key,value) in enumerate(fields)]
            if rows("SELECT key,kind,position FROM document_fields WHERE document_id=? ORDER BY position",
                    (identifier,))!=expected_fields:
                raise ValueError("reader document search lost literal metadata field identities")
            facets={}
            for key,value in fields:
                for position,literal in enumerate(value if isinstance(value,list) else [value]):
                    facets.setdefault((key,literal),position)
            expected_facets=sorted((key,value,position) for (key,value),position in facets.items())
            if sorted(rows("SELECT key,value,position FROM document_facets WHERE document_id=?",
                           (identifier,)))!=expected_facets:
                raise ValueError("reader document search lost categorical metadata values")
            if any(char.isalnum() for char in title):
                phrase='title: "'+title.replace('"','""')+'"'
                if rows("SELECT rowid FROM document_fts WHERE document_fts MATCH ? AND rowid=?",
                        (phrase,identifier))!=[(identifier,)]:
                    raise ValueError("reader document title is absent from full-text search")
        return len(documents)
    except (sqlite3.Error,UnicodeError,json.JSONDecodeError) as exc:
        raise ValueError("reader document search corpus cannot be qualified") from exc
    finally:
        connection.close()


def _validation_tools():
    result=[]
    for name in ("git","pandoc","ssh-keygen"):
        located=shutil.which(name)
        if not located:raise ValueError("reader validation tool is unavailable")
        path=Path(located).resolve(strict=True);status=path.stat()
        if not path.is_file() or status.st_size>MAX_FILE_BYTES:
            raise ValueError("reader validation tool exceeds its finite profile")
        result.append((name,path,status.st_dev,status.st_ino,status.st_mode,
                       status.st_size,status.st_mtime_ns,status.st_ctime_ns))
    return tuple(result)


def _validation_profile(tools,repo,site):
    identities=[]
    for name,path,*_ in tools:
        if path.is_relative_to(repo) or path.is_relative_to(site):
            raise ValueError("reader source or output cannot supply validation tools")
        value=hashlib.sha256();remaining=MAX_FILE_BYTES
        with path.open("rb") as stream:
            while block:=stream.read(min(1024*1024,remaining+1)):
                remaining-=len(block)
                if remaining<0:raise ValueError("reader validation tool exceeds its finite profile")
                value.update(block)
        identities.append((name,value.hexdigest()))
    # These are the actual default validation flags used by discovery, rather
    # than a caller-supplied cache profile or a generator's reported success.
    return ("offline-media","validate-tree","pandoc-3.12.1",*identities)


def _source_context(repo,policy):
    # Full object IDs remain the source identity. Directory identity also stops
    # a different object store being substituted at the same repository path.
    locations=run(repo,"rev-parse","--path-format=absolute","--git-dir","--git-common-dir",
                  "--git-path","objects","--is-shallow-repository",limit=65536).decode("utf-8").splitlines()
    if len(locations)!=4 or locations.pop()!="false":
        raise ValueError("reader requires exact Git stores and complete history")
    # Git reports recursively used alternate stores. Their physical identity is
    # part of this invocation even when all selected objects also exist locally.
    alternates=run(repo,"count-objects","-v",limit=65536).decode("utf-8").splitlines()
    locations.extend(line.removeprefix("alternate: ") for line in alternates if line.startswith("alternate: "))
    if len(locations)>64:raise ValueError("reader Git stores exceed their finite profile")
    configuration=digest(run(repo,"config","--null","--list",limit=65536))
    stores=[]
    for location in (str(repo),*locations):
        path=Path(location)
        if not path.is_absolute() or not path.is_dir():
            raise ValueError("reader requires canonical Git store identities")
        path=path.resolve(strict=True);status=path.stat()
        stores.append((str(path),status.st_dev,status.st_ino))
    return tuple(stores),digest(regular(policy,65536)[1]),_validation_tools(),configuration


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
    context=_source_context(repo,policy)
    profile=_validation_profile(context[2],repo,site)
    def unchanged():
        if _source_context(repo,policy)!=context:
            raise ValueError("reader source, trust or validation context changed")
    accepted,_,verified=_discover_verified(repo,ref=catalog["tip"],allowed_signers=policy,previous=catalog)
    unchanged()
    # Detached inert values are local to this invocation and keyed by exact
    # repository/store identity, source objects, trust contents and tool profile.
    proofs={(context,profile,item["revision"],item["tree"]):canonical(verified[item["revision"]])
            for item in accepted["editions"]}
    del verified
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
    totals={"editions":0,"source_documents":0,"passages":0,"restored_bundles":0,"search_documents":0,"metadata_documents":0,"contents_headings":0}
    for selected in catalog["editions"]:
        edition=selected["revision"]
        unchanged()
        page=pages()
        proof=decode(proofs[(context,profile,edition,selected["tree"])],maximum=MAX_JSON_BYTES)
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
        sources={}
        for name,anchors in documents.items():
            manuscript=name==proof["manuscript"]
            stem=Path(name).stem
            route="index.html" if manuscript else "supporting/"+stem+".html"
            html=owned(reader,route)
            document_page=page(html)
            links=local_links(site,html,page)
            downloads={target for target,_,attrs in links if "download" in attrs}
            details=view["documents"][name]
            if type(details) is not dict or details.get("view")!=route or details.get("anchors")!=anchors or not set(anchors)<=document_page.ids:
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
            contents_links=local_links(site,contents,page)
            if not manuscript:
                source=supporting_source(raw)
                sources[name]=source
                if details.get("title")!=source["facts"]["title"]:
                    raise ValueError("reader document title differs from signed source")
                expected={(html,anchor) for anchor in source["headings"]}
                if not expected<={(target,fragment) for target,fragment,_ in contents_links}:
                    raise ValueError("reader contents cannot discover every signed document heading")
                totals["contents_headings"]+=len(expected)
                if source["fields"]:
                    shown=document_page.text_within(source["metadata_anchor"])
                    for label,value in source["fields"]:
                        literals=[label,*(value if isinstance(value,list) else [value])]
                        if any(" ".join(literal.split()) not in shown for literal in literals if literal.strip()):
                            raise ValueError("reader declared metadata differs from signed source fields")
                    totals["metadata_documents"]+=1
            for artifact in ("SOURCE.json","source.bundle"):
                if directory/artifact not in downloads:
                    raise ValueError("reader lost a usable verification or source repository download")
            if manuscript and not any(target==reader/"documents.html" for target,_,_ in links):
                raise ValueError("reader lost supporting document navigation")
            for anchor in anchors:
                relative=("cite" if manuscript else "supporting/"+stem+".cite")+"/passage/"+anchor+".json"
                target=owned(reader,relative)
                if (read_json(target)!=citation(proof,anchor,name)
                        or target not in downloads):
                    raise ValueError("reader passage citation is missing, wrong or unreachable")
            totals["source_documents"]+=1
            totals["passages"]+=len(anchors)
        listed=set()
        for listing in [reader/"documents.html",*sorted((reader/"documents").rglob("*.html"))]:
            listed.update(target for target,_,_ in local_links(site,listing,page))
        expected={reader/"supporting"/(Path(name).stem+".html") for name in documents if name!=proof["manuscript"]}
        if not expected<=listed:
            raise ValueError("reader static listing cannot discover every supporting document")
        totals["search_documents"]+=verify_document_search(site,directory,edition,sources)
        restored_source(repo,edition,directory/"source.bundle",policy,proof)
        unchanged()
        totals["editions"]+=1
        totals["restored_bundles"]+=1
    # Recheck source integrity after all uses. This catches object corruption
    # after discovery without trusting the reader's downloaded copies or flags.
    run(repo,"fsck","--strict","--no-reflogs","--no-dangling",catalog["tip"])
    unchanged()
    if manifest["files"]!=inventory(site,exclude=("SITE.json",)):
        raise ValueError("reader output changed during qualification")
    return {"schema":"guavajam.contract-reader-qualification.v1",
            "qualification_scope":"installed-reader","site_inventory_sha256":digest(canonical(manifest["files"])),
            "catalog_sha256":digest(canonical(catalog)),**totals}
