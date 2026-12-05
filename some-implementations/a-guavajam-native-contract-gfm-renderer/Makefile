.DEFAULT_GOAL := help
PYTHON ?= mise exec -- uv run --locked --package a-guavajam-native-contract-gfm-renderer python
.PHONY: help render test build
help:
	@echo 'render INPUT=record.json OUTPUT=new-directory; test; build'
render:
	@$(PYTHON) -m a_guavajam_native_contract_gfm_renderer --input "${INPUT:?Set INPUT}" --output "${OUTPUT:?Set OUTPUT}"
test:
	@$(PYTHON) ../../tools/run_tests.py a-guavajam-native-contract-gfm-renderer
build:
	mise exec -- uv build --package a-guavajam-native-contract-gfm-renderer
