# Common Syndrome tasks. Run `make help` for the list.
PY ?= .venv/bin/python
NETUID ?= 745
NETWORK ?= test
WALLET ?= validator

.DEFAULT_GOAL := help
.PHONY: help install install-chain test lint format headroom simulate simulate-quick localnet \
        train-lite train-open train-cnn validator testnet-deploy site deploy-site video clean

help:  ## Show this help
	@awk 'BEGIN{FS=":.*## "} /^[a-zA-Z_-]+:.*## /{printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install:  ## Create .venv and install pinned dependencies plus dev tools
	python3 -m venv .venv
	$(PY) -m pip install -r requirements.txt pytest ruff

install-chain: install  ## Also install the Bittensor SDK (needed for testnet/mainnet)
	$(PY) -m pip install "bittensor==11.3.11" bittensor-cli

test:  ## Run the full test suite (unit + integration)
	$(PY) -m pytest -q

lint:  ## Lint with ruff
	$(PY) -m ruff check syndrome neurons scripts tests

format:  ## Auto-fix lint issues (imports, style)
	$(PY) -m ruff check --fix syndrome neurons scripts tests

headroom:  ## Reproduce the decoder headroom table
	$(PY) scripts/research/headroom.py

simulate-quick:  ## Full local subnet, small models (~1 min)
	$(PY) scripts/research/simulate.py --quick

simulate:  ## Full local subnet with properly trained models (~5-10 min)
	$(PY) scripts/research/simulate.py

localnet:  ## Deploy on a local subtensor chain (needs Docker; see docs/DEPLOY.md)
	$(PY) scripts/deploy/localnet_demo.py

train-lite:  ## Train a lite-budget sc-d3 decoder
	$(PY) scripts/training/train_mlp.py --task sc-d3 --hidden 48 48 --out runs/d3-lite.onnx

train-open:  ## Train an open-budget sc-d3 decoder
	$(PY) scripts/training/train_mlp.py --task sc-d3 --hidden 256 256 --out runs/d3-open.onnx

train-cnn:  ## Train the 3D-CNN sc-d5 decoder (needs PyTorch, ~25 min CPU)
	$(PY) scripts/training/train_cnn.py --task sc-d5 --out runs/d5-cnn.onnx

validator:  ## Run a validator (NETUID, NETWORK, WALLET overridable)
	$(PY) neurons/validator.py --netuid $(NETUID) --network $(NETWORK) --wallet.name $(WALLET) --wallet.hotkey default

testnet-deploy:  ## Create/continue a testnet subnet with validator and miner (spends testnet TAO)
	bash scripts/deploy/testnet_deploy.sh

site:  ## Build the website into web/ from the validator's latest reports
	$(PY) scripts/media/build_site.py

deploy-site: site  ## Build and deploy the website to Vercel
	cd web && vercel deploy --prod --yes

video:  ## Re-render the demo video from the last localnet run (needs node + Chrome)
	PW_CHANNEL=chrome $(PY) scripts/media/make_demo_video.py

clean:  ## Remove caches (keeps runs/ and trained models)
	find . -name __pycache__ -prune -exec rm -rf {} + ; rm -rf .pytest_cache .ruff_cache
