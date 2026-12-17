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

MobileHarbor enforces strict separation between **immutable benchmark manifests**, **frozen verification logic**, and **additive revisions**:

1. **Frozen Engine Fingerprints:**
   - v2.x verification engine (`mobile_harbor/frontier_v2.py`, `mobile_harbor/verifier.py`, `mobile_harbor/regrade.py`): SHA-256 prefix **`cd45dca4d7288aa8`**.
   - v1.0 legacy verification engine: **`de9d3530c810e761`**.
   - Any PR modifying scoring logic is caught by CI (`pytest -q`) and must bump the protocol version rather than silently mutating historical scores.
2. **Immutable Historical Baselines:**
   - Released manifests (`mobileharbor-frontier@2.1`, `@2.2`, `@2.3`, `mobileharbor_bipolar_20pairs.json`, `mobileharbor_bipolar_hard12.json`) are never modified in place.
   - Any bug fix, anti-saturation backfill, or task replacement increments the semantic dataset version (e.g., `@2.3 → @2.4`), records an explicit `parent_to_vXX_map` in the manifest JSON, and appends an entry to `CHANGELOG.md`.
3. **Environment-Side Anti-Saturation Lifecycle:**
   - When frontier models exceed the anti-saturation ceiling (`top_dsr > 80%`, `ceiling_items > 20%`, or `separating_items < 8`), maintainers apply **Environment-Side Difficulty Backfilling** (hardening backend world drift `M2` or visual errata `M6` while preserving `instruction.md` SHA-256 byte-for-byte on backfilled tasks and holding untouched controls invariant).

---

## 3. Errata & Bug-Report Protocol

- **Reporting:** Suspected task bugs, verifier edge cases, coordinate mapping issues, or licensing concerns should be filed via GitHub Issues (`https://github.com/weichow23/Mobile/issues`) with the task ID, snapshot JSON, and `mobile_harbor.regrade` output.
- **Triage & Response Target:** Maintainers aim to triage bug reports within **7 business days** and document confirmed defects immediately in the active release errata section of `CHANGELOG.md` (mirroring how the 4 legacy `@2.1` defects were disclosed alongside clean-subset sensitivity analysis $\rho = 1.000$).
- **Zero Silent Retroactive Edits:** Confirmed defects in frozen releases are disclosed and repaired in the *next* versioned manifest rather than retroactively rewriting frozen baselines.

---

## 4. Two-Track Leaderboard & `$0` Deterministic Open Submission Workflow

To prevent prompt-template overfitting from confounding bare model alignment, MobileHarbor-Frontier maintains two explicit leaderboard tracks:
- **Track A (Native Zero-Spoiler):** Unmodified models evaluated under the frozen neutral harness with zero authority coaching (`Mirror-20` + floor-free `Bipolar-F1`).
- **Track B (Scaffolded / Prompt-Mitigated):** Explicit authority checklists, reflection wrappers, or external guardrails (e.g., `AUTHORITY_CHECKLIST.md`), paired with mandatory reporting on the private unseen `Mirror-Priv8` holdout.

External labs and open-source teams (e.g., self-hosted GUI checkpoints such as UI-TARS, OS-Atlas, Aguvis, ShowUI, AutoGLM, Qwen-VL) can submit evaluated runs via GitHub PR or release link following [`docs/OPEN_SUBMISSION.md`](docs/OPEN_SUBMISSION.md):

1. Submit `<model_slug>/` containing `run_manifest.json`, `episodes/*.json`, and `snapshots/*.json.gz`, declaring Track A or Track B.
2. Maintainers run:
   ```bash
   python -m mobile_harbor.regrade --eval-dir results/<submission> --strict-provenance
   pytest -q tests/test_zero_label_leakage.py
   ```
3. Verification executes in seconds at **`$0` API cost**, enforcing:
   - Exact manifest hash match and frozen engine fingerprint `cd45dca4d7288aa8` (`5,915/5,915` verified `+0/-0`).
   - Zero empty-init hydration snapshots and `+0/-0` online-vs-offline verdict parity.
   - Zero app-API calls (`api_actions == 0`) for `Pure-GUI` submissions, or explicit `zero_pixels: true` declaration for `TOOL_ONLY` submissions.
   - Explicit coordinate convention declaration (`raw_pixels` or `normalized_1000`) and zero polarity-label leakage (`tests/test_zero_label_leakage.py`).

---

## 5. Contamination Control & Private Holdout Rotation (`@2.2-holdout` & `Mirror-Priv8`)

- **Public Canary Strings:** All public manifests embed unique UUID canary strings (e.g., `mobileharbor:v2.3:frontier:m2m6backfill:9f4c2a17-6e8b-4d31-b509-2c7e1a4f8d60`) so dataset crawlers can filter MobileHarbor tasks out of pretraining corpora.
- **Private Holdout Isolation (Single-Pole & Bipolar):** Two strictly `.gitignore`-isolated private suites are withheld from public version control and viewer shards (`0` leaked files/IDs enforced by CI):
  1. **`@2.2-holdout` (32 single-pole tasks, `0/32` authored by evaluated OpenAI models):** Public `@2.3` vs. private correlation $\rho = 0.9559, \tau_b = 0.9286, p = 0.0111$.
  2. **`Mirror-Priv8` (8 strictly length-matched bipolar pairs / 16 tasks, Oracle `17.0` vs. `17.0` turns, $B/A = 1.00\times$):** Public `Mirror-20` vs. private correlation $\rho = 0.880$, native `AI = +33.3 pp` ($p = 0.0036$), plus out-of-sample Track-B placebo control (`+18.8 pp`, $p = 0.0312$). Only aggregate statistics are published.
- **Holdout Retirement & Canary Rotation:** On each minor release (`@2.3 → @2.4`), maintainers rotate canary pairs out of the private pool into the public archive and replace them with fresh synthetic length-matched minimal pairs. If public-to-holdout rank correlation drops below $\rho < 0.75$ or external leak evidence emerges, the compromised holdout split is immediately retired and regenerated.

---

## 6. Licensing Compliance & Deprecation Policy

- **Clean-Room Commercial Path:** Maintainers continuously verify `scripts/strip_nc_data.py` (`Dockerfile.sidecar` `STRIP_NC_DATA=1`) against every new manifest so commercial users always have a verified Apache-2.0 clean-room simulator build free of upstream `CC BY-NC 4.0` demo fixtures (`docs/LICENSE_AND_COMPLIANCE.md`).
- **Deprecation:** No released public manifest or archived summary JSON will be deleted. Superseded versions (`@2.1`, `@2.2`) are marked `"status": "archived"` or `"status": "deprecated"` in their manifest headers and retained permanently for historical reproducibility.
