"""Commitments, manifests and hardened downloads (syndrome.network.protocol)."""

import hashlib
import json
from pathlib import Path

import pytest

from syndrome.network.protocol import BadCommitment, Commitment, resolve
from syndrome.validation.guard import inspect_model
from tests.conftest import D3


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


def test_downloads_refuse_internal_hosts_and_unsafe_redirects(monkeypatch):
    from syndrome.network.protocol import _CheckedRedirects, check_public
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

    import syndrome.network.protocol as protocol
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
