"""End-to-end validator epochs: manifests, priority, leaderboard."""

import hashlib
from pathlib import Path

from syndrome.decoders.mlp import export_reference
from syndrome.network.protocol import Commitment, write_manifest
from syndrome.validation.epoch import Entry, evaluate_epoch


def test_epoch_end_to_end_with_manifests(tmp_path, trained, monkeypatch):
    monkeypatch.setenv("SYNDROME_ALLOW_INSECURE_URLS", "1")
    _, _, good = trained
    manifest, sha = write_manifest({"sc-d3": (Path(good).resolve().as_uri(), good)}, tmp_path / "m.json")
    commitment = Commitment(manifest.resolve().as_uri(), sha).encode()
    late = Entry(uid=9, hotkey="late", commitment=commitment, first_seen_block=500)
    ok = Entry(uid=2, hotkey="hk2", commitment=commitment, first_seen_block=100)
    junk = Entry(uid=7, hotkey="junk", commitment="hello", first_seen_block=50)
    block_hash = "0x" + hashlib.sha256(b"b").hexdigest()
    report = evaluate_epoch([ok, late, junk], block_hash, cutoff_block=360, cache_dir=tmp_path / "cache",
                            shots=100_000, tasks=["sc-d3"])
    uids = {o.submission.uid for o in report.outcomes["sc-d3"]}
    assert uids == {2}  # junk commitment skipped, late commitment waits for next epoch
    assert report.weights.get(2, 0) > 0.9


def test_recommitting_does_not_hand_priority_to_a_copier(tmp_path, monkeypatch):
    """The chain only keeps a miner's latest commitment. If the original re-commits after
    a copier, the validator must remember that it published the model first."""
    monkeypatch.setenv("SYNDROME_ALLOW_INSECURE_URLS", "1")
    ref = export_reference("sc-d3", tmp_path / "orig.onnx")

    def commitment(name):
        m, sha = write_manifest({"sc-d3": (ref.resolve().as_uri(), ref)}, tmp_path / f"{name}.json")
        return Commitment(m.resolve().as_uri(), sha).encode()

    first_seen: dict = {}
    h = "0x" + "ab" * 32
    original = Entry(uid=1, hotkey="original", commitment=commitment("a"), first_seen_block=100)
    copier = Entry(uid=2, hotkey="copier", commitment=commitment("b"), first_seen_block=200)
    evaluate_epoch([original, copier], h, 360, tmp_path / "c", shots=2000, tasks=["sc-d3"], first_seen=first_seen)
    recommit = Entry(uid=1, hotkey="original", commitment=commitment("c"), first_seen_block=500)
    report = evaluate_epoch([recommit, copier], h, 720, tmp_path / "c", shots=2000, tasks=["sc-d3"],
                            first_seen=first_seen)
    status = {o.submission.hotkey: o.rejected for o in report.outcomes["sc-d3"]}
    assert status["original"] is None
    assert "duplicate" in status["copier"]


def test_leaderboard_renders_champions_and_burn(tmp_path, trained, monkeypatch):
    monkeypatch.setenv("SYNDROME_ALLOW_INSECURE_URLS", "1")
    import json

    from syndrome.reporting.leaderboard import write_leaderboard
    from syndrome.validation.epoch import report_to_json
    _, _, good = trained
    manifest, sha = write_manifest({"sc-d3": (Path(good).resolve().as_uri(), good)}, tmp_path / "m.json")
    entry = Entry(uid=2, hotkey="hk2abcdefghijk", commitment=Commitment(manifest.resolve().as_uri(), sha).encode(),
                  first_seen_block=1)
    reports = tmp_path / "reports"
    reports.mkdir()
    for block in (360, 720):
        bh = f"0x{block:064x}"
        rep = evaluate_epoch([entry], bh, cutoff_block=block, cache_dir=tmp_path / "c", shots=100_000, tasks=["sc-d3"])
        (reports / f"{block}.json").write_text(json.dumps(report_to_json(rep, bh, block)))
    page = write_leaderboard(reports, tmp_path / "lb.html").read_text()
    assert "Syndrome leaderboard" in page and "Epoch 2 at block 720" in page
    assert "uid 2" in page
    assert "No model beats the reference yet" in page  # sc-d5 had no submissions
