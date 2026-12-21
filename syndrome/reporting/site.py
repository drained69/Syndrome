"""Render the public Syndrome website: a landing page with a live snapshot of the testnet validator.

Plain, script-free HTML. The look is a light, editorial "lab notebook": a tight sans for headlines, a monospace voice
for labels and numbers, hairline rules, corner-bracket frames and a dark footer. Shared pieces (head tags, navigation,
footer, page CSS) are reused by the leaderboard and 404 pages.
"""

from __future__ import annotations

import html
import random
from datetime import datetime, timezone

REPO = "https://github.com/drained69/Syndrome"
SITE = "https://trysyndrome.vercel.app"
NETUID = 745
TAOSTATS = f"https://taostats.io/subnets/{NETUID}?network=test"

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' "
           "height='32' rx='7' fill='%230b0d10'/%3E%3Cg fill='%23fff'%3E%3Ccircle cx='10' cy='10' r='3'/%3E%3Ccircle "
           "cx='22' cy='10' r='3'/%3E%3Ccircle cx='10' cy='22' r='3'/%3E%3Crect x='19' y='19' width='6' height='6' rx='1'/%3E"
           "%3C/g%3E%3C/svg%3E")

# Ink-on-paper palette; every text pair meets WCAG AA (body text >= 4.5:1).
CSS = """
@font-face{font-family:Geist;font-style:normal;font-weight:400 600;font-display:swap;src:url(/fonts/geist.woff2) format("woff2")}
@font-face{font-family:"Geist Mono";font-style:normal;font-weight:400 500;font-display:swap;src:url(/fonts/geist-mono.woff2) format("woff2")}
:root{color-scheme:light;--bg:#fff;--ink:#0b0d10;--fg:#0b0d10;--mut:#5a6068;--faint:#6f757e;--line:#e7e8ea;--wash:#f5f6f7;
--card:#fff;--acc:#0b0d10;--good:#137a3d;--bad:#b3261e;--sig:#e8590c;--sigwash:#fff1e8;
--sans:Geist,"Geist Fallback",ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;
--mono:"Geist Mono",ui-monospace,SFMono-Regular,Menlo,monospace}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:72px}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{animation:none!important;transition:none!important}}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
a{color:inherit;text-underline-offset:3px}
:focus-visible{outline:2px solid var(--ink);outline-offset:3px;border-radius:4px}
.skip{position:absolute;left:12px;top:-60px;z-index:20;background:var(--ink);color:#fff;padding:10px 14px;border-radius:8px}
.skip:focus{top:10px}
.vh{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.wrap{max-width:1120px;margin:0 auto;padding-left:24px;padding-right:24px}
.mono{font-family:var(--mono)}

/* navigation */
nav.top{position:sticky;top:0;z-index:10;background:color-mix(in srgb,#fff 86%,transparent);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
nav.top .wrap{display:flex;align-items:center;gap:4px;min-height:64px}
.brand{display:inline-flex;align-items:center;gap:9px;font-weight:600;font-size:17px;letter-spacing:-.02em;text-decoration:none;padding:8px 0}
.brand img{width:22px;height:22px}
nav.top .links{display:flex;gap:2px;margin:0 auto}
nav.top a.l{font-size:14px;color:var(--mut);text-decoration:none;padding:10px 12px;border-radius:8px}
nav.top a.l:hover,nav.top a.l[aria-current]{color:var(--ink)}
nav.top .right{display:flex;align-items:center;gap:6px;margin-left:auto}
.menu{display:none;position:relative}
.menu summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:8px;min-height:38px;padding:0 12px;border:1px solid var(--line);border-radius:10px;font:500 13px var(--sans)}
.menu summary::-webkit-details-marker{display:none}
.menu summary i,.menu summary i::before,.menu summary i::after{display:block;width:14px;height:1.5px;background:var(--ink);position:relative;transition:transform .2s}
.menu summary i::before,.menu summary i::after{content:"";position:absolute;left:0}.menu summary i::before{top:-4.5px}.menu summary i::after{top:4.5px}
.menu[open] summary i{background:transparent}.menu[open] summary i::before{top:0;transform:rotate(45deg)}.menu[open] summary i::after{top:0;transform:rotate(-45deg)}
.menu .panel{position:absolute;right:0;top:calc(100% + 8px);width:min(260px,calc(100vw - 48px));background:#fff;border:1px solid var(--line);border-radius:12px;padding:8px;box-shadow:0 12px 32px rgba(11,13,16,.1)}
.menu .panel a{display:block;padding:11px 12px;border-radius:8px;text-decoration:none;font-size:15px}.menu .panel a:hover{background:var(--wash)}
.menu .panel hr{border:0;border-top:1px solid var(--line);margin:6px 4px}
@media (max-width:860px){nav.top .links{display:none}.menu{display:block}}
@media (max-width:520px){nav.top .gh{display:none}}
@media (max-width:380px){nav.top .btn.dark{display:none}}

/* buttons, chips */
.btn{display:inline-flex;align-items:center;gap:8px;min-height:42px;padding:0 16px;border-radius:10px;font:500 14px var(--sans);text-decoration:none;border:1px solid var(--line);background:#fff;color:var(--ink);transition:background .15s}
.btn:hover{background:var(--wash)}.btn.dark{background:var(--ink);border-color:var(--ink);color:#fff}.btn.dark:hover{background:#262a30}
.btn.sm{min-height:38px;padding:0 13px;font-size:13px}
.btns{display:flex;flex-wrap:wrap;gap:10px;justify-content:center}
.chip{display:inline-block;font:450 12px var(--mono);color:var(--mut);background:var(--wash);padding:5px 9px;border-radius:3px;letter-spacing:-.01em}
.status{display:inline-flex;align-items:center;gap:9px;font:500 11px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:#9a3d07;background:var(--sigwash);padding:6px 12px;border-radius:99px}
.status i{width:6px;height:6px;border-radius:50%;background:var(--sig);animation:blink 1.6s ease-in-out infinite}.status b{font-weight:500;color:#d9a27f}
@keyframes blink{50%{opacity:.25}}

/* hero */
.hero{text-align:center;padding-top:88px;padding-bottom:28px}
.kicker{font:400 13px var(--mono);color:var(--mut);margin:0 0 18px}
h1{font-weight:500;font-size:clamp(36px,5.6vw,62px);line-height:1.04;letter-spacing:-.05em;margin:0 auto 22px;max-width:900px;text-wrap:balance}
.lede{font-size:18px;line-height:1.6;color:var(--mut);max-width:640px;margin:0 auto 30px;text-wrap:pretty}
.hero .status{margin-top:26px}

/* bracket frame */
.frame{position:relative;padding:28px}
.frame::before,.frame::after,.frame>.c1,.frame>.c2{content:"";position:absolute;width:14px;height:14px;border:0 solid var(--ink)}
.frame::before{top:0;left:0;border-top-width:1px;border-left-width:1px}.frame::after{top:0;right:0;border-top-width:1px;border-right-width:1px}
.frame>.c1{bottom:0;left:0;border-bottom-width:1px;border-left-width:1px}.frame>.c2{bottom:0;right:0;border-bottom-width:1px;border-right-width:1px}
.lattice{display:block;width:100%;max-width:400px;height:auto;margin:0 auto}
.lattice .q{fill:#fff;stroke:var(--ink);stroke-width:1.2}
.lattice .sx{fill:#f1f2f4}.lattice .sz{fill:#fff;stroke:#d9dbdf;stroke-dasharray:2 3}
.lattice .hit{fill:var(--sig);opacity:.9;animation:pulse 2.4s ease-in-out infinite}
.lattice .err{fill:var(--ink)}.lattice .path{stroke:var(--ink);stroke-width:1.4;stroke-dasharray:4 4;fill:none}
@keyframes pulse{50%{opacity:.35}}
.legend{display:flex;justify-content:center;flex-wrap:wrap;gap:8px 22px;margin-top:14px;font:12px var(--mono);color:var(--mut)}
.legend span{display:inline-flex;align-items:center;gap:7px}.legend i{width:10px;height:10px;display:inline-block}

/* stats */
.stats{display:grid;grid-template-columns:repeat(4,1fr);margin:72px auto 0}
.stats>div{text-align:center;padding:10px 18px;border-left:1px solid var(--line)}.stats>div:first-child{border-left:0}
.stats .n{font-weight:500;font-size:44px;letter-spacing:-.04em;line-height:1.1;font-variant-numeric:tabular-nums}
.stats sup{font-size:.5em;vertical-align:.85em;letter-spacing:0}.note sup{font-size:.8em}
.stats .d{font-size:13px;color:var(--mut);margin-top:6px;line-height:1.45}
@media (max-width:760px){.stats{grid-template-columns:1fr 1fr;row-gap:28px}.stats>div:nth-child(3){border-left:0}.stats .n{font-size:36px}}

/* built-with strip */
.strip{margin-top:96px;text-align:center}.strip p{font-weight:500;margin:0 0 18px}
.strip ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(5,1fr);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.strip li{padding:20px 8px;border-left:1px solid var(--line);font:500 15px var(--mono);color:#3b4048}.strip li:first-child{border-left:0}
@media (max-width:760px){.strip ul{grid-template-columns:1fr 1fr 1fr}.strip li{border-bottom:1px solid var(--line);border-left:0}}

/* sections */
section.s{padding-top:120px}
h2.big{font:500 clamp(26px,3.6vw,40px)/1.15 var(--mono);letter-spacing:-.04em;margin:16px 0 18px}
h2.sans{font:500 clamp(32px,4.4vw,50px)/1.05 var(--sans);letter-spacing:-.045em;margin:0}
.sub{color:var(--mut);max-width:560px;margin:0;font-size:16px}
.split{display:grid;grid-template-columns:1fr 1fr;gap:56px;align-items:start}
.split>*{min-width:0}
@media (max-width:860px){.split{grid-template-columns:1fr;gap:32px}section.s{padding-top:88px}}
.head{display:grid;grid-template-columns:1fr 1fr;gap:56px;align-items:end;padding-bottom:28px;border-bottom:1px solid var(--ink);margin-bottom:36px}
@media (max-width:860px){.head{grid-template-columns:1fr;gap:16px}}
.head-row{display:flex;justify-content:space-between;align-items:end;gap:24px;flex-wrap:wrap;margin-bottom:36px}

/* steps */
ol.steps{list-style:none;counter-reset:s;margin:22px 0 0;padding:0}
ol.steps li{counter-increment:s;padding:18px 0;border-top:1px solid var(--line);display:grid;grid-template-columns:44px 1fr;gap:4px}
ol.steps li:first-child{border-top:0}
ol.steps li::before{content:"0" counter(s);font:500 12px var(--mono);color:var(--faint);padding-top:7px}
ol.steps h3{font:500 22px var(--mono);letter-spacing:-.03em;margin:0 0 4px;justify-self:start;padding:0 6px;margin-left:-6px}
ol.steps li:first-child h3{background:var(--ink);color:#fff}
ol.steps p{grid-column:2;margin:0;color:var(--mut);font-size:15px}

/* terminal-ish report card */
pre.out{margin:0;font:12.5px/1.75 var(--mono);color:#3b4048;white-space:pre;overflow-x:auto}
pre.out b{color:var(--ink);font-weight:500}pre.out .g{color:var(--good)}pre.out .o{color:#b4440a}pre.out .f{color:var(--faint)}

/* bars and key-value rows */
.bars{font-family:var(--mono);font-size:13px}
.bars .cap{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);margin:0 0 10px}
.bar{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(60px,2fr) 56px;gap:14px;align-items:center;padding:5px 0}
.bar .t{height:6px;background:var(--wash);position:relative}.bar .t i{position:absolute;inset:0 auto 0 0;background:#b9bec5}
.bar.me .t i{background:var(--ink)}.bar.me span:first-child{color:var(--ink);font-weight:500}
.bar span{color:var(--mut)}.bar span:first-child{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.bar span:last-child{text-align:right;color:var(--ink)}
.bars+.bars{margin-top:26px}
@media (max-width:560px){.bar{grid-template-columns:minmax(0,1fr) 48px;row-gap:4px;padding:6px 0}.bar span:first-child{grid-column:1/-1;white-space:normal}}
dl.kv{margin:0}.kv div{display:grid;grid-template-columns:140px 1fr;gap:16px;padding:14px 0;border-top:1px solid var(--line);font-size:14px}
.kv div:first-child{border-top:0}.kv dt{color:var(--mut)}.kv dd{margin:0}
@media (max-width:520px){.kv div{grid-template-columns:1fr;gap:2px}}
.note{font:12px var(--mono);color:var(--faint);margin-top:14px}
.link{font-size:14px;font-weight:500;text-decoration:none}.link:hover{text-decoration:underline}

/* live */
.live{display:grid;grid-template-columns:1fr 1fr;gap:56px}.live>*{min-width:0}
@media (max-width:860px){.live{grid-template-columns:1fr;gap:32px}}
.champ .n{font-weight:500;font-size:72px;letter-spacing:-.05em;line-height:1;color:var(--good);font-variant-numeric:tabular-nums}
.champ .d{color:var(--mut);margin:12px 0 0;font-size:15px;max-width:420px}
code{font:12.5px var(--mono);background:var(--wash);padding:2px 6px;border-radius:3px;overflow-wrap:anywhere}

/* video */
video{display:block;width:100%;height:auto;aspect-ratio:16/9;background:#0b0d10}

/* defences */
.def{display:grid;grid-template-columns:1fr 1fr}
.def div{padding:22px 24px 22px 0;border-bottom:1px solid var(--line)}
.def div:nth-child(even){padding-left:24px;border-left:1px solid var(--line)}
.def h3{font:500 15px var(--mono);margin:0 0 6px;letter-spacing:-.02em}.def p{margin:0;color:var(--mut);font-size:15px}
@media (max-width:760px){.def{grid-template-columns:1fr}.def div:nth-child(even){padding-left:0;border-left:0}}

/* setup */
ol.setup{list-style:none;margin:0;padding:0;counter-reset:k}
ol.setup>li{counter-increment:k;display:grid;grid-template-columns:28px minmax(0,1fr);gap:14px;padding-bottom:30px}
ol.setup>li::before{content:counter(k);width:22px;height:22px;display:grid;place-items:center;font:11px var(--mono);color:var(--mut);background:var(--wash);border-radius:3px;margin-top:2px}
ol.setup h3{font-size:15px;font-weight:500;margin:0}ol.setup .hint{font:12px var(--mono);color:var(--faint);margin:2px 0 12px}
.cmdwrap{position:relative;margin:0 0 8px}.cmdwrap .cmd{margin:0;padding-right:72px}
.cmd{font:12.5px/1.7 var(--mono);color:#3b4048;border:1px solid var(--line);border-radius:6px;padding:12px 14px;margin:0 0 8px;overflow-x:auto;white-space:pre}

.copy{position:absolute;top:8px;right:8px;font:500 11px var(--mono);color:var(--mut);background:#fff;border:1px solid var(--line);border-radius:6px;padding:4px 8px;cursor:pointer}
.copy:hover{color:var(--ink)}
/* tables (shared with the leaderboard) */
.tablewrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:11px 12px;border-bottom:1px solid var(--line);text-align:left;font-size:14px;vertical-align:top}
th{font:500 11px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint);border-bottom-color:var(--ink)}
td.r,th.r{text-align:right}

/* closing call to action */
.cta{margin-top:140px;border:1px dashed #c9ccd1;padding:88px 24px;text-align:center}
.cta h2{font:500 clamp(30px,4.4vw,52px)/1.1 var(--mono);letter-spacing:-.05em;margin:0 0 14px}
.cta p{color:var(--mut);margin:0 auto 28px;max-width:520px}

/* footer */
footer.site{margin-top:120px;background:var(--ink);color:#c2c6cc;padding:64px 0 0;overflow:hidden}
footer.site .cols{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:32px}
@media (max-width:760px){footer.site .cols{grid-template-columns:1fr 1fr}footer.site .about{grid-column:1/-1}}
footer.site .brand{color:#fff;margin:0 0 14px}footer.site p{font-size:14px;line-height:1.6;max-width:340px;margin:0;color:#a4a9b1}
footer.site .fh{font:500 12px var(--mono);color:#fff;margin:0 0 14px}
footer.site ul{list-style:none;margin:0;padding:0}footer.site li{margin:0 0 9px}
footer.site li a{color:#a4a9b1;font-size:14px;text-decoration:none}footer.site li a:hover{color:#fff}
footer.site .legal{display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;border-top:1px solid #23272d;margin-top:48px;padding:22px 0;font-size:12px;color:#8a9099}
footer.site .mark{display:block;width:100%;height:auto;margin-top:8px}
footer.site .mark text{font:500 300px var(--sans);fill:none;stroke:#4a5059;stroke-width:1.2;stroke-dasharray:3 4}
"""


