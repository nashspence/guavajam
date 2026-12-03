# cell resume-shell
bash --noprofile --norc
# cell resume-input-1
read -r -p 'Existing setup directory (absolute path): ' SETUP
# cell resume-input-2
read -r -p 'Exact reviewed software commit SHA: ' CODE
# cell resume-input-3
SOFTWARE="$SETUP/guavajam"
# cell resume-input-4
cd "$SOFTWARE"
# cell resume-input-5
git rev-parse HEAD
# cell resume-env-1
export MISE_DATA_DIR="$SETUP/mise/data"
# cell resume-env-2
export MISE_CONFIG_DIR="$SETUP/mise/config"
# cell resume-env-3
export MISE_CACHE_DIR="$SETUP/mise/cache"
# cell resume-env-4
export MISE_STATE_DIR="$SETUP/mise/state"
# cell resume-env-5
export MISE_DISABLE_TOOLS=node
# cell resume-env-6
export CODE SOFTWARE SETUP
# cell resume-env-7
export PATH="$SETUP/bin:$SOFTWARE/.venv/bin:$PATH"
# cell resume-env-8
mise exec -- bash --noprofile --norc
# cell optional-cwd
cd "$SOFTWARE"
# cell generator-command
mise exec -- uv sync --locked --package guavajam \
  --package a-guavajam-static-website-generator --no-dev
# cell generator-check-1
command -v a-guavajam-static-website-generator
# cell generator-check-2
a-guavajam-static-website-generator site --help
# cell extractor-command
mise exec -- uv sync --locked --package guavajam \
  --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
# cell extractor-check-1
command -v a-chatgpt-conversation-archive-gfm-extractor
# cell extractor-check-2
a-chatgpt-conversation-archive-gfm-extractor --help
# cell both-command
mise exec -- uv sync --locked --package guavajam \
  --package a-guavajam-static-website-generator \
  --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
# cell both-check-1
command -v a-guavajam-static-website-generator
# cell both-check-2
command -v a-chatgpt-conversation-archive-gfm-extractor
