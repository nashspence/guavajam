# cell open-shell
bash --noprofile --norc
# cell preflight-1
cat /etc/os-release
# cell preflight-2
uname -m
# cell apt-update
sudo apt-get update
# cell ca-install
sudo apt-get install --yes --no-install-recommends ca-certificates
# cell git-install
sudo apt-get install --yes --no-install-recommends git
# cell git-check
git --version
# cell choose-code
read -r -p 'Exact reviewed software commit SHA: ' CODE
# cell setup-directory-1
umask 077
# cell setup-directory-2
SETUP=$(mktemp -d "$HOME/guavajam-setup.XXXXXX")
# cell setup-directory-3
printf '%s\n' "$SETUP"
# cell clone-code-1
SOFTWARE="$SETUP/guavajam"
# cell clone-code-2
git clone https://github.com/nashspence/guavajam.git "$SOFTWARE"
# cell checkout-code-1
cd "$SOFTWARE"
# cell checkout-code-2
git checkout --detach "$CODE"
# cell check-code
git rev-parse HEAD
# cell read-pins
cat mise.toml
# cell curl-install
sudo apt-get install --yes --no-install-recommends curl
# cell curl-check
curl --version
# cell minisign-install
sudo apt-get install --yes --no-install-recommends minisign
# cell minisign-check
minisign -v
# cell mise-location-1
mkdir "$SETUP/download" "$SETUP/bin"
# cell mise-location-2
cd "$SETUP/download"
# cell mise-location-3
MISE_RELEASE=https://github.com/jdx/mise/releases/download/v2026.11.0
# cell mise-location-4
MISE_ASSET=mise-v2026.11.0-linux-x64
# cell mise-download-1
curl --fail --location --remote-name "$MISE_RELEASE/$MISE_ASSET"
# cell mise-download-2
curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt"
# cell mise-download-3
curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt.minisig"
# cell mise-signature
minisign -Vm SHASUMS256.txt \
  -P RWTC3g8W3z4RZK3V3qv7fa1QY4JEWyBtqIHW+85QlJpZc5yG+uNYNBSZ
# cell mise-checksum
sha256sum --check --ignore-missing SHASUMS256.txt
# cell mise-install-1
install -m 0755 "$MISE_ASSET" "$SETUP/bin/mise"
# cell mise-install-2
export PATH="$SETUP/bin:$PATH"
# cell mise-version-1
command -v mise
# cell mise-version-2
mise --version
# cell mise-state-1
export MISE_DATA_DIR="$SETUP/mise/data"
# cell mise-state-2
export MISE_CONFIG_DIR="$SETUP/mise/config"
# cell mise-state-3
export MISE_CACHE_DIR="$SETUP/mise/cache"
# cell mise-state-4
export MISE_STATE_DIR="$SETUP/mise/state"
# cell trust-config-1
cd "$SOFTWARE"
# cell trust-config-2
mise trust
# cell trust-config-3
export MISE_DISABLE_TOOLS=node
# cell python-install
mise install python
# cell python-where
mise where python
# cell uv-install
mise install uv
# cell uv-where
mise where uv
# cell pandoc-install
mise install pandoc
# cell pandoc-where
mise where pandoc
# cell install
mise exec -- uv sync --locked --package guavajam --no-dev
# cell ssh-install
sudo apt-get install --yes --no-install-recommends openssh-client
# cell ssh-check
command -v ssh-keygen
# cell environment-1
export CODE SOFTWARE SETUP
# cell environment-2
export PATH="$SOFTWARE/.venv/bin:$PATH"
# cell environment-3
mise exec -- bash --noprofile --norc
# cell check-guavajam-1
python --version
# cell check-guavajam-2
uv --version
# cell check-guavajam-3
pandoc --version
# cell check-guavajam-4
command -v guavajam
# cell check-guavajam-5
guavajam --help
