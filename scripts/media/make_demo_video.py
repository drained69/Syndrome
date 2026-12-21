"""Render the demo video from real run outputs (no mock data).

Inputs (produced by scripts/deploy/localnet_demo.py):
  runs/localnet_demo.log                    terminal output of the on-chain run
  runs/localnet/validator/leaderboard.html  the validator's leaderboard
  runs/localnet/chain_result.json           incentive read back from the chain
And from the live testnet deployment (NetUID 745):
  runs/testnet/session.log                  miner commit and a validator epoch, copied from their terminals
  runs/testnet/chain_result.json            incentive and dividends read back from testnet

    python scripts/media/make_demo_video.py        # -> docs/demo/syndrome-demo.mp4

Needs ffmpeg and Node with Playwright. Either Playwright's own Chromium, or
`playwright-core` plus an installed Chrome:
    npm install --prefix runs/video playwright-core
    PW_CHANNEL=chrome python scripts/media/make_demo_video.py
"""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "demo"
WORK = ROOT / "runs" / "video"

SKIP = re.compile(r"mnemonic|write this|way to recover|help: once|e\[3J|generating new|created wallet|coldkey Type|"
                  r"hotkey Type|^\s+path\s|coldkey_ss58|^\s+(coldkey|hotkey)\s|retrying|^\s*$|manifest written|^\$ btcli|"
                  r"Enter password|wrong password|unlocking coldkeys|^\s*(INFO|WARNING)\b|\d{4}-\d\d-\d\d \d\d:\d\d:\d\d")


def terminal_lines() -> list[str]:
    raw = (ROOT / "runs" / "localnet_demo.log").read_text().splitlines()
    out = []
    for line in raw:
        if SKIP.search(line):
            continue
        line = re.sub(r"/\S*/bin/python\S*", "python", line)
        line = line.replace(str(ROOT) + "/", "")
        line = re.sub(r"--model (\S+?)=(\S+?):\S+", r"--model \1=\2", line)
        if line.startswith("$ ") and len(line) > 150:
            line = line[:147] + "..."
        out.append(line)
    return out


def testnet_lines() -> list[str]:
    return [line for line in (ROOT / "runs" / "testnet" / "session.log").read_text().splitlines() if line.strip()]


ROLE = {0: "owner (burn)", 1: "validator", 2: "miner 1"}