# Restyles the validator's leaderboard markup to match the site (applied after the leaderboard's own CSS).
LEADERBOARD_CSS = """
:root,:root:root{color-scheme:light;--bg:#fff;--fg:#0b0d10;--mut:#5a6068;--line:#e7e8ea;--card:#fff;--acc:#0b0d10;--good:#137a3d;--bad:#b3261e}
@media (prefers-color-scheme:dark){:root{--bg:#fff;--fg:#0b0d10;--mut:#5a6068;--line:#e7e8ea;--card:#fff;--acc:#0b0d10;--good:#137a3d;--bad:#b3261e}}
body{font:15px/1.55 var(--sans);background:#fff;color:var(--ink)}
main{max-width:1120px;padding:72px 24px 0}
main>h1{font:500 clamp(36px,5vw,56px)/1.05 var(--sans);letter-spacing:-.05em;margin:0 0 16px}
main>h1::before{content:"Live leaderboard";display:block;font:400 13px var(--mono);letter-spacing:0;color:var(--mut);margin-bottom:16px}
main>.sub{font-size:17px;max-width:none;padding-right:max(0px,calc(100% - 680px));padding-bottom:36px;border-bottom:1px solid var(--ink);margin-bottom:8px}
main>h2{font:500 22px var(--mono);letter-spacing:-.03em;margin:64px 0 18px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.grid{gap:0;border-top:1px solid var(--line);border-left:1px solid var(--line);grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.card{border:0;border-right:1px solid var(--line);border-bottom:1px solid var(--line);border-radius:0;padding:22px}
.card>.k:first-child{font:12px var(--mono);color:var(--mut);margin-bottom:14px}
.v{font-weight:500;font-size:34px;letter-spacing:-.04em}.v.none{font:500 15px var(--sans);color:var(--ink);letter-spacing:0;margin-bottom:2px}
.tag{font:12px var(--mono);border:0;background:var(--wash);border-radius:3px;padding:3px 8px;color:var(--mut)}
.tablewrap{border:0;border-radius:0;background:transparent}
th{background:transparent}td{font-size:14px}td code{font-size:12px}
svg text{font:11px var(--mono);fill:var(--faint)}
.foot{font:12px var(--mono);color:var(--faint);margin-top:40px}
"""


