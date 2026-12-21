# Syndrome

**A Bittensor subnet for quantum error-correction decoders.**

Syndrome is an open, verifiable competition to find quantum error-correction
decoders that beat correlated PyMatching, the strongest open-source matching
decoder. Miners publish decoder models. Validators test them on fresh,
physically simulated experiments, and only **statistically proven progress**
gets paid.

| | |
|---|---|
| **Website** | https://trysyndrome.vercel.app |
| **Live leaderboard** | https://trysyndrome.vercel.app/leaderboard |
| **Demo video (80 s)** | https://trysyndrome.vercel.app/syndrome-demo.mp4 ([`docs/demo/syndrome-demo.mp4`](docs/demo/syndrome-demo.mp4)) |
| **Testnet** | Bittensor testnet, **NetUID 745** (live: validator running, miner earning) |
| **Track** | 2026 Bittensor Global Hackathon, Track 1: Build a Subnet |
| **Licence** | MIT |


### Reading guide

| If you are… | Read |
|---|---|
| A judge or first-time reader | [Part I](#part-i-overview), then [9. Results](#9-results) |
| A miner | [5. Tasks](#5-tasks-and-the-noise-model), [6. Model contract](#6-the-model-contract-what-miners-submit), [7. Scoring](#7-scoring-and-incentives), [11. Mining guide](#11-mining-guide) |
| A validator | [12. Validating guide](#12-validating-guide), [16. Configuration](#16-configuration-reference), [17. Determinism](#17-determinism-and-reproducibility) |
| A contributor | [14. Repository layout](#14-repository-layout), [15. Architecture](#15-architecture), [18. Testing](#18-testing) |
| Security reviewer | [6. Model contract](#6-the-model-contract-what-miners-submit), [8. Anti-gaming design](#8-anti-gaming-design), [16.4 Protocol limits](#164-protocol-limits) |

---

## Contents

- **[Part I: Overview](#part-i-overview)**
  - [1. At a glance](#1-at-a-glance)
    - [1.1 Milestones](#11-milestones)
    - [1.2 Live testnet snapshot](#12-live-testnet-snapshot)
  - [2. The problem](#2-the-problem)
    - [2.1 Why decoding matters](#21-why-decoding-matters)
    - [2.2 Where matching falls short](#22-where-matching-falls-short)
    - [2.3 Measured headroom](#23-measured-headroom)
    - [2.4 Design lessons](#24-design-lessons)
  - [3. Why a Bittensor subnet](#3-why-a-bittensor-subnet)
- **[Part II: Design](#part-ii-design)**
  - [4. How the subnet works](#4-how-the-subnet-works)
    - [4.1 Roles](#41-roles)
    - [4.2 One round, step by step](#42-one-round-step-by-step)
  - [5. Tasks and the noise model](#5-tasks-and-the-noise-model)
    - [5.1 Tasks](#51-tasks)
    - [5.2 Noise channels](#52-noise-channels)
    - [5.3 Hidden drift](#53-hidden-drift)
  - [6. The model contract (what miners submit)](#6-the-model-contract-what-miners-submit)
    - [6.1 Rules](#61-rules)
    - [6.2 Exact cost counting](#62-exact-cost-counting)
    - [6.3 Residual design](#63-residual-design)
    - [6.4 Checking a model locally](#64-checking-a-model-locally)
  - [7. Scoring and incentives](#7-scoring-and-incentives)
    - [7.1 Slots](#71-slots)
    - [7.2 Within a slot](#72-within-a-slot)
    - [7.3 Why Bonferroni](#73-why-bonferroni)
    - [7.4 Scoring constants](#74-scoring-constants)
  - [8. Anti-gaming design](#8-anti-gaming-design)
- **[Part III: Results](#part-iii-results)**
  - [9. Results](#9-results)
    - [9.1 Local simulation](#91-local-simulation)
    - [9.2 Local Bittensor chain](#92-local-bittensor-chain)
    - [9.3 Bittensor testnet (NetUID 745)](#93-bittensor-testnet-netuid-745)
- **[Part IV: Usage](#part-iv-usage)**
  - [10. Quick start](#10-quick-start)
    - [10.1 Requirements](#101-requirements)
    - [10.2 With make](#102-with-make)
    - [10.3 Without make](#103-without-make)
    - [10.4 Make targets](#104-make-targets)
  - [11. Mining guide](#11-mining-guide)
    - [11.1 Step 1: Train a decoder](#111-step-1-train-a-decoder)
    - [11.2 Step 2: Write the manifest](#112-step-2-write-the-manifest)
    - [11.3 Step 3: Commit on chain first](#113-step-3-commit-on-chain-first)
    - [11.4 Step 4: Upload the files](#114-step-4-upload-the-files)
    - [11.5 Manifest format](#115-manifest-format)
    - [11.6 Tips for better decoders](#116-tips-for-better-decoders)
  - [12. Validating guide](#12-validating-guide)
    - [12.1 Running a validator](#121-running-a-validator)
    - [12.2 What happens each epoch](#122-what-happens-each-epoch)
    - [12.3 Output files](#123-output-files)
    - [12.4 Reliability](#124-reliability)
    - [12.5 Docker](#125-docker)
    - [12.6 Full testnet guide](#126-full-testnet-guide)
  - [13. Website and leaderboard](#13-website-and-leaderboard)
    - [13.1 Pages](#131-pages)
    - [13.2 Refreshing the snapshot](#132-refreshing-the-snapshot)
- **[Part V: Reference](#part-v-reference)**
  - [14. Repository layout](#14-repository-layout)
  - [15. Architecture](#15-architecture)
    - [15.1 Module dependencies](#151-module-dependencies)
    - [15.2 Data flow in one epoch](#152-data-flow-in-one-epoch)
  - [16. Configuration reference](#16-configuration-reference)
    - [16.1 `neurons/validator.py`](#161-neuronsvalidatorpy)
    - [16.2 `neurons/miner.py`](#162-neuronsminerpy)
    - [16.3 Environment variables](#163-environment-variables)
    - [16.4 Protocol limits](#164-protocol-limits)
  - [17. Determinism and reproducibility](#17-determinism-and-reproducibility)
  - [18. Testing](#18-testing)
    - [18.1 Running the tests](#181-running-the-tests)
    - [18.2 What each file covers](#182-what-each-file-covers)
- **[Part VI: Help and project](#part-vi-help-and-project)**
  - [19. Troubleshooting](#19-troubleshooting)
  - [20. FAQ](#20-faq)
    - [20.1 Do miners need a GPU or a server?](#201-do-miners-need-a-gpu-or-a-server)
    - [20.2 Can I submit a model for only one task?](#202-can-i-submit-a-model-for-only-one-task)
    - [20.3 What happens when nobody beats the reference?](#203-what-happens-when-nobody-beats-the-reference)
    - [20.4 Why is d5 unclaimed?](#204-why-is-d5-unclaimed)
    - [20.5 Can someone steal my model after I upload it?](#205-can-someone-steal-my-model-after-i-upload-it)
    - [20.6 How do I check a score independently?](#206-how-do-i-check-a-score-independently)
  - [21. Roadmap](#21-roadmap)
  - [22. Hackathon submission](#22-hackathon-submission)
  - [23. Originality, credits and licence](#23-originality-credits-and-licence)

---

## Part I: Overview

> What Syndrome is, the problem it solves, and where it stands.

---

### 1. At a glance

#### 1.1 Milestones

| Milestone | State |
|---|---|
| Core subnet logic (simulation, guard, scoring, protocol) | Done, 32 tests passing (8 need the Bittensor SDK: `make install-chain`) |
| Local simulation with honest miners, copycats and cheaters | Done (`make simulate`) |
| Full on-chain run on a local subtensor node | Done (`make localnet`) |
| **Testnet deployment** | **Live on NetUID 745** |
| Public website and leaderboard | Live at https://trysyndrome.vercel.app |

#### 1.2 Live testnet snapshot

Validator epoch at block 8,710,920:

| uid | Role | What happened | On-chain incentive |
|---|---|---|---|
| 0 | Subnet owner | Receives the **burn**: slots where nobody beat the reference | 0.75 |
| 1 | Validator | Scores every model; receives 100% of dividends | 0 |
| **2** | **Miner** | **`sc-d3/open` champion: 5.76% fewer logical errors than correlated PyMatching** (1,430 wins vs 868 losses, p ≈ 3.1 × 10⁻³², 73,245 MACs/shot) | **0.25** |

The miner's `sc-d5` model scores −2.03% (worse than the reference), so it is
correctly not paid. The incentive the chain computes matches the validator's
weights exactly.

---

### 2. The problem

#### 2.1 Why decoding matters

Quantum computers fail constantly. **Quantum error correction** spreads one
logical qubit over many physical qubits and repeatedly measures **syndromes**:
parity checks that reveal errors without disturbing the stored information.

A **decoder** turns each block of syndrome measurements into a correction. Its
accuracy directly sets the **logical error rate**, which decides whether a
quantum computer is useful at all.

#### 2.2 Where matching falls short

- **Minimum-weight perfect matching** (PyMatching) is the workhorse decoder. It
  is fast, but matching **cannot represent errors that trigger many checks at
  once**, such as Y errors and hook errors (correlated faults).
- **Learned decoders** can capture that structure. Google DeepMind's AlphaQubit
  beat matching on real hardware data. That research is centralised, expensive
  and closed.

#### 2.3 Measured headroom

We measured how much headroom actually exists on our tasks
(`scripts/research/headroom.py`, 640k shots per task, identical shots for every
decoder):

| Task | Standard matching | + perfect calibration | **Correlated matching (our reference)** | Correlated + perfect calibration |
|---|---|---|---|---|
| d3 | 3.86% | 3.79% | **3.87%** | 3.72% |
| d5 | 2.75% | 2.77% | **2.35%** | 2.34% |

#### 2.4 Design lessons

Two lessons shaped the design:

1. **Calibration drift barely hurts matching.** A perfect calibration buys at
   most 0.6% on the reference, so the reference is never handicapped. Hidden
   drift exists to stop miners overfitting one noise model, not to make the
   baseline look bad.
2. **The reference is correlated PyMatching**, which makes 14% fewer errors than
   standard matching at distance 5. Beating it means a miner learned structure
   that matching cannot represent.

---

### 3. Why a Bittensor subnet

Decoder research suits Bittensor unusually well:

- **The score is objective and exact.** The validator simulates the errors
  itself, so it knows the right answer for every shot. There is no human
  labelling and no subjective judging.
- **Validation is cheap.** Validators need only a CPU: Stim simulates millions
  of shots per second, and models run in onnxruntime.
- **Every result is reproducible.** Test data is derived from a block hash, so
  any validator, or anyone else, can regenerate the exact same shots.
- **The problem is open-ended.** There is no ceiling on decoder quality, so
  miners keep competing and the network keeps producing better decoders.
- **The output is useful.** Winning models are small ONNX files sized for real
  hardware budgets, ready for FPGA or ASIC decoders.

---

## Part II: Design

> How the subnet works and why it is hard to game.

---

### 4. How the subnet works

#### 4.1 Roles

| Role | What it does | What it runs |
|---|---|---|
| **Miner** | Trains ONNX decoder models, hosts them at public URLs, and writes one commitment string on chain. **No server to run.** | `neurons/miner.py` once per submission |
| **Validator** | Every epoch: reads commitments, downloads and checks models, simulates fresh data, scores every model, sets weights, publishes a leaderboard. | `neurons/validator.py`, continuously |
| **Subnet owner** | Receives the burned share of slots where nobody beats the reference. | Nothing |

#### 4.2 One round, step by step

```mermaid
sequenceDiagram
    participant M as Miner
    participant H as Public host (HTTPS)
    participant C as Bittensor chain
    participant V as Validator
    M->>C: commit "syn1|<manifest_url>|<manifest_sha256>"
    M->>H: upload manifest.json + model.onnx files
    Note over C: epoch boundary block (every 360 blocks)
    V->>C: read all commitments + the block each was first seen
    V->>C: read boundary block hash (shared random seed)
    V->>H: download manifest + models, verify sha256
    V->>V: guard: whitelist ops, static shapes, count MACs
    V->>V: Stim: simulate fresh shots under hidden noise drift
    V->>V: run each model and PyMatching on identical shots
    V->>V: exact McNemar test, champions, tail pool, burn
    V->>C: set weights
    V->>V: write report JSON + leaderboard.html
```

1. **Commit.** A miner writes `syn1|<manifest_url>|<sha256>` to its on-chain
   commitment channel. The commit block timestamps the submission, and it is
   used for both the copy defence and the epoch cutoff.
2. **Seed.** At each epoch boundary, the validator takes that block's **hash**
   as the random seed. Miners cannot know it in advance, and every validator
   derives **identical** test data, so validators agree.
3. **Simulate under drift.** For each task, the validator draws hidden noise
   profiles and samples hundreds of thousands of shots with Stim. The reference
   (correlated PyMatching) decodes with the nominal calibration.
4. **Evaluate in pairs.** Every model sees exactly the same shots as PyMatching.
   An exact **McNemar test** on the shots where they disagree decides whether a
   model *really* beats the baseline, rather than by luck.
5. **Score and pay.** Champions, the tail pool and the burn are computed (see
   [Scoring](#7-scoring-and-incentives)). Then weights are set.

Commitments published after the boundary block wait for the next epoch.

---

### 5. Tasks and the noise model

#### 5.1 Tasks

Defined in [`syndrome/core/tasks.py`](syndrome/core/tasks.py).

| Task | Code | Detectors | Model input width | Hidden drift |
|---|---|---|---|---|
| `sc-d3` | Rotated surface code (Z memory), distance 3, 3 rounds | 24 | 25 | p ∈ [0.3%, 0.8%], each channel ×0.5 to ×2 |
| `sc-d5` | Rotated surface code (Z memory), distance 5, 5 rounds | 120 | 121 | p ∈ [0.2%, 0.7%], each channel ×0.5 to ×2 |

#### 5.2 Noise channels

For a base rate *p*, the nominal profile is:

| Channel | Nominal probability | Where it acts |
|---|---|---|
| Gate | p | depolarization after each Clifford gate |
| Idle | p / 2 | data-qubit depolarization before each round |
| Measure | 2p | measurement flip |
| Reset | p | reset flip |

#### 5.3 Hidden drift

Each evaluation draws *p* uniformly from the task's range, then
scales each of the four channels independently by a factor from the
`channel_scale` range. Miners know the ranges but never the draw, so a model
must stay accurate across the whole drift range instead of being tuned to one
calibration.

---

### 6. The model contract (what miners submit)

#### 6.1 Rules

A submission is an **ONNX graph**, not code. One model per task.

| Rule | Requirement |
|---|---|
| Input | Exactly one `float32` input of shape `[batch, input_width]`: every detector bit, plus **PyMatching's prediction as the last column** |
| Output | Exactly one output: one **logit per shot**. `logit > 0` means "the logical qubit flipped" |
| Operators | Whitelist only: `MatMul`, `Gemm`, `Conv`, `Add`, `Sub`, `Mul`, `Div`, `Relu`, `LeakyRelu`, `Sigmoid`, `Tanh`, `Gelu`, `Concat`, `Reshape`, `Flatten`, `Identity`, `Neg`, `Clip`, `Slice`, `Squeeze`, `Unsqueeze`, `Gather` |
| Weights | Every `MatMul` / `Gemm` / `Conv` uses a fixed weight tensor (an initializer) |
| Shapes | Every intermediate tensor has a static shape except the batch dimension |
| File | Under 50 MB, no external tensor data, no custom operator domains |
| Cost | Counted exactly in **multiply-accumulates (MACs) per shot**, and must fit the slot's budget |

#### 6.2 Exact cost counting

Cost is not wall-clock time, which varies by machine.
The guard counts MACs from the graph, so every validator gets the same number,
and the number maps directly onto FPGA/ASIC budgets. A `MatMul` is charged once
per row it is applied to, so reshaping to `[batch, k, n]` costs *k* times as
much and cannot hide compute.

#### 6.3 Residual design

Because PyMatching's prediction is an input, a miner can
always *match* the baseline and is paid only for what it learns on top. The
reference miners learn *when matching is wrong*:

```
final_logit = flip_logit(detectors, pm) × (1 − 2·pm)
```

#### 6.4 Checking a model locally

Check a model before submitting:

```bash
python scripts/training/train_mlp.py --task sc-d3 --hidden 64 64 --out runs/d3.onnx
# prints its MAC count and which categories (open / lite) it qualifies for
```

---

### 7. Scoring and incentives

Implemented in [`syndrome/validation/scoring.py`](syndrome/validation/scoring.py)
and [`syndrome/validation/evaluate.py`](syndrome/validation/evaluate.py).

#### 7.1 Slots

Emission is split equally across **slots**. A slot is one task × one category,
so there are four slots: `sc-d3/open`, `sc-d3/lite`, `sc-d5/open`, `sc-d5/lite`.

| Category | Compute budget (MACs/shot) | Why it exists |
|---|---|---|
| `open` | d3: 2,000,000 · d5: 4,000,000 | Best accuracy: GPU-class decoders |
| `lite` | d3: 20,000 · d5: 60,000 | Small decoders sized for real-time hardware (FPGA/ASIC) |

A `lite` model is also eligible in `open`.

#### 7.2 Within a slot

1. **Eligibility.** A model is eligible if it beats correlated PyMatching in an
   exact McNemar test at the **Bonferroni-corrected** threshold: with *m*
   models tested on a task, p < 0.001 / *m*.
2. **Champion: 70%.** The most improved eligible model takes 70% of the slot.
   An incumbent keeps the title unless a challenger beats it by a margin of
   **1 percentage point** of reference errors, so noise cannot flip the title
   back and forth.
3. **Tail pool: 30%.** The rest goes to challengers that beat the **champion
   itself** in a paired McNemar test on the same shots, in proportion to their
   improvement over it. Beating PyMatching alone earns nothing here, so
   distilling or perturbing the champion pays nothing. If no challenger beats
   the champion, the champion takes the whole slot.
4. **Burn.** With no eligible model, the slot's share goes to the subnet owner
   (the burn convention), so the network never pays for nothing.

#### 7.3 Why Bonferroni

With 200 near-baseline models and a fixed p < 0.001, about 0.2 lucky models
would enter the paid set every epoch. Dividing the threshold by the number of
models tested keeps false positives near zero however crowded the subnet gets.

#### 7.4 Scoring constants

| Constant | Value | Meaning |
|---|---|---|
| `SIGNIFICANCE` | 0.001 | Base significance level (before Bonferroni) |
| `CHAMPION_SHARE` | 0.7 | Champion's share of a slot |
| `CHAMPION_MARGIN` | 0.01 | Improvement over the incumbent needed to take the title |
| `COPY_SIMILARITY` | 0.95 | Fingerprint overlap that counts as a copy |
| `MIN_OVERRIDES_FOR_FINGERPRINT` | 20 | Overrides needed before fingerprinting applies |
| `DEFAULT_SHOTS` | 200,000 | Evaluation shots per task per epoch |
| Epoch length | 360 blocks | About 72 minutes |

---

### 8. Anti-gaming design

| Attack | Defence |
|---|---|
| Memorise the test set | Test data comes from a future block hash and is drawn fresh every epoch |
| Overfit one noise model | Hidden noise drifts across a published range, with independent channel scales |
| Get paid for nothing | Paid only for a *statistically significant* improvement over PyMatching, Bonferroni-corrected for the number of models; slots with no progress are **burned** |
| Distil the champion and ride the tail pool | The 30% pool pays only models that beat the champion head to head |
| Copy the leader's file | Byte-identical models count only for the earliest commit |
| Copy and tweak weights | Behavioural fingerprint: the set of shots where a model overrides PyMatching. ≥95% overlap with an earlier model counts as a copy |
| Flip-flop the title with noise | The champion keeps the title unless beaten by a 1-point margin |
| Ship malicious or unbounded code | Models are ONNX graphs, not code: whitelisted operators, fixed weights, no external data, 50 MB cap |
| Game wall-clock speed | Cost is **counted exactly** (MACs per shot), deterministic across validators |
| Hide compute by reshaping | A MatMul is charged once per row it is applied to |
| Make validators fetch internal URLs | `https://` only; hosts resolving to private, loopback or link-local addresses are refused; every redirect is checked before it is followed |
| Stall validators with a slow server | Each download has a 120 s overall deadline (not per read) |
| Crash validators with a huge graph | All shapes static; models over the largest budget are rejected **before they run**; evaluation batches shrink for wide models |
| Copy a model, then wait for the original to re-commit | Validators remember the first block each model was committed, so re-committing never loses priority |
| Poison the cache with a rival's hash | Downloads are cached only after their hash matches; a bad model skips only that task |

---

## Part III: Results

> Measured outcomes in simulation, on a local chain and on testnet.

---

### 9. Results

#### 9.1 Local simulation

`make simulate` (`scripts/research/simulate.py`): six miners, two epochs,
numpy-trained reference MLPs, 300k evaluation shots per task, scored against
correlated PyMatching. Epoch 1 / epoch 2 on fresh, independent test data:

| uid | Miner | `sc-d3` vs reference | Outcome |
|---|---|---|---|
| 3 | Residual MLP 256×256 (73k MACs) | **−7.1% / −7.7%** logical errors (p < 10⁻⁴⁰ both epochs) | `open` champion |
| 2 | Residual MLP 48×48 (3.8k MACs) | **−5.2% / −5.1%** (p < 10⁻²²) | `lite` champion; no `open` share (does not beat the `open` champion head to head) |
| 1 | Reference clone | 0% | Not paid |
| 4 | Byte copy of uid 3 | identical | Rejected: duplicate |
| 5 | uid 3 with tweaked weights | identical | Rejected: 99.9% fingerprint overlap |
| 6 | Model with a forbidden operator | n/a | Rejected by the guard |

On `sc-d5`, simple MLPs do **not** beat correlated matching, and neither does
the 3D-CNN reference miner (`scripts/training/train_cnn.py`: 240k parameters,
4M shots, about 25 minutes on 4 CPU cores, −0.35% and not significant). Those
slots burn. That is intended: d5 is the frontier task. It needs convolutional,
recurrent or transformer decoders, which is exactly the research the subnet
pays for.

#### 9.2 Local Bittensor chain

`make localnet` (`scripts/deploy/localnet_demo.py`) deploys Syndrome on the
official `subtensor-localnet` Docker image with the same tools a testnet
deployment uses: disk wallets, subnet creation, registration, staking,
`neurons/miner.py` writing on-chain commitments, and `neurons/validator.py`
downloading models over HTTP, scoring them and setting weights. The chain's own
epoch then computes incentive:

| uid | Wallet | On-chain incentive |
|---|---|---|
| 0 | owner (burn: no progress on `sc-d5`) | 0.500 |
| 3 | miner-lite (`sc-d3/lite` champion, −5.8% errors) | 0.250 |
| 4 | miner-open (`sc-d3/open` champion, −7.1% errors) | 0.250 |
| 2, 5, 6 | reference clone, copycat, cheater | 0 |

The chain adapter supports both commitment systems: per-channel commitments
(current runtimes) and the legacy single commitment slot (older runtimes, such
as the July 2026 localnet image).

#### 9.3 Bittensor testnet (NetUID 745)

See [Status at a glance](#1-at-a-glance). The full production path runs
live: registration, staking, a channel commitment signed by the miner, models
hosted under [`deploy/miner1/`](deploy/miner1/), validator scoring, weights,
and the chain's Yuma consensus paying the miner.

---

## Part IV: Usage

> Installing, mining, validating and publishing results.

---

### 10. Quick start

#### 10.1 Requirements

Python 3.10 or newer. Docker only for the local chain. PyTorch
only for the CNN decoder.

#### 10.2 With make

```bash
git clone https://github.com/drained69/Syndrome && cd Syndrome
make install          # .venv with pinned dependencies, pytest and ruff
make test             # 24 unit, integration and security tests (+8 chain-adapter tests after `make install-chain`)
make simulate-quick   # a full local subnet: 6 miners, 2 epochs, about 1 minute
```

#### 10.3 Without make

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest
.venv/bin/python -m pytest -q
.venv/bin/python scripts/research/simulate.py --quick
```

#### 10.4 Make targets

Run `make help` for the same list:

| Target | What it does |
|---|---|
| `install` / `install-chain` | Create `.venv`; `install-chain` also adds the Bittensor SDK and `btcli` |
| `test` / `lint` / `format` | Run tests; lint with ruff; auto-fix |
| `headroom` | Reproduce the headroom table |
| `simulate-quick` / `simulate` | Local subnet with small (~1 min) or properly trained (~5–10 min) models |
| `localnet` | Full on-chain run on a local subtensor node |
| `train-lite` / `train-open` / `train-cnn` | Train reference decoders |
| `validator` | Run a validator (`NETUID`, `NETWORK`, `WALLET` overridable) |
| `testnet-deploy` | One-command testnet deployment (spends testnet TAO; `btcli` asks first) |
| `site` / `deploy-site` | Build the website into `web/`; deploy it to Vercel |
| `video` | Re-render the demo video from the last localnet run |

---

### 11. Mining guide

Mining means publishing models. There is no server to run.

#### 11.1 Step 1: Train a decoder

Or bring any ONNX model that meets the
[model contract](#6-the-model-contract-what-miners-submit).

```bash
python scripts/training/train_mlp.py --task sc-d3 --hidden 64 64   --out runs/miner/sc-d3.onnx
python scripts/training/train_mlp.py --task sc-d5 --hidden 256 256 --out runs/miner/sc-d5.onnx
```

#### 11.2 Step 2: Write the manifest

Choose public HTTPS URLs (for example a Hugging Face
model repo or a GitHub raw URL). This step prints the commitment string and
commits nothing:

```bash
python neurons/miner.py \
  --model sc-d3=https://<host>/sc-d3.onnx:runs/miner/sc-d3.onnx \
  --model sc-d5=https://<host>/sc-d5.onnx:runs/miner/sc-d5.onnx \
  --manifest-out runs/miner/manifest.json \
  --manifest-url https://<host>/manifest.json
```

The local guard runs on every model first and refuses anything a validator
would reject.

#### 11.3 Step 3: Commit on chain first

Run the same command with chain flags. The
commitment pins the hashes, so nothing needs to be online yet:

```bash
python neurons/miner.py ...same flags... \
  --netuid 745 --network test --wallet.name miner --wallet.hotkey default
```

#### 11.4 Step 4: Upload the files

Upload the `.onnx` files and the manifest to their URLs, before the
next epoch boundary. Once a file is public anyone can commit its hash, and the
**earliest commitment owns it**, so always commit before you upload.

#### 11.5 Manifest format

```json
{"version": 1, "models": {"sc-d3": {"url": "https://...", "sha256": "..."}, "sc-d5": {"url": "https://...", "sha256": "..."}}}
```

#### 11.6 Tips for better decoders

- Start from the residual design: learn when PyMatching is wrong.
- Train across the whole drift range, not at the nominal noise.
- `lite` slots reward accuracy per MAC: small, well-trained models can win them.
- `sc-d5` is unclaimed: convolutional, recurrent and transformer decoders are the frontier.

---

### 12. Validating guide

#### 12.1 Running a validator

```bash
make install-chain
python neurons/validator.py --netuid 745 --network test \
  --wallet.name validator --wallet.hotkey default
```

#### 12.2 What happens each epoch

Every epoch (360 blocks by default) the validator:

1. reads every miner's commitment and the block it was first seen at,
2. takes the boundary block's hash as the shared seed,
3. downloads and checks models, simulates fresh data, and scores every model,
4. sets weights, and saves its state and a JSON report.

#### 12.3 Output files

Everything is written under `--workdir` (default `runs/validator/`):

| Path | Contents |
|---|---|
| `state.json` | Current champions and first-seen blocks (keeps priority across restarts) |
| `reports/<block>.json` | Full report per epoch: every submission, its score, p-value, MACs and status |
| `leaderboard.html` | Self-contained leaderboard rendered from all reports |
| `cache/` | Downloaded models, stored only after their hash matched |

#### 12.4 Reliability

The validator survives RPC drops: a failed chain read is logged and retried
after 30 seconds. Validators need only a CPU.

#### 12.5 Docker

```bash
docker build -t syndrome .
docker run --rm -v ~/.bittensor:/root/.bittensor -v "$PWD/runs:/app/runs" syndrome \
  python neurons/validator.py --netuid 745 --network test --wallet.name validator --wallet.hotkey default
```

#### 12.6 Full testnet guide

Step-by-step testnet guide (wallets, subnet creation, staking, miners,
troubleshooting): [`docs/DEPLOY.md`](docs/DEPLOY.md).

---

### 13. Website and leaderboard

#### 13.1 Pages

- **Website:** https://trysyndrome.vercel.app, rendered by
  `syndrome/reporting/site.py`.
- **Leaderboard:** https://trysyndrome.vercel.app/leaderboard, rendered by
  `syndrome/reporting/leaderboard.py` from the validator's reports.

#### 13.2 Refreshing the snapshot

Both are plain HTML with no external assets. The deployed leaderboard is a
snapshot; refresh it with:

```bash
make deploy-site    # rebuilds from runs/validator/reports and deploys to Vercel
```

---

## Part V: Reference

> Code layout, architecture, configuration, determinism and tests.

---

### 14. Repository layout

```
Syndrome/
├── syndrome/                    the Python package (all subnet logic)
│   ├── core/                    the problem definition
│   │   ├── tasks.py             codes, hidden-drift noise model, compute budgets, reference decoder
│   │   └── data.py              block-hash seeds and deterministic Stim sampling
│   ├── validation/              the referee
│   │   ├── guard.py             static ONNX checks and exact MAC counting
│   │   ├── evaluate.py          paired evaluation and the exact McNemar test
│   │   ├── scoring.py           copy defence, champions, slots, tail pool, burn, weights
│   │   └── epoch.py             one validator epoch (shared by validator and simulation)
│   ├── network/                 talking to the outside world
│   │   ├── protocol.py          commitment format, manifests, hardened downloads
│   │   └── chain.py             Bittensor SDK v11 adapter (commitments, block hashes, weights)
│   ├── decoders/                reference decoders miners can start from
│   │   ├── mlp.py               residual MLP (numpy training, ONNX export)
│   │   └── cnn.py               3D-CNN (PyTorch training, hand-built ONNX export)
│   └── reporting/               human-readable output
│       ├── leaderboard.py       self-contained HTML leaderboard from validator reports
│       └── site.py              public landing page
├── neurons/                     the two programs the network runs
│   ├── miner.py                 write a manifest and commit it on chain
│   └── validator.py             the epoch loop: read, score, set weights, report
├── scripts/                     everything else, grouped by purpose
│   ├── research/                headroom.py (baseline measurements), simulate.py (full local subnet)
│   ├── training/                train_mlp.py, train_cnn.py
│   ├── deploy/                  localnet_demo.py (local chain), testnet_deploy.sh (testnet)
│   └── media/                   build_site.py (website), make_demo_video.py (demo video)
├── tests/
│   ├── conftest.py              shared fixtures (one trained model, one evaluation batch)
│   ├── unit/                    test_core, test_guard, test_evaluate, test_scoring, test_protocol, test_chain
│   └── integration/             test_epoch (end-to-end epochs, priority, leaderboard)
├── deploy/
│   ├── miner1/                  the live testnet miner's manifest and models (referenced on chain: do not move)
│   └── testnet.env              the testnet NetUID
├── docs/
│   ├── PROPOSAL.md              Checkpoint #1 proposal
│   ├── DEPLOY.md                step-by-step testnet guide
│   ├── SUBMISSION.md            hackathon submission checklist and key numbers
│   └── demo/syndrome-demo.mp4   the demo video
├── Makefile                     one-command tasks (`make help`)
├── Dockerfile                   validator/miner image
├── pyproject.toml               package metadata, pytest and ruff config
└── requirements.txt             exact dependency pins (see Determinism)
```

Generated and ignored by git: `runs/` (models, reports, caches) and `web/` (the
built website).

---

### 15. Architecture

#### 15.1 Module dependencies

Dependencies only point downwards: `core` knows nothing about validation,
networking or the chain.

```mermaid
flowchart TD
    N1[neurons/validator.py] --> E[validation/epoch]
    N1 --> CH[network/chain]
    N1 --> LB[reporting/leaderboard]
    N2[neurons/miner.py] --> P[network/protocol]
    N2 --> G[validation/guard]
    N2 --> CH
    E --> P
    E --> S[validation/scoring]
    E --> D[core/data]
    S --> EV[validation/evaluate]
    S --> G
    P --> G
    EV --> D
    D --> T[core/tasks]
    G --> T
    MLP[decoders/mlp] --> D
    CNN[decoders/cnn] --> MLP
    LB --> S
    LB --> T
```

#### 15.2 Data flow in one epoch

As implemented in `syndrome.validation.epoch.evaluate_epoch`:

1. `network.chain.Chain.entries` → `Entry(uid, hotkey, commitment, first_seen_block)` per miner.
2. `network.protocol.resolve` → decode `syn1|url|sha`, fetch the manifest, fetch
   each model, verify hashes, cache → one `Submission` per task.
3. `core.data.generate(task, derive_seed(block_hash, task), shots)` → a `Batch`
   of detector bits, true observables and PyMatching's predictions.
4. `validation.scoring.run_round` → for each model: `guard.inspect_model`
   (MACs, categories), `evaluate.predict` and `compare` (McNemar vs the
   reference), copy fingerprints, champions vs incumbents, tail pool, burn →
   a `RoundReport`.
5. `validation.epoch.chain_weights` maps the burn sentinel to the owner's uid,
   and `network.chain.Chain.set_weights` writes the weights.

The **local simulation** and the **production validator** call the same
`evaluate_epoch`, so the simulation exercises exactly the production logic.

---

### 16. Configuration reference

#### 16.1 `neurons/validator.py`

| Flag | Default | Meaning |
|---|---|---|
| `--netuid` | required | Subnet to validate |
| `--network` | `test` | `test`, `finney`, `local` or a websocket URL |
| `--wallet.name` / `--wallet.hotkey` | `default` | Validator wallet |
| `--epoch-blocks` | 360 | Blocks between evaluations (about 72 min) |
| `--shots` | 200,000 | Evaluation shots per task |
| `--workdir` | `runs/validator` | State, reports, cache, leaderboard |
| `--once` | off | Evaluate the latest epoch once, then exit |

#### 16.2 `neurons/miner.py`

| Flag | Meaning |
|---|---|
| `--model TASK=PUBLIC_URL:LOCAL_PATH` | One per task (repeat) |
| `--manifest-out` | Where to write the manifest |
| `--manifest-url` | Public URL the manifest will be served from |
| `--netuid`, `--network`, `--wallet.name`, `--wallet.hotkey` | Commit on chain; without `--netuid` only the commitment string is printed |
| `--no-check` | Skip the local guard (only for testing that validators reject bad models) |

#### 16.3 Environment variables

| Variable | Meaning |
|---|---|
| `SYNDROME_ALLOW_INSECURE_URLS=1` | Allow `http://` and `file://` URLs and private hosts. **Local demos and tests only**; production validators must never set it |
| `PW_CHANNEL=chrome` | Use the installed Chrome when rendering the demo video |

#### 16.4 Protocol limits

| Limit | Value |
|---|---|
| Commitment prefix | `syn1` |
| Manifest size | 64 KB |
| Model size | 50 MB |
| Download deadline | 120 s per file overall; 20 s per read |
| Commitment channel / mechanism | channel 0, mechid 0 |

---

### 17. Determinism and reproducibility

Validators must agree, so every validator must produce **identical** Stim
samples, PyMatching predictions and ONNX outputs from the same block hash.
`requirements.txt` therefore pins exact versions:

```
numpy==2.5.5  scipy==1.18.1  stim==1.16.0  pymatching==2.4.0  onnx==1.23.2  onnxruntime==1.32.0
```

Upgrade all validators together. Cost is counted in MACs rather than time for
the same reason. Anyone can re-derive any epoch's test data from its block hash
(`syndrome.core.data.derive_seed`) and reproduce any score on the leaderboard.

---

### 18. Testing

#### 18.1 Running the tests

```bash
make test       # or: .venv/bin/python -m pytest -q
```

#### 18.2 What each file covers

| File | Covers |
|---|---|
| `tests/unit/test_core.py` | Seeds are deterministic and task-specific; every validator generates identical data |
| `tests/unit/test_guard.py` | Exact MAC counting, forbidden operators, input width, reshape tricks, oversized graphs rejected before running |
| `tests/unit/test_evaluate.py` | A reference clone scores zero; a trained model wins significantly; Bonferroni; batch sizing |
| `tests/unit/test_scoring.py` | Fingerprints, copies rejected, burn, title margin, tail pool pays only for beating the champion |
| `tests/unit/test_protocol.py` | Commitment format, HTTPS only, cache poisoning, internal hosts and redirects, slow servers |
| `tests/unit/test_chain.py` | The chain adapter against the real Bittensor SDK classes with a fake network client (skipped without the SDK) |
| `tests/integration/test_epoch.py` | End-to-end epochs from manifests, commit priority across re-commits, leaderboard rendering |

The shared fixtures in `tests/conftest.py` train one small model and generate
one evaluation batch per session, so the whole suite runs in about 15 seconds.

---

## Part VI: Help and project

> Troubleshooting, FAQ, roadmap, submission and licence.

---

### 19. Troubleshooting

| Symptom | Fix |
|---|---|
| A model is skipped with a hash mismatch | The hosted file changed after committing. Re-run `neurons/miner.py` after any change and commit again |
| "Model rejected" | Run `neurons/miner.py` without `--netuid`: the local guard prints the exact reason (operator, shape, size or budget) |
| A submission was not scored this epoch | It was committed after the epoch's boundary block, or the files were not online yet. It is picked up next epoch |
| Validator logs "chain read failed (retrying in 30s)" | A transient RPC drop; it recovers on its own |
| `SlippageTooHigh` when staking | The subnet's pool is thin: stake a smaller amount, or pass `--rate-tolerance` / `--no-slippage-protection` to `btcli` |
| Validators disagree on scores | Check every validator uses the exact pins in `requirements.txt` |
| Local chain registration fails with SDK 11.3 | The published localnet image predates SDK 11.3; see `docs/DEPLOY.md` for the SDK 11.0 setup |

More in [`docs/DEPLOY.md`](docs/DEPLOY.md#troubleshooting).

---

### 20. FAQ

#### 20.1 Do miners need a GPU or a server?

No server. A GPU helps training but is not
required: the reference MLPs train on a laptop CPU in minutes.

#### 20.2 Can I submit a model for only one task?

Yes. Include only the tasks you
want in the manifest.

#### 20.3 What happens when nobody beats the reference?

That slot's share is burned
(paid to the subnet owner). The network never pays for no progress.

#### 20.4 Why is d5 unclaimed?

Correlated matching is very strong at distance 5.
Beating it needs architectures that see the space-time structure of the
syndrome (convolutional, recurrent, transformer). That is the open research
problem the subnet pays for.

#### 20.5 Can someone steal my model after I upload it?

A byte copy or a lightly
perturbed copy is rejected, because the earliest commitment owns a model.
Always commit before you upload.

#### 20.6 How do I check a score independently?

Take the epoch's block hash from the
report, regenerate the data with `syndrome.core.data.generate`, and run the
model and PyMatching yourself.

---

### 21. Roadmap

- Larger code distances and more rounds.
- Richer noise: leakage, crosstalk and non-Pauli errors.
- Evaluation on public experimental syndrome datasets from real hardware.
- **Decoder bounties:** hardware teams pay to add their own device's noise
  profile as a scored task and receive the winning model.
- Mainnet launch after the hackathon.

---

### 22. Hackathon submission

| Requirement | Where |
|---|---|
| Project overview and track | [`docs/PROPOSAL.md`](docs/PROPOSAL.md) |
| Open-source repo with setup instructions | This repository and [`docs/DEPLOY.md`](docs/DEPLOY.md) |
| Working prototype | `make simulate`, `make localnet`, and the live testnet subnet |
| Demo video | https://trysyndrome.vercel.app/syndrome-demo.mp4 |
| Testnet NetUID | **745** |
| Checklist, deadlines and key numbers | [`docs/SUBMISSION.md`](docs/SUBMISSION.md) |

---

### 23. Originality, credits and licence

All code in this repository was written during the 2026 Bittensor Global
Hackathon; it is not based on an earlier project. It builds on open-source
libraries: [Stim](https://github.com/quantumlib/Stim) (circuit simulation),
[PyMatching](https://github.com/oscarhiggott/PyMatching) (the reference
decoder), ONNX and onnxruntime, PyTorch (CNN training only) and the Bittensor
SDK.

Released under the MIT licence ([`LICENSE`](LICENSE)).
