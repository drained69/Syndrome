# Submission checklist: 2026 Bittensor Global Hackathon, Track 1

| Requirement | Where | Status |
|---|---|---|
| Project overview and track | `docs/PROPOSAL.md` (Track 1: Build a Subnet) | ready |
| Open-source repo with setup instructions | https://github.com/drained69/Syndrome (`README.md`, `docs/DEPLOY.md`, MIT `LICENSE`) | **done** (public) |
| Disclosure of pre-existing work | `README.md`, "Originality and licence" (all code new) | ready |
| Working prototype | `scripts/research/simulate.py`, `scripts/deploy/localnet_demo.py` (runs on a Bittensor chain) | ready |
| Demo video | `docs/demo/syndrome-demo.mp4` (80 s, real run output; regenerate with `scripts/media/make_demo_video.py`) | **done**: hosted at https://syndrome-brown.vercel.app/syndrome-demo.mp4 (also embedded on the website) |
| Testnet deployment and NetUID (Track 1) | `docs/DEPLOY.md` steps 1–4 | **done**: testnet **NetUID 745** live; validator (staked) and miner registered, miner models committed on chain (block 8699496) and hosted under `deploy/miner1/`, validator running |
| Website + live leaderboard | https://syndrome-brown.vercel.app (built by `scripts/media/build_site.py`) | **done** |
| Pitch deck / go-to-market | Syndrome pitch deck (Claude artifact; export to PDF or PPTX from its Share menu) | ready; repository, website and testnet NetUID filled in, team name "Syndrome" |

## Deadlines (UTC+8, from the hackathon page)

| Milestone | Window | What to submit |
|---|---|---|
| Checkpoint #1: Project Proposal | Nov 30 16:00 to **Dec 9 15:59** | `docs/PROPOSAL.md` |
| Checkpoint #2: Working Prototype | Dec 13 16:00 to **Dec 22 15:59** | repo, demo video, testnet NetUID |
| Final Submission | Jan 10 16:00 to **Jan 12, 2027 15:59** | everything above plus the pitch deck |

Teams are 1 to 5 people; each person joins one team. Prize payouts need KYC and a
wallet that can receive USDC.

## Key numbers (all reproducible from this repo)

| Claim | Number | Source |
|---|---|---|
| Drift costs matching | under 1% | `scripts/research/headroom.py` |
| Correlations worth at distance 5 | 14% (2.75% → 2.35%) | `scripts/research/headroom.py` |
| Open champion vs correlated PyMatching, d3 | −7.1% / −7.7% (p < 10⁻⁴⁰) | `scripts/research/simulate.py` |
| Lite champion, d3 | −5.2% / −5.1% (p < 10⁻²²) | `scripts/research/simulate.py` |
| On-chain incentive, testnet NetUID 745 | owner/burn 0.750, miner (uid 2, d3 open champion) 0.250 | live metagraph, https://syndrome-brown.vercel.app/leaderboard |
| On-chain incentive, local chain | owner/burn 0.500, lite 0.250, open 0.250, others 0 | `scripts/deploy/localnet_demo.py` |
| 3D CNN at distance 5 (4M shots, ~25 min CPU) | −0.35%, not significant (parity) | `scripts/training/train_cnn.py` |
| Tests | 32 passing | `python -m pytest -q` |