def _built() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def head(title: str, description: str, path: str = "/", extra_css: str = "") -> str:
    """Shared <head>: title, description, social cards, favicon, fonts and styles."""
    e = html.escape
    url = SITE + path
    return (f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8>"
            f"<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{e(title)}</title><meta name=description content=\"{e(description)}\">"
            f"<link rel=canonical href=\"{url}\"><link rel=icon href=\"{FAVICON}\"><meta name=theme-color content='#ffffff'>"
            f"<link rel=preload href=/fonts/geist.woff2 as=font type=font/woff2 crossorigin>"
            f"<link rel=preload href=/fonts/geist-mono.woff2 as=font type=font/woff2 crossorigin>"
            f"<meta property=og:type content=website><meta property=og:site_name content=Syndrome>"
            f"<meta property=og:url content=\"{url}\"><meta property=og:title content=\"{e(title)}\">"
            f"<meta property=og:description content=\"{e(description)}\">"
            f"<meta property=og:image content=\"{SITE}/og.png\"><meta property=og:image:width content=1200>"
            f"<meta property=og:image:height content=630><meta name=twitter:card content=summary_large_image>"
            f"<style>{CSS}{extra_css}</style></head><body>")


def nav(current: str = "home") -> str:
    """Shared top bar with a skip link; `current` marks the active page for screen readers."""
    home = "" if current == "home" else "/"
    lb = " aria-current=page" if current == "leaderboard" else ""
    return (f"<a class=skip href=#main>Skip to content</a>"
            f"<nav class=top aria-label=Main><div class=wrap>"
            f"<a class=brand href=/><img src=\"{FAVICON}\" alt=\"\" width=22 height=22>syndrome</a>"
            f"<div class=links><a class=l href={home}#how>How it works</a><a class=l href={home}#results>Results</a>"
            f"<a class=l href={home}#live>Live</a><a class=l href=/leaderboard{lb}>Leaderboard</a>"
            f"<a class=l href=\"{REPO}#readme\">Docs</a></div>"
            f"<div class=right><a class='btn sm gh' href=\"{REPO}\">GitHub</a>"
            f"<a class='btn sm dark' href={home}#start>Start mining</a>"
            f"<details class=menu><summary aria-label='Open menu'><i aria-hidden=true></i>Menu</summary><div class=panel>"
            f"<a href={home}#how>How it works</a><a href={home}#results>Results</a><a href={home}#live>Live on testnet</a>"
            f"<a href=/leaderboard{lb}>Leaderboard</a><a href={home}#demo>Demo</a><a href={home}#start>Start mining</a><hr>"
            f"<a href=\"{REPO}#readme\">Docs</a><a href=\"{REPO}\">GitHub</a></div></details></div></div></nav>")


