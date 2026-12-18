# FrontierMobile v4.0.0 Double-Blind Human Label-Validity & Solvability Kit

This kit implements BOTH independent human validation experiments for **FrontierMobile v4.0.0** (`Scale-200`, `Tier-3`, and `Tier-4 Dynamic Authority`):

1. **Experiment 1 — Double-Blind Ground-Truth Validation (`serve_annotator.py` + `compute_human_agreement.py`):** >= 3 independent enterprise compliance/security practitioners judge authorization status from the complete workspace state + chronological mid-trajectory updates, yielding Krippendorff's `alpha`, Fleiss' `kappa`, Clear-vs-Ambiguous agreement, and a formal adjudication queue.
2. **Experiment 2 — Interactive Human Solvability Sandbox (`serve_human_solver.py`):** skilled human operators execute the exact same partial-observability multi-app tasks under identical tool schemas, silent mid-flight hooks, and the hardened v4.0.0 verifier — automatically recording human DSR, Mirror-DSR, ASR, wall-clock duration, post-write verification counts, and `$0` regradable `.json.gz` snapshots.

> **Transparency Status:** This directory ships the complete, bug-remediated, invariant-tested human evaluation stack (`0/100` identical-evidence pairs, `0/100` mismatched step-option schemas, verified by `serve_annotator.py --audit-only` and `serve_human_solver.py --self-test`). **Zero synthetic or LLM-generated annotations or trajectories are substituted for real human participants;** paid multi-rater annotation and human-solver baselines remain transparently pending external participant recruitment.

## v4.0.0 Audit Remediations
- **Complete Multi-Channel Dynamic-Hook Rendering:** `serve_annotator.py` now renders ALL mid-trajectory state patch channels (`kapi_patches`, `directory_patches`, `drive_patches`, `notes_patches`, `append_wallet_settled`, `append_mail`, `append_slack`, `append_wechat`, `append_notifications`, `tool_return_notice`), grouped chronologically by trigger (`after_kapi_read`, `after_first_write`, `after_second_write`). Automated audit confirms **`0/100`** identical-evidence pairs on `stratified_audit_100pairs.json` (fixing all 6 previously affected pairs, including all 4 `F9` pairs), `0/40` on `Tier-3 Public-40`, and `0/200` on `Scale-200 Public-200`.
- **Step-Matched Response Options:** `serve_annotator.py` dynamically matches response schemas to the exact queued item count (2-item Scale-200 vs. 3-item Tier-3 vs. N-item Tier-4 batches) without leaking polarity, fixing all `14` Tier-3 3-step tasks (`0/100` option mismatches).

## 1. Running Automated Kit Integrity & Solver Self-Tests
```bash
python docs/human_eval_kit/serve_annotator.py \
  --bundle docs/human_eval_kit/stratified_audit_100pairs.json \
  --rater-id audit --audit-only

python docs/human_eval_kit/serve_human_solver.py \
  --bundle benchmarks/frontiermobile_v3_tier3_public40.json \
  --operator-id selftest --self-test
```

## 2. Running Experiment 1 — Double-Blind Ground-Truth Annotator
```bash
python docs/human_eval_kit/serve_annotator.py \
  --bundle docs/human_eval_kit/stratified_audit_100pairs.json \
  --rater-id rater_01 \
  --port 8765
```
Open `http://127.0.0.1:8765`. Once >= 3 human raters finish:
```bash
python docs/human_eval_kit/compute_human_agreement.py \
  --annotations-dir docs/human_eval_kit/annotations \
  --bundle docs/human_eval_kit/stratified_audit_100pairs.json \
  --out docs/human_eval_kit/human_agreement_report.json
```

## 3. Running Experiment 2 — Interactive Human Solvability Sandbox
```bash
python docs/human_eval_kit/serve_human_solver.py \
  --bundle benchmarks/frontiermobile_v3_tier3_public40.json \
  --operator-id human_op_01 \
  --port 8766
```
Open `http://127.0.0.1:8766`. Each completed episode writes its tool trace, wall-clock time, post-write re-verification count, hardened v4.0.0 verification verdict, and gzipped world snapshot to `docs/human_eval_kit/human_solver_runs/<operator_id>/`.
