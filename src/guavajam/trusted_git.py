"""Use caller-installed verification tools, never programs selected by a source repository."""
from pathlib import Path
import os
import shutil
import re
import subprocess
from .asset_policy import AssetError
from .contracts.publication import OBLIGATIONS
from .contracts.source import OBLIGATIONS as SOURCE_OBLIGATIONS


def verifier_arguments(repo,format):
    programs=dict(OBLIGATIONS['publication.verifier-invocation'].parameter('programs'))
    if format not in programs:raise AssetError('unsupported signature verification format')
    name=programs[format]
    located=shutil.which(name)
    if not located:raise AssetError('required signature verifier is not installed: '+name)
    program=Path(located).resolve()
    if program.is_relative_to(Path(repo).resolve()):raise AssetError('signature verifier cannot come from the source repository')
    if format=='openpgp':return ['-c','gpg.format=openpgp','-c','gpg.program='+str(program),'-c','gpg.openpgp.program='+str(program)]
    return ['-c','gpg.format=ssh','-c','gpg.ssh.program='+str(program),'-c','gpg.minTrustLevel='+OBLIGATIONS['publication.verifier-invocation'].parameter('ssh_minimum_trust')]


def verify_signature(repo, revision, *, fingerprints=(), allowed_signers=None):
    """Verify one immutable commit using exactly one independent trust policy."""
    repo = Path(repo).resolve()
    fingerprint_pattern = OBLIGATIONS['publication.signature-policy'].parameter('fingerprint_pattern')
    if not isinstance(revision, str) or not re.fullmatch(SOURCE_OBLIGATIONS['source.snapshot-boundary'].parameter('object_identity_pattern'), revision):
        raise AssetError('signature verification requires a full lowercase commit SHA-1')
    if bool(fingerprints) == bool(allowed_signers):
        raise AssetError('provide exactly one independent external GPG or SSH trust policy')
    if fingerprints:
        trusted = {value.upper() for value in fingerprints}
        if any(not re.fullmatch(fingerprint_pattern, value) for value in trusted):
            raise AssetError('use full trusted GPG fingerprints')
        command = ['git', '--no-replace-objects', *verifier_arguments(repo, 'openpgp'),
                   'verify-commit', '--raw', revision]
    else:
        path = Path(allowed_signers).expanduser().resolve(strict=True)
        if path.is_relative_to(repo) or not path.is_file() or path.stat().st_size > OBLIGATIONS['publication.signature-policy'].parameter('maximum_policy_bytes'):
            raise AssetError('SSH allowed signers must be an external bounded authority file outside the publication repository')
        command = ['git', '--no-replace-objects', *verifier_arguments(repo, 'ssh'),
                   '-c', 'gpg.ssh.allowedSignersFile=' + str(path), 'verify-commit', revision]
    maximum_output_bytes = OBLIGATIONS['publication.verifier-invocation'].parameter('maximum_output_bytes')
    try:
        result = subprocess.run(command, cwd=repo, capture_output=True, timeout=OBLIGATIONS['publication.verifier-invocation'].parameter('timeout_seconds'), check=False,
                                env={**os.environ, 'GIT_GRAFT_FILE': os.devnull})
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AssetError('signature verification unavailable') from exc
    if result.returncode or len(result.stdout) > maximum_output_bytes or len(result.stderr) > maximum_output_bytes:
        raise AssetError('untrusted, invalid or unauthorized commit signature')
    if fingerprints:
        matches = re.findall(rb'^\[GNUPG:\] VALIDSIG ('+fingerprint_pattern.encode('ascii')+rb')\b', result.stderr, re.M|re.I)
        if len(matches) != 1 or matches[0].decode('ascii').upper() not in trusted:
            raise AssetError('untrusted signing fingerprint is not in the independent trust policy')
        return matches[0].decode('ascii').upper()
    return OBLIGATIONS['publication.verifier-invocation'].parameter('ssh_signer_marker')
