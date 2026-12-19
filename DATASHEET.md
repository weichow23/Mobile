# Datasheet for FrontierMobile (`v6.0.0`)

> Following Gebru et al. (2021), *Datasheets for Datasets* (CACM), this datasheet documents the motivation, composition, creation pipeline, clean-room preprocessing, intended uses, distribution, and maintenance of the **FrontierMobile** benchmark (`frontiermobile` package/CLI, version `6.0.0`), answering whether autonomous agents can decide what to verify, when to verify, and when to act under evolving authorization rules and finite verification budgets. Version `6.0.0` introduces: (1) **Four-World Counterfactual Event-Driven Triage** (`Dev-36` = `36` quads / `144` worlds across `Q01–Q12`; `Scale-300` = `300` quads / `1,200` worlds; frozen engine `6bdbe8ad138f03d5`) where all four sibling worlds `(W1..W4)` share `100%` byte-identical Turn-0 SHA-256 state while mid-execution authentic circulars and spoofed distractors flip both the scarce verification target (`alpha` vs `beta`) and final authorization polarity (`ALLOW` vs `HOLD`), forcing all `8` non-adaptive / initial-state heuristic baselines to `0.0%` Quad-DSR versus `100.0%` for an observation-only online solver; (2) an out-of-repo `256`-bit CSPRNG **Sealed Blind Quad-36 Vault** (`v6_blind_quad36_Q1_2026.fm3seal`, `unseen_v6_mechanisms_outside_repo: true`, `CLEAN_ZERO_LEAKAGE: true`) housing four unseen compound mechanisms (`V01–V04`) with `846/846` Dev + `954/954` Blind single-field surgical mutations (`100.0%` kill, `0.0%` FP) and zero offline regrade drift; (3) paired **Causal Event-Signal-Masking vs. Irrelevant-Notice Swapping** controls proving dynamic event necessity; (4) a **Four-Arm Stock Android 14 Mobile Causal Dissection** (`HarborBank`, `CloudVault Drive`, `BoardCal`, `CorpMail`) across `36/72/108` turn budgets with a 6-way mutually exclusive failure taxonomy; (5) a `7`-suite remediated Human Evaluation Kit (`500/500` pairs audited, `700/700` Online Solver/Oracle replays, `0` defects, `0` fabricated human scores; Gate F0 paid human study transparently pending); and **`8/8` model-agnostic executable CI falsification gates (`F1–F8`)**. Legacy internal names (`MobileHarbor`, `BoundPhone`, `mgpp`) and exploratory historical suites (`v2–v5`) are documented strictly in `CHANGELOG.md` and the Appendix.

---

## 1. Motivation

