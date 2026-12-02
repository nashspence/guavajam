#!/usr/bin/env python3
"""Prepare original bytes for validated image delivery or an opaque download."""
from .repository import repository_root
import argparse
import hashlib
import os
import stat
import sys
from pathlib import Path
from .asset_policy import AssetError, MAX_BYTES, MIME, load_policy, verify_bytes


def prepare_image(image):
    """Read bounded original bytes once, without following a final symlink."""
    descriptor = os.open(image, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise AssetError("asset must be a regular file, not a symlink or device")
        raw = stream.read(MAX_BYTES + 1)
    extension = image.suffix[1:].lower()
    # A claimed inline-image extension must validate; never fall back on failure.
    extension = extension if extension in MIME else 'bin'
    media_type = verify_bytes(raw, extension, MIME.get(extension, 'application/octet-stream'))
    key = f"sha256/{hashlib.sha256(raw).hexdigest()}.{extension}"
    return raw, key, media_type

def argument_parser(prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__, epilog="Run inside a work repository with content/asset-policy.json declaring the approved HTTPS origin. Supply a readable original file. This identifies bytes without uploading them or granting public access.")
    parser.add_argument("image", type=Path, help="Local source asset file.")
    return parser


def main():
    parser = argument_parser()
    args = parser.parse_args()
    try:
        policy = load_policy(repository_root())
        if policy is None:
            raise AssetError("no approved asset origin configured")
        raw, key, media_type = prepare_image(args.image)
    except (AssetError, OSError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1
    print("Object:", key)
    print("URL:", f"{policy.origin}/{key}")
    print("Content-Type:", media_type)
    print("Cache-Control: public, max-age=31536000, immutable")
    print("Bytes:", len(raw))
    return 0

if __name__ == "__main__":
    sys.exit(main())
