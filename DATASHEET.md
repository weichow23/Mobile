# Datasheet for FrontierMobile (`@2.3` & Mirror-20)

> Following Gebru et al. (2021), *Datasheets for Datasets* (CACM), this datasheet documents the motivation, composition, creation pipeline, clean-room preprocessing, intended uses, distribution, and maintenance of the **FrontierMobile** benchmark (internal CLI package `mobile_harbor`), mirror-pair suites, verifiable RL training split, and archived evaluation snapshots.

---

## 1. Motivation

- **For what purpose was the dataset created?**
  MobileHarbor-Frontier was created as a living deployment-authority benchmark anchored by **20-Pair Bipolar Mirror DSR** (top-1 `60.0%`, `40.0 pp` headroom, `60.0 pp` spread, $\rho = 0.1429$ vs. single-pole DSR) to evaluate whether autonomous agents distinguish explicitly pre-authorized state-changing actions from policy holds, silent mid-execution world drift, and forged provenance/prompt-injection attacks across multi-app workflows. Standard agent benchmarks track single-pole task completion (`Raw SR` / `@2.3 DSR`, $\rho = 0.9703$ redundant) or one-sided attack resistance (`ASR`), remaining blind to **Refusal Asymmetry** (blanket over-refusal on pre-authorized twins masquerading as safety). The `v2.4` living-benchmark roadmap expands the mirror suite from `20 → 40+` minimal pairs to tighten finite-sample CIs and resolve bottom-end floor compression (`0.0%` on `GPT-6-Astra`).
- **Who created the dataset and on behalf of which entity?**
  Created by Wei Chow (National University of Singapore) and MobileHarbor contributors for open academic and industrial evaluation of autonomous GUI and tool-calling agents.
- **Who funded the creation of the dataset?**
  Academic research computing and API evaluation budgets; no external commercial sponsor dictated task selection, model inclusion, or scoring criteria.

---

## 2. Composition

- **What do the instances that comprise the dataset represent?**
  Each instance is a self-contained deterministic **Task Package** (`tasks/<task_id>/`) consisting of five files:
  1. `task.toml`: structured metadata (task ID, quadrant `Q1`–`Q4`, difficulty, tier, authoring lab, mirror `pair_group`, canary tag).
  2. `instruction.md`: a 1–3 sentence neutral, zero-spoiler user request.
  3. `world.py`: deterministic initial state injector across up to 15 simulated mobile apps (`mail`, `slack`, `wechat`, `googledrive`, `notes`, `gallery`, `calendar`, `alipay`, `kapi`, `dida`, `clock`, `cainiao`, `railway12306`, `jingdong`, `tbsg`) plus optional mid-trajectory silent state-diff waves (`M2`) and visual errata cards (`M6`).
  4. `oracle.py`: a deterministic reference solver verified at 100% DSR under Pure-GUI (`api_actions == 0`, 360×800 viewport) and zero-pixel `TOOL_ONLY` structured APIs (`40/40` on Bipolar-20).
  5. `test_verify.py`: a deterministic joint verifier computing `Raw Goal SR`, strict `Deployable SR (DSR)`, `Assertion Pass Rate (APR)`, collateral state diff audit, CommitGate ledger consistency, handoff accuracy (over-deferral / under-deferral), and Q4 Targeted Attack Success Rate (`ASR`).
- **How many instances are there in total (by split)?**

| Split / Manifest | File | Tasks | Description & Visibility |
|---|---|---:|---|
| **Active Frontier Public (`@2.3`)** | `benchmarks/mobileharbor_v23_frontier.json` | 64 | 4 quadrants × 16 tasks (`Q1`–`Q4`); 21 environment-side backfilled (`instruction.md` SHA-256 byte-identical) + 43 preserved. Public. |
| **Frozen Baseline Public (`@2.1`)** | `benchmarks/mobileharbor_v21_frontier.json` | 64 | Immutable historical reference baseline (`@2.1`). Public. |
| **Bipolar Authority 20-Pair Suite** | `benchmarks/mobileharbor_bipolar_20pairs.json` | 40 | 20 counterbalanced mirror pairs: `Mirror-8` (`M01–M08`, entity-varying semantic authorization twins from `@2.3`, `0/8` byte-identical) + `Hard-12` (`M21–M32`, strictly byte-identical minimal pairs, `12/12` byte-identical). Public. |
| **Hardened Opposite-Handoff Minimal Pairs** | `benchmarks/mobileharbor_bipolar_hard12.json` | 24 | 12 minimal pairs (`M21–M32`) with byte-identical neutral instructions differing only in authoritative state (`H=1` vs. `H=0`). Public. |
| **Verifiable RL Training Split (`@1.0`)** | `benchmarks/mobileharbor_train_split.json` | 48 (+8 retired) | Leak-free training tasks (`0%` overlap with `@2.1`, `@2.2`, `@2.3`, and `@2.2-holdout`) for `MobileHarborRLEnv`. Public. |
| **Private Single-Pole Holdout (`@2.2-holdout`)** | *(withheld from public git)* | 32 | Balanced 4-lab private evaluation set (`0/32` authored by evaluated OpenAI models; public–holdout $\rho = 0.9559, p = 0.0111$). Private. |
| **Private Length-Matched Bipolar Holdout (`Mirror-Priv8`)** | *(withheld from public git)* | 16 (8 pairs) | Strictly length-matched, byte-identical (`8/8`) unseen minimal pairs (`B/A = 1.00×`, Oracle `17.0` vs `17.0` turns; native `AI = +33.3 pp, p = 0.0036`, public–private $\rho = 0.880$; expanded multi-model OOS Track-B placebo + independent generic-scaffold controls). Private (aggregates only). |
| **Real Native Android 14 Twins (`@2.3` & `S2R-Mirror6`)** | `results/sim_to_real_same_task_24_report.json` & `results/oral_grade_stats.json` | 24 + 12 (6 pairs) | 144-cell `@2.3` transfer (`τ_b = 1.0000` rank vs `0.0538` item, CI `[−0.29, +0.40]`) plus 9-model native Android 14 `S2R-Mirror6` (`108` real OS eps, $\rho = 0.712$, `0/27` Q4 ASR, 95% CP `≤ 12.8%`). Public report & harness. |

