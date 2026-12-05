# cell workspace-1
umask 077
# cell workspace-2
LAB=$(mktemp -d)
# cell workspace-3
printf '%s\n' "$LAB"
# cell identity-1
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
# cell identity-2
export GIT_AUTHOR_NAME="Example Author" GIT_AUTHOR_EMAIL=author@example.invalid
# cell identity-3
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
# cell settings-1
WORK="$LAB/field-notes"
# cell settings-2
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
# cell enter-1
cd "$WORK"
# cell enter-2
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
# cell stage-1
git add content
# cell stage-2
git ls-files content
# cell validate
guavajam validate-sources
# cell draft-1
git switch -c draft
# cell draft-2
git commit --no-gpg-sign -m "Record the observation"
# cell draft-id-1
DRAFT=$(git rev-parse HEAD)
# cell draft-id-2
printf '%s\n' "$DRAFT"
# cell prepare
guavajam publication-prepare --revision "$DRAFT"
# cell key
ssh-keygen -q -t ed25519 -N '' -f "$LAB/publisher"
# cell signing-config-1
git config --local gpg.format ssh
# cell signing-config-2
git config --local user.signingkey "$LAB/publisher"
# cell sign-1
git commit --amend -S -m "Publish the observation"
# cell sign-2
REV=$(git rev-parse HEAD)
# cell sign-3
printf '%s\n' "$REV"
# cell accept-1
git branch guavajam "$REV"
# cell accept-2
git switch guavajam
# cell reader-1
READER="$LAB/reader"
# cell reader-2
git clone --no-local --single-branch --branch guavajam --no-tags "$WORK" "$READER"
# cell policy-1
SIGNERS="$LAB/allowed-signers"
# cell policy-2
printf 'publisher namespaces="git" %s\n' "$(cat "$LAB/publisher.pub")" > "$SIGNERS"
# cell verify-command
guavajam publication-check --repo "$READER" --revision "$REV" \
  --ssh-allowed-signers "$SIGNERS" --anchor observation --offline > "$LAB/citation.json"
# cell citation
cat "$LAB/citation.json"
# cell catalog-1
CATALOG="$LAB/accepted.json"
# cell catalog-2
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
# cell first-catalog
cat "$CATALOG"
# cell edit-1
cd "$WORK"
# cell edit-2
printf '\nThe observation was made from the shore.\n' >> content/manuscript.md
# cell revalidate-1
git add content
# cell revalidate-2
guavajam validate-sources
# cell revision-1
git commit -S -m "Clarify the observation"
# cell revision-2
NEXT=$(git rev-parse HEAD)
# cell revision-3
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
guavajam catalog-export --repo "$READER" --ref "$REV" \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
# cell unchanged
cmp "$CATALOG" "$LAB/retained-copy.json"