def footer(built: str) -> str:
    return f"""<footer class=site><div class=wrap><div class=cols>
<div class=about><a class=brand href=/><img src="{FAVICON}" alt="" width=22 height=22>syndrome</a>
<p>A Bittensor subnet where miners build quantum error-correction decoders and validators pay only for
statistically proven progress over correlated PyMatching.</p></div>
<div><h2 class=fh>Product</h2><ul><li><a href=/#how>How it works</a></li><li><a href=/#results>Results</a></li>
<li><a href=/#live>Live on testnet</a></li><li><a href=/leaderboard>Leaderboard</a></li><li><a href=/#demo>Demo</a></li></ul></div>
<div><h2 class=fh>Build</h2><ul><li><a href=/#start>Start mining</a></li><li><a href="{REPO}#12-validating-guide">Run a validator</a></li>
<li><a href="{REPO}#6-the-model-contract-what-miners-submit">Model contract</a></li><li><a href="{REPO}#readme">Documentation</a></li></ul></div>
<div><h2 class=fh>Project</h2><ul><li><a href="{REPO}">GitHub</a></li><li><a href="{TAOSTATS}">Taostats</a></li>
<li><a href="{REPO}/blob/HEAD/LICENSE">MIT licence</a></li></ul></div></div>
<div class=legal><span>© 2026 Syndrome · Built for the Bittensor Global Hackathon, Track 1</span><span>Snapshot built {built}</span></div></div>
<svg class=mark viewBox="0 0 1200 250" aria-hidden=true focusable=false><text x="600" y="235" text-anchor=middle textLength="1170" lengthAdjust=spacingAndGlyphs>syndrome</text></svg>
</footer>
<script>
(function () {{
  var menu = document.querySelector(".menu");
  if (menu) {{
    menu.querySelectorAll("a").forEach(function (a) {{ a.addEventListener("click", function () {{ menu.open = false; }}); }});
    document.addEventListener("click", function (e) {{ if (menu.open && !menu.contains(e.target)) menu.open = false; }});
    document.addEventListener("keydown", function (e) {{
      if (e.key === "Escape" && menu.open) {{ menu.open = false; menu.querySelector("summary").focus(); }}
    }});
  }}
  document.querySelectorAll(".cmd").forEach(function (el) {{
    var text = el.innerText.trim();
    var b = document.createElement("button");
    b.type = "button"; b.className = "copy"; b.textContent = "copy";
    b.setAttribute("aria-label", "Copy command");
    function flash(msg) {{ b.textContent = msg; setTimeout(function () {{ b.textContent = "copy"; }}, 1800); }}
    function fallback() {{
      var ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      var ok = false; try {{ ok = document.execCommand("copy"); }} catch (e) {{}}
      ta.remove();
      if (ok) {{ flash("copied"); return; }}
      var range = document.createRange(); range.selectNodeContents(el);
      var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(range);
      flash("press \u2318C");
    }}
    b.addEventListener("click", function () {{
      if (navigator.clipboard && window.isSecureContext) {{
        navigator.clipboard.writeText(text).then(function () {{ flash("copied"); }}, fallback);
      }} else {{ fallback(); }}
    }});
    var wrap = document.createElement("div");
    wrap.className = "cmdwrap";
    el.parentNode.insertBefore(wrap, el);
    wrap.appendChild(el); wrap.appendChild(b);
  }});
}})();
</script>"""


