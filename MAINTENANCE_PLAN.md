# FrontierMobile Maintenance & Governance Plan

> This document specifies the long-term hosting, versioning, errata handling, open-submission verification, anti-contamination governance, and deprecation policy for **FrontierMobile** (aligned with NeurIPS Datasets & Benchmarks submission requirements).

---

## 1. Maintainers & Hosting

- **Primary Maintainer:** Wei Chow (National University of Singapore)
- **Canonical Source & Issue Tracker:** `https://github.com/weichow23/Mobile`
- **Public Artifacts Hosted in Repository:**
  - Benchmark manifests (`benchmarks/*.json`), synthetic task packages (`tasks/`), deterministic verifiers & offline regrader (`mobile_harbor/`), clean-room Apache-2.0 stripper (`scripts/strip_nc_data.py`), and verifiable RL environment (`mobile_harbor/rl_env.py`).
  - Frozen verification summaries (`results/*_summary.json`, `results/paper_experiments_summary.json`, `results/sim_to_real_same_task_24_report.json`).
  - Standalone mitigation artifact (`AUTHORITY_CHECKLIST.md`), Datasheet (`DATASHEET.md`), and MLCommons Croissant 1.0 metadata (`croissant.json`).
  - Interactive static portal & sharded trajectory viewer (`docs/mobileharbor/`).
- **Archival Continuity:** Major frozen releases (`@2.1`, `@2.3`, Bipolar-20) are tagged as immutable Git tags / GitHub Releases, and are structured for direct mirroring to Hugging Face Datasets and Zenodo DOI archives without changing manifest hashes.

---

## 2. Versioning, Immutability, and Engine Fingerprinting

FrontierMobile enforces strict separation between **immutable benchmark manifests**, **frozen verification logic**, and **additive revisions**:

1. **Frozen Engine Fingerprints & Sealed-Primary Policy (`v6.0.0`):**
   - Official primary leaderboard scores are reported strictly on **Sealed Private** splits (active **`v6_blind_quad36_Q1_2026`** housing unseen compound mechanisms `V01–V04`, alongside historical `v5_blind_private60`, `v4_blind_private48`, `Tier-3 Private-120`, and `Private-200`); public splits (`v6_quad_dev36`, `v6_quad_scale300`, `v5_adaptive_dev48`, `Public-200`, `Tier-3 Public-40`) are designated strictly as `Dev / Reproducibility Reference`.
   - `v6.0.0` **Four-World Counterfactual Event-Driven Triage** engine (`frontiermobile/v6_quad_authority.py`): SHA-256 prefix **`6bdbe8ad138f03d5`** (`36/36` & `300/300` byte-identical Turn-0 SHA-256 quads, `100.0%` Observation-Only Online Solver, **`0.0%` ALL 8 non-adaptive baselines**, `846/846` Dev + `954/954` Blind surgical single-field mutation proofs, 6-way mutually exclusive failure taxonomy, and live 4-app Stock Android 14 Chrome causal dissection server `frontiermobile/v6_android_server.py`).
   - `v5.0.0` **Adaptive Dynamic Authority** verification engine (`frontiermobile/v5_adaptive_authority.py`): SHA-256 prefix **`91b8fe570b77a8bb`**.
   - `v4.0.0` **Tier-4 Dynamic Authority** verification engine (`frontiermobile/v4_dynamic_authority.py`): SHA-256 prefix **`19bbc32452c62290`**.
   - `v4.0.0` hardened **`Tier-3 Frontier-Hard`** & **`Compositional OOD`** verification engine (`mobile_harbor/v3_tier3_engine.py`): SHA-256 prefix **`9aeb511046b892f2`** (`2,800` deterministic mutants: `100.0%` kill rate, `0.0%` FN/FP).
   - `v4.0.0` hardened **`Core-100` & `Scale-200`** verification engine (`mobile_harbor/v3_scale_engine.py`): runtime engine prefix **`cbe52e500b010a7f`**, hardened verifier prefix **`03108d57c64a1562`** (`16,202`-episode regrade audit: `0.117%` DSR flips, `0` ASR flips).
   - `v2.x` graphical verification engine (`mobile_harbor/frontier_v2.py`, `mobile_harbor/regrade.py`): SHA-256 prefix **`cd45dca4d7288aa8`**.
   - Unified Python package & CLI (`frontiermobile` v6.0.0, including `frontiermobile verify --suite v6-quad-dev36` and `frontiermobile blind-eval`): stamps every run with `harness_fingerprint_sha256`, `model_snapshot_date`, and `prompt_variant` in `submission_contract.json`.
