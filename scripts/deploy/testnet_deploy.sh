#!/usr/bin/env bash
# Deploy Syndrome on the Bittensor testnet: subnet, validator, one miner, models hosted on GitHub.
#
#   bash scripts/deploy/testnet_deploy.sh            # create a new subnet
#   NETUID=123 bash scripts/deploy/testnet_deploy.sh # continue on a subnet you already created
#
# Needs testnet TAO on the `owner` wallet (subnet creation, about τ1) and on `validator`
# (registration plus stake). btcli shows every cost and asks before it spends anything.
# Models are hosted in this public GitHub repo, so no Hugging Face account is needed: the
# miner commits on chain FIRST, then pushes the files (the earliest commitment owns a model).
set -euo pipefail
cd "$(dirname "$0")/../.."

NET=${NET:-test}
BTCLI=${BTCLI:-.venv/bin/btcli}
PY=${PY:-.venv/bin/python}
OWNER=${OWNER:-owner}
VALIDATOR=${VALIDATOR:-validator}
MINER=${MINER:-miner1}
VALIDATOR_STAKE=${VALIDATOR_STAKE:-1}
MODELS=${MODELS:-runs/simulation/miners/open}   # trained by scripts/research/simulate.py
REMOTE=$(git remote get-url origin | sed -E 's#(git@github.com:|https://github.com/)##; s#\.git$##')
BRANCH=$(git rev-parse --abbrev-ref HEAD)
HOST_DIR=deploy/$MINER
RAW=https://raw.githubusercontent.com/$REMOTE/refs/heads/$BRANCH/$HOST_DIR

step() { printf '\n==> %s\n' "$*"; }
ss58() { python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['ss58Address'])" "$HOME/.bittensor/wallets/$1/hotkeys/defaultpub.txt"; }
retry() {  # the chain refuses owner changes during its protected weights window: wait it out
  for _ in $(seq 1 60); do "$@" && return 0; echo "  (not allowed yet, retrying in 30 s)"; sleep 30; done; return 1; }

step "balances on $NET"
$BTCLI wallet balance --all --empty --network "$NET"
$BTCLI subnets create-cost --network "$NET"

if [ -z "${NETUID:-}" ]; then
  step "owner creates the subnet (btcli asks you to confirm the cost)"
  $BTCLI subnets create --wallet "$OWNER" --network "$NET"
  read -r -p "Enter the netuid btcli just printed: " NETUID
fi
echo "NETUID=$NETUID" > deploy/testnet.env
echo "  netuid $NETUID saved to deploy/testnet.env"

step "start emissions and use plain weights"
retry $BTCLI hparams start --netuid "$NETUID" --wallet "$OWNER" --network "$NET"
retry $BTCLI hparams set --netuid "$NETUID" --name commit_reveal_weights_enabled --value false \
  --wallet "$OWNER" --network "$NET"

step "register validator and miner"
$BTCLI subnets register --netuid "$NETUID" --wallet "$VALIDATOR" --network "$NET"
$BTCLI subnets register --netuid "$NETUID" --wallet "$MINER" --network "$NET"

step "stake τ$VALIDATOR_STAKE on the validator for a permit"
$BTCLI stake add --netuid "$NETUID" --hotkey "$(ss58 "$VALIDATOR")" --amount-tao "$VALIDATOR_STAKE" \
  --wallet "$VALIDATOR" --network "$NET"

step "miner commits on chain first (hashes only), then publishes the files"
mkdir -p "$HOST_DIR"
args=()
for f in "$MODELS"/*.onnx; do
  task=$(basename "$f" .onnx)
  cp "$f" "$HOST_DIR/$task.onnx"
  args+=(--model "$task=$RAW/$task.onnx:$HOST_DIR/$task.onnx")
done
$PY neurons/miner.py "${args[@]}" --manifest-out "$HOST_DIR/manifest.json" --manifest-url "$RAW/manifest.json" \
  --netuid "$NETUID" --network "$NET" --wallet.name "$MINER" --wallet.hotkey default
git add "$HOST_DIR" deploy/testnet.env
git commit -q -m "Testnet deploy: publish $MINER models for netuid $NETUID"
git push -q origin HEAD
echo "  published at $RAW/manifest.json"

step "validator: evaluating every epoch (leave this running; Ctrl-C stops it)"
exec $PY neurons/validator.py --netuid "$NETUID" --network "$NET" \
  --wallet.name "$VALIDATOR" --wallet.hotkey default
