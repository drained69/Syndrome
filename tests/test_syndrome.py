import hashlib
import json
from pathlib import Path

import numpy as np
import onnx
import pytest
from onnx import helper

from syndrome.data import derive_seed, generate
from syndrome.epoch import Entry, evaluate_epoch
from syndrome.evaluate import SIGNIFICANCE, compare, compare_paired, corrected_alpha, predict
from syndrome.guard import ModelRejected, inspect_model
from syndrome.models import export_mlp, export_reference, train_mlp
from syndrome.protocol import BadCommitment, Commitment, resolve, write_manifest
from syndrome.scoring import BURN_UID, Submission, override_similarity, run_round
from syndrome.tasks import TASKS

D3 = TASKS["sc-d3"]


@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    root = tmp_path_factory.mktemp("models")
    params = train_mlp("sc-d3", hidden=(64, 64), shots=800_000, epochs=6, seed=3, log=lambda *_: None)
    return root, params, export_mlp("sc-d3", params, root / "mlp.onnx")


@pytest.fixture(scope="module")
def batch():
    return generate("sc-d3", derive_seed("0xfeed", "sc-d3"), 300_000)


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


def test_guard_counts_macs_exactly(trained):
    _, params, path = trained
    info = inspect_model(path, D3)
    weight_macs = D3.input_width * 1 + sum(params[i].size for i in range(0, len(params), 2))
    assert info.macs_per_shot >= weight_macs
    assert info.macs_per_shot < weight_macs + 1_000  # elementwise work is small


def test_guard_rejects_forbidden_operator(tmp_path, trained):
    _, _, path = trained
    m = onnx.load(str(path))
    m.graph.node.append(helper.make_node("Cast", ["logit"], ["unused"], to=onnx.TensorProto.FLOAT))
    bad = tmp_path / "bad.onnx"
    onnx.save(m, str(bad))
    with pytest.raises(ModelRejected, match="Cast"):
        inspect_model(bad, D3)


def test_guard_rejects_wrong_input_width(tmp_path):
    path = export_reference("sc-d5", tmp_path / "d5.onnx")
    with pytest.raises(ModelRejected, match="input"):
        inspect_model(path, D3)


def test_commitment_roundtrip_and_validation():
    c = Commitment("https://example.org/m.json", "a" * 64)
    assert Commitment.decode(c.encode()) == c
    for bad in ["", "syn1|ftp://x|" + "a" * 64, "syn1|https://x|nothex", "other|https://x|" + "a" * 64]:
        with pytest.raises(BadCommitment):
            Commitment.decode(bad)


def test_production_accepts_https_only(monkeypatch):
    monkeypatch.delenv("SYNDROME_ALLOW_INSECURE_URLS", raising=False)
    for scheme in ("file:///etc/passwd", "http://10.0.0.1/m.json"):
        with pytest.raises(BadCommitment, match="scheme"):
            Commitment.decode(f"syn1|{scheme}|" + "a" * 64)
    monkeypatch.setenv("SYNDROME_ALLOW_INSECURE_URLS", "1")
    Commitment.decode("syn1|file:///tmp/m.json|" + "a" * 64)


def test_cache_cannot_be_poisoned_with_another_miners_hash(tmp_path, trained, monkeypatch):
    """An attacker claims the victim's model hash but serves garbage. The garbage must
    not land in the cache under that hash, or the victim's model would be rejected."""
    monkeypatch.setenv("SYNDROME_ALLOW_INSECURE_URLS", "1")
    _, _, good = trained
    junk = tmp_path / "junk.onnx"
    junk.write_bytes(b"not a model")
    victim_sha = hashlib.sha256(Path(good).read_bytes()).hexdigest()
    cache = tmp_path / "cache"

    def commit(name, url):
        body = json.dumps({"version": 1, "models": {"sc-d3": {"url": url, "sha256": victim_sha}}})
        m = tmp_path / f"{name}.json"
        m.write_text(body)
        return Commitment(m.resolve().as_uri(), hashlib.sha256(body.encode()).hexdigest()).encode()

    attacker = resolve(1, "attacker", commit("a", junk.resolve().as_uri()), 10, cache)
    assert attacker == []  # skipped: its file does not match the hash it claimed
    assert not (cache / "models" / f"{victim_sha}.onnx").exists()
    victim = resolve(2, "victim", commit("v", Path(good).resolve().as_uri()), 20, cache)
    assert len(victim) == 1 and inspect_model(victim[0].model_path, D3).sha256 == victim_sha


