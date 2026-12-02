# cell setup
set -eu
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
LAB=$(mktemp -d)
WORK="$LAB/field-notes"
READER="$LAB/reader"
SIGNERS="$LAB/allowed-signers"
CATALOG="$LAB/accepted.json"
export GIT_AUTHOR_NAME="Example Author" GIT_AUTHOR_EMAIL=author@example.invalid
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
# cell initialize
umask 077
cat > "$LAB/work.env" <<EOF
GUAVAJAM_REPO=example/field-notes
GUAVAJAM_TITLE=Field Notes
GUAVAJAM_AUTHOR=Example Author
GUAVAJAM_LANGUAGE=en
GUAVAJAM_RIGHTS=all-rights-reserved
GUAVAJAM_TOOL_REF=$CODE
EOF
guavajam init work --env "$LAB/work.env" --output "$WORK" --local
cd "$WORK"
# cell write
cat > content/manuscript.md <<'EOF'
---
schema: guavajam.work.v1
title: Field Notes
author: Example Author
language: en
rights: all-rights-reserved
---

<a id="observation"></a>
## Observation

The tide was low.
EOF
git add content
guavajam validate-sources
git switch -c draft
git commit --no-gpg-sign -m "Record the observation"
DRAFT=$(git rev-parse HEAD)
guavajam publication-prepare --revision "$DRAFT"
# cell accept
ssh-keygen -q -t ed25519 -N '' -f "$LAB/publisher"
git config --local gpg.format ssh
git config --local user.signingkey "$LAB/publisher"
git commit --amend -S -m "Publish the observation"
REV=$(git rev-parse HEAD)
git branch guavajam "$REV"
git switch guavajam
# cell verify
printf 'publisher namespaces="git" %s\n' "$(cat "$LAB/publisher.pub")" > "$SIGNERS"
git clone --no-local --single-branch --branch guavajam --no-tags "$WORK" "$READER"
guavajam publication-check --repo "$READER" --revision "$REV" \
  --ssh-allowed-signers "$SIGNERS" --anchor observation --offline > "$LAB/citation.json"
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
# cell revise
cd "$WORK"
printf '\nThe observation was made from the shore.\n' >> content/manuscript.md
git add content
guavajam validate-sources
git commit -S -m "Clarify the observation"
NEXT=$(git rev-parse HEAD)
git -C "$READER" fetch origin refs/heads/guavajam:refs/remotes/origin/guavajam
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
# cell continuity
cp "$CATALOG" "$LAB/retained-copy.json"
if guavajam catalog-export --repo "$READER" --ref "$REV" \
    --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"; then
  echo "Unexpected acceptance of an earlier history" >&2
  exit 1
fi
cmp "$CATALOG" "$LAB/retained-copy.json"
python - "$CATALOG" "$REV" "$NEXT" "$LAB/citation.json" <<'PY'
import json, sys
from pathlib import Path
catalog = json.loads(Path(sys.argv[1]).read_text())
assert [e["revision"] for e in catalog["editions"]] == sys.argv[2:4]
assert catalog["tip"] == sys.argv[3]
citation = json.loads(Path(sys.argv[4]).read_text())
assert citation["citation"]["revision"] == sys.argv[2]
assert citation["citation"]["anchor"] == "observation"
assert citation["assets_verified"] is False
print("Two editions retained; rollback refused; checkpoint unchanged.")
PY
