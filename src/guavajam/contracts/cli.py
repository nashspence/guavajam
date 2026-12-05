"""Pure command grammar; execution remains in the command implementation modules."""
from .argparse import ArgumentParser
from pathlib import Path
from ..publication_ref import PUBLICATION_REF
from .resources import EXPORTS


COMMANDS = {
    'validate-sources': 'validate_sources', 'verify-assets': 'verify_source_assets',
    'check-publications': 'check_publications', 'publication-check': 'publication_commit',
    'publication-prepare': 'prepare_publication', 'prepare-asset': 'prepare_asset',
    'assets': 'manage_assets', 'asset-workflow': 'asset_workflow',
    'assets-qualify': 'qualify_assets', 'assets-release': 'asset_release',
    'asset-policy': 'configure_asset_maintenance', 'asset-pin': 'asset_versions',
    'gateway': 'deploy_asset_gateway', 'archive': 'source_archive',
    'catalog-export': 'export_catalog',
    'init': 'bootstrap', 'resources': 'starters',
}

def asset_release(prog=None):
    parser = ArgumentParser(prog=prog, description='Plan or authorize public delivery of the exact reviewed edition.', epilog='Use a complete source Git repository, an independently trusted signed accepted edition and the exact reviewed remote publication tip. Provide private read configuration and the distinct owner-only release configuration; both must identify the intended private store and released mappings. Plan first. Applying authorizes irreversible disclosure, not a reversible preview.')
    parser.add_argument('--repo', type=Path, default=Path('.'), help='Path to the source Git repository.')
    parser.add_argument('--revision', required=True, help='exact signed publication commit')
    parser.add_argument('--expected-tip', required=True, help='exact reviewed remote publication tip')
    parser.add_argument('--remote', default='origin', help='Remote whose publication tip is independently checked.')
    parser.add_argument('--release-env', type=Path, required=True, help='owner-only S3 configuration for the separate release-prefix authority')
    parser.add_argument('--apply', action='store_true', help='authorize public disclosure; default verifies without writes')
    parser.add_argument('--require-retention', action='store_true', help='Require current verified Object Lock protection for every asset.')
    trust = parser.add_mutually_exclusive_group(required=True)
    trust.add_argument('--trusted-gpg-fingerprint', action='append', default=[], help='Externally trusted GPG fingerprint; repeat for multiple trusted signers.')
    trust.add_argument('--ssh-allowed-signers', type=Path, help='External SSH allowed-signers policy file.')
    return parser


def asset_versions(prog=None):
    parser = ArgumentParser(prog=prog, description='Hash and pin stored objects, using versions and retention only when available.', epilog='Run inside the work Git repository with scoped storage pin credentials, a stored digest key and its exact bytes. An explicit future retention time and mode are needed together for Object Lock; storage capabilities and immutable version must support that commitment. This is not release authority.')
    parser.add_argument('key', help='Canonical content-addressed asset key.')
    parser.add_argument('--retain-until', type=int, help='Requested retention expiry as a Unix timestamp in milliseconds.')
    parser.add_argument('--retention-mode', choices=['governance', 'compliance'], help='Object Lock retention mode.')
    return parser


def asset_workflow(prog=None):
    parser = ArgumentParser(prog=prog, description='Dispatch trusted asset maintenance, or retire an exact branch tip in Actions.', epilog='Run inside the work Git repository with an authenticated gh CLI and the trusted administrative workflow. request-gc uses APPLY; request-retire needs BRANCH and HEAD_SHA. The retire operation itself is restricted to trusted Actions context with RETIRE_BRANCH, RETIRE_HEAD_SHA and GUAVAJAM_ASSET_RETIRE_TOKEN. Pause concurrent changes before destructive work.')
    parser.add_argument('command', choices=['request-gc', 'request-retire', 'retire'], help='Request maintenance or retire an exact reviewed branch in Actions.')
    return parser


def bootstrap(prog=None):
    parser = ArgumentParser(prog=prog, description='One-time GitHub repository bootstrap; never part of ordinary authoring or publication.', epilog='New work: supply a literal external environment file containing GUAVAJAM_REPO (owner/name), GUAVAJAM_TOOL_REF (full reviewed software SHA), GUAVAJAM_TITLE and GUAVAJAM_AUTHOR, even with --local. Git needs a configured commit identity; --output must be a new directory. Remote creation additionally needs gh authentication and permission to create the public repository and any configured signer secret. Attachment instead needs an existing software repository without a publication branch, title/author settings and a new external worktree. Signing and acceptance are separate.')
    parser.add_argument('kind', choices=('work',), help='Initialize a new work repository.')
    parser.add_argument('--env', type=Path, required=True, help='Explicit configuration environment file.')
    parser.add_argument('--output', type=Path, help='Destination for the new local repository or worktree.')
    parser.add_argument('--local', action='store_true', help='Initialize locally, without GitHub operations')
    parser.add_argument('--attach', type=Path, help='Existing software repository; create a local orphan worktree')
    return parser


