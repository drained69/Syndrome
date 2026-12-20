"""Shared fixtures: one trained reference model and one evaluation batch, built once per session."""

import pytest

from syndrome.core.data import derive_seed, generate
from syndrome.core.tasks import TASKS
from syndrome.decoders.mlp import export_mlp, train_mlp

D3 = TASKS["sc-d3"]


@pytest.fixture(scope="session")
def trained(tmp_path_factory):
    """A small residual MLP trained on sc-d3: (directory, parameters, onnx path)."""
    root = tmp_path_factory.mktemp("models")
    params = train_mlp("sc-d3", hidden=(64, 64), shots=800_000, epochs=6, seed=3, log=lambda *_: None)
    return root, params, export_mlp("sc-d3", params, root / "mlp.onnx")


@pytest.fixture(scope="session")
def batch():
    """300k sc-d3 evaluation shots derived from a fixed block hash."""
    return generate("sc-d3", derive_seed("0xfeed", "sc-d3"), 300_000)
