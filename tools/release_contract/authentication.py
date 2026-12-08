"""Authenticate exact retained statement bytes with independently supplied release trust."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from guavajam.contracts.encoding import canonical,decode,digest

NAMESPACE = "guavajam-release-v1"
MAX_RECORD_BYTES = 16 * 1024 * 1024
MAX_SIGNATURE_BYTES = 8192
MAX_POLICY_BYTES = 65536


class AuthenticationError(ValueError):
    pass


def sha256(value):
    if type(value) is not str or re.fullmatch(r"[0-9a-f]{64}",value) is None:
        raise AuthenticationError("an independently selected exact SHA-256 digest is required")
    return value


def regular(path,maximum):
    path=Path(path).expanduser().absolute()
    if path.resolve() != path or not path.is_file() or path.is_symlink():
        raise AuthenticationError("authentication input requires a canonical regular file")
    with path.open("rb") as stream:
        raw=stream.read(maximum + 1)
    if not raw or len(raw)>maximum:
        raise AuthenticationError("authentication input exceeds its finite byte profile")
    return path,raw


@dataclass(frozen=True)
class Authenticated:
    raw: bytes
    sha256: str

    def value(self):
        return decode(self.raw,maximum=MAX_RECORD_BYTES)


def verify(path,signature,*,expected_sha256,allowed_signers,principal,candidate_root,excluded_roots=()):
    """The caller selects trust and digest; candidate bytes select neither."""
    expected_sha256=sha256(expected_sha256)
    root=Path(candidate_root).expanduser().resolve(strict=True)
    if not root.is_dir() or not isinstance(excluded_roots,(tuple,list)) or len(excluded_roots)>8:
        raise AuthenticationError("bounded external candidate custody roots are required")
    blocked=(root,Path(__file__).resolve().parents[2],*(Path(p).resolve(strict=True) for p in excluded_roots))
    path,raw=regular(path,MAX_RECORD_BYTES)
    if not path.is_relative_to(root) or digest(raw)!=expected_sha256:
        raise AuthenticationError("retained statement differs from the selected immutable identity")
    try:
        decode(raw,maximum=MAX_RECORD_BYTES)
    except ValueError as exc:
        raise AuthenticationError("statement is not canonical native JSON") from exc
    signature,_=regular(signature,MAX_SIGNATURE_BYTES)
    policy,_=regular(allowed_signers,MAX_POLICY_BYTES)
    if any(policy.is_relative_to(directory) for directory in blocked):
        raise AuthenticationError("candidate-supplied signer policy cannot authorize its own statement")
    if type(principal) is not str or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.@+-]{0,127}",principal) is None:
        raise AuthenticationError("an independent bounded release principal is required")
    located=shutil.which("ssh-keygen")
    if not located:
        raise AuthenticationError("release signature verifier is unavailable")
    program=Path(located).resolve()
    if any(program.is_relative_to(directory) for directory in blocked):
        raise AuthenticationError("signature verifier cannot come from the candidate")
    command=[str(program),"-Y","verify","-f",str(policy),"-I",principal,
             "-n",NAMESPACE,"-s",str(signature)]
    try:
        with tempfile.TemporaryFile() as output,tempfile.TemporaryFile() as errors:
            result=subprocess.run(command,input=raw,stdout=output,stderr=errors,timeout=30,
                                  env={**os.environ,"SSH_ASKPASS_REQUIRE":"never"},check=False)
            if result.returncode or output.tell()>MAX_POLICY_BYTES or errors.tell()>MAX_POLICY_BYTES:
                raise AuthenticationError("untrusted, invalid or unauthorized release statement signature")
    except (OSError,subprocess.TimeoutExpired) as exc:
        raise AuthenticationError("release signature verification was unavailable") from exc
    return Authenticated(raw,expected_sha256)
