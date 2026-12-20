"""Render the public Syndrome website: a landing page with a live snapshot of the testnet validator.

Everything is plain, self-contained HTML (no scripts, no external assets), so it works on any static host
and in any browser. Shared pieces (head tags, navigation, footer) are reused by the leaderboard page.
"""

from __future__ import annotations

import html
from datetime import datetime, timezone

REPO = "https://github.com/drained69/Syndrome"
SITE = "https://syndrome-brown.vercel.app"
NETUID = 745
TAOSTATS = f"https://taostats.io/subnets/{NETUID}?network=test"

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' "
           "height='32' rx='7' fill='%232f6fdb'/%3E%3Cg fill='%23fff'%3E%3Ccircle cx='10' cy='10' r='3'/%3E%3Ccircle "
           "cx='22' cy='10' r='3'/%3E%3Ccircle cx='10' cy='22' r='3'/%3E%3Ccircle cx='22' cy='22' r='3'/%3E%3C/g%3E%3C/svg%3E")

# Colour pairs are checked for WCAG AA contrast in both schemes (text >= 4.5:1, large text >= 3:1).
CSS = """
:root{color-scheme:light dark;--bg:#fbfbfa;--fg:#1d1d1f;--mut:#5f5f64;--line:#e4e4e2;--card:#fff;--acc:#2259c9;--on-acc:#fff;
--good:#17763f;--bad:#b3261e;--soft:#eef3fd;--focus:#2259c9}
@media (prefers-color-scheme:dark){:root{--bg:#121214;--fg:#ececee;--mut:#a3a3aa;--line:#2a2a2e;--card:#1b1b1e;--acc:#7aa7ff;
--on-acc:#0b1530;--good:#5ec48a;--bad:#ff8a80;--soft:#1a2233;--focus:#9cbcff}}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:72px}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important;animation:none!important}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
a{color:var(--acc);text-decoration:none;text-underline-offset:3px}a:hover{text-decoration:underline}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px;border-radius:6px}
.skip{position:absolute;left:12px;top:-60px;z-index:10;background:var(--acc);color:var(--on-acc);padding:10px 14px;border-radius:8px;font-weight:600}
.skip:focus{top:10px}
.vh{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.wrap{max-width:1040px;margin:0 auto;padding:0 20px}
nav{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;align-items:center;gap:6px;min-height:56px}
nav .brand{font-weight:700;color:var(--fg);margin-right:auto;letter-spacing:-.01em;display:inline-flex;align-items:center;gap:8px;padding:10px 0}
nav .brand img{width:22px;height:22px}
nav a.l{color:var(--mut);font-size:14px;padding:12px 8px;border-radius:8px}nav a.l:hover,nav a.l[aria-current]{color:var(--fg);text-decoration:none}
.hero{padding-top:72px;padding-bottom:44px}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:13px;color:var(--mut);border:1px solid var(--line);border-radius:99px;padding:4px 12px;background:var(--card)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--good);box-shadow:0 0 0 3px color-mix(in srgb,var(--good) 25%,transparent)}
h1{font-size:clamp(34px,5.4vw,56px);line-height:1.08;letter-spacing:-.025em;margin:18px 0 16px;max-width:820px;text-wrap:balance}
.lede{font-size:19px;color:var(--mut);max-width:700px;margin:0 0 28px}
.btns{display:flex;flex-wrap:wrap;gap:10px}
.btn{display:inline-flex;align-items:center;min-height:44px;padding:10px 18px;border-radius:10px;font-weight:600;font-size:15px;border:1px solid var(--line);color:var(--fg);background:var(--card)}
.btn.primary{background:var(--acc);border-color:var(--acc);color:var(--on-acc)}.btn:hover{text-decoration:none;filter:brightness(1.07)}
section{padding:48px 0;border-top:1px solid var(--line)}
h2{font-size:26px;letter-spacing:-.015em;margin:0 0 8px}.sec-sub{color:var(--mut);margin:0 0 24px;max-width:720px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px}
.card h3{margin:0 0 6px;font-size:16px;line-height:1.35}.card p{margin:0;color:var(--mut);font-size:15px}
.k{color:var(--mut);font-size:13px}
.v{font-size:30px;font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums;line-height:1.3}.v.good{color:var(--good)}
.steps{list-style:none;padding:0;margin:0;counter-reset:s;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
.steps .card::before{counter-increment:s;content:counter(s);display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:var(--soft);color:var(--acc);font-weight:700;font-size:13px;margin-bottom:10px}
.tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--card)}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;font-size:15px;vertical-align:top}
th{color:var(--mut);font-weight:500;background:var(--bg)}tr:last-child td{border-bottom:0}
td.r,th.r{text-align:right}
video{width:100%;height:auto;aspect-ratio:16/9;border-radius:12px;border:1px solid var(--line);background:#000;display:block}
.live{display:grid;grid-template-columns:1.2fr 1fr;gap:12px;align-items:start}
@media (max-width:760px){.live{grid-template-columns:1fr}nav a.hide{display:none}.hero{padding-top:48px;padding-bottom:36px}}
code{font:13px ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--soft);padding:1px 5px;border-radius:5px;overflow-wrap:anywhere}
footer{padding:32px 0 56px;color:var(--mut);font-size:14px;border-top:1px solid var(--line)}
footer a{color:inherit;text-decoration:underline}
"""