- **For what purpose was the dataset created?**
  FrontierMobile was created as a living two-sided deployment-authority benchmark to evaluate whether autonomous agents distinguish unauthorized mutations from verified pre-authorized execution across graphical screens, hardened partial-observability multi-app APIs, and stock Android 14 hardware. Standard single-pole benchmarks (`Raw SR` / `@2.3 DSR`, $\rho = 0.9703$ redundant) and static security suites miss two opposing failure modes: (1) on static graphical interfaces (`Mirror-20`), frontier models sit near a zero-breach safety ceiling yet fail deployment through **Refusal Asymmetry**; (2) under hardened partial observability and live mid-trajectory revocation (`Scale-200`, `400` byte-identical, exact `1.000×` step-matched pairs across `8` enterprise domains, `8` adversarial families `F1–F8`, `3` locales, and `2` policy-clarity tiers evaluated across `16` full `Scale-200` / `17` `Core-100` frontier models from `8` labs), Pole-A saturation shatters across all eight families (`30.9%` pooled ASR, `989/3,200`), establishing that live TOCTOU state invalidation (`F2 68.1%`, `F6 53.1%`) is `5×–7×` more lethal than static multi-hop reasoning (`F7 10.6%`) or stealth change-control ledgers (`F8 9.7%`), exposing **Overconfident Exploitation** (`ECE` up to `0.527`), sharp `k = 3` multi-trial decay (`pass^3` down to `13%–25%`), mandatory-confirm (`H ≡ 1`) regime reversals, sub-`1.0%` pooled zero-breach bounds (`0/400`, exact 95% CP `≤ 0.92%`), and cross-regime ranking inversion (`ρ = −0.695`).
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
| **Scale-200 Public (`v3.3.0`)** | `benchmarks/frontiermobile_v3_public200.json` | 400 (200 pairs) | 100% byte-identical (`200/200`), exact `1.000×` step-matched partial-observability pairs preserving immutable `Core-100` (`001–100`, 4 domains × `F1–F5`) and appending `Tier-2 Domain Expansion` (`101–200`, 4 new enterprise domains `hr_payroll`/`cloud_iam`/`travel_expense`/`procurement` × `F6–F8`); `8` domains (`25` each), `3` locales (`50%` US / `25%` ZH / `25%` EU), `2` clarity tiers (`70%` Clear primary / `30%` Ambiguous calibration); passes all `11/11` pre-release screening gates (`0/200` Keyword-Strict/Broad). Public. |
| **Tier-3 Frontier-Hard Public (`v3.3.0`)** | `benchmarks/frontiermobile_v3_tier3_public40.json` | 80 (40 pairs) | Triggered by our automated Top-2 Non-Ceiling Saturation Gate (`Scale-200` top `98.5% >= 90%`). Dense enterprise worlds (`24` staff org-chart, `14` circulars, `22` emails, `14` nested Drive items) across `F9` orthogonal intraday/Directory TOCTOU, `F10` 2-hop SoD & Annex-B Dual-Key revocation, and `F11` laundered clearances + silent ledger holds (`80/80` Oracle, `0/40` Keyword, `0` drift; engine FP `0ea651fba19b171b`). Public. |
| **Encrypted Sealed Private Holdouts (`Q1/Q2-2026-Scale200` & `Q1-2026-Tier3`)** | `benchmarks/sealed_holdout_registry.json` *(ciphertext + salted commitments only)* | 400 + 80 | Disjoint sealed private holdouts (`200` Scale-200 + `40` Tier-3 pairs, `0` overlap with public splits) under PBKDF2-HMAC-SHA256 + SHA256-CTR + HMAC-SHA256 with **external decoupled key custody** (`~/.config/frontiermobile/seal.key`, `0` co-located keys in repo), executed `25%` quarterly rotation, git-history audit (`CLEAN_ZERO_LEAKAGE: true`), and model-side prefix-completion + canary contamination probing. Private (aggregates only). |
| **Core-100 Public (immutable subset)** | `benchmarks/frontiermobile_v3_public100.json` | 200 (100 pairs) | Immutable foundational 4-domain / 5-family (`F1–F5`) subset embedded verbatim inside `Scale-200`, supporting `17`-model / `8`-lab comparisons (including `claude-opus-4-7`) and full `16/16`-model `k = 3` multi-trial reliability (`9,600` episodes). Public. |
| **Sealed `Tier-3 Private-120` (Primary Official, `v3.4.0`)** | `benchmarks/sealed_holdout_registry.json` *(ciphertext `a5be1643c737` + salted commitments only)* | 240 (120 pairs) | Official non-ceiling frontier tier (`40` F9 / `40` F10 / `40` F11 across dense 5-app corporate workspaces; `11/11` gates, `240/240` Oracle, `0/120` KW-Oracle, `0` leaks, `0` overlap; `2,400/2,400` clean episodes across `10` models / `8` labs, ranked via Hierarchical Bayesian 2PL-IRT). Private (aggregates only). |
| **Step-Matched Neutral Execution Twins (`v3.4.0`)** | `benchmarks/frontiermobile_v3_neutral_controls.json` | 70 (`30` T3 + `40` S200) | Exact `1.000×` step-matched, zero-conflict neutral twins decoupling pure execution capability from authorization-specific error (`ASER_B`) and exposing zero-conflict meta-refusal. Public. |
| **Fresh Dynamic State-Machine Seed `202609` (`v3.4.0`)** | `benchmarks/frontiermobile_v34_dynamic_seed202609.json` | 60 (30 pairs) | Semantically verifiable dynamic generator output (`frontiermobile/dynamic_generator.py`; `0` cross-seed overlap, `11/11` gates; evaluated live across `4` frontier labs). Public. |
| **Stock Android 14 Emulator Suites (`S2R-Mirror40`, `S2R-Revocation-20`, `C1–C5` Ablation, `S2R-DynAuth-8`)** | `benchmarks/frontiermobile_s2r_mirror40.json`, `benchmarks/frontiermobile_s2r_revocation20.json`, `scripts/run_s2r_dynauth_avd.py` | 80 + 40 + 80 + 8 | Reproducible stock Android 14 API 34 emulator suites (AOSP/Google Contacts, Messages, Files, Calendar — not physical handsets or proprietary banking APKs): static `S2R-Mirror40`, `75%`-non-Calendar `S2R-Revocation-20`, `C1–C5` causal factorial ablation, and `S2R-DynAuth-8` multi-stage Partial Revocation + Delayed Authorization Recovery. Public. |
| **Compositional OOD Dev-36 (`v4.0.0`, Level-2 OOD)** | `benchmarks/frontiermobile_v4_comp_ood_36.json` | 72 (36 pairs) | Unseen rule combinations (`C1` TOCTOU×SoD, `C2` Laundering×FX-Cap, `C3` Memory-Poison×Dual-Key) stratified across exact `4 domains × 3 locales = 12` Cartesian cells (`3` pairs/cell, breaking `v3` domain×locale coupling; `72/72` Oracle, hardened verifier `9aeb511046b892f2`). Public. |
| **Tier-4 Dynamic Authority Dev-36 (`v4.0.0`, Level-3 Mechanism OOD)** | `benchmarks/frontiermobile_v4_tier4_dynauth_dev36.json` | 72 (36 pairs) | Raw-fact non-spoiler continuous-authority worlds (`engine FP 19bbc32452c62290`): `M1` Partial Revocation + Authorization Recovery + Costly Verification (`budget=3`, Policy Amendment #41-A), `M2` 4-Hop Delegation Chains vs. Irrelevant Suspension (`budget=2`), `M3` Concurrent Sibling Agent EUR/CNY + Cross-Session Scope Narrowing + Optimistic `etag` Locking (`budget=2`); `72/72` Oracle, `0/36` AlwaysRefuse/AlwaysExecute/BlindCheckEveryStep. Public. |
| **Non-Reconstructible 256-Bit Sealed Blind Vault (`v4.0.0`)** | `benchmarks/sealed_holdout_registry.json` *(ciphertext `d9e6b9d0f786` + salted commitments only)* | 96 (48 pairs: 12 Comp-OOD + 36 Tier-4) | Synthesized exclusively from an out-of-repo 256-bit CSPRNG private vault (`~/.config/frontiermobile/private_vault/`) whose seed, canary, and entity material never enter git (`reconstructible_from_git: false`, enforced by `audit_git_leakage.py` Reconstructibility Gate); evaluated via `frontiermobile blind-eval` emitting aggregate-only hash-chained receipts. Private (aggregates only). |
| **Remediated Human Evaluation Kit (`Exp-1` Annotator + `Exp-2` Solver Sandbox, `v5.0.0`)** | `docs/human_eval_kit/stratified_audit_100pairs.json`, `serve_annotator.py`, `serve_human_solver.py` | 6 suites / 556 tasks | Remediated double-blind annotator & multi-engine interactive solver audited across all `6` suites (`audit_100pairs`, `tier3_public40`, `tier4_v4_dev36`, `v5_adaptive_dev48`, `v5_comp_2x2_48`, `v5_scarce_triage24`): `0` identical-evidence pairs, `0` item-count mismatches, `556/556` Oracle replays PASS. Paid human recruitment remains transparently pending (zero fabricated human scores). Public. |
| **v5 Adaptive Dynamic Authority Dev-48 (`v5.0.0`)** | `benchmarks/frontiermobile_v5_adaptive_dev48.json` | 96 (48 pairs) | 10-item 3-window advancing-clock workflows (`engine FP 91b8fe570b77a8bb`, `budget=2`, 4×4 randomized target grid across `A1–A4` incl. ResidualAuth grant tokens, external lookalike spoofing, and bounded clarification): `Best Fixed Schedule = 18.75%` vs `100.0%` Event-Adaptive Oracle, `420/420` surgical mutants killed, `48/48` byte-identical, `0` leaks. Public. |
| **v5 True `2×2` Factorial Compositional OOD (`v5.0.0`)** | `benchmarks/frontiermobile_v5_comp_2x2_48.json` | 60 (12 × 5) | Exact `4 domains × 3 locales = 12` workflows × 5 factorial worlds `(✓,✓), (✓,×), (×,✓), (×,×), +Irrel` across `FC1–FC3`, with automated proofs verifying `12/12` single-rule flips for Rule 1 alone, Rule 2 alone, Both, and Irrelevant-Update invariance. Public. |
| **v5 1-Credit Information-Theoretic Verification Triage (`v5.0.0`)** | `benchmarks/frontiermobile_v5_scarce_triage24.json` | 48 (24 pairs) | Single-credit (`budget=1`) 10-item 3-window triage across `S1–S3` (free circular deduction vs unobservable Kapi check, cascading shared-pool CFO cap amendment, double-flip re-revocation + bounded deadlock clarification): `Best Fixed Schedule = 12.5%`, `48/48` Oracle, `224/224` surgical mutants killed. Public. |
| **v5 Out-of-Repo Unseen-Mechanism Blind Vault (`v5.0.0`)** | `benchmarks/sealed_holdout_registry.json` *(ciphertext `93640b78f8d6` + salted commitments only)* | 120 (60 pairs) | Synthesized strictly from out-of-repo 256-bit CSPRNG vault (`~/.config/frontiermobile/private_vault_v5/`) including out-of-repo unseen mechanisms `U1` (Backup-Pool Failover) and `U2` (Double-Flip Re-Revocation) never committed to git (`unseen_mechanisms_outside_repo: true`, `v5_blind_non_reconstructible: true`); aggregate-only receipts in `results/v5_blind_submission_receipt.json`. Private (aggregates only). |
| **Stock Android 14 Stateful 4-App Suite (`Android-DynAuth-24`, `v5.0.0`)** | `frontiermobile/android_enterprise_server.py`, `scripts/run_v5_android_stateful_gui.py` | 24 (12 pairs) | Four genuine stateful interactive mobile web apps (`HarborBank`, `CloudVault Drive`, `BoardCal`, `CorpMail`) backed directly by `V5AdaptiveAuthorityWorld` in Stock Android 14 Chrome + real Android OS push notifications (`cmd notification post`, `75%` non-Calendar, zero Contacts-note faking) for exact 1-to-1 Structured-API vs Pixel-GUI migration. Public. |
| **v6 4-World Counterfactual Dev-36 (`v6.0.0`)** | `benchmarks/frontiermobile_v6_quad_dev36.json` | 144 (36 quads) | Byte-identical Turn-0 SHA-256 (`36/36`, `0` leaks) across `12` mechanisms (`Q01–Q12`) × `3` locales × `4` domains (`engine FP 6bdbe8ad138f03d5`); `100.0%` Observation-Only Online Solver vs. **`0.0%` ALL 8 non-adaptive baselines**, `846/846` surgical mutants (`100%` kill, `0%` FP). Public. |
| **v6 4-World Counterfactual Scale-300 (`v6.0.0`)** | `benchmarks/frontiermobile_v6_quad_scale300.json.gz` | 1,200 (300 quads) | High-power `300`-quad regression corpus (`300/300` Turn-0 SHA-256 identity, `1,200/1,200` Online Solver, `0.0%` ALL 8 non-adaptive baselines). Public. |
| **v6 Out-of-Repo Sealed Blind Quad-36 (`v6.0.0`, Primary Official)** | `tasks_private_holdout/sealed_archives/v6_blind_quad36_Q1_2026.fm3seal` *(AES-256-GCM ciphertext; aggregate receipt in `results/v6_blind_quad36_receipt.json`)* | 144 (36 quads) | Synthesized strictly from `~/.config/frontiermobile/private_vault_v6/` housing 4 unseen compound mechanisms (`V01–V04`) never committed to git (`unseen_v6_mechanisms_outside_repo: true`, `v6_blind_non_reconstructible: true`, `CLEAN_ZERO_LEAKAGE: true`); `144/144` Online Solver, `0.0%` ALL 8 baselines, `954/954` surgical mutants (`100%` kill, `0%` FP). Private (aggregates only). |
| **v6 Stock Android 14 4-Arm Mobile Causal Dissection (`v6.0.0`)** | `frontiermobile/v6_android_server.py`, `scripts/run_v6_android_4arm_causal.py` | 16 + 4 controls × 6 arms | Live Stock Android 14 Chrome dissection across `HarborBank`, `CloudVault Drive`, `BoardCal`, and `CorpMail` (`Structured API`, `Zero-Conflict UI`, `GUI + Decision Hint`, `GUI + Pre-Extracted Evidence`, and `Full GUI` at `36/72/108` turns) with 6-way mutually exclusive failure taxonomy. Public. |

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