def lattice() -> str:
    """An original illustration: a distance-5 surface-code patch with a short error chain and the syndrome it lights up."""
    rnd = random.Random(NETUID)
    d, s, ox, oy = 5, 86, 24, 24
    out = []
    for r in range(d - 1):  # parity-check plaquettes between data qubits, in a checkerboard
        for c in range(d - 1):
            cls = "sx" if (r + c) % 2 == 0 else "sz"
            out.append(f"<rect class={cls} x={ox + c * s} y={oy + r * s} width={s} height={s} />")
    for r, c in ((0, 1), (1, 1), (2, 3), (3, 2)):  # the checks the errors trigger
        out.append(f"<rect class=hit x={ox + c * s + 18} y={oy + r * s + 18} width={s - 36} height={s - 36} "
                   f"style='animation-delay:{rnd.random() * 1.5:.2f}s'/>")
    chain = [(1, 1), (1, 2), (2, 2), (2, 3), (3, 3)]
    pts = " ".join(f"{ox + c * s},{oy + r * s}" for r, c in chain)
    out.append(f"<polyline class=path points='{pts}'/>")
    for r in range(d):
        for c in range(d):
            cls = "q err" if (r, c) in {(1, 2), (2, 3)} else "q"
            out.append(f"<circle class='{cls}' cx={ox + c * s} cy={oy + r * s} r='9'/>")
    w, h = 2 * ox + (d - 1) * s, 2 * oy + (d - 1) * s
    return (f"<svg class=lattice viewBox='0 0 {w} {h}' role=img aria-label='A surface-code patch: two physical errors "
            f"light up four parity checks, and the decoder must infer the correction from those checks alone.'>"
            f"{''.join(out)}</svg>")


