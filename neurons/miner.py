"""Syndrome miner: publish your decoder models. There is no server to run.

1. Train or build an ONNX model per task (see scripts/training/train_mlp.py).
2. Choose the public URLs (for example a Hugging Face repo) and run this script. It
   writes a manifest, then prints (or commits) the on-chain string.
3. Only after committing, upload the .onnx files and the manifest to those URLs. Once
   a file is public anyone can commit its hash, and the earliest commitment owns it.

    python neurons/miner.py \
        --model sc-d3=https://huggingface.co/you/syndrome/resolve/main/d3.onnx:runs/d3.onnx \
        --manifest-out runs/manifest.json \
        --manifest-url https://huggingface.co/you/syndrome/resolve/main/manifest.json \
        --netuid <NETUID> --network test --wallet.name miner --wallet.hotkey default

Upload everything to its URL before the next epoch boundary, or that epoch skips you.
Without --netuid, the script prints the commitment string and commits nothing.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from syndrome.core.tasks import TASKS  # noqa: E402
from syndrome.network.protocol import Commitment, write_manifest  # noqa: E402
from syndrome.validation.guard import inspect_model  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", action="append", required=True,
                    help="TASK=PUBLIC_URL:LOCAL_PATH (repeat per task)")
    ap.add_argument("--manifest-out", required=True)
    ap.add_argument("--manifest-url", required=True)
    ap.add_argument("--netuid", type=int)
    ap.add_argument("--network", default="test")
    ap.add_argument("--wallet.name", dest="wallet_name", default="default")
    ap.add_argument("--wallet.hotkey", dest="wallet_hotkey", default="default")
    ap.add_argument("--no-check", action="store_true",
                    help="skip the local guard (only for testing that validators reject bad models)")
    a = ap.parse_args()

    models = {}
    for spec in a.model:
        task_id, rest = spec.split("=", 1)
        url, local = rest.rsplit(":", 1)
        if task_id not in TASKS:
            raise SystemExit(f"unknown task {task_id}; choose from {list(TASKS)}")
        if a.no_check:
            print(f"{task_id}: local checks skipped")
        else:
            info = inspect_model(local, TASKS[task_id])  # fail fast with the validator's own checks
            print(f"{task_id}: ok, {info.num_params} params, {info.macs_per_shot} MACs/shot, "
                  f"sha256 {info.sha256[:12]}")
        models[task_id] = (url, local)

    path, sha = write_manifest(models, a.manifest_out)
    commitment = Commitment(a.manifest_url, sha).encode()
    print(f"manifest written to {path}\ncommitment: {commitment}")

    if a.netuid is None:
        print("No --netuid given: nothing committed.")
        return
    from syndrome.network.chain import Chain  # noqa: PLC0415

    Chain(a.network, a.netuid).commit(a.wallet_name, a.wallet_hotkey, commitment)
    print(f"committed on netuid {a.netuid} ({a.network})")


if __name__ == "__main__":
    main()
