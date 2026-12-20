"""Deterministic seeds and Stim sampling (syndrome.core)."""


import numpy as np

from syndrome.core.data import derive_seed, generate
from tests.conftest import D3


def test_seed_is_deterministic_and_task_specific():
    assert derive_seed("0xabc", "sc-d3") == derive_seed("0xabc", "sc-d3")
    assert derive_seed("0xabc", "sc-d3") != derive_seed("0xabc", "sc-d5")
    assert derive_seed("0xabc", "sc-d3") != derive_seed("0xabd", "sc-d3")


def test_validators_generate_identical_data():
    a = generate("sc-d3", 42, 5_000)
    b = generate("sc-d3", 42, 5_000)
    assert np.array_equal(a.detectors, b.detectors)
    assert np.array_equal(a.observable, b.observable)
    assert a.model_input().shape == (5_000, D3.input_width)
