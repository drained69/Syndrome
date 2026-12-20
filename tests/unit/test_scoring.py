"""Copy defence, champions, slots, tail pool and burn (syndrome.validation.scoring)."""

from pathlib import Path

import numpy as np
import pytest

from syndrome.decoders.mlp import export_mlp, export_reference, train_mlp
from syndrome.validation.evaluate import SIGNIFICANCE
from syndrome.validation.scoring import BURN_UID, Submission, override_similarity, run_round


def test_override_similarity():
    a = np.zeros(1000, bool)
    a[:100] = True
    assert override_similarity(a, a) == 1.0
    assert override_similarity(a, np.zeros(1000, bool)) == 0.0  # a PyMatching clone matches nobody
    b = a.copy()
    b[:50] = False
    b[100:150] = True
    assert override_similarity(a, b) == pytest.approx(50 / 150)


def _sub(uid, path, block, task="sc-d3"):
    from syndrome.validation.guard import sha256_file
    return Submission(uid=uid, hotkey=f"hk{uid}", task_id=task, sha256=sha256_file(path),
                      first_seen_block=block, model_path=Path(path))


def test_round_pays_real_progress_and_rejects_copies(tmp_path, trained, batch):
    root, params, good = trained
    ref = export_reference("sc-d3", tmp_path / "ref.onnx")
    copy = tmp_path / "copy.onnx"
    copy.write_bytes(Path(good).read_bytes())
    rng = np.random.default_rng(1)
    tweaked = export_mlp("sc-d3", [p + rng.normal(0, 1e-4, p.shape).astype(np.float32) for p in params],
                         tmp_path / "tweak.onnx")
    subs = [_sub(1, ref, 10), _sub(2, good, 20), _sub(3, copy, 30), _sub(4, tweaked, 40)]
    report = run_round(subs, {"sc-d3": batch})

    by_uid = {o.submission.uid: o for o in report.outcomes["sc-d3"]}
    assert by_uid[1].categories == []  # no real progress
    assert "duplicate" in by_uid[3].rejected
    assert "overrides PyMatching" in by_uid[4].rejected
    assert report.champions["sc-d3/open"]["uid"] == 2
    assert report.champions["sc-d3/lite"]["uid"] == 2
    assert set(report.weights) == {2}
    assert sum(report.weights.values()) == pytest.approx(1.0)


def test_nobody_improving_means_burn(tmp_path, batch):
    ref = export_reference("sc-d3", tmp_path / "ref.onnx")
    report = run_round([_sub(1, ref, 10)], {"sc-d3": batch})
    assert report.weights == {BURN_UID: pytest.approx(1.0)}
    assert report.champions == {}


def test_incumbent_keeps_title_unless_beaten_by_margin(tmp_path, trained, batch, monkeypatch):
    import syndrome.validation.scoring as scoring
    _, _, good = trained
    other_params = train_mlp("sc-d3", hidden=(64, 64), shots=800_000, epochs=6, seed=11, log=lambda *_: None)
    other = export_mlp("sc-d3", other_params, tmp_path / "other.onnx")
    subs = [_sub(2, good, 20), _sub(5, other, 50)]
    first = run_round(subs, {"sc-d3": batch})
    eligible = {o.submission.uid for o in first.outcomes["sc-d3"] if "open" in o.categories}
    assert eligible == {2, 5}, "both independently trained models should beat PyMatching"
    best = first.champions["sc-d3/open"]["uid"]
    worse = ({2, 5} - {best}).pop()
    incumbent = {"sc-d3/open": {"hotkey": f"hk{worse}", "sha256": next(s.sha256 for s in subs if s.uid == worse)}}

    monkeypatch.setattr(scoring, "CHAMPION_MARGIN", 1.0)  # nobody can beat the incumbent by 100 points
    assert run_round(subs, {"sc-d3": batch}, champions=incumbent).champions["sc-d3/open"]["uid"] == worse
    monkeypatch.setattr(scoring, "CHAMPION_MARGIN", 0.0)  # any improvement takes the title
    assert run_round(subs, {"sc-d3": batch}, champions=incumbent).champions["sc-d3/open"]["uid"] == best


def test_tail_pool_pays_only_for_beating_the_champion(tmp_path, trained, batch, monkeypatch):
    import syndrome.validation.scoring as scoring
    _, _, good = trained

    # Two independently trained models of the same size are statistically tied head to head.
    # Both beat PyMatching, but the runner-up does not beat the champion: champion takes it all.
    tied = export_mlp("sc-d3", train_mlp("sc-d3", hidden=(64, 64), shots=800_000, epochs=6, seed=11,
                                         log=lambda *_: None), tmp_path / "tied.onnx")
    report = run_round([_sub(2, good, 20), _sub(5, tied, 50)], {"sc-d3": batch})
    champ = report.champions["sc-d3/open"]["uid"]
    runner_up = ({2, 5} - {champ}).pop()
    runner = {o.submission.uid: o for o in report.outcomes["sc-d3"]}[runner_up]
    assert "open" in runner.categories                       # beats PyMatching...
    assert not runner.vs_champion["open"].beats(SIGNIFICANCE)  # ...but not the champion
    assert runner_up not in report.weights
    assert report.weights[champ] == pytest.approx(1.0)

    # A weaker incumbent keeps the title (margin too large to take it), and a challenger that
    # beats it head to head earns the 30% pool.
    weak = export_mlp("sc-d3", train_mlp("sc-d3", hidden=(32, 32), shots=800_000, epochs=4, seed=5,
                                         log=lambda *_: None), tmp_path / "weak.onnx")
    subs = [_sub(2, good, 20), _sub(6, weak, 60)]
    held = {"hotkey": "hk6", "sha256": subs[1].sha256}
    monkeypatch.setattr(scoring, "CHAMPION_MARGIN", 1.0)
    report = run_round(subs, {"sc-d3": batch}, champions={"sc-d3/open": held, "sc-d3/lite": held})
    assert report.champions["sc-d3/open"]["uid"] == 6
    assert report.weights[2] == pytest.approx(1 - scoring.CHAMPION_SHARE)
    assert report.weights[6] == pytest.approx(scoring.CHAMPION_SHARE)
