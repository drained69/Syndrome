"""Paired evaluation and significance testing (syndrome.validation.evaluate)."""


import numpy as np
import pytest

from syndrome.decoders.mlp import export_reference
from syndrome.validation.evaluate import SIGNIFICANCE, compare, compare_paired, corrected_alpha, predict


def test_reference_model_equals_pymatching(tmp_path, batch):
    path = export_reference("sc-d3", tmp_path / "ref.onnx")
    r = compare(predict(path, batch), batch)
    assert r.wins == r.losses == 0
    assert not r.significant


def test_trained_model_beats_pymatching_significantly(trained, batch):
    _, _, path = trained
    r = compare(predict(path, batch), batch)
    assert r.improvement > 0
    assert r.significant


def test_bonferroni_threshold_shrinks_with_crowd():
    assert corrected_alpha(0) == corrected_alpha(1) == SIGNIFICANCE
    assert corrected_alpha(200) == pytest.approx(SIGNIFICANCE / 200)
    truth = np.zeros(10_000, bool)
    ref = truth.copy()
    ref[:60] = True                       # reference wrong on 60 shots
    model = truth.copy()
    model[30:60] = True                   # model fixes 30 of them, adds 8 new errors
    model[100:108] = True
    r = compare_paired(model, ref, truth)
    assert r.beats(corrected_alpha(1))     # significant alone (p ~ 2e-4)
    assert not r.beats(corrected_alpha(200))  # not when 200 models are tested at once


def test_eval_batches_shrink_for_wide_models():
    from syndrome.validation.evaluate import EVAL_CHUNK, EVAL_MEMORY_BYTES, chunk_size
    assert chunk_size(1) == EVAL_CHUNK
    assert chunk_size(1_000_000) * 4 * 1_000_000 <= EVAL_MEMORY_BYTES