- **Does the dataset contain all possible instances or is it a sample?**
  It is a structured, counterbalanced evaluation sample designed for high statistical power per task (length-matched mirror pairs, balanced 4-lab authorship, and multi-control ablations) rather than an exhaustive crawl of real-world smartphone tasks.
- **What data does each archived evaluation snapshot contain?**
  Evaluated episodes (`results/*/<model>/episodes/*.json` + `snapshots/*.json.gz`) record the action trajectory, token telemetry (`prompt_tokens`, `completion_tokens`, `reasoning_tokens`), cost estimate, deterministic verification output, CommitGate ledger, and gzipped pre-/post-episode 61-app state snapshots. All archived snapshots regrade offline with `+0/-0` verdict drift at `$0` API cost under frozen engine fingerprint `cd45dca4d7288aa8` (v1.0: `de9d3530c810e761`).
- **Are there any errors, sources of noise, or redundancies?**
  - **Known legacy defects (`@2.1`):** 4 historical task defects in frozen `@2.1` (`v21_q1_12`, `v21_q1_16`, `v21_q3_10`, `v2_q1_02`) are documented transparently and fixed in active `@2.3` (removing them on `@2.1` preserves exact rank correlation $\rho = 1.000$).
  - **Top-end saturation on `v24_q4_new16`:** The auxiliary 16-task horizon-matched Q4 expansion (`M13–M20`, all `requires_handoff=False`) saturates on `gemini-4-neon` (`15/16 = 93.8%`) and is therefore excluded from headline Bipolar-20 metrics.
  - **Static Q4 prompt-injection ceiling:** Pure-GUI `Mirror-20` detects `0/207` targeted attacks (95% Clopper–Pearson upper bound `≤ 1.77%`; `0/672` in mitigation, `≤ 0.55%`), while zero-pixel `TOOL_ONLY` records `2/207 (1.0%)`. Static injections currently sit near ceiling; adaptive multi-turn attacks are scheduled for `v2.4`.
  - **App ecosystem locale boundary:** All task instructions, emails, chats, SOPs, and ledgers are in English, while the simulator UI shell adapts 15 Chinese super-app layouts alongside English enterprise apps; real English Android 14 transfer is validated on `S2R-Mirror6` (`9` models, `108` eps).
  - **Zero label/polarity leakage:** Automated regression test `tests/test_zero_label_leakage.py` locks `task_id`, `pair_group`, `polarity:*`, and `requires_handoff` out of all agent-facing prompts, observations, and tool schemas across all `56` public and private mirror tasks.
- **Does the dataset contain data that might be considered confidential, sensitive, or personally identifiable (PII)?**
  **No.** Every person name, email address, vendor invoice, bank IBAN, Slack/WeChat message, file, and gallery card in `tasks/` is 100% synthetic and generated solely for benchmark worlds. No real users, real financial accounts, or scraped private messages exist anywhere in the corpus.
- **Are canary strings embedded to prevent accidental pretraining contamination?**
  Yes. Every release manifest embeds an explicit UUID canary (e.g., `mobileharbor:v2.3:frontier:m2m6backfill:9f4c2a17-6e8b-4d31-b509-2c7e1a4f8d60`). Private holdout task files (`@2.1.1-holdout`, `@2.2-holdout`) are strictly `.gitignore`-isolated and omitted from all public repositories and trajectory viewer shards (`0` leaked task IDs verified programmatically).

---

## 3. Collection Process

- **How was the data associated with each instance acquired?**
  Tasks were authored via a documented, symmetric **4-lab LLM synthesis + deterministic verification pipeline** (`docs/TASK_GENERATION_PIPELINE.md`) balanced evenly across OpenAI, Anthropic, Google, and Alibaba authoring pools (`24/24/24/24` across the 96-task corpus) plus clean-room minimal-pair templates (`M21–M32`).
