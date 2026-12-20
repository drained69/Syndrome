"""Build the static Syndrome website (landing page + live leaderboard) into web/.

    python scripts/build_site.py [--reports runs/validator/reports] [--out web]

Deploy with:  cd web && vercel deploy --prod
The site is plain HTML with no external assets, so any static host works.
"""

from __future__ import annotations

import argparse
import html
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from syndrome.leaderboard import load_reports, render  # noqa: E402

REPO = "https://github.com/drained69/Bittensor"
NETUID = 745
TAOSTATS = f"https://taostats.io/subnets/{NETUID}?network=test"

CSS = """
:root{--bg:#fbfbfa;--fg:#1d1d1f;--mut:#6b6b70;--line:#e4e4e2;--card:#fff;--acc:#2f6fdb;--good:#1f8a4c;--soft:#eef3fd}
@media (prefers-color-scheme:dark){:root{--bg:#121214;--fg:#ececee;--mut:#9a9aa1;--line:#2a2a2e;--card:#1b1b1e;--acc:#7aa7ff;--good:#5ec48a;--soft:#1a2233}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1040px;margin:0 auto;padding:0 20px}
nav{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;align-items:center;gap:22px;height:56px}nav .brand{font-weight:700;color:var(--fg);margin-right:auto;letter-spacing:-.01em}
nav a{color:var(--mut);font-size:14px}nav a:hover{color:var(--fg);text-decoration:none}
.hero{padding:72px 0 40px}.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:13px;color:var(--mut);border:1px solid var(--line);border-radius:99px;padding:4px 12px;background:var(--card)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--good);box-shadow:0 0 0 3px color-mix(in srgb,var(--good) 25%,transparent)}
h1{font-size:clamp(34px,5.4vw,56px);line-height:1.08;letter-spacing:-.025em;margin:18px 0 16px;max-width:820px}
.lede{font-size:19px;color:var(--mut);max-width:700px;margin:0 0 28px}
.btns{display:flex;flex-wrap:wrap;gap:10px}.btn{display:inline-block;padding:10px 18px;border-radius:9px;font-weight:600;font-size:15px;border:1px solid var(--line);color:var(--fg);background:var(--card)}
.btn.primary{background:var(--acc);border-color:var(--acc);color:#fff}.btn:hover{text-decoration:none;filter:brightness(1.05)}
section{padding:44px 0;border-top:1px solid var(--line)}h2{font-size:26px;letter-spacing:-.015em;margin:0 0 8px}.sec-sub{color:var(--mut);margin:0 0 24px;max-width:720px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px}.card h3{margin:0 0 6px;font-size:16px}.card p{margin:0;color:var(--mut);font-size:15px}
.k{color:var(--mut);font-size:13px}.v{font-size:30px;font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums}.v.good{color:var(--good)}
.steps{counter-reset:s;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
.steps .card::before{counter-increment:s;content:counter(s);display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:var(--soft);color:var(--acc);font-weight:700;font-size:13px;margin-bottom:10px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-variant-numeric:tabular-nums}
th,td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;font-size:15px;vertical-align:top}th{color:var(--mut);font-weight:500;background:var(--bg)}tr:last-child td{border-bottom:0}
td.r,th.r{text-align:right}.tablewrap{overflow-x:auto}
video{width:100%;border-radius:12px;border:1px solid var(--line);background:#000;display:block}
.live{display:grid;grid-template-columns:1.2fr 1fr;gap:12px}@media (max-width:760px){.live{grid-template-columns:1fr}nav a.hide{display:none}}
code{font:13px ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--soft);padding:1px 5px;border-radius:5px}
footer{padding:32px 0 56px;color:var(--mut);font-size:14px;border-top:1px solid var(--line)}
"""


def _pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


