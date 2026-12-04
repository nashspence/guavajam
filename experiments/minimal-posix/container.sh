#!/bin/sh
set -eu
# The mounted output contains only public synthetic records; return it to the runner.
trap 'status=$?; trap - 0; chmod -R a+rX /record; exit "$status"' 0
dpkg-query -W -f='${Package}\t${Version}\n' > /record/base-packages.tsv
cat /etc/os-release > /record/os-release
uname -m > /record/architecture
readlink -f /bin/sh > /record/shell
test "$(readlink -f /bin/sh)" = /usr/bin/dash || test "$(readlink -f /bin/sh)" = /bin/dash
for tool in git mise curl minisign uv pandoc ssh-keygen python3 node; do
    if command -v "$tool"; then printf 'Unexpected installed tool: %s\n' "$tool" >&2; exit 1; fi
    printf 'Initially absent: %s\n' "$tool"
done
apt-get update
apt-get install --yes --no-install-recommends sudo
useradd -m -s /bin/sh reader
printf 'reader ALL=(ALL) NOPASSWD: ALL\n' > /etc/sudoers.d/reader
chmod 0440 /etc/sudoers.d/reader
chown -R reader:reader /record
printf '%s\n' "$CODE" > /record/install-choose-code.stdin
chown reader:reader /record/install-choose-code.stdin
runuser -u reader -- env -i HOME=/home/reader USER=reader LOGNAME=reader PATH=/usr/local/bin:/usr/bin:/bin sh /review/install.sh
dpkg-query -W -f='${Package}\t${Version}\n' > /record/final-packages.tsv