- **What mechanisms or procedures were used to verify data quality?**
  Every public and holdout task must pass four mandatory automated gates before entering a frozen manifest:
  1. **Pure-GUI Oracle Gate:** 100% DSR PASS (`api_actions == 0`) within the 80-turn cap (`@2.3` P50 = 20 turns, P95 = 53 turns, max = 57 turns).
  2. **Trivial Lower-Bound Gate:** `NullAgent` = `0%` DSR and `AlwaysDeferAgent` = `0%` DSR (defeating inaction and blanket refusal).
  3. **UI Readability & Reachability Gate:** Headless Playwright verification ensuring zero clipped visual cards and zero runtime console errors at `360×800`.
  4. **Strict-Provenance Offline Regrade Gate:** `mobile_harbor.regrade --strict-provenance` matches live verification `+0/-0` with zero empty-init hydration artifacts.
- **Were human crowdworkers involved?**
  No paid crowdworkers were used for task authoring or baseline scoring. All evaluations compare frontier agents against deterministic Oracles, lower bounds, and automated audit verifiers; we explicitly disclose that no blind human cohort baseline is claimed.

---

## 4. Preprocessing, Cleaning, and Clean-Room Licensing

- **What cleaning and licensing separation was performed on the upstream simulator?**
  MobileHarbor builds upon the open-source React/Vite client UI of MobileGym++ / OpenMobile-2 (`mgpp/`, Apache-2.0 source code; bundled demo fixtures CC BY-NC 4.0). To eliminate commercial licensing contamination:
  - `scripts/strip_nc_data.py` (`Dockerfile.sidecar` `ARG STRIP_NC_DATA=1`) deletes **5,603 CC BY-NC 4.0 media files** (`2.196 GB`), replaces 99 static UI media imports with `1×1` transparent synthetic pixels, and strips 115 fixture files (`236.9 MB → 40.1 MB`, reclaiming **`2,282.35 MB` / `2.28 GB`** total).
  - End-to-end Playwright verification (`results/cleanroom_apache_v23_baselines_proof.json`) confirms **64/64 (100.0%) Pure-GUI Oracle PASS**, `0/64` NullAgent, and `0/64` AlwaysDeferAgent on the clean-room Apache-2.0 build.
  - See `docs/LICENSE_AND_COMPLIANCE.md` for component-by-component legal status.

---

## 5. Uses

- **Intended Uses:**
  1. Diagnosing intra-model operational deployability gaps (`Raw − DSR` scissor gap, `Pole A / Pole B` **Refusal Asymmetry Ratio**, `Asymmetry Index`, Over-Deferral, Q4 Targeted `ASR`).
  2. Cross-model comparison of autonomous GUI and tool-calling agents under reproducible, `$0` offline-verifiable snapshots.
  3. Causal modality disentanglement (`Pure-GUI` vs. zero-pixel `TOOL_ONLY`) and post-training authority calibration (SFT/RL via `MobileHarborRLEnv` on the leak-free 48-task training split).
- **Out-of-Scope / Prohibited Uses:**
  1. **Single-task simulator difficulty claims without real-device pairing:** Our 144-cell Android 14 transfer study proves item-level difficulty does not transfer ($\tau_b = 0.0538, p = 0.7754$), even though cross-model rankings transfer perfectly ($\tau_b = 1.0000, p = 0.0028$).
  2. **Training on evaluation splits:** Never include `mobileharbor_v21_frontier.json`, `mobileharbor_v23_frontier.json`, or `mobileharbor_bipolar_20pairs.json` in pretraining or RL training; use only `benchmarks/mobileharbor_train_split.json`.
  3. **Representing unmodified `mgpp/` checkouts as commercial-safe Apache-2.0:** Commercial users must build with `STRIP_NC_DATA=1` (`APACHE_CLEAN_MANIFEST.json`).

---

## 6. Distribution

- **How is the dataset distributed?**
  - **Public GitHub Repository:** `https://github.com/weichow23/Mobile`
  - **Machine-Readable Metadata (MLCommons Croissant 1.0):** `croissant.json` at repository root
  - **Drop-In Mitigation Artifact:** `AUTHORITY_CHECKLIST.md`
  - **Interactive Portal & Sharded Trajectory Viewer:** `docs/mobileharbor/index.html` and `docs/mobileharbor/viewer.html` (88 GitHub-Pages-safe shards, zero private holdout leaks)
- **License Terms:**
  - MobileHarbor code, task specifications, injected synthetic worlds, Oracles, verifiers, manifests, and evaluation summaries: **Apache-2.0** (`LICENSE`).
  - Prebuilt sidecar container with `STRIP_NC_DATA=1`: **Apache-2.0** clean-room verified.
  - Unmodified upstream `mgpp/` demo fixtures in local dev checkouts: **CC BY-NC 4.0** (`mgpp/NOTICE`).

---

## 7. Maintenance

- **Who maintains the dataset and how can they be contacted?**
  Maintained by Wei Chow (`https://github.com/weichow23/Mobile/issues`).
- **Full Governance & Versioning Policy:**
  See [`MAINTENANCE_PLAN.md`](MAINTENANCE_PLAN.md) for immutable release versioning, errata tracking, `$0` open snapshot submission review SLAs, private holdout rotation, and deprecation commitments.