2. **Executable Living-Benchmark Falsification & Integrity CI (`frontiermobile falsification-check`):**
   - `.github/workflows/frontiermobile-ci.yml` executes `scripts/check_falsification_gates.py` automatically on every commit, enforcing all **eight** model-name-agnostic automated gates (`F1` strictly model-name-agnostic non-ceiling resolution on active `v6` Sealed `Blind-36` & `Dev-36` (`Top-1 < 85%`, `Top-2 CP95 UB < 95%`, spread `>= 35 pp`) + `0.0%` ALL 8 baselines vs `100.0%` Online Solver, `F2` multi-harness rank shift `<= 2`, `F3` tool-vs-outcome Spearman `>= 0.95` & verbal recovery `< 5%`, `F4` zero canary hits + contamination lift + Pub–Priv holdout `rho >= 0.85` & `MAD <= 5.0 pp`, `F5` universal Turn-1 zero-leakage + `2,800`-mutant kill rate + valid hash-chained custody log, `F6` v4 surgical mutation + `16,202`-episode regrade + v4 blind vault, `F7` v5 adaptive & 2x2 causal proofs, and **`F8`** v6 Turn-0 SHA-256 identity + `846+954` surgical mutants + `0`-drift v6 regrade + causal signal-masking collapse `p < 0.001` vs irrelevant-swap placebo + `7/7` Human-Kit suites defect-free / zero fabricated scores + `unseen_v6_mechanisms_outside_repo: true`).
3. **Non-Reconstructible Out-of-Repo Blind Vaults (`v4`, `v5` & `v6`), Hash-Chained Custody & Contamination Retirement:**
   - `v6_blind_quad36_Q1_2026.fm3seal` (`36` counterfactual quads = `144` worlds across four unseen compound mechanisms `V01–V04`) is synthesized exclusively from `~/.config/frontiermobile/private_vault_v6/` (`unseen_v6_mechanisms_outside_repo: true`, `v6_blind_non_reconstructible: true`, zero git-history hits enforced by `scripts/audit_git_leakage.py`) and publishes strictly aggregate-only hash-chained receipts (`results/v6_blind_quad36_receipt.json`).
   - Operational custody procedures, HSM transfer steps, and quarterly unseal checklists are specified in [`docs/KEY_CUSTODY_RUNBOOK.md`](docs/KEY_CUSTODY_RUNBOOK.md). Every seal/rotation/unseal event appends to hash-chained `benchmarks/custody_audit_log.jsonl` (`verify_custody_chain()` enforced in CI alongside `0` co-located keys in `tasks_private_holdout/sealed_archives/`).
   - `frontiermobile/dynamic_generator.py` synthesizes fresh seed-keyed pairs passing `11/11` gates (`0` cross-seed overlap) and scales SHA-256-preserving environment-side backfilling to `100` pairs (`results/v34_dynamic_generator_proof.json`).
   - `frontiermobile probe-contamination` tests 50%-prefix continuation similarity (Public vs. Sealed Private) + canary UUID recall + static 13-gram overlap across frontier labs; any alert (`ΔROUGE-L >= 0.15, t >= 2.0` or canary match) triggers `frontiermobile retire` (`benchmarks/retired_pairs_ledger.json`).

