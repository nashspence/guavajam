#!/bin/bash
set -euo pipefail
echo "=== Provision only the declared OS/administrator baseline ==="
apt-get update
apt-get install --yes --no-install-recommends sudo
useradd -m -s /bin/bash reader
printf 'reader ALL=(ALL) NOPASSWD: ALL\n' > /etc/sudoers.d/reader
chmod 0440 /etc/sudoers.d/reader
for tool in git mise curl minisign uv pandoc ssh-keygen; do
  if command -v "$tool"; then
    echo "Unexpected preinstalled tool: $tool" >&2
    exit 1
  fi
  echo "Initially absent: $tool"
done
if command -v python3; then
  echo 'An OS Python is present; the exercise still selects its own pinned Python.'
else
  echo 'Initially absent: python3'
fi
echo "=== Execute as unprivileged reader from the declared baseline ==="
printf '%s\n' "$CODE" | runuser -u reader -- env -i \
  HOME=/home/reader USER=reader LOGNAME=reader PATH=/usr/local/bin:/usr/bin:/bin \
  bash --noprofile --norc /review/entry.sh
