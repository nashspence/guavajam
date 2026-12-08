#!/usr/bin/env python3
"""Dispatch trusted asset maintenance, or retire an exact branch tip in Actions."""
from .contracts.cli import asset_workflow as argument_parser
from .repository import repository_root
from .publication_ref import PUBLICATION_REF, PUBLICATION_BRANCH
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from .asset_policy import AssetError
from .contracts.asset import OBLIGATIONS
from .manage_assets import SHA, git, pages, repository, require_action
from .github import gh


def branch_name(root, branch):
    result = subprocess.run(["git", "check-ref-format", "--branch", branch], cwd=root, capture_output=True)
    if (result.returncode or not branch or branch.startswith("-") or result.stdout.strip() != branch.encode()
            or branch == PUBLICATION_BRANCH):
        raise AssetError("provide a valid feature branch; administrative and publication branches cannot be retired")
    return branch


def request(root, command, env):
    repo = repository(root)
    declaration = OBLIGATIONS['asset.maintenance-request']
    names = dict(declaration.parameter('environment_fields'))
    operations = dict(declaration.parameter('operations'))
    workflow = OBLIGATIONS['asset.collection-authorization'].parameter('workflow_path')
    if command == "request-gc":
        apply = env.get(names['apply'], '')
        if apply not in declaration.parameter('apply_values'):
            raise AssetError("APPLY must be 0 or 1")
        fields = {'operation': operations['apply'] if apply == declaration.parameter('apply_value') else operations['preview']}
    else:
        branch = branch_name(root, env.get(names['branch'], ''))
        sha = env.get(names['head'], '')
        if not SHA.fullmatch(sha):
            raise AssetError("HEAD_SHA must be the full reviewed 40-character branch tip")
        fields = {'operation': operations['retire'], 'branch': branch, 'head_sha': sha}
    # JSON stdin keeps branch names as data and never selects a feature workflow.
    result = subprocess.run(["gh", "api", "--method", "POST",
                             f"repos/{repo}/actions/workflows/{quote(Path(workflow).name, safe='')}/dispatches", "--input", "-"],
                            input=json.dumps({"ref": PUBLICATION_BRANCH, "inputs": fields}), text=True, capture_output=True)
    if result.returncode:
        raise AssetError("cannot dispatch asset maintenance on main; check workflow setup and gh authentication")
    print("Requested", fields["operation"], "at https://github.com/" + repo + "/" + workflow)


def summary(record):
    print(json.dumps(record, sort_keys=True))
    if path := os.environ.get(OBLIGATIONS['asset.maintenance-summary'].parameter('summary_environment')):
        with open(path, "a", encoding="utf-8") as stream:
            # JSON escaping does not escape Markdown fences; HTML-escape instead.
            import html
            stream.write("<pre>" + html.escape(json.dumps(record, indent=2)) + "</pre>\n")


def retirement_record(branch, expected, deleted):
    declaration = OBLIGATIONS['asset.maintenance-summary']
    values = {'branch': branch, 'expected_head': expected,
              'retirement': declaration.parameter('deleted_label' if deleted else 'absent_label')}
    return {name: values[name] for name in declaration.parameter('fields')}


def retire(root, repo, branch, expected, token):
    declaration = OBLIGATIONS['asset.branch-retirement']
    branch_name(root, branch)
    if not SHA.fullmatch(expected):
        raise AssetError("retirement requires a full reviewed branch tip SHA")
    if not token:
        raise AssetError("branch retirement requires its separate repository-scoped App token")
    metadata = json.loads(gh("api", "repos/" + repo))
    if branch == metadata["default_branch"]:
        raise AssetError("the default branch cannot be retired")
    for pr in pages(repo, OBLIGATIONS['asset.retention-roots'].parameter('pull_endpoint')):
        if ((pr["head"].get("repo") or {}).get("full_name") == repo and pr["head"]["ref"] == branch
                or pr["base"]["ref"] == branch):
            raise AssetError("close or merge every PR using the branch before retiring it")
    # Only an HTTP 404 establishes that a previous retirement is already complete.
    ref = "refs/heads/" + branch
    result = subprocess.run(["gh", "api", f"repos/{repo}/git/ref/heads/{quote(branch, safe='')}"],
                            capture_output=True, text=True)
    if result.returncode:
        if not re.search(declaration.parameter('missing_ref_pattern'), result.stderr):
            raise AssetError("cannot establish branch state before retirement")
        summary(retirement_record(branch, expected, False))
        return
    actual = json.loads(result.stdout)
    if actual.get("ref") != ref or actual.get("object", {}).get("sha") != expected:
        raise AssetError("branch tip differs from the requested SHA; review it before retiring")
    publication = declaration.parameter('tracking_prefix') + PUBLICATION_BRANCH
    git(root, "fetch", "--no-tags", "--no-write-fetch-head", "origin", PUBLICATION_REF + ":" + publication, expected)
    # Only first-parent publication history publishes editions. A feature branch may
    # contain signed drafts; retiring it cannot erase accepted editions.
    # Compare-and-delete in Git, rather than a separate API read followed by an
    # unconditional DELETE. A concurrent push makes the lease fail atomically.
    git(root, *declaration.parameter('credential_options'),
        "push", "--no-verify", "--porcelain", "--force-with-lease=" + ref + ":" + expected,
        "https://github.com/" + repo + ".git", ":" + ref,
        env={**os.environ, declaration.parameter('token_environment'): token})
    summary(retirement_record(branch, expected, True))


def main():
    parser = argument_parser()
    args = parser.parse_args()
    root = repository_root()
    try:
        if args.command.startswith("request-"):
            request(root, args.command, os.environ)
        else:
            repo = repository(root)
            require_action(repo)
            fields = dict(OBLIGATIONS['asset.branch-retirement'].parameter('environment_fields'))
            retire(root, repo,
                   os.environ.get(fields['branch'], ''),
                   os.environ.get(fields['head'], ''),
                   os.environ.get(fields['token'], ''))
        return 0
    except AssetError as exc:
        print("ERROR:", exc, file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print("ERROR: asset maintenance failed; no credential or response details logged", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