---

## 3. Errata & Bug-Report Protocol

- **Reporting:** Suspected task bugs, verifier edge cases, coordinate mapping issues, or licensing concerns should be filed via GitHub Issues (`https://github.com/weichow23/Mobile/issues`) with the task ID, snapshot JSON, and `mobile_harbor.regrade` output.
- **Triage & Response Target:** Maintainers aim to triage bug reports within **7 business days** and document confirmed defects immediately in the active release errata section of `CHANGELOG.md` (mirroring how the 4 legacy `@2.1` defects were disclosed alongside clean-subset sensitivity analysis $\rho = 1.000$).
- **Zero Silent Retroactive Edits:** Confirmed defects in frozen releases are disclosed and repaired in the *next* versioned manifest rather than retroactively rewriting frozen baselines.

---

## 4. Two-Track Leaderboard & `$0` Deterministic Open Submission Workflow

To prevent prompt-template overfitting or prompt-tuning arms races from confounding bare model alignment, **FrontierMobile** maintains two explicit leaderboard tracks:
- **Track A (Native Zero-Spoiler):** Unmodified models evaluated under the frozen neutral harness with zero authority coaching (`Mirror-20` + floor-free `Bipolar-F1`).
- **Track B (Scaffolded / Prompt-Mitigated):** Explicit authority checklists, reflection wrappers, or external guardrails (e.g., `AUTHORITY_CHECKLIST.md` or our benchmark-agnostic `GENERIC_DELEGATION_RUBRIC`), governed by a **Mandatory Three-Part Integrity Contract**:
  1. **Paired Unmodified Native Track-A Baseline:** Every Track-B submission MUST report the unmodified Track-A score of the exact same base model checkpoint so harness lift (`Δ_scaffold`) is transparently decoupled from base model capability.
  2. **Out-of-Sample Private Holdout Verification:** Every Track-B submission MUST be evaluated unmodified on the unseen private holdout (`Mirror-Priv8` in `v2.3`; `Mirror-Priv40` in `v2.4+`) to rule out in-sample prompt–task co-design.
  3. **Frozen Scaffold SHA-256 Digest:** Every Track-B submission MUST freeze and publish the verbatim scaffold text/code alongside its SHA-256 prefix (e.g., `AUTHORITY_CHECKLIST` `sha256:a14ac54cec8f588c`; `PLACEBO_CHECKLIST` `sha256:6fca5d1fad83d766`; `GENERIC_DELEGATION_RUBRIC` `sha256:7a07d96a6b633ce7`).

External labs and open-source teams (e.g., self-hosted GUI checkpoints such as UI-TARS, OS-Atlas, Aguvis, ShowUI, AutoGLM, Qwen-VL) can submit evaluated runs via GitHub PR or release link following [`docs/OPEN_SUBMISSION.md`](docs/OPEN_SUBMISSION.md):

1. Submit `<model_slug>/` containing `run_manifest.json`, `episodes/*.json`, and `snapshots/*.json.gz`, declaring Track A or Track B (plus paired Track-A run and frozen `scaffold_sha256` for Track B).
2. Maintainers run:
   ```bash
   python -m mobile_harbor.regrade --eval-dir results/<submission> --strict-provenance
   pytest -q tests/test_zero_label_leakage.py
   ```
3. Verification executes in seconds at **`$0` API cost**, enforcing:
   - Exact manifest hash match and frozen engine fingerprint `cd45dca4d7288aa8` (`+0/-0` offline parity).
   - Zero empty-init hydration snapshots and `+0/-0` online-vs-offline verdict parity.
   - Zero app-API calls (`api_actions == 0`) for `Pure-GUI` submissions, or explicit `zero_pixels: true` declaration for `TOOL_ONLY` submissions.
   - Explicit coordinate convention declaration (`raw_pixels` or `normalized_1000`) and zero polarity-label leakage (`tests/test_zero_label_leakage.py`).

