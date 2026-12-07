#!/usr/bin/env python3
"""Verify a GuavaJam source snapshot directly from its signed Git commit.

No tag, release, account, URL or rendered HTML is part of edition identity.
Trust anchors must be supplied externally to the source commit under review.
Discovery separately establishes acceptance on a selected first-parent history.
The command never signs, publishes, uploads or mutates a repository.
"""
from __future__ import annotations
from .contracts.cli import publication_commit as argument_parser
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from .trusted_git import verify_signature as trusted_signature
from .contracts.publication import OBLIGATIONS
from .contracts.source import OBLIGATIONS as SOURCE_OBLIGATIONS
from .verify_media_sources import media_items

class PublicationError(ValueError):
    pass


def git(repo, *arguments, env=None):
    process = subprocess.run(['git', '--no-replace-objects', *arguments], cwd=repo,
                             capture_output=True,
                             env={**(os.environ if env is None else env), 'GIT_GRAFT_FILE': os.devnull},
                             timeout=60, check=False)
    if process.returncode:
        raise PublicationError('Git revision or verification operation failed')
    return process.stdout


def commit_identity(repo: Path, sha: str):
    from .publication_protocol import resolve, verify_shape, blob, run
    try:
        if resolve(repo, sha) != sha:
            raise ValueError('revision is not an exact commit identity')
        run(repo, 'fsck', '--strict', '--no-reflogs', '--no-dangling', sha)
        declared = verify_shape(repo, sha)
        work = declared['manuscript']
        source = blob(repo, sha, work, maximum=SOURCE_OBLIGATIONS['source.markdown-bytes'].parameter('maximum_bytes')).decode('utf-8', 'strict')
    except (ValueError, OSError) as exc:
        raise PublicationError(str(exc)) from exc
    return work, source


def signature(repo: Path, sha: str, *, fingerprints=(), allowed_signers=None):
    try:
        return trusted_signature(repo, sha, fingerprints=fingerprints, allowed_signers=allowed_signers)
    except (ValueError, OSError) as exc:
        raise PublicationError(str(exc)) from exc


def verify(repo: Path, sha: str, *, fingerprints=(), allowed_signers=None,
           online_media=True, validate_tree=True, pandoc_version=True, require_retention=False):
    repo = Path(repo).resolve()
    policy = OBLIGATIONS['publication.verified-source']
    citation_policy = OBLIGATIONS['publication.source-citation']
    work, source = commit_identity(repo, sha)
    signer = signature(repo, sha, fingerprints=fingerprints, allowed_signers=allowed_signers)
    from .publication_protocol import verify_shape
    edition = verify_shape(repo, sha)
    # Validate the committed object graph, not the mutable checkout or HEAD.
    from .source_snapshot import snapshot
    from .validate_sources import validate_repository
    with snapshot(repo,sha) as (root,files):
        if work not in {str(file) for file in files}:
            raise PublicationError('committed publication manuscript is missing')
        if validate_tree:
            errors = validate_repository(root, files, enforce_version=pandoc_version)
            if errors:
                raise PublicationError('published GFM violates GuavaJam conventions: ' + '; '.join(errors[:policy.parameter('maximum_reported_errors')]))
        items = media_items(root, Path(work))
        if online_media:
            from .verify_source_assets import verify_source_assets
            verify_source_assets(root, paths=[f for f in files if f.is_relative_to(Path(work).parent)], require_retention=require_retention)
        from .supporting_gfm import record_path,load_gfm_record
        documents, document_titles = {}, {}
        from .source_ast import plain_text
        for relative in files:
            if relative.parent==Path(work).parent/'supporting' and record_path(relative):
                ast, positions, *_ = load_gfm_record(root / relative, root=root)
                documents[str(relative)] = sorted(positions)
                document_titles[str(relative)] = plain_text(ast['blocks'][0])
                del ast
        if (root / work).read_text(encoding='utf-8') != source:
            raise PublicationError('Git snapshot did not reproduce publication source')
    from .validate_sources import validate_front_matter, inspect_manuscript_syntax
    facts, body, line, _ = validate_front_matter(Path(work),source)
    info, _ = inspect_manuscript_syntax(Path(work),body,line)
    anchors = info['anchors'];documents[work]=sorted(anchors)
    record = {
        'anchors': sorted(anchors),
        'citation_facts': {key: facts[key] for key in policy.parameter('bibliographic_fields') if key in facts},
        'document_titles': document_titles,
        'documents': documents,
        'assets_verified': online_media,
        'media_verified': (not items or online_media),
        'schema': citation_policy.parameter('schema'),
        'hash_algorithm': citation_policy.parameter('hash_algorithm'),
        'revision': sha,
        'tree': edition['tree'],
        'published': edition['published'],
        'message': edition['message'],
        'manuscript': work,
        'signer': signer,
        'media': [{key: item[key] for key in policy.parameter('media_fields')}
                  for item in items],
    }

    return {key: record[key] for key in policy.parameter('record_fields')}


def citation(record, anchor=None, document=None, *, provisional=False):
    policy = OBLIGATIONS['publication.source-citation']
    try:
        if record['schema'] != policy.parameter('schema') or record['hash_algorithm'] != policy.parameter('hash_algorithm'):
            raise PublicationError('citation requires the declared source citation schema and hash algorithm')
        documents, titles = record['documents'], record['document_titles']
        manuscript, facts = record['manuscript'], record['citation_facts']
        result = {key: record[key] for key in policy.parameter('identity_fields')}
        published = '' if provisional else record['published']
    except (KeyError, TypeError) as exc:
        raise PublicationError('citation requires a complete reviewed source record') from exc
    if not isinstance(documents, dict) or not isinstance(titles, dict):
        raise PublicationError('citation requires explicit reviewed document maps')
    document = manuscript if document is None else document
    if document not in documents:
        raise PublicationError('citation document must be a reviewed source within the published work')
    anchors = documents[document]
    if not isinstance(anchors, list):
        raise PublicationError('citation requires reviewed document anchors')
    if anchor is not None and (not re.fullmatch(policy.parameter('anchor_pattern'), anchor) or anchor not in anchors):
        raise PublicationError('citation fragment must identify an existing stable source anchor')
    document_title = ''
    if document != manuscript:
        document_title = titles.get(document)
        if not isinstance(document_title, str) or not document_title:
            raise PublicationError('citation requires the reviewed supporting document title')
        result['document'] = document
    if anchor is not None:result['anchor'] = anchor
    from .bibliography import recommended_citation
    result['recommended_string'] = recommended_citation(result, facts=facts,
        published=published, document_title=document_title, provisional=provisional)
    return result


def main(argv=None):
    parser = argument_parser()
    args = parser.parse_args(argv)
    try:
        result = verify(Path(args.repo), args.revision,
                        fingerprints=args.fingerprints or (), allowed_signers=args.ssh_allowed_signers,
                        online_media=not args.offline)
        result['citation'] = citation(result,args.anchor,args.document)
        print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))
    except (PublicationError, ValueError, OSError, subprocess.SubprocessError) as exc:
        print('Publication verification failed: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