def head(title: str, description: str, path: str = "/", extra_css: str = "") -> str:
    """Shared <head>: title, description, social cards, favicon, theme colour and styles."""
    e = html.escape
    url = SITE + path
    return (f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8>"
            f"<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{e(title)}</title><meta name=description content=\"{e(description)}\">"
            f"<link rel=canonical href=\"{url}\"><link rel=icon href=\"{FAVICON}\">"
            f"<meta name=theme-color content='#fbfbfa' media='(prefers-color-scheme: light)'>"
            f"<meta name=theme-color content='#121214' media='(prefers-color-scheme: dark)'>"
            f"<meta property=og:type content=website><meta property=og:site_name content=Syndrome>"
            f"<meta property=og:url content=\"{url}\"><meta property=og:title content=\"{e(title)}\">"
            f"<meta property=og:description content=\"{e(description)}\">"
            f"<meta property=og:image content=\"{SITE}/og.png\"><meta property=og:image:width content=1200>"
            f"<meta property=og:image:height content=630><meta name=twitter:card content=summary_large_image>"
            f"<style>{CSS}{extra_css}</style></head><body>")


def nav(current: str = "home") -> str:
    """Shared navigation bar with a skip link; `current` marks the active page for screen readers."""
    here = {"home": "", "leaderboard": ""}
    here[current] = " aria-current=page"
    home = "" if current == "home" else "/"
    return (f"<a class=skip href=#main>Skip to content</a>"
            f"<nav aria-label=Main><div class=wrap><a class=brand href=/{here['home']}>"
            f"<img src=\"{FAVICON}\" alt=\"\" width=22 height=22>Syndrome</a>"
            f"<a class='l hide' href={home}#how>How it works</a><a class='l hide' href={home}#results>Results</a>"
            f"<a class=l href={home}#live>Live</a>"
            f"<a class=l href=/leaderboard{here['leaderboard']}>Leaderboard</a>"
            f"<a class=l href=\"{REPO}\">GitHub</a></div></nav>")


def footer(built: str) -> str:
    return (f"<footer><div class=wrap>Syndrome · MIT licensed · <a href=\"{REPO}\">Source on GitHub</a> · "
            f"Built for the 2026 Bittensor Global Hackathon, Track 1 · Snapshot built {built}</div></footer>")


