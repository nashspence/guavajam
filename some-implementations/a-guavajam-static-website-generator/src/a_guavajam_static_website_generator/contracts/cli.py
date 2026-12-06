"""Pure command grammar; execution remains in the command implementation modules."""
from guavajam.contracts.argparse import ArgumentParser
from guavajam.contracts.behavior import Obligation,obligation_map
from pathlib import Path
from guavajam.publication_ref import PUBLICATION_REF
from .origin import normalize_site_origin,SITE_ORIGIN

CONVERTERS={normalize_site_origin:SITE_ORIGIN}


COMMANDS = {'init': 'bootstrap', 'preview-docker': 'preview_docker', 'index': 'index',
            'preview': 'preview', 'update': 'update', 'site': 'site', 'render': 'renderer'}

DISPATCH=Obligation(
    "presentation.cli-dispatch","The generator's console and module entry points",
    ("The caller invokes the console script or package module.",
     "A leading declared command is selected before its own arguments are parsed."),
    "Both entry points use the same dispatcher. A declared command token is removed and its remaining arguments "
    "are forwarded unchanged to the native command module. The default command and a bare invocation use the "
    "same rendering parser and operation. For these default rendering invocations, help exits zero and invalid "
    "arguments exit two through argparse before rendering or importing another command.",
    (("default_command","render"),))
OBLIGATIONS=obligation_map(DISPATCH)


def bootstrap(prog=None):
    parser = ArgumentParser(prog=prog, description='Initialize an optional static website index using GuavaJam repository primitives.', epilog='Supply a literal external env file with GUAVAJAM_REPO and GUAVAJAM_TOOL_REF (exact reviewed SHA), even for --local. Git needs a commit identity; output must be new. Remote initialization also needs gh authentication, repository creation, Actions and Pages configuration authority. The index starts without publisher trust.')
    parser.add_argument('kind', choices=('index',), help='Initialize a new index repository.')
    parser.add_argument('--env', type=Path, required=True, help='Explicit configuration environment file.')
    parser.add_argument('--output', type=Path, help='Destination for the new local index repository.')
    parser.add_argument('--local', action='store_true', help='Initialize locally, without GitHub operations.')
    return parser


def index(prog=None):
    parser = ArgumentParser(prog=prog, description='Optional collection view: a public repository directory plus independent trust.', epilog='Use Git, pinned Pandoc, a public HTTPS index URL or local YAML file listing repositories, and an independently supplied trust YAML with external keys. Verify every selected public dependency. The managed output retains state; Pages mode requires both previous-state and state-output, and those arguments are invalid outside Pages mode.')
    parser.add_argument('--index', required=True, help='Public index URL or local YAML index.')
    parser.add_argument('--site-origin', type=normalize_site_origin, help='Optional deployed HTTP(S) origin for link classification')
    parser.add_argument('--trust', required=True, type=Path, help='External per-repository trust policy file.')
    parser.add_argument('--output', required=True, type=Path, help='Destination for the verified collection view.')
    parser.add_argument('--pages', action='store_true', help='Build a static GitHub Pages artifact')
    parser.add_argument('--previous-state', type=Path, help='Previously retained Pages checkpoint.')
    parser.add_argument('--state-output', type=Path, help='Destination for the verified next Pages checkpoint.')
    return parser


def preview(prog=None):
    parser = ArgumentParser(prog=prog, description='Preview exactly one committed draft without issuing or claiming a publication.\n\nAn unsigned preview is always labelled as such, even when the selected commit\nalso happens to be signed. Private assets stay behind the isolated session server.\n', epilog='Use a complete local source repository, exact commit or explicit local ref, pinned Pandoc and a new output directory. Private managed assets need scoped read-only S3 configuration; serving them needs the isolated session server. Preview is not accepted publication.')
    parser.add_argument('--repo', type=Path, required=True, help='Path to the source Git repository.')
    parser.add_argument('--site-origin', type=normalize_site_origin, help='Optional deployed HTTP(S) origin for link classification')
    parser.add_argument('--ref', required=True, help='full commit or explicit local branch ref')
    parser.add_argument('--output', type=Path, required=True, help='New destination for the explicitly unsigned preview.')
    parser.add_argument('--serve', action='store_true', help='Serve the preview in an isolated local session.')
    parser.add_argument('--port', type=int, default=0, help='Local preview port; zero chooses a free port.')
    parser.add_argument('--require-retention', action='store_true', help='Require current verified Object Lock protection for every asset.')
    return parser


def preview_docker(prog=None):
    parser = ArgumentParser(prog=prog, description='Launch the optional static website preview from a publication checkout.\n\nOnly exact committed author branches are read.\nDocker runs an independently pinned GuavaJam image with read-only source,\noptional read-only private S3 access; no source program\nruns with either credential. No Docker socket is mounted inside the container.\n', epilog='Use Docker and an independently reviewed digest-pinned GUAVAJAM_PREVIEW_IMAGE, a local committed work repository, and a free local port. If the work uses private assets, provide owner-only read-only S3_ENV. Do not mount publisher signing keys or release credentials.')
    parser.add_argument('--repo', default='.', help='Path to the source Git repository.')
    parser.add_argument('--site-origin', type=normalize_site_origin, help='Optional deployed HTTP(S) origin for link classification')
    parser.add_argument('--port', type=int, default=8082, help='Local preview service port.')
    return parser


