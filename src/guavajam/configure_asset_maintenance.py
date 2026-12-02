#!/usr/bin/env python3
"""Plan or install the branch-deletion-only ruleset for a dedicated maintenance App."""
from .repository import repository_root
from .publication_ref import PUBLICATION_REF
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from .asset_policy import AssetError
from .manage_assets import pages, repository
from .github import api, gh

RULESET_NAME = "Retire branches through asset maintenance"


def deletion_ruleset(app_id):
    return {"name": RULESET_NAME, "target": "branch", "enforcement": "active",
            "bypass_actors": [{"actor_id": app_id, "actor_type": "Integration", "bypass_mode": "always"}],
            "conditions": {"ref_name": {"include": ["~ALL"], "exclude": []}},
            "rules": [{"type": "deletion"}]}


def configure(repo, slug, *, apply=False):
    app = json.loads(gh("api", "apps/" + slug))
    if app.get("permissions") != {"contents": "write", "metadata": "read"} or type(app.get("id")) is not int:
        raise AssetError("maintenance App must have only Contents write and Metadata read")
    expected = deletion_ruleset(app["id"])
    existing = pages(repo, "rulesets?per_page=100")
    metadata = json.loads(gh("api", "repos/" + repo))
    default = metadata.get("default_branch")
    if not isinstance(default, str) or not default:
        raise AssetError("cannot establish the repository default branch")
    protected = {PUBLICATION_REF, "refs/heads/main", "refs/heads/" + default}
    protections = {ref: set() for ref in protected}
    matches = []
    for item in existing:
        detail = api(repo, "rulesets/" + str(item["id"]))
        if detail["name"] == RULESET_NAME:
            matches.append(detail)
        # Independent no-bypass rules must outlive the maintenance App's grant.
        refs = detail.get("conditions", {}).get("ref_name", {})
        if (detail.get("target") == "branch" and detail.get("enforcement") == "active"
                and not refs.get("exclude") and not detail.get("bypass_actors")):
            includes = refs.get("include", [])
            for ref in protected:
                if (ref in includes or "~ALL" in includes
                        or ref == "refs/heads/" + default and "~DEFAULT_BRANCH" in includes):
                    protections[ref].update(rule.get("type") for rule in detail["rules"])
    if (any("deletion" not in rules for rules in protections.values())
            or "non_fast_forward" not in protections[PUBLICATION_REF]):
        raise AssetError("administrative/default branches require independent no-bypass deletion protection; "
                         "the publication branch also requires non-fast-forward protection")
    if len(matches) > 1 or matches and any(matches[0].get(k) != v for k, v in expected.items()):
        raise AssetError("existing maintenance ruleset differs; resolve drift before activating")
    if metadata["delete_branch_on_merge"]:
        raise AssetError("disable automatic branch deletion before activating maintenance")
    print(json.dumps(expected, indent=2))
    if not apply:
        print("Preview only; no repository settings changed.")
        return
    if not matches:
        result = subprocess.run(["gh", "api", "--method", "POST", f"repos/{repo}/rulesets", "--input", "-"],
                                input=json.dumps(expected), text=True, capture_output=True)
        if result.returncode:
            raise AssetError("cannot create asset maintenance ruleset")
        created = json.loads(result.stdout)
        if any(created.get(k) != v for k, v in expected.items()):
            raise AssetError("created maintenance ruleset differs from the approved plan")
    print("Branch retirement protection is active; independent administrative and publication protection was not modified.")


def argument_parser(prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__, epilog="Run inside a GitHub work repository with authenticated gh administrative permissions and ASSET_APP set to the dedicated maintenance App slug. Independent active no-bypass protections and disabled automatic branch deletion are prerequisites; planning does not bypass those checks.")
    parser.add_argument("--apply", action="store_true", help="Apply the reviewed maintenance policy; otherwise only plan.")
    return parser


def main():
    parser = argument_parser()
    args = parser.parse_args()
    try:
        slug = os.environ.get("ASSET_APP", "")
        import re
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise AssetError("set ASSET_APP to the dedicated maintenance App slug")
        configure(repository(repository_root()), slug, apply=args.apply)
        return 0
    except AssetError as exc:
        print("ERROR:", exc, file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError):
        print("ERROR: cannot establish branch protection configuration", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