def build_page() -> Path:
    lines = terminal_lines()
    tlines = testnet_lines()
    tchain = json.loads((ROOT / "runs" / "testnet" / "chain_result.json").read_text())
    trows = "".join(
        f"<tr><td>{n['uid']}</td><td>{ROLE.get(n['uid'], 'neuron')}</td><td class=r>{n['incentive']:.3f}</td>"
        f"<td class=r>{n['dividends']:.3f}</td></tr>" for n in tchain["neurons"])
    chain = json.loads((ROOT / "runs" / "localnet" / "chain_result.json").read_text())
    board = (ROOT / "runs" / "localnet" / "validator" / "leaderboard.html").read_text()
    rows = "".join(
        f"<tr><td>{n['uid']}</td><td>{html.escape(n['wallet'])}</td><td class=r>{n['incentive']:.3f}</td></tr>"
        for n in chain["neurons"] if n["wallet"] != "validator")
    page = f"""<!DOCTYPE html><html><head><meta charset=utf-8>
<link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400..700&family=Inter:wght@400;600&family=JetBrains+Mono:wght@400;600&display=swap">
<style>
*{{box-sizing:border-box}}body{{margin:0;width:1920px;height:1080px;overflow:hidden;background:#0E1726;color:#F4F6F8;font-family:Inter,sans-serif}}
.scene{{position:absolute;inset:0;opacity:0;transition:opacity .6s}}.scene.on{{opacity:1}}
.card{{display:flex;flex-direction:column;justify-content:center;padding:160px;gap:36px}}
h1{{font-family:'Space Grotesk';font-size:150px;margin:0;line-height:1}}h2{{font-family:'Space Grotesk';font-size:72px;margin:0}}
.eyebrow{{font-family:'JetBrains Mono';color:#3CCFC0;font-size:28px;letter-spacing:.06em;text-transform:uppercase}}
.lead{{font-size:44px;color:#B8C4D6;max-width:1500px;line-height:1.3;margin:0}}
#term,.term{{position:absolute;left:96px;right:96px;top:150px;bottom:150px;background:#0A111D;border:2px solid #2A3A55;border-radius:14px;padding:28px 34px;
font-family:'JetBrains Mono';font-size:21px;line-height:1.45;color:#CFE3F0;white-space:pre;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end}}
.term .h,#term .h{{color:#3CCFC0;font-weight:600}}.term .c,#term .c{{color:#F2A94E}}.term .ok,#term .ok{{color:#7EE0A2}}tr.th td{{color:#8796AD;font-size:26px;font-family:'JetBrains Mono'}}
.cap{{position:absolute;left:96px;right:96px;top:60px;font-family:'Space Grotesk';font-size:40px;font-weight:600;white-space:nowrap;overflow:hidden}}
.sub{{position:absolute;left:96px;right:96px;bottom:52px;font-size:30px;color:#B8C4D6}}
#board{{position:absolute;left:96px;right:96px;top:150px;bottom:110px;border-radius:14px;overflow:hidden;border:2px solid #2A3A55;background:#fbfbfa}}
#board iframe{{width:100%;height:1800px;border:0;transition:transform 8s ease-in-out}}
table{{border-collapse:collapse;font-size:40px;width:1400px}}td{{padding:16px 28px;border-bottom:1px solid #2A3A55}}td.r{{text-align:right;font-family:'JetBrains Mono';color:#3CCFC0}}
</style></head><body>
<div class="scene card" id="s0"><div class=eyebrow>2026 Bittensor Global Hackathon · Track 1</div><h1>Syndrome</h1>
<p class=lead>A Bittensor subnet where miners compete to build better quantum error-correction decoders, scored against exact physics simulation.</p></div>
<div class="scene card" id="s1"><div class=eyebrow>How it works</div><h2>Validators simulate. Miners decode. The chain pays proven progress.</h2>
<p class=lead>Stim generates fresh surface-code experiments from the block hash, so the validator knows every right answer. Models must beat correlated PyMatching with p&nbsp;&lt;&nbsp;0.001, or that slot's emission is burned.</p></div>
<div class="scene" id="s2"><div class=cap id=cap></div><div id=term></div><div class=sub>Real output of scripts/deploy/localnet_demo.py on a local subtensor chain (official image), real wallets, real extrinsics.</div></div>
<div class="scene" id="s3"><div class=cap>The validator publishes a public leaderboard every epoch</div><div id=board><iframe id=bf srcdoc="{html.escape(board)}"></iframe></div></div>
<div class="scene card" id="s4"><div class=eyebrow>Local chain rehearsal · read back after its epoch · netuid {chain['netuid']}</div><h2>On-chain incentive = validator weights</h2>
<table>{rows}</table><p class=lead style="font-size:32px">Burn to owner: nobody beat the reference on distance 5 yet. Clone, copycat and cheater: zero.</p></div>
<div class="scene card" id="t0"><div class=eyebrow>Now live on Bittensor testnet · NetUID {tchain['netuid']}</div><h2>The same subnet, running on the public testnet.</h2>
<p class=lead>Owner, validator and miner registered on testnet. The validator has scored every epoch since Dec 19 and sets weights on-chain.</p></div>
<div class="scene" id="t1"><div class=cap id=tcap></div><div id=tterm class=term></div><div class=sub>Real output from the miner and validator terminals on testnet NetUID {tchain['netuid']}.</div></div>
<div class="scene card" id="t2"><div class=eyebrow>Read back from testnet · NetUID {tchain['netuid']}</div><h2>On-chain incentive matches the validator's weights</h2>
<table><tr class=th><td>uid</td><td>role</td><td class=r>incentive</td><td class=r>dividends</td></tr>{trows}</table>
<p class=lead style="font-size:32px">Miner 1 earns 25% for beating correlated PyMatching on distance 3. Distance 5 is unbeaten, so its share is burned.</p></div>
<div class="scene card" id="p1"><div class=eyebrow>The problem</div><h2>A decoder sets how often a quantum computer fails.</h2>
<p class=lead>The standard decoder, matching, cannot model correlated faults. The learned decoders that beat it are built in closed, centralised labs.</p></div>
<div class="scene card" id="p2"><div class=eyebrow>Who pays</div><h2>Quantum hardware teams.</h2>
<p class=lead>Decoder bounties: a hardware team pays to add its own device's noise as a scored task, and receives the winning model. Every model is costed in multiply-accumulates, so it maps onto FPGA and ASIC budgets.</p></div>
<div class="scene card" id="p3"><div class=eyebrow>Why Bittensor</div><h2>Open competition, paid only for proven progress.</h2>
<p class=lead>The validator simulates every error, so it knows every right answer and results cannot be faked. Emission goes only to statistically significant gains; everything else is burned.</p></div>
<div class="scene card" id="p4"><div class=eyebrow>Roadmap</div><h2>Testnet live today. Mainnet after the hackathon.</h2>
<p class=lead>Next: larger code distances, richer noise (leakage, crosstalk), scoring on real hardware syndrome data, then decoder bounties on mainnet.</p></div>
<div class="scene card" id="s5"><div class=eyebrow>Syndrome</div><h2>About 7% fewer logical errors than the strongest open-source decoder, verified live on testnet.</h2>
<p class=lead>trysyndrome.vercel.app · github.com/drained69/Syndrome</p></div>
<script>
const L={json.dumps(lines)};const TL={json.dumps(tlines)};
const term=document.getElementById('term'),cap=document.getElementById('cap');
const caps=[[/wallets/,'1 · Wallets funded for owner, validator and five miners'],[/creates the Syndrome subnet/,'2 · The owner creates the Syndrome subnet'],
[/register the validator/,'3 · Validator and miners register; the validator stakes'],[/miners publish/,'4 · Miners commit models on-chain, including a cheater and a copycat'],
[/validator: one epoch/,'5 · Validator: fetch, check, evaluate on fresh data, set weights'],[/wait for the subnet/,'6 · The chain runs its epoch and computes incentive']];
function cls(l){{return l.startsWith('==>')?'h':l.startsWith('$ ')?'c':/committed|funded|netuid =|open, lite|  open$|^sc-d3.open/.test(l)?'ok':''}}
const tcaps=[[/miner 1 publishes/,'Miner 1 commits its models on testnet'],[/validator: running/,'The validator scores an epoch on fresh data and sets weights']];
function show(id){{document.querySelectorAll('.scene').forEach(s=>s.classList.toggle('on',s.id===id))}}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{{
 show('s0');await sleep(5500);show('s1');await sleep(9000);show('s2');
 for(const l of L){{for(const [re,t] of caps) if(re.test(l)) cap.textContent=t;
  const d=document.createElement('div');d.className=cls(l);d.textContent=l;term.appendChild(d);
  await sleep(l.startsWith('==>')?1400:l.startsWith('  ==')||l.startsWith('   uid')?500:330);}}
 await sleep(4000);show('s3');await sleep(1500);const bf=document.getElementById('bf');const h=bf.contentDocument.documentElement.scrollHeight;bf.style.transform='translateY(-'+Math.max(0,h-800)+'px)';await sleep(10500);
 show('s4');await sleep(8000);
 show('t0');await sleep(6500);show('t1');const tt=document.getElementById('tterm'),tc=document.getElementById('tcap');
 for(const l of TL){{for(const [re,t] of tcaps) if(re.test(l)) tc.textContent=t;
  const d=document.createElement('div');d.className=cls(l);d.textContent=l;tt.appendChild(d);
  await sleep(l.startsWith('==>')?1600:l.startsWith('==')||l.startsWith(' uid')?600:450);}}
 await sleep(5000);show('t2');await sleep(9000);
 show('p1');await sleep(7500);show('p2');await sleep(9500);show('p3');await sleep(8500);show('p4');await sleep(7500);
 show('s5');await sleep(7000);document.title='done';
}})();
</script></body></html>"""
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / "demo.html"
    path.write_text(page)
    return path


RECORD_JS = """
let pw;try{pw=require('playwright')}catch(e){pw=require('playwright-core')}
(async()=>{const b=await pw.chromium.launch(process.env.PW_CHANNEL?{channel:process.env.PW_CHANNEL}:{});
const ctx=await b.newContext({viewport:{width:1920,height:1080},recordVideo:{dir:process.argv[2],size:{width:1920,height:1080}}});
const p=await ctx.newPage();await p.goto('file://'+process.argv[3]);
await p.waitForFunction(()=>document.title==='done',null,{timeout:300000,polling:500});
await ctx.close();await b.close();})();
"""


def main() -> None:
    page = build_page()
    vids = WORK / "raw"
    shutil.rmtree(vids, ignore_errors=True)
    js = WORK / "record.js"
    js.write_text(RECORD_JS)
    subprocess.run(["node", str(js), str(vids), str(page)], check=True, cwd=ROOT)
    webm = next(vids.glob("*.webm"))
    OUT.mkdir(parents=True, exist_ok=True)
    mp4 = OUT / "syndrome-demo.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "28", "-preset", "slow", "-movflags", "+faststart", str(mp4)], check=True)
    print(f"wrote {mp4} ({mp4.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