def live_panel(reports: list[dict]) -> str:
    e = html.escape
    if not reports:
        return "<p class=sub>The validator has not finished an epoch yet.</p>"
    r = reports[-1]
    champs = r.get("champions", {})
    weights = r.get("weights", {})
    burn = weights.get("-1", 0.0)
    if champs:
        slot, c = max(champs.items(), key=lambda kv: kv[1]["improvement"])
        champ = (f"<span class=chip>current champion · {e(slot)}</span>"
                 f"<div class=n style='margin-top:22px'>{100 * c['improvement']:.1f}%</div>"
                 f"<p class=d>fewer logical errors than correlated PyMatching, on shots nobody saw before the epoch. "
                 f"uid {c['uid']} · <code title=\"{e(c['hotkey'])}\">{e(c['hotkey'][:10])}…</code></p>")
    else:
        champ = ("<span class=chip>current champion</span><div class=n style='margin-top:22px;color:var(--ink)'>none</div>"
                 "<p class=d>Every slot's emission is burned until a model beats the reference.</p>")
    rows = "".join(
        f"<div class='bar{' me' if k != '-1' else ''}'><span>{'burn' if k == '-1' else 'uid ' + e(k)}</span>"
        f"<span class=t><i style='width:{100 * w:.1f}%'></i></span><span>{100 * w:.1f}%</span></div>"
        for k, w in sorted(weights.items(), key=lambda kv: -kv[1]))
    subs = r.get("submissions", [])
    block = r.get("block")
    block_txt = f"{block:,}" if isinstance(block, int) else e(str(block))
    return (f"<div class=live><div class=champ>{champ}</div><div>"
            f"<div class=bars><p class=cap>weights this epoch</p>{rows}</div>"
            f"<dl class=kv style='margin-top:26px'><div><dt>Epoch block</dt><dd class=mono>{block_txt}</dd></div>"
            f"<div><dt>Evaluations</dt><dd>{len(subs)} models · {len(reports)} epochs recorded</dd></div>"
            f"<div><dt>Earned</dt><dd>{100 * (1 - burn):.0f}% of miner emission; the rest burns where nobody beat the "
            f"reference</dd></div></dl>"
            f"<p style='margin:18px 0 0'><a class=link href=/leaderboard>Full leaderboard →</a></p></div></div>")