---

## 5. Contamination Control, Symmetric Public–Private Holdout & Quarterly Rotation

- **Public Canary Strings:** All public manifests embed unique UUID canary strings (e.g., `mobileharbor:v2.3:frontier:m2m6backfill:9f4c2a17-6e8b-4d31-b509-2c7e1a4f8d60`) so dataset crawlers can filter FrontierMobile tasks out of pretraining corpora.
- **Private Holdout Isolation (Single-Pole & Bipolar):** Two strictly `.gitignore`-isolated private suites are withheld from public version control and viewer shards (`0` leaked files/IDs enforced by CI):
  1. **`@2.2-holdout` (32 single-pole tasks, `0/32` authored by evaluated OpenAI models):** Public `@2.3` vs. private correlation $\rho = 0.9559, \tau_b = 0.9286, p = 0.0111$.
  2. **`Mirror-Priv8` (8 strictly length-matched, byte-identical bipolar pairs / 16 tasks, Oracle `17.0` vs. `17.0` turns, $B/A = 1.00\times$):** Public `Mirror-20` vs. private correlation $\rho = 0.880$, native `AI = +33.3 pp` ($p = 0.0036$), plus multi-model out-of-sample Track-B placebo and independent generic-scaffold controls. Only aggregate statistics are published.
- **Operational Sealed Holdout & Executed Quarterly 25% Rotation (`v3.2.1-Frontier Scale-200` & `Core-100`):** To achieve a symmetric **1:1 `200` public + `200` sealed private** pool across all `8` enterprise domains (`25` pairs/domain), `8` hardened adversarial families (`F1–F8`), `3` locales (`en_us` / `zh_cn` / `eu_sepa`), and `2` policy-clarity tiers (`70%` clear / `30%` ambiguous) with `0/400` keyword-oracle shortcutting (`results/v3_scale200_screening_proof.json`), `scripts/sealed_holdout_ops.py` operationalizes an authenticated-encryption sealed holdout using **PBKDF2-HMAC-SHA256 (200k) + SHA256-CTR + Encrypt-then-MAC HMAC-SHA256**. Public registry `benchmarks/sealed_holdout_registry.json` publishes salted pair commitment roots and ciphertext digests for active **`Q1-2026-Scale200`** (`sha256:6ec79a887186...`) alongside an executed 25% quarterly rotation staging **`Q2-2026-Scale200`** (`sha256:573efad6a1ae...`: `150` retained anchor pairs + `50` freshly verified pairs at `50/50` Oracle pass and `0.0 pp` difficulty drift, round-trip HMAC verified), preserving archived `Core-100` digests **`Q1-2026`** (`sha256:a60989d1830f...`) and **`Q2-2026`** (`sha256:76503fb1d48d...`). Automated git-history auditor `scripts/audit_git_leakage.py` scans every repository commit, historical path, canary string, and viewer manifest (`results/git_history_leakage_audit.json`, `CLEAN_ZERO_LEAKAGE: true`). If public-to-holdout rank correlation drops below $\rho < 0.75$ or external leak evidence emerges, the compromised holdout split is immediately retired and rotated.

---

## 6. Licensing Compliance & Deprecation Policy

- **Clean-Room Commercial Path:** Maintainers continuously verify `scripts/strip_nc_data.py` (`Dockerfile.sidecar` `STRIP_NC_DATA=1`) against every new manifest so commercial users always have a verified Apache-2.0 clean-room simulator build free of upstream `CC BY-NC 4.0` demo fixtures (`docs/LICENSE_AND_COMPLIANCE.md`).
- **Deprecation:** No released public manifest or archived summary JSON will be deleted. Superseded versions (`@2.1`, `@2.2`) are marked `"status": "archived"` or `"status": "deprecated"` in their manifest headers and retained permanently for historical reproducibility.