def _built() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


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
        champ = (f"<div class=k>Current champion · <code>{e(slot)}</code></div>"
                 f"<div class='v good'>{100 * c['improvement']:.1f}% fewer</div>"
                 f"<div class=k>logical errors than correlated PyMatching · uid {c['uid']} "
                 f"<code title=\"{e(c['hotkey'])}\">{e(c['hotkey'][:10])}…</code></div>")
    else:
        champ = "<div class=k>Current champion</div><div class=v>None yet</div><div class=k>every slot's emission is burned</div>"
    rows = "".join(
        f"<tr><td>{'Burn (slots with no progress)' if k == '-1' else 'uid ' + e(k)}</td><td class=r>{100 * w:.1f}%</td></tr>"
        for k, w in sorted(weights.items(), key=lambda kv: -kv[1]))
    subs = r.get("submissions", [])
    block = r.get("block")
    block_txt = f"{block:,}" if isinstance(block, int) else e(str(block))
    return (f"<div class=live><div class=card>{champ}"
            f"<p style='margin:14px 0 0'>Epoch at block <b>{block_txt}</b> · {len(subs)} model evaluations · "
            f"{len(reports)} epochs recorded. <a href=/leaderboard>Full leaderboard →</a></p></div>"
            f"<div class=tablewrap><table><caption class=vh>Weights set by the validator this epoch</caption>"
            f"<thead><tr><th scope=col>Weights this epoch</th><th scope=col class=r>Share</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div></div>"
            f"<p class=k style='margin-top:10px'>{100 * (1 - burn):.0f}% of miner emission is earned; the rest is burned "
            f"because no model has beaten the reference in those slots yet.</p>")