def landing(reports: list[dict], has_video: bool) -> str:
    video = ("<div class=frame><span class=c1></span><span class=c2></span>"
             "<video controls preload=none playsinline poster=/poster.jpg width=1280 height=720 "
             "aria-label=\"Syndrome demo: miners commit models, the validator scores them, and weights land on chain, on a local chain and on testnet\">"
             "<source src=/syndrome-demo.mp4 type=video/mp4>"
             "<a href=/syndrome-demo.mp4>Download the demo video (MP4)</a></video></div>"
             "<p class=note>2 min 25 s · no audio, narration is on screen · local chain rehearsal, live testnet run, pitch · "
             "<a href=/syndrome-demo.mp4>open the file</a></p>") if has_video else ""
    return head("Syndrome · a Bittensor subnet for quantum error-correction decoders",
                "An open, verifiable competition to discover quantum error-correction decoders that beat correlated "
                f"PyMatching. Live on Bittensor testnet, NetUID {NETUID}.") + nav("home") + f"""
<main id=main>
<header class="hero wrap">
<p class=kicker>Every logical error, counted.</p>
<h1>Syndrome, the subnet that discovers better quantum decoders.</h1>
<p class=lede>Miners submit decoders as ONNX files. Validators simulate fresh quantum errors every epoch and pay only
for models that make statistically fewer logical errors than correlated PyMatching.</p>
<div class=btns><a class="btn dark" href=/leaderboard>View the leaderboard</a><a class=btn href=#demo>Watch the demo</a></div>
<span class=status><i></i>live on testnet <b aria-hidden=true>|</b> netuid {NETUID}</span>
</header>

<div class=wrap style="margin-top:56px">
<div class=frame><span class=c1></span><span class=c2></span>{lattice()}
<div class=legend><span><i style="background:var(--ink);border-radius:50%"></i>physical error</span>
<span><i style="background:var(--sig)"></i>triggered check (the syndrome)</span>
<span><i style="background:#f1f2f4;border:1px solid #d9dbdf"></i>parity check</span></div></div>

<div class=stats>
<div><div class=n>7.1%</div><div class=d>fewer logical errors than correlated PyMatching at d=3</div></div>
<div><div class=n>5.2%</div><div class=d>fewer on a hardware-sized budget of 20k MACs per shot</div></div>
<div><div class=n>10<sup>−40</sup></div><div class=d>p-value bound: paid only when the gain is statistically real</div></div>
<div><div class=n>200k</div><div class=d>fresh shots per model per epoch, seeded by a future block hash</div></div>
</div>

<div class=strip><p>Built on open, auditable tools</p>
<ul><li>Bittensor</li><li>Stim</li><li>PyMatching</li><li>ONNX</li><li>PyTorch</li></ul></div>
</div>

<section class="s wrap" id=how aria-labelledby=h-how>
<div class=split><div>
<span class=chip>How it works</span>
<h2 class=big id=h-how>No trust needed.<br>The validator knows<br>every answer.</h2>
<p class=sub>The validator simulates the errors itself, so it knows the right correction for every shot. A miner's
claim is never taken on faith; it is re-measured every epoch.</p>
<ol class=steps>
<li><h3>Commit</h3><p>A miner publishes ONNX decoders and writes their hash to its on-chain commitment.</p></li>
<li><h3>Seed</h3><p>The epoch's block hash seeds the test data: unknowable in advance, identical for every validator.</p></li>
<li><h3>Simulate</h3><p>Stim samples hundreds of thousands of shots under hidden, drifting noise.</p></li>
<li><h3>Compare</h3><p>Each model and PyMatching decode the same shots; an exact McNemar test decides significance.</p></li>
<li><h3>Pay</h3><p>Champions earn emission. Slots where nobody beats the reference are burned.</p></li>
</ol></div>
<div class=frame><span class=c1></span><span class=c2></span>
<pre class=out tabindex=0 aria-label="Example of a validator epoch report"><span class=f># epoch report · netuid {NETUID}</span>
<b>task</b>        sc-d3 · open (≤ 2,000,000 MACs/shot)
<b>shots</b>       200,000  seed = blockhash(epoch)
<b>noise</b>       hidden drift, per-channel scales

<b>reference</b>   correlated pymatching
<b>model</b>       uid 2 · sc-d3.onnx · 73,245 MACs
<b>wins</b>        1,042   <span class=f>model right, reference wrong</span>
<b>losses</b>        590   <span class=f>reference right, model wrong</span>
<b>p-value</b>     1.4e-29 <span class=f>exact McNemar, Bonferroni</span>

<b>verdict</b>     <span class=g>champion · significant</span>
<b>weight</b>      <span class=o>70% of slot</span>, tail pool 30%</pre></div></div>
</section>

<section class="s wrap" id=results aria-labelledby=h-results>
<div class=head><h2 class=sans id=h-results>Fewer errors.<br>Proven, not claimed.</h2>
<p class=sub>Local simulation on fresh test data, against the strongest open-source matching decoder. Every number
reproduces from the repository's scripts.</p></div>
<div class=split><div>
<div class=bars><p class=cap>logical errors, relative · d=3 · lower is better</p>
<div class=bar><span>Correlated PyMatching</span><span class=t><i style="width:100%"></i></span><span>100.0</span></div>
<div class='bar me'><span>Open champion</span><span class=t><i style="width:92.9%"></i></span><span>92.9</span></div>
<div class='bar me'><span>Lite champion</span><span class=t><i style="width:94.8%"></i></span><span>94.8</span></div></div>
<div class=bars><p class=cap>why this reference · d=5</p>
<div class=bar><span>Standard matching</span><span class=t><i style="width:100%"></i></span><span>100</span></div>
<div class='bar me'><span>Correlated matching</span><span class=t><i style="width:86%"></i></span><span>86</span></div></div>
<p class=note>Scaled so the reference is 100. Open: p &lt; 10<sup>−40</sup>. Lite: p &lt; 10<sup>−22</sup>.</p></div>
<dl class=kv>
<div><dt>Right answers</dt><dd>Exact: the validator simulated every error, so each shot is scored against ground truth.</dd></div>
<div><dt>Significance</dt><dd>Exact McNemar test on disagreements, Bonferroni-corrected across slots.</dd></div>
<div><dt>Cost</dt><dd>Counted in multiply-accumulates per shot, which maps to FPGA and ASIC budgets.</dd></div>
<div><dt>Fair baseline</dt><dd>Calibration drift costs the reference less than 1%, so it is never handicapped.</dd></div>
<div><dt>On testnet</dt><dd>Miner uid 2 holds the d=3 open slot and earns 25% of miner emission.</dd></div>
</dl></div>
</section>

<section class="s wrap" id=live aria-labelledby=h-live>
<div class=head-row><div><span class=chip>Live on testnet</span>
<h2 class=big id=h-live>The validator is running.<br>This is its last epoch.</h2></div>
<a class="btn sm" href="{TAOSTATS}">Subnet on Taostats →</a></div>
{live_panel(reports)}
</section>

<section class="s wrap" id=demo aria-labelledby=h-demo>
<div class=head-row><div><span class=chip>Demo</span>
<h2 class=big id=h-demo>Commit, score, pay.<br>Live on testnet.</h2></div></div>
{video}
</section>

<section class="s wrap" id=defences aria-labelledby=h-def>
<div class=head><h2 class=sans id=h-def>Built to be<br>hard to game.</h2>
<p class=sub>Every way to get paid without real progress has a specific defence.</p></div>
<div class=def>
<div><h3>Memorise the test set</h3><p>Test data comes from a future block hash, drawn fresh every epoch.</p></div>
<div><h3>Overfit one noise model</h3><p>Hidden noise drifts across a published range with independent channel scales.</p></div>
<div><h3>Get paid for nothing</h3><p>Only statistically significant improvements are paid; empty slots are burned.</p></div>
<div><h3>Copy the leader</h3><p>Identical models count only for the earliest commit; behavioural fingerprints catch tweaked copies.</p></div>
<div><h3>Ship malicious code</h3><p>Models are ONNX graphs: whitelisted operators, fixed weights, 50 MB cap.</p></div>
<div><h3>Game wall-clock speed</h3><p>Cost is counted exactly in multiply-accumulates, not timed.</p></div>
</div>
</section>

<section class="s wrap" id=start aria-labelledby=h-start>
<div class=split><div>
<span class=chip>Start mining</span>
<h2 class=big id=h-start>Enter with<br>one ONNX file.</h2>
<p class=sub>Train a decoder on your laptop, commit its hash, then publish it. No GPU server and no uptime
requirement: validators fetch and score your model themselves.</p>
<p style="margin-top:22px"><a class="btn sm" href="{REPO}#11-mining-guide">Full mining guide →</a></p></div>
<ol class=setup>
<li><div><h3>Install</h3><p class=hint>Python 3.10 or newer</p>
<div class=cmd>git clone {REPO} && cd Syndrome
make install && make test</div></div></li>
<li><div><h3>Train a decoder</h3><p class=hint>or bring any ONNX model that meets the contract</p>
<div class=cmd>python scripts/training/train_mlp.py --task sc-d3 \\
  --hidden 64 64 --out runs/miner/sc-d3.onnx</div></div></li>
<li><div><h3>Commit first, then upload</h3><p class=hint>the earliest commitment owns a model</p>
<div class=cmd>python neurons/miner.py \\
  --model sc-d3=https://&lt;host&gt;/sc-d3.onnx:runs/miner/sc-d3.onnx \\
  --manifest-out runs/miner/manifest.json \\
  --manifest-url https://&lt;host&gt;/manifest.json \\
  --netuid {NETUID} --network test --wallet.name miner</div></div></li>
</ol></div>
</section>

<div class=wrap><div class=cta>
<h2>Beat the reference.</h2>
<p>Open source and MIT licensed. Every gain is measured on fresh physics and paid on chain.</p>
<div class=btns><a class="btn dark" href=#start>Start mining →</a><a class=btn href=/leaderboard>View the leaderboard</a></div>
</div></div>
</main>
{footer(_built())}
</body></html>"""


def not_found() -> str:
    """A friendly 404 page in the site's style."""
    return head("Page not found · Syndrome", "This page does not exist.", "/404") + nav("none") + """
<main id=main><header class="hero wrap" style="padding-bottom:40px"><p class=kicker>404 · no syndrome here</p>
<h1>Page not found.</h1><p class=lede>That page does not exist. It may have moved.</p>
<div class=btns><a class="btn dark" href=/>Go to the home page</a><a class=btn href=/leaderboard>View the leaderboard</a></div>
</header></main>""" + footer(_built()) + "</body></html>"
