#!/usr/bin/env python3
"""Dispatch trusted asset maintenance, or retire an exact branch tip in Actions."""
from .repository import repository_root
from .publication_ref import PUBLICATION_REF, PUBLICATION_BRANCH
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from .asset_policy import AssetError
from .manage_assets import SHA, git, pages, repository, require_action
from .github import gh


def branch_name(root, branch):
    result = subprocess.run(["git", "check-ref-format", "--branch", branch], cwd=root, capture_output=True)
    if (result.returncode or not branch or branch.startswith("-") or result.stdout.strip() != branch.encode()
            or branch in {"main", PUBLICATION_BRANCH}):
        raise AssetError("provide a valid feature branch; administrative and publication branches cannot be retired")
    return branch


def request(root, command, env):
    repo = repository(root)
    if command == "request-gc":
        apply = env.get("APPLY", "")
        if apply not in {"", "0", "1"}:
            raise AssetError("APPLY must be 0 or 1")
        fields = {"operation": "sweep" if apply == "1" else "preview"}
    else:
        branch = branch_name(root, env.get("BRANCH", ""))
        sha = env.get("HEAD_SHA", "")
        if not SHA.fullmatch(sha):
            raise AssetError("HEAD_SHA must be the full reviewed 40-character branch tip")
        fields = {"operation": "retire", "branch": branch, "head_sha": sha}
    # JSON stdin keeps branch names as data and never selects a feature workflow.
    result = subprocess.run(["gh", "api", "--method", "POST",
                             f"repos/{repo}/actions/workflows/maintain-assets.yml/dispatches", "--input", "-"],
                            input=json.dumps({"ref": "main", "inputs": fields}), text=True, capture_output=True)
    if result.returncode:
        raise AssetError("cannot dispatch asset maintenance on main; check workflow setup and gh authentication")
    print("Requested", fields["operation"], "at https://github.com/" + repo + "/actions/workflows/maintain-assets.yml")


def summary(record):
    print(json.dumps(record, sort_keys=True))
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(path, "a", encoding="utf-8") as stream:
            # JSON escaping does not escape Markdown fences; HTML-escape instead.
            import html
            stream.write("<pre>" + html.escape(json.dumps(record, indent=2)) + "</pre>\n")


def retire(root, repo, branch, expected, token):
    branch_name(root, branch)
    if not SHA.fullmatch(expected):
        raise AssetError("retirement requires a full reviewed branch tip SHA")
    if not token:
        raise AssetError("branch retirement requires its separate repository-scoped App token")
    metadata = json.loads(gh("api", "repos/" + repo))
    if branch == metadata["default_branch"]:
        raise AssetError("the default branch cannot be retired")
    for pr in pages(repo, "pulls?state=open&per_page=100"):
        if ((pr["head"].get("repo") or {}).get("full_name") == repo and pr["head"]["ref"] == branch
                or pr["base"]["ref"] == branch):
            raise AssetError("close or merge every PR using the branch before retiring it")
    # Only an HTTP 404 establishes that a previous retirement is already complete.
    ref = "refs/heads/" + branch
    result = subprocess.run(["gh", "api", f"repos/{repo}/git/ref/heads/{quote(branch, safe='')}"],
                            capture_output=True, text=True)
    if result.returncode:
        if not re.search(r"\bHTTP 404\b", result.stderr):
            raise AssetError("cannot establish branch state before retirement")
        summary({"branch": branch, "expected_head": expected, "retirement": "already absent"})
        return
    actual = json.loads(result.stdout)
    if actual.get("ref") != ref or actual.get("object", {}).get("sha") != expected:
        raise AssetError("branch tip differs from the requested SHA; review it before retiring")
    publication = "refs/remotes/origin/" + PUBLICATION_BRANCH
    git(root, "fetch", "--no-tags", "--no-write-fetch-head", "origin", PUBLICATION_REF + ":" + publication, expected)
    # Only first-parent publication history publishes editions. A feature branch may
    # contain signed drafts; retiring it cannot erase accepted editions.
    # Compare-and-delete in Git, rather than a separate API read followed by an
    # unconditional DELETE. A concurrent push makes the lease fail atomically.
    git(root, "-c", "credential.helper=", "-c", "credential.https://github.com.helper=!gh auth git-credential",
        "push", "--no-verify", "--porcelain", "--force-with-lease=" + ref + ":" + expected,
        "https://github.com/" + repo + ".git", ":" + ref,
        env={**os.environ, "GH_TOKEN": token})
    summary({"branch": branch, "expected_head": expected, "retirement": "deleted"})


def argument_parser(prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__, epilog="Run inside the work Git repository with an authenticated gh CLI and the trusted administrative workflow. request-gc uses APPLY; request-retire needs BRANCH and HEAD_SHA. The retire operation itself is restricted to trusted Actions context with RETIRE_BRANCH, RETIRE_HEAD_SHA and GUAVAJAM_ASSET_RETIRE_TOKEN. Pause concurrent changes before destructive work.")
    parser.add_argument("command", choices=["request-gc", "request-retire", "retire"], help="Request maintenance or retire an exact reviewed branch in Actions.")
    return parser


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
            retire(root, repo, os.environ.get("RETIRE_BRANCH", ""), os.environ.get("RETIRE_HEAD_SHA", ""),
                   os.environ.get("GUAVAJAM_ASSET_RETIRE_TOKEN", ""))
        return 0
    except AssetError as exc:
        print("ERROR:", exc, file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print("ERROR: asset maintenance failed; no credential or response details logged", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