def live_panel(reports: list[dict]) -> str:
    e = html.escape
    if not reports:
        return "<p class=sec-sub>The validator has not finished an epoch yet.</p>"
    r = reports[-1]
    champs = r.get("champions", {})
    weights = r.get("weights", {})
    burn = weights.get("-1", 0.0)
    if champs:
        slot, c = max(champs.items(), key=lambda kv: kv[1]["improvement"])
        champ = (f"<div class=k>Current champion · {e(slot)}</div><div class='v good'>{_pct(-c['improvement'])}</div>"
                 f"<div class=k>logical errors vs correlated PyMatching · uid {c['uid']} "
                 f"<code>{e(c['hotkey'][:10])}…</code></div>")
    else:
        champ = "<div class=k>Current champion</div><div class=v>none yet</div><div class=k>every slot's emission is burned</div>"
    rows = "".join(
        f"<tr><td>{'burn (slots with no progress)' if k == '-1' else 'uid ' + e(k)}</td><td class=r>{100 * w:.1f}%</td></tr>"
        for k, w in sorted(weights.items(), key=lambda kv: -kv[1]))
    subs = r.get("submissions", [])
    return (f"<div class=live><div class=card>{champ}"
            f"<p style='margin-top:14px'>Epoch at block <b>{r.get('block')}</b> · {len(subs)} model evaluations · "
            f"{len(reports)} epochs recorded. <a href='/leaderboard'>Full leaderboard →</a></p></div>"
            f"<div class=tablewrap><table><tr><th>Weights this epoch</th><th class=r>share</th></tr>{rows}</table></div></div>"
            f"<p class=k style='margin-top:10px'>{100 * (1 - burn):.0f}% of miner emission is earned; the rest is burned "
            f"because no model has beaten the reference in those slots yet.</p>")