def test_guard_counts_matmul_applied_to_every_row(tmp_path):
    """Reshaping the input to [batch, k, n] must not let k MatMuls count as one."""
    k, n = 5, D3.input_width // 5
    assert k * n == D3.input_width
    w = helper.make_tensor("w", onnx.TensorProto.FLOAT, [n, 1000], np.zeros(n * 1000, dtype=np.float32))
    shape = helper.make_tensor("s", onnx.TensorProto.INT64, [3], [-1, k, n])
    shape2 = helper.make_tensor("s2", onnx.TensorProto.INT64, [2], [-1, k * 1000])
    w2 = helper.make_tensor("w2", onnx.TensorProto.FLOAT, [k * 1000, 1], np.zeros(k * 1000, dtype=np.float32))
    g = helper.make_graph(
        [helper.make_node("Reshape", ["x", "s"], ["r"]), helper.make_node("MatMul", ["r", "w"], ["h"]),
         helper.make_node("Reshape", ["h", "s2"], ["f"]), helper.make_node("MatMul", ["f", "w2"], ["y"])],
        "g", [helper.make_tensor_value_info("x", onnx.TensorProto.FLOAT, ["b", D3.input_width])],
        [helper.make_tensor_value_info("y", onnx.TensorProto.FLOAT, ["b", 1])], [w, shape, shape2, w2])
    path = tmp_path / "hidden.onnx"
    onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), str(path))
    info = inspect_model(path, D3)
    assert info.macs_per_shot >= k * n * 1000 + k * 1000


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
    from syndrome.guard import sha256_file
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
    import syndrome.scoring as scoring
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


def test_tail_pool_pays_only_for_beating_the_champion(tmp_path, trained, batch, monkeypatch):
    import syndrome.scoring as scoring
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


def test_leaderboard_renders_champions_and_burn(tmp_path, trained, monkeypatch):
    monkeypatch.setenv("SYNDROME_ALLOW_INSECURE_URLS", "1")
    import json

    from syndrome.epoch import report_to_json
    from syndrome.leaderboard import write_leaderboard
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


def test_guard_rejects_models_over_the_largest_budget_before_running(tmp_path):
    """A small file can describe an enormous graph. It must be rejected statically:
    running it would make every validator try to allocate hundreds of gigabytes."""
    n = D3.mac_budget_open  # one MatMul alone already exceeds the open budget
    x = helper.make_tensor_value_info("x", onnx.TensorProto.FLOAT, [None, D3.input_width])
    y = helper.make_tensor_value_info("y", onnx.TensorProto.FLOAT, [None, 1])
    inits = [onnx.numpy_helper.from_array(np.zeros((D3.input_width, 1), np.float32), "w1"),
             onnx.numpy_helper.from_array(np.zeros((1, n), np.float32), "w2"),
             onnx.numpy_helper.from_array(np.zeros((n, 1), np.float32), "w3")]
    g = helper.make_graph([helper.make_node("MatMul", ["x", "w1"], ["h"]),
                           helper.make_node("MatMul", ["h", "w2"], ["big"]),
                           helper.make_node("MatMul", ["big", "w3"], ["y"])], "g", [x], [y], inits)
    path = tmp_path / "bomb.onnx"
    onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), str(path))
    with pytest.raises(ModelRejected, match="exceeds the largest budget"):
        inspect_model(path, D3)


def test_eval_batches_shrink_for_wide_models():
    from syndrome.evaluate import EVAL_CHUNK, EVAL_MEMORY_BYTES, chunk_size
    assert chunk_size(1) == EVAL_CHUNK
    assert chunk_size(1_000_000) * 4 * 1_000_000 <= EVAL_MEMORY_BYTES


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


def test_downloads_refuse_internal_hosts_and_unsafe_redirects(monkeypatch):
    from syndrome.protocol import _CheckedRedirects, check_public
    monkeypatch.delenv("SYNDROME_ALLOW_INSECURE_URLS", raising=False)
    for url in ("https://127.0.0.1/m.json", "https://169.254.169.254/latest", "https://10.0.0.5/x",
                "https://[::1]/x", "https://localhost/x"):
        with pytest.raises(BadCommitment):
            check_public(url)
    with pytest.raises(BadCommitment):  # checked before urllib follows it
        _CheckedRedirects().redirect_request(None, None, 302, "", {}, "http://example.org/x")


def test_slow_download_is_cut_off(tmp_path, monkeypatch):
    import http.server
    import threading
    import time

    import syndrome.protocol as protocol
    monkeypatch.setenv("SYNDROME_ALLOW_INSECURE_URLS", "1")
    monkeypatch.setattr(protocol, "DOWNLOAD_DEADLINE_S", 1)
    payload = b"x" * 20

    class Drip(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            try:
                for c in payload:
                    self.wfile.write(bytes([c]))
                    self.wfile.flush()
                    time.sleep(0.3)
            except OSError:
                pass

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Drip)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with pytest.raises(BadCommitment, match="longer than"):
            protocol.fetch(f"http://127.0.0.1:{srv.server_port}/m", tmp_path / "f", 1000,
                           hashlib.sha256(payload).hexdigest())
    finally:
        srv.shutdown()
