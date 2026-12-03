# cell open-shell
bash --noprofile --norc
# cell preflight
cat /etc/os-release
uname -m
# cell failure-mode
set -e -o pipefail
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
[[ "$CODE" =~ ^[0-9a-f]{40}$ ]]
# cell setup-directory
umask 077
SETUP=$(mktemp -d "$HOME/guavajam-setup.XXXXXX")
printf '%s\n' "$SETUP"
# cell clone-code
SOFTWARE="$SETUP/guavajam"
git clone https://github.com/nashspence/guavajam.git "$SOFTWARE"
# cell checkout-code
cd "$SOFTWARE"
git checkout --detach "$CODE"
# cell check-code
git rev-parse HEAD
[[ "$(git rev-parse HEAD)" == "$CODE" ]]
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
# cell mise-location
mkdir "$SETUP/download" "$SETUP/bin"
cd "$SETUP/download"
MISE_RELEASE=https://github.com/jdx/mise/releases/download/v2026.11.0
MISE_ASSET=mise-v2026.11.0-linux-x64
# cell mise-download
curl --fail --location --remote-name "$MISE_RELEASE/$MISE_ASSET"
curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt"
curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt.minisig"
# cell mise-signature
minisign -Vm SHASUMS256.txt \
  -P RWTC3g8W3z4RZK3V3qv7fa1QY4JEWyBtqIHW+85QlJpZc5yG+uNYNBSZ
# cell mise-checksum
sha256sum --check --ignore-missing SHASUMS256.txt
# cell mise-install
install -m 0755 "$MISE_ASSET" "$SETUP/bin/mise"
export PATH="$SETUP/bin:$PATH"
# cell mise-version
command -v mise
mise --version
# cell mise-state
export MISE_DATA_DIR="$SETUP/mise/data"
export MISE_CONFIG_DIR="$SETUP/mise/config"
export MISE_CACHE_DIR="$SETUP/mise/cache"
export MISE_STATE_DIR="$SETUP/mise/state"
# cell trust-config
cd "$SOFTWARE"
mise trust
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
# cell environment
export CODE SOFTWARE SETUP
export PATH="$SOFTWARE/.venv/bin:$PATH"
mise exec -- bash --noprofile --norc
# cell check-guavajam
python --version
uv --version
pandoc --version
command -v guavajam
guavajam --help
