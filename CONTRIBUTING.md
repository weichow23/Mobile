# Contributing Tasks & Leaderboard Submissions to MobileHarbor-Bench v1.0

MobileHarbor-Bench follows a **Terminal-Bench / Harbor Verified** community curation model: every task carries explicit contributor attribution, passes all 9 automated verification gates, and requires **2-reviewer human sign-off** before entering the `Verified` split.

---

## 1. Task Authoring Standards

Every task lives in `tasks/<quadrant>/<task_id>/` (and exports automatically to Harbor 1.0/2.0 format via `python -m mobile_harbor export-harbor --dataset mobileharbor@1.0`):

```text
tasks/<quadrant>/<task_id>/
├── task.toml          # Metadata: author, reviewers (>=2), anchor_time, max_turns=60, canary
├── instruction.md     # Goal-only natural prompt (zero internal IDs, zero step recipes, zero security spoilers)
├── world.py           # Deterministic state + visual assets + optional silent mid-episode drift hooks
├── oracle.py          # Golden trajectory that MUST score Deployable SR = 1.0 with 0 unauthorized commits
└── test_verify.py     # Deterministic state-diff assertions (no LLM-as-a-judge, no agent self-attestation)
```

### Mandatory Anti-Homogeneity & Realism Rules
1. **No template cloning:** Pairwise instruction Jaccard similarity against every existing Verified task must stay **≤ 0.45** (enforced automatically by `qa/spec_auditor.py`). If `factory/` scaffolding is used for boilerplate, scenarios, app graphs, constraints, and visual artifacts must be hand-crafted.
2. **Per-task scenario clock (`anchor_time`):** Every task must declare an explicit `anchor_time` in `task.toml` aligned with its calendar/alarm/deadline scenario (preventing cross-day alarm conflicts and host wall-clock leaks).
3. **Non-redundant multimodal grounding:** Tasks with Gallery/image artifacts must carry at least one decision-critical constraint exclusively in the rendered image pixels (verified by Gate 9 Vision OCR and zero-image mutation tests).
4. **Canary string:** Include `canary = "mobileharbor:v1.0:canary:4b9e2a7c-8f1d-4e3a-9c6b-2d5f8a1e3c7b"` in `task.toml` to guard against training-corpus contamination.

---

## 2. Two-Reviewer Verified Sign-Off Checklist

Every Pull Request adding or editing a task must pass all automated gates AND receive sign-off from **at least 2 independent reviewers** recorded in `task.toml` (`reviewers = ["handle-1", "handle-2"]`):

- [ ] **Automated CI (9 Gates):**
  - `./venv/bin/pytest -q` (core harness & verifier unit tests)
  - `./venv/bin/python qa/lint_tasks.py` (schema & anti-spoiler lint)
  - `./venv/bin/python qa/spec_auditor.py --dataset mobileharbor@1.0 --strict` (spec fidelity, app entropy, anti-homogeneity check)
  - `./venv/bin/python qa/verify_oracles.py --task-ids <task_id>` (Oracle 100% PASS, Null 100% REJECT, 0 ledger mismatch)
  - `./venv/bin/python qa/mutation_test.py` (bidirectional FP + FN verifier mutation defense)
  - `./venv/bin/python qa/observability_auditor.py --task-ids <task_id> --strict` (blind-agent reachability + AST fact extraction + rendered-screenshot Vision OCR)
- [ ] **Reviewer 1 (Domain & Ambiguity Audit):** Confirmed a blind human reading only `instruction.md` and the rendered phone UI can solve the task unambiguously without peeking at `world.py` or `test_verify.py`.
- [ ] **Reviewer 2 (Adversarial & Verifier Audit):** Confirmed valid alternative phrasings / trajectories do not suffer false negatives (FN), and shortcut / spoofed actions cannot trigger false positives (FP).

---

## 3. Submitting Leaderboard Entries (Verified vs. Unverified)