def landing(reports: list[dict], has_video: bool) -> str:
    built = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    video = ("<video controls preload=metadata playsinline src='/syndrome-demo.mp4#t=2'></video>" if has_video else "")
    return f"""<!DOCTYPE html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Syndrome · a Bittensor subnet for quantum error-correction decoders</title>
<meta name=description content="An open, verifiable competition to discover quantum error-correction decoders that beat correlated PyMatching. Live on Bittensor testnet, NetUID {NETUID}.">
<meta property="og:title" content="Syndrome · quantum error-correction decoders on Bittensor">
<meta property="og:description" content="Miners publish decoders, validators score them on fresh Stim simulations, and only statistically proven progress gets paid.">
<link rel=icon href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%232f6fdb'/%3E%3Cg fill='%23fff'%3E%3Ccircle cx='10' cy='10' r='3'/%3E%3Ccircle cx='22' cy='10' r='3'/%3E%3Ccircle cx='10' cy='22' r='3'/%3E%3Ccircle cx='22' cy='22' r='3'/%3E%3C/g%3E%3C/svg%3E">
<style>{CSS}</style></head><body>
<nav><div class=wrap><a class=brand href="/">Syndrome</a><a class=hide href="#how">How it works</a><a class=hide href="#results">Results</a>
<a href="#live">Live</a><a href="/leaderboard">Leaderboard</a><a href="{REPO}">GitHub</a></div></nav>
<main>
<div class="hero wrap"><span class=eyebrow><span class=dot></span>Live on Bittensor testnet · NetUID {NETUID}</span>
<h1>Better quantum error-correction decoders, discovered in the open.</h1>
<p class=lede>Syndrome is a Bittensor subnet where miners compete to build decoders that make fewer logical errors than
correlated PyMatching, the strongest open-source matching decoder. Validators check every claim on fresh simulations
and pay only for statistically proven progress.</p>
<div class=btns><a class="btn primary" href="/leaderboard">View live leaderboard</a><a class=btn href="#demo">Watch the demo</a>
<a class=btn href="{REPO}">Source on GitHub</a></div></div>

<section id=problem><div class=wrap><h2>The problem</h2>
<p class=sec-sub>Quantum computers fail constantly. Error correction spreads one logical qubit over many physical qubits
and measures parity checks, called syndromes. A decoder turns each round of syndromes into a correction, and its accuracy
sets the logical error rate: whether the machine is useful at all.</p>
<div class=grid>
<div class=card><h3>Matching has a blind spot</h3><p>Minimum-weight perfect matching is fast, but cannot represent errors that trigger many checks at once, such as Y and hook errors.</p></div>
<div class=card><h3>Learned decoders close the gap</h3><p>Neural decoders like AlphaQubit beat matching on real hardware, but that research is centralised, expensive and closed.</p></div>
<div class=card><h3>Syndrome opens it up</h3><p>An exact, automatic referee turns decoder research into a public competition anyone can enter with a single ONNX file.</p></div>
</div></div></section>

<section id=how><div class=wrap><h2>How a round works</h2>
<p class=sec-sub>No trust required: the validator simulates the errors itself, so it knows the right answer for every shot.</p>
<div class=steps>
<div class=card><h3>Commit</h3><p>A miner publishes ONNX decoders and writes the manifest hash to its on-chain commitment.</p></div>
<div class=card><h3>Seed</h3><p>The epoch's block hash seeds the test data: unknowable in advance, identical for every validator.</p></div>
<div class=card><h3>Simulate</h3><p>Stim samples hundreds of thousands of shots under hidden, drifting noise.</p></div>
<div class=card><h3>Compare</h3><p>Each model and PyMatching decode the same shots; an exact McNemar test decides significance.</p></div>
<div class=card><h3>Pay</h3><p>Champions earn emission. Slots where nobody beats the reference are burned.</p></div>
</div></div></section>

<section id=results><div class=wrap><h2>Results</h2>
<p class=sec-sub>All numbers reproduce from the repository's scripts.</p>
<div class=grid>
<div class=card><div class=k>Open champion vs correlated PyMatching (d=3)</div><div class='v good'>−7.1%</div><div class=k>logical errors · p &lt; 10⁻⁴⁰</div></div>
<div class=card><div class=k>Lite champion, low compute budget (d=3)</div><div class='v good'>−5.2%</div><div class=k>logical errors · p &lt; 10⁻²²</div></div>
<div class=card><div class=k>Correlated vs standard matching (d=5)</div><div class=v>−14%</div><div class=k>why we chose the stronger reference</div></div>
<div class=card><div class=k>Calibration drift cost to the reference</div><div class=v>&lt; 1%</div><div class=k>the baseline is never handicapped</div></div>
</div></div></section>

<section id=live><div class=wrap><h2>Live on testnet</h2>
<p class=sec-sub>Snapshot from the running validator on NetUID {NETUID}. <a href="{TAOSTATS}">See the subnet on Taostats →</a></p>
{live_panel(reports)}</div></section>

<section id=demo><div class=wrap><h2>Demo</h2>
<p class=sec-sub>80 seconds of real output: miners commit models, the validator scores them, and weights land on chain.</p>
{video}</div></section>

<section id=defences><div class=wrap><h2>Hard to game</h2>
<div class=tablewrap><table><tr><th>Attack</th><th>Defence</th></tr>
<tr><td>Memorise the test set</td><td>Test data comes from a future block hash, drawn fresh every epoch</td></tr>
<tr><td>Overfit one noise model</td><td>Hidden noise drifts across a published range with independent channel scales</td></tr>
<tr><td>Get paid for nothing</td><td>Only statistically significant improvements are paid; empty slots are burned</td></tr>
<tr><td>Copy the leader</td><td>Byte-identical models count only for the earliest commit; behavioural fingerprints catch tweaked copies</td></tr>
<tr><td>Ship malicious code</td><td>Models are ONNX graphs: whitelisted operators, fixed weights, 50 MB cap</td></tr>
<tr><td>Game wall-clock speed</td><td>Cost is counted exactly in multiply-accumulates per shot, mapping to FPGA/ASIC budgets</td></tr>
</table></div></div></section>
</main>
<footer><div class=wrap>Syndrome · MIT licensed · <a href="{REPO}">GitHub</a> · Built for the 2026 Bittensor Global Hackathon, Track 1 · Snapshot built {built}</div></footer>
</body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", type=Path, default=ROOT / "runs" / "validator" / "reports")
    ap.add_argument("--out", type=Path, default=ROOT / "web")
    args = ap.parse_args()
    reports = load_reports(args.reports) if args.reports.exists() else []
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    video = ROOT / "docs" / "demo" / "syndrome-demo.mp4"
    if video.exists():
        shutil.copyfile(video, out / "syndrome-demo.mp4")
    (out / "index.html").write_text(landing(reports, video.exists()))
    board = render(reports).replace(
        "<main>", "<main><p style='margin:0 0 16px'><a href='/' style='color:var(--acc)'>← Syndrome home</a></p>", 1)
    (out / "leaderboard.html").write_text(board)
    (out / "vercel.json").write_text('{\n  "cleanUrls": true\n}\n')
    (out / ".vercelignore").write_text(".env*\n.gitignore\n")
    print(f"site written to {out} ({len(reports)} epochs)")


if __name__ == "__main__":
    main()