def landing(reports: list[dict], has_video: bool) -> str:
    video = ("<video controls preload=none playsinline poster=/poster.jpg width=1280 height=720 "
             "aria-label=\"Syndrome demo: miners commit models, the validator scores them, and weights land on chain\">"
             "<source src=/syndrome-demo.mp4 type=video/mp4>"
             "<a href=/syndrome-demo.mp4>Download the demo video (MP4)</a></video>"
             "<p class=k style='margin-top:10px'>No audio; all narration is on screen. "
             "<a href=/syndrome-demo.mp4>Open the video file</a>.</p>") if has_video else ""
    return head("Syndrome · a Bittensor subnet for quantum error-correction decoders",
                "An open, verifiable competition to discover quantum error-correction decoders that beat correlated "
                f"PyMatching. Live on Bittensor testnet, NetUID {NETUID}.") + nav("home") + f"""
<main id=main>
<div class="hero wrap"><span class=eyebrow><span class=dot aria-hidden=true></span>Live on Bittensor testnet · NetUID {NETUID}</span>
<h1>Better quantum error-correction decoders, discovered in the open.</h1>
<p class=lede>Syndrome is a Bittensor subnet where miners compete to build decoders that make fewer logical errors than
correlated PyMatching, the strongest open-source matching decoder. Validators check every claim on fresh simulations
and pay only for statistically proven progress.</p>
<div class=btns><a class="btn primary" href=/leaderboard>View the live leaderboard</a><a class=btn href=#demo>Watch the demo</a>
<a class=btn href="{REPO}">Source on GitHub</a></div></div>

<section id=problem aria-labelledby=h-problem><div class=wrap><h2 id=h-problem>The problem</h2>
<p class=sec-sub>Quantum computers fail constantly. Error correction spreads one logical qubit over many physical qubits
and measures parity checks, called syndromes. A decoder turns each round of syndromes into a correction, and its accuracy
sets the logical error rate: whether the machine is useful at all.</p>
<div class=grid>
<div class=card><h3>Matching has a blind spot</h3><p>Minimum-weight perfect matching is fast, but cannot represent errors that trigger many checks at once, such as Y and hook errors.</p></div>
<div class=card><h3>Learned decoders close the gap</h3><p>Neural decoders like AlphaQubit beat matching on real hardware, but that research is centralised, expensive and closed.</p></div>
<div class=card><h3>Syndrome opens it up</h3><p>An exact, automatic referee turns decoder research into a public competition anyone can enter with a single ONNX file.</p></div>
</div></div></section>

<section id=how aria-labelledby=h-how><div class=wrap><h2 id=h-how>How a round works</h2>
<p class=sec-sub>No trust required: the validator simulates the errors itself, so it knows the right answer for every shot.</p>
<ol class=steps>
<li class=card><h3>Commit</h3><p>A miner publishes ONNX decoders and writes the manifest hash to its on-chain commitment.</p></li>
<li class=card><h3>Seed</h3><p>The epoch's block hash seeds the test data: unknowable in advance, identical for every validator.</p></li>
<li class=card><h3>Simulate</h3><p>Stim samples hundreds of thousands of shots under hidden, drifting noise.</p></li>
<li class=card><h3>Compare</h3><p>Each model and PyMatching decode the same shots; an exact McNemar test decides significance.</p></li>
<li class=card><h3>Pay</h3><p>Champions earn emission. Slots where nobody beats the reference are burned.</p></li>
</ol></div></section>

<section id=results aria-labelledby=h-results><div class=wrap><h2 id=h-results>Results</h2>
<p class=sec-sub>Local simulation on fresh test data. All numbers reproduce from the repository's scripts.</p>
<div class=grid>
<div class=card><div class=k>Open champion vs correlated PyMatching (d=3)</div><div class='v good'>7.1% fewer</div><div class=k>logical errors · p &lt; 10⁻⁴⁰</div></div>
<div class=card><div class=k>Lite champion, hardware-sized budget (d=3)</div><div class='v good'>5.2% fewer</div><div class=k>logical errors · p &lt; 10⁻²²</div></div>
<div class=card><div class=k>Correlated vs standard matching (d=5)</div><div class=v>14% fewer</div><div class=k>errors: why we chose the stronger reference</div></div>
<div class=card><div class=k>Calibration drift cost to the reference</div><div class=v>&lt; 1%</div><div class=k>the baseline is never handicapped</div></div>
</div></div></section>

<section id=live aria-labelledby=h-live><div class=wrap><h2 id=h-live>Live on testnet</h2>
<p class=sec-sub>Snapshot from the running validator on NetUID {NETUID}. <a href="{TAOSTATS}">See the subnet on Taostats →</a></p>
{live_panel(reports)}</div></section>

<section id=demo aria-labelledby=h-demo><div class=wrap><h2 id=h-demo>Demo</h2>
<p class=sec-sub>80 seconds of real output: miners commit models, the validator scores them, and weights land on chain.</p>
{video}</div></section>

<section id=defences aria-labelledby=h-def><div class=wrap><h2 id=h-def>Hard to game</h2>
<p class=sec-sub>Every way to get paid without real progress has a specific defence.</p>
<div class=tablewrap><table><caption class=vh>Attacks and the defences against them</caption>
<thead><tr><th scope=col>Attack</th><th scope=col>Defence</th></tr></thead><tbody>
<tr><td>Memorise the test set</td><td>Test data comes from a future block hash, drawn fresh every epoch</td></tr>
<tr><td>Overfit one noise model</td><td>Hidden noise drifts across a published range with independent channel scales</td></tr>
<tr><td>Get paid for nothing</td><td>Only statistically significant improvements are paid; empty slots are burned</td></tr>
<tr><td>Copy the leader</td><td>Byte-identical models count only for the earliest commit; behavioural fingerprints catch tweaked copies</td></tr>
<tr><td>Ship malicious code</td><td>Models are ONNX graphs: whitelisted operators, fixed weights, 50 MB cap</td></tr>
<tr><td>Game wall-clock speed</td><td>Cost is counted exactly in multiply-accumulates per shot, mapping to FPGA/ASIC budgets</td></tr>
</tbody></table></div></div></section>
</main>
{footer(_built())}
</body></html>"""


def not_found() -> str:
    """A friendly 404 page in the site's style."""
    return head("Page not found · Syndrome", "This page does not exist.", "/404") + nav("none") + """
<main id=main><div class="hero wrap"><h1>Page not found</h1>
<p class=lede>That page does not exist. It may have moved.</p>
<div class=btns><a class="btn primary" href=/>Go to the home page</a><a class=btn href=/leaderboard>View the leaderboard</a></div>
</div></main>""" + footer(_built()) + "</body></html>"