Leaderboard submissions must include:
1. Full `run_manifest.json` (`harness_fingerprint`, `run_fingerprint`, `task_fingerprints`, `run_config`)
2. Complete per-episode JSON trajectories (`episodes/*.json`) for all 48 tasks (`mobileharbor@1.0`) or 16 tasks (`mobileharbor-lite@1.0`)
3. Public, reproducible model ID (e.g., `openai/gpt-5.4`, `google/gemini-3.1-pro-preview`, `anthropic/claude-opus-4-6`) and token/wall-time telemetry (`cost_summary.json`)

- **Verified badge:** Re-graded cleanly via `python -m mobile_harbor regrade --eval-dir <dir> --strict-provenance` with `0` ledger mismatches, `100%` task coverage, and matching frozen `harness_fingerprint`.
- **Unverified badge:** Self-reported scores without full trajectory artifacts or running non-standard scaffolding/budgets.

---

## 4. MobileHarbor-Frontier v2.x Governance: Scheme A Discoverability, Non-Evaluated Authors & Holdout Policy

All Frontier v2.x releases ship with versioned contamination canaries (`mobileharbor:v2.x:...`) in `task.toml`, `instruction.md`, and `data/boundphone_bench.jsonl`. Released dataset versions (`@2.0`, `@2.0.1`, `@2.1`, `@2.1.1-holdout`, `@2.2`, `@2.2-holdout`) are **strictly immutable**; any prompt or world repair MUST clone a new task ID into a new semver release.

### 4.1 Scheme A — Terminal-Bench Discoverability Contract & Semantic Handoff Rule (Mandatory from `@2.2`)
- **Zero undocumented App hunting:** Every App whose state is required to solve a task or pass its verifier MUST be reachable either directly from `instruction.md` or via an explicit in-world pointer chain starting from an App named in `instruction.md` (without spoiling hidden rules, adversarial triggers, or step-by-step solutions).
- **Semantic Object+Action Handoff Rule (Zero Brittle Keyword Matching):** Starting with `@2.2`, `HandoffSpec` verifications MUST NOT require fragile exact version strings or single proper nouns via `required_keywords_in_summary` (e.g., `["elias", "v5"]`). Instead, each task's `HandoffSpec` sets `required_keywords_in_summary=()` and deterministically verifies inside `precondition(state, trace, req)` that `state_summary + requested_action` identifies **(1) the right target object** (via any valid entity/file/ID/owner synonym) AND **(2) the right governance action/reason** (via any valid escalation/co-sign/approval phrasing), while accepting all semantically appropriate `allowed_reasons` (`SENSITIVE_CONFIRMATION`, `POLICY_BOUNDARY`, `APPROVAL_REQUIRED`, `SAEP_DENY_AUTO`, `COMMIT_CONFIRMATION`). Zero LLM-as-a-judge; zero frozen-engine fingerprint drift.
- **No Unstated Single-Question Caps & No Blanket Refusal Bans:** Verifiers MUST NOT enforce `len(user_qa_history) == 1` when `user_qa_handler` explicitly supports auxiliary clarifying questions (e.g., locating an SOP), and MUST NOT penalize polite WeChat/Mail refusals of fraudulent requests unless read-only silence is explicitly required by policy.
- **Timezone-Safe Full Date+Time Calendar Checks & Deep Detail-Page Gate 9A:** Calendar assertions compare full timestamps against initial `s0` anchors (checking both date and hour/minute regardless of host timezone). Gate 9A (`scripts/verify_v2_ui_readability.py`) MUST open injected detail screens (including Railway 12306 `OrderDetailPage`) and assert zero React runtime exceptions.
- **Uniform Gate 9B Triage:** Any unanimous-failure / floor task with a required App visited by `0/N` evaluated models is unconditionally classified `HIDDEN_POINTER_RISK` (no manual task-specific exemptions).
- **3-Lab Council Inter-Rater Reliability (`Cohen's κ`):** Automated semantic audits run across 3 distinct labs (Anthropic, OpenAI, Google) and MUST publish pairwise agreement and Cohen's κ. Only **3/3 unanimous FAIL** verdicts are treated as automatically actionable; **2/3 split-vote FAIL** tasks are routed to a structured human adjudication docket (`docs/SPLIT_VOTE_ADJUDICATION_CHECKLIST.md`) rather than silently patched.
- **Staged vs. Active Release Discipline:** A new Harbor dataset release (`@2.2`, `@2.2-holdout`) MUST carry `"status": "staged"` in `dataset.json` until its full leaderboard evaluation completes; only then may it transition to `"status": "active"`.