def renderer(prog=None):
    p = ArgumentParser(prog=prog, description='Render a pinned GuavaJam-convention Git tree as a disposable, script-free view.\n\nNo GitHub API, source-program execution, B2 credentials, runtime JavaScript, or\nrelease identity is required. Callers explicitly supply an independently\ntrusted revision/signature policy, or request an unmistakable draft preview.\n', epilog='Use a complete source Git repository with the exact full commit and the pinned Pandoc toolchain. Supply external SSH or GPG trust for verified rendering; unsigned preview is explicitly provisional. The output directory must be new. Verified rendering checks source and signatures without verifying public asset delivery; readers need access to referenced assets. Use site for a work history and index for a collection.')
    p.add_argument('--repo', required=True, type=Path, help='Path to the source Git repository.')
    p.add_argument('--revision', required=True, help='Full exact commit to render.')
    p.add_argument('--output', required=True, type=Path, help='New destination for the edition view.')
    p.add_argument('--site-origin', type=normalize_site_origin, help='Optional deployed HTTP(S) origin for link classification')
    trust = p.add_mutually_exclusive_group(required=True)
    trust.add_argument('--trusted-gpg-fingerprint', action='append', default=[], help='Externally trusted GPG fingerprint; repeat for multiple trusted signers.')
    trust.add_argument('--ssh-allowed-signers', type=Path, help='External SSH allowed-signers policy file.')
    trust.add_argument('--unsigned-preview', action='store_true', help='Render explicitly unverified draft source, never public publication.')
    return p


def site(prog=None):
    parser = ArgumentParser(prog=prog, description='Derive a script-free edition directory from one independently verified work.', epilog='Use a complete source Git repository and an explicit independently trusted publication history. Supply Git, pinned Pandoc and external signer policy. The build verifies source history; public asset delivery is checked separately. Output is a new directory; use a separately retained catalog to establish continuity.')
    parser.add_argument('--repo', required=True, type=Path, help='Path to the source Git repository.')
    parser.add_argument('--ref', default=PUBLICATION_REF, help='Publication history ref to inspect.')
    parser.add_argument('--output', required=True, type=Path, help='New destination for the verified site.')
    parser.add_argument('--site-origin', type=normalize_site_origin, help='Optional deployed HTTP(S) origin for link classification')
    parser.add_argument('--previous-catalog', type=Path, help='Previously retained catalog for continuity checks.')
    trust = parser.add_mutually_exclusive_group(required=True)
    trust.add_argument('--trusted-gpg-fingerprint', action='append', default=[], help='Externally trusted GPG fingerprint; repeat for multiple trusted signers.')
    trust.add_argument('--ssh-allowed-signers', type=Path, help='External SSH allowed-signers policy file.')
    return parser


def update(prog=None):
    parser = ArgumentParser(prog=prog, description='One periodic update: fetch, verify, derive, reuse views, atomically switch site.\n\nNo scheduler is installed. No source checkout, publication, DOI record or\nremote branch is changed. Only an operator-selected local fetch ref is updated.\nServe OUTPUT/current; never serve the private cache or generation parent.\n', epilog='Use a complete local source repository with a configured remote/ref unless --no-fetch selects an independently refreshed local history. Supply Git, pinned Pandoc, independent publisher trust and reachable public dependencies. If no explicit trust flags, use TRUSTED_GPG_FINGERPRINT or SSH_ALLOWED_SIGNERS (default external file ~/.config/guavajam/allowed_signers). The output is a managed root; serve only current, not private caches.')
    parser.add_argument('--repo', type=Path, required=True, help='Path to the source Git repository.')
    parser.add_argument('--output', type=Path, default=Path('.build/site'), help='Managed root for cached and currently selected site generations.')
    parser.add_argument('--site-origin', type=normalize_site_origin, help='Optional deployed HTTP(S) origin for link classification')
    parser.add_argument('--ref', default=PUBLICATION_REF, help='Publication history ref to update.')
    parser.add_argument('--remote', default='origin', help='Remote supplying the selected ref.')
    parser.add_argument('--no-fetch', action='store_true', help='read the selected local branch, e.g. an independently refreshed mirror')
    parser.add_argument('--rebuild', action='store_true', help='requalify views without using the private render cache')
    trust = parser.add_mutually_exclusive_group()
    trust.add_argument('--trusted-gpg-fingerprint', action='append', default=[], help='Externally trusted GPG fingerprint; repeat for multiple trusted signers.')
    trust.add_argument('--ssh-allowed-signers', type=Path, help='External SSH allowed-signers policy file.')
    return parser


def service(prog=None):
    parser = ArgumentParser(prog=prog, description='Environment-configured collection view service with independent publisher trust.')
    parser.add_argument('--once', action='store_true')
    parser.add_argument('--health', action='store_true')
    return parser


def preview_service(prog=None):
    parser = ArgumentParser(prog=prog, description='Host an authenticated private preview of an operator-selected local Git branch.\n\nSource and storage are read-only. Candidate programs, hooks and build files never run.\nThe operator owns the checkout, selection, TLS ingress and a mode-0600 session key.\n')
    parser.add_argument('--health', action='store_true')
    return parser
