# cell resume-shell
bash --noprofile --norc
# cell resume-input
set -e -o pipefail
read -r -p 'Existing setup directory (absolute path): ' SETUP
read -r -p 'Exact reviewed software commit SHA: ' CODE
SOFTWARE="$SETUP/guavajam"
cd "$SOFTWARE"
[[ "$(git rev-parse HEAD)" == "$CODE" ]]
# cell resume-env
export MISE_DATA_DIR="$SETUP/mise/data"
export MISE_CONFIG_DIR="$SETUP/mise/config"
export MISE_CACHE_DIR="$SETUP/mise/cache"
export MISE_STATE_DIR="$SETUP/mise/state"
export MISE_DISABLE_TOOLS=node
export CODE SOFTWARE SETUP
export PATH="$SETUP/bin:$SOFTWARE/.venv/bin:$PATH"
mise exec -- bash --noprofile --norc
# cell optional-cwd
cd "$SOFTWARE"
# cell generator-command
mise exec -- uv sync --locked --package guavajam \
  --package a-guavajam-static-website-generator --no-dev
# cell generator-check
command -v a-guavajam-static-website-generator
a-guavajam-static-website-generator site --help
# cell extractor-command
mise exec -- uv sync --locked --package guavajam \
  --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
# cell extractor-check
command -v a-chatgpt-conversation-archive-gfm-extractor
a-chatgpt-conversation-archive-gfm-extractor --help
# cell both-command
mise exec -- uv sync --locked --package guavajam \
  --package a-guavajam-static-website-generator \
  --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
# cell both-check
command -v a-guavajam-static-website-generator
command -v a-chatgpt-conversation-archive-gfm-extractor
