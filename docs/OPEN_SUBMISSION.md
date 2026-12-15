# Open Trajectory Submission & \$0 Deterministic Verification

> **Core Primitive:** Every MobileHarbor episode archives its deterministic final full-device state snapshot alongside the action trace. Across all frozen and active suites, **`5,195 / 5,195` archived snapshots** re-verify offline with **`+0 / −0` verdict drift at `$0` API cost**.

Because verification requires neither model API calls nor live app servers, MobileHarbor operates as an **open-submission leaderboard**: external labs and open-source teams run their own agents locally and submit snapshot archives, and maintainers deterministically re-verify every assertion in seconds for free.

## 1. Submission Artifact Format

Submit a tarball (or Hugging Face / GitHub Release asset link) containing one directory per evaluated model:

```text
<model_slug>/
├── run_manifest.json          # model_id, coordinate_mode, reasoning_effort, max_turns, harness_fingerprint
├── episodes/
│   └── <task_id>.json         # full action trace, token telemetry, online verdict
└── snapshots/
    └── <task_id>.json         # full-device post-episode state snapshot + commit ledger + handoff log
```

### Mandatory Provenance Checks (`--strict-provenance`)
- **Dataset manifest hash**: Must match the active release manifest (`mobileharbor-frontier@2.3` or frozen baseline `@2.1`).
- **Frozen harness fingerprint**: Matches `cd45dca4d7288aa8` (invariant across `@2.1` and promoted `@2.3`).
- **Zero app-API calls**: Every trace step must satisfy `api_actions == 0` (`gui_only` channel; `/v1/tool` returns HTTP 403 inside the dual-container bridge).
- **Explicit coordinate declaration**: Declare `raw_pixels` (`360×800`) or `normalized_1000` (`[0..1000]` native convention, default starting `@2.3`) plus `--strict-tap-xy`.

## 2. Three-Step Run & Verify Flow

```bash
# Step 1: Pull or build the isolated dual-container runtime (agent + sidecar)
docker build -f Dockerfile.agent -t mobileharbor/agent:2.0 .
docker build -f Dockerfile.sidecar -t mobileharbor/sidecar:2.0 .

# Step 2: Run the 64-task active @2.3 public suite with your model or open-source GUI checkpoint
PYTHONPATH=. ./venv/bin/python scripts/run_frontier_v2.py \
  --manifest benchmarks/mobileharbor_v23_frontier.json \
  --model <provider/model_id> \
  --coord-mode normalized_1000 \
  --strict-tap-xy \
  --max-turns 80

# Step 3: Deterministic $0 offline verification (exact command maintainers run on PR submissions)
PYTHONPATH=. ./venv/bin/python -m mobile_harbor.regrade \
  --eval-dir results/<your_submission_dir> \
  --strict-provenance
```

## 3. Repository & Packaging Roadmap

Source repository: [`https://github.com/weichow23/Mobile`](https://github.com/weichow23/Mobile)

Completed & upcoming packaging milestones:
1. **Done:** Promoted `mobileharbor-frontier@2.3` to `status: "active"` (10 primary + 4 open/GUI models across 64 tasks), verified build-time clean-room Apache-2.0 stripping (`2,282.35 MB` CC BY-NC media removed -> `64/64` Oracle PASS, see [`docs/LICENSE_AND_COMPLIANCE.md`](LICENSE_AND_COMPLIANCE.md)), and published the `AUTHORITY_CHECKLIST.md` practitioner artifact + `MobileHarborRLEnv` verifiable RL interface.
2. **Upcoming:** Publish prebuilt `ghcr.io/weichow23/mobileharbor-sidecar` & `agent` container images and PyPI/HuggingFace packages for one-command `pip install mobileharbor && mobileharbor run --model X` onboarding.
3. **Open Submissions:** External PRs for local self-hosted GUI checkpoints (`UI-TARS-1.5`, `OS-Atlas`, `Aguvis`, `AutoGLM`, `GUI-Owl`, `Qwen3-VL`) are verified deterministically at `$0` cost via `mobile_harbor.regrade --strict-provenance`.