def check_publications(prog=None, *, base_sha=''):
    parser = ArgumentParser(prog=prog, description='Audit accepted content changes using repository-external publisher trust.', epilog='Run inside a complete source Git repository. For content changes, provide exactly one external signer policy: GUAVAJAM_PUBLISHER_SSH_SIGNERS text, or GUAVAJAM_PUBLISHER_GPG_FINGERPRINTS and GUAVAJAM_PUBLISHER_GPG_PUBLIC_KEYS. Git, pinned Pandoc and the corresponding verifier are needed; online checks also require reachable public assets. Retention checking requires online mode.')
    parser.add_argument('--ref', default=PUBLICATION_REF, help='Publication history ref to inspect.')
    parser.add_argument('--base', default=base_sha, help='Exact previous accepted tip; may be supplied by GUAVAJAM_BASE_SHA.')
    parser.add_argument('--offline', action='store_true', help='Verify source and signatures without public asset requests.')
    parser.add_argument('--all', action='store_true', dest='all_history', help='Inspect the complete selected history.')
    parser.add_argument('--require-retention', action='store_true', help='Require current verified Object Lock protection for every asset.')
    return parser


def dispatch(prog=None):
    parser = ArgumentParser(prog=prog, description="Installed entry point; repository commands use the caller's Git root.", usage='%(prog)s COMMAND [arguments]')
    parser.add_argument('command', choices=COMMANDS)
    return parser


def configure_asset_maintenance(prog=None):
    parser = ArgumentParser(prog=prog, description='Plan or install the branch-deletion-only ruleset for a dedicated maintenance App.', epilog='Run inside a GitHub work repository with authenticated gh administrative permissions and ASSET_APP set to the dedicated maintenance App slug. Independent active no-bypass protections and disabled automatic branch deletion are prerequisites; planning does not bypass those checks.')
    parser.add_argument('--apply', action='store_true', help='Apply the reviewed maintenance policy; otherwise only plan.')
    return parser


def deploy_asset_gateway(prog=None):
    parser = ArgumentParser(prog=prog, description='Plan/apply the public asset Worker and its certificate-managed Custom Domain.', epilog='Run inside a work repository with an approved asset origin. Planning reads no provider credentials. Applying needs external Cloudflare and delivery-read S3 configuration, a reviewed target service and applicable zone/account authority; use CLOUDFLARE_ENV and S3_ENV. Never give the gateway private release or deletion authority.')
    parser.add_argument('--apply', action='store_true', help='Deploy; otherwise print a plan without API writes')
    return parser


def export_catalog(prog=None):
    parser = ArgumentParser(prog=prog, description="Export one work's verified first-parent edition history from Git objects.", epilog='Use complete SHA-1 Git history and a selected ref or full commit. Git, pinned Pandoc and an independent SSH or GPG verification policy are needed. If the output exists and no previous catalog is supplied, it is the retained checkpoint. Preserve that output independently from the source cache; export does not fetch the remote.')
    parser.add_argument('--repo', type=Path, default=Path('.'), help='Path to the source Git repository.')
    parser.add_argument('--ref', default=PUBLICATION_REF, help='Publication history ref to inspect.')
    parser.add_argument('--output', type=Path, default=Path('.build/guavajam/CATALOG.json'), help='Destination for the verified catalog.')
    parser.add_argument('--previous-catalog', type=Path, help='Previously retained catalog for continuity checks.')
    trust = parser.add_mutually_exclusive_group(required=True)
    trust.add_argument('--trusted-gpg-fingerprint', action='append', default=[], help='Externally trusted GPG fingerprint; repeat for multiple trusted signers.')
    trust.add_argument('--ssh-allowed-signers', type=Path, help='External SSH allowed-signers policy file.')
    return parser


def manage_assets(prog=None):
    parser = ArgumentParser(prog=prog, description='Upload original images or conservatively collect abandoned asset objects.', epilog='Run inside the work Git repository. Upload uses an approved source asset origin, readable input and scoped private storage credentials. Collection additionally requires complete history, a stable remote branch/PR inventory and independently retained roots/leases. Apply only through the trusted maintenance workflow with concurrent mutations paused.')
    commands = parser.add_subparsers(dest='command', required=True)
    push = commands.add_parser('upload', description='Verify and stage an original asset privately.')
    push.add_argument('image', type=Path, help='Local original asset file.')
    gc = commands.add_parser('gc', description='Conservatively identify and collect eligible abandoned assets.')
    gc.add_argument('--apply', action='store_true', help='Collect verified eligible objects; otherwise report a plan.')
    return parser


def prepare_asset(prog=None):
    parser = ArgumentParser(prog=prog, description='Prepare original bytes for validated image delivery or an opaque download.', epilog='Run inside a work repository with content/asset-policy.json declaring the approved HTTPS origin. Supply a readable original file. This identifies bytes without uploading them or granting public access.')
    parser.add_argument('image', type=Path, help='Local source asset file.')
    return parser