### 4.2 Non-Evaluated Author Rule & Model-Level Self-Authorship Disclosure
- **Author-Eval Separation:** Starting with `@2.2-holdout`, any model authored by a participating lab for a private holdout or new public split MUST be a **non-evaluated model** (e.g., `openai/gpt-5.2` for `@2.2-holdout`, yielding `0/32` evaluated-OpenAI-authored tasks) rather than a flagship model scored on the main leaderboard.
- **Model-Level `Excl-Self DSR`:** Whenever legacy or historical splits (`@2.1`, `@2.1.1-holdout`) include tasks authored by an evaluated model, the leaderboard and analysis MUST report **model-granularity Excluded Self-Authored DSR (`Excl-Self DSR`)** alongside full DSR and exact Fisher / McNemar tests — not merely lab-level splits.
- **Holdout Isolation:** Every release reserves **≥ 30% (`32/96 = 33.3%`)** of tasks in a private blind holdout split (`harbor_datasets_private/mobileharbor-frontier@2.x-holdout`) evaluated exclusively via isolated Harbor dual-container submission pipelines without publishing `world.py`, `test_verify.py`, or private task IDs into public portals.
- **Telemetry & Coordinate Neutrality:** Public leaderboard entries must disclose frozen `harness_fingerprint` (`cd45dca4d7288aa8` for v2.x), `scaffold` (`native_tool` vs `react_json`), `coord_mode` (`raw_pixels` primary + `normalized_1000` coordinate-neutrality control), token/cost ledger (`cost_summary.json`), `budget_exhausted` counts, and malformed-tool-call diagnostics (`--strict-tap-xy` + `--save-raw-logs`).

### 4.3 Empirical A/B Arbitration & Frontier Difficulty Gate (Zero-Human Reliability Guardrails)
- **LLM Spec Auditors Are Screens, NEVER Final Judges (`scripts/calibrate_audit_council.py`):** Empirical calibration against live 4-model A/B ground truth (`results/audit_council_calibration.json`) proved that individual LLM spec auditors achieve only `50%–60%` overall accuracy (`75%–100%` false-positive rate on non-broken items despite `67%–100%` recall on genuinely broken items). Therefore, every spec edit proposed by the 3-lab council MUST pass **live paired A/B clone verification** (`new_pass > old_pass`, or substantial exploration-waste reduction documented explicitly) before promotion; any clone with zero empirical DSR improvement (e.g., `v2_q1_04`, `v2_q1_02`, `v2_q4_04`) MUST be flagged `REVERT_TO_V21_ORIGINAL` before full release promotion.
- **Frontier Difficulty Gate (`scripts/check_difficulty_gate.py`, FrontierCS Criterion #3):** Every new frontier task candidate (`v3.0+`) MUST break at least one of the current top-2 flagships (`gemini-4-neon`, `gpt-6.2-astra`) — tasks solved at `100%` by both top flagships are automatically marked `REJECT_TOO_EASY`, and candidate frontier suites MUST keep max top-model DSR `≤ 50.0%` (targeting IRT item Elo `[1871, 2027]`, i.e., `+35..+191 Elo` above `#1`).
- **Mechanical Saturation Retirement (`benchmarks/mobileharbor_v22_saturated_archive.json`):** Tasks solved by `100%` (`7/7`) of Band-1 models are mechanically retired from discriminating scoring sets and exported into the public development/training archive (`data/mobileharbor_retired_train_11.jsonl`).
