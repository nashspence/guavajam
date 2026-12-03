# cell workspace
set -eu
umask 077
LAB=$(mktemp -d)
printf '%s\n' "$LAB"
# cell identity
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME="Example Author" GIT_AUTHOR_EMAIL=author@example.invalid
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
# cell settings
WORK="$LAB/field-notes"
cat > "$LAB/work.env" <<EOF
GUAVAJAM_REPO=example/field-notes
GUAVAJAM_TITLE=Field Notes
GUAVAJAM_AUTHOR=Example Author
GUAVAJAM_LANGUAGE=en
GUAVAJAM_RIGHTS=all-rights-reserved
GUAVAJAM_TOOL_REF=$CODE
EOF
# cell initialize
guavajam init work --env "$LAB/work.env" --output "$WORK" --local
# cell enter
cd "$WORK"
git branch --show-current
# cell manuscript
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
# cell stage
git add content
git ls-files content
# cell validate
guavajam validate-sources
# cell draft
git switch -c draft
git commit --no-gpg-sign -m "Record the observation"
# cell draft-id
DRAFT=$(git rev-parse HEAD)
printf '%s\n' "$DRAFT"
# cell prepare
guavajam publication-prepare --revision "$DRAFT"
# cell key
ssh-keygen -q -t ed25519 -N '' -f "$LAB/publisher"
# cell signing-config
git config --local gpg.format ssh
git config --local user.signingkey "$LAB/publisher"
# cell sign
git commit --amend -S -m "Publish the observation"
REV=$(git rev-parse HEAD)
printf '%s\n' "$REV"
# cell accept
git branch guavajam "$REV"
git switch guavajam
# cell reader
READER="$LAB/reader"
git clone --no-local --single-branch --branch guavajam --no-tags "$WORK" "$READER"
# cell policy
SIGNERS="$LAB/allowed-signers"
printf 'publisher namespaces="git" %s\n' "$(cat "$LAB/publisher.pub")" > "$SIGNERS"
# cell verify
guavajam publication-check --repo "$READER" --revision "$REV" \
  --ssh-allowed-signers "$SIGNERS" --anchor observation --offline > "$LAB/citation.json"
# cell citation
cat "$LAB/citation.json"
# cell catalog
CATALOG="$LAB/accepted.json"
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
# cell first-catalog
cat "$CATALOG"
# cell edit
cd "$WORK"
printf '\nThe observation was made from the shore.\n' >> content/manuscript.md
# cell revalidate
git add content
guavajam validate-sources
# cell revision
git commit -S -m "Clarify the observation"
NEXT=$(git rev-parse HEAD)
printf '%s\n' "$NEXT"
# cell fetch
git -C "$READER" fetch origin refs/heads/guavajam:refs/remotes/origin/guavajam
# cell update-catalog
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
# cell updated-catalog
cat "$CATALOG"
# cell retain-copy
cp "$CATALOG" "$LAB/retained-copy.json"
# cell rollback
if guavajam catalog-export --repo "$READER" --ref "$REV" \
    --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"; then
  echo "Unexpected acceptance of an earlier history" >&2
  exit 1
fi
# cell unchanged
cmp "$CATALOG" "$LAB/retained-copy.json"
printf '%s\n' 'Rollback refused; checkpoint unchanged.'