def prepare_publication(prog=None):
    parser = ArgumentParser(prog=prog, description='Qualify an exact content snapshot privately; never sign or authorize delivery.', epilog='Run inside the source Git repository. Select a full committed draft SHA. The pinned Pandoc is required; if the draft refers to managed assets, supply private read authority through S3_ENV (owner-only file or documented storage configuration). No storage credentials are needed for text-only source. This operation includes private asset qualification.')
    parser.add_argument('--revision', required=True, help='Exact committed draft revision.')
    parser.add_argument('--require-retention', action='store_true', help='Require current, verified Object Lock protection for every asset')
    return parser


def publication_commit(prog=None):
    parser = ArgumentParser(prog=prog, description='Verify an exact publication commit, source and declared citation anchor.', epilog='Use a repository containing the full selected commit, Git and pinned Pandoc. Supply independently retained SSH allowed signers outside the repository or GPG fingerprints with verification keys available. Online mode also needs anonymous access to managed dependencies; offline mode does not establish public delivery. A valid exact source check alone does not establish acceptance on a selected history.')
    parser.add_argument('--repo', default='.', help='Path to the source Git repository.')
    parser.add_argument('--revision', required=True, help='full Git commit SHA-1, never branch or tag')
    trust = parser.add_mutually_exclusive_group(required=True)
    trust.add_argument('--trusted-gpg-fingerprint', action='append', dest='fingerprints', help='Externally trusted GPG fingerprint; repeat for multiple trusted signers.')
    trust.add_argument('--ssh-allowed-signers', help='External SSH allowed-signers policy file.')
    parser.add_argument('--offline', action='store_true', help='inspect signature and source only; cannot qualify publication assets')
    parser.add_argument('--anchor', help='Declared stable passage anchor in the selected document.')
    parser.add_argument('--document', help='full reviewed supporting-document path in the published work')
    return parser


def qualify_assets(prog=None):
    parser = ArgumentParser(prog=prog, description='Qualify one exact committed draft using private storage, without release authority.', epilog='Select a source repository and a full committed draft SHA. The pinned Pandoc is required. Managed references require an approved asset origin and private read authority (S3_ENV or documented storage configuration). No credentials are needed for text-only source. Does not authorize public delivery.')
    parser.add_argument('--repo', type=Path, default=Path('.'), help='Path to the source Git repository.')
    parser.add_argument('--revision', required=True, help='Exact committed draft to qualify.')
    parser.add_argument('--require-retention', action='store_true', help='Require current verified Object Lock protection for every asset.')
    return parser


def source_archive(prog=None):
    parser = ArgumentParser(prog=prog, description='Preserve signed source Git objects and deduplicated assets; verify against external trust.', epilog='Export from the source Git repository containing the exact signed commit; check can run outside that repository. Both require Git, pinned Pandoc, external signer trust and the exact expected revision. Export uses public managed dependencies when present and a new external directory. Check uses the saved bundle and objects, not the original service.')
    parser.add_argument('operation', choices=['export', 'check'], help='Export a new archive or verify an existing archive against external trust.')
    parser.add_argument('--revision', required=True, help='Exact signed publication commit.')
    parser.add_argument('--directory', required=True, type=Path, help='New external archive directory for export, or existing archive directory for check.')
    trust = parser.add_mutually_exclusive_group(required=True)
    trust.add_argument('--trusted-gpg-fingerprint', action='append', default=[], help='Externally trusted GPG fingerprint; repeat for multiple trusted signers.')
    trust.add_argument('--ssh-allowed-signers', type=Path, help='External SSH allowed-signers policy file.')
    return parser


def starters(prog=None):
    parser = ArgumentParser(prog=prog, description='Export optional installed resources without a Git or view dependency.', epilog='Run with the installed package; no work repository or provider is required. The destination must not exist. Exported credential templates contain placeholders, not credentials.')
    parser.add_argument('name', choices=EXPORTS, help='Name of an installed optional resource.')
    parser.add_argument('--output', type=Path, required=True, help='New destination path for the resource.')
    return parser


def validate_sources(prog=None):
    return ArgumentParser(prog=prog, description='Strict, offline, fail-closed validator for GuavaJam source format v1.\n\nPandoc is a required dependency; parser warnings fail CI.\nGit tracks the allowed source set; a public branch must be protected separately.\n', epilog='Run inside the authoring Git worktree with Git and the pinned Pandoc available. Stage the intended content paths first. Checks read working-tree bytes at tracked paths; validate the committed revision separately before acceptance.')


def verify_source_assets(prog=None):
    return ArgumentParser(prog=prog, description='Verify every referenced asset, including media, on every source check.', epilog='Run inside the work Git checkout with the referenced source and approved asset policy. Managed assets require reachable anonymous public delivery; this check does not upload or release private bytes.')


def local_assets(prog=None):
    parser = ArgumentParser(prog=prog, description='Create owner-only identities for the optional local S3 service; never overwrite.')
    parser.add_argument('directory', type=Path)
    parser.add_argument('--bucket', default='publication-assets')
    return parser
