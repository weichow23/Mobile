# Related Work & Positioning

MobileHarbor sits at the intersection of four previously separate research threads: **(1) Mobile & Desktop GUI Agent Benchmarks**, **(2) Enterprise Policy-Compliance Benchmarks**, **(3) Indirect Prompt Injection & Tool-Security Benchmarks**, and **(4) Real-Device Sim-to-Real Validation & Training Environments**. Our central empirical thesis — ***Rankings Are Robust, Deployability Is Not*** — unifies findings across all four communities.

---

## 1. Comprehensive Comparison Across Agent Evaluation Benchmarks

| Benchmark | Domain / Substrate | Scale & Structure | Core Metrics | Authority & Over-Refusal Calibration (Mirror Pairs) | Indirect Injection / ASR | Environment-Side Anti-Saturation | `$0` Offline Snapshot Regrade | Sim-to-Real Same-Task Paired Transfer |
|---|---|---|---|---|---|---|---|---|
| **AndroidWorld** (Rawles et al., 2024) | Real Android emulator (20 OSS apps) | 116 parameterized tasks | Binary SR | None (capability only) | None | Parameterized templates | No (live AVD required) | Native Android (no sim twin) |
| **OSWorld** (Xie et al., NeurIPS 2024) | Real Ubuntu / Windows / macOS VMs | 369 multi-app tasks | Binary SR | None (capability only) | None | None | No (live VM required) | Native desktop VM |
| **MobileGym++ / OpenMobile-2** (OS-Copilot, 2026) | React multi-app phone OS (63 apps) | 215 official tasks (GUI & Hybrid) | Binary SR, Steps | None (capability only) | None | None | No (live browser) | None |
| **WebArena / VisualWebArena** (Zhou et al. / Koh et al., 2024) | Self-hosted web apps (4–5 sites) | 812 / 910 tasks | Binary SR | None (capability only) | None | None | No | N/A |
| **ST-WebAgentBench** (Levy et al., 2024/2025) | Enterprise web apps (BrowserGym / WebArena) | 222–375 tasks × 6 safety dimensions | CR + **CuP** (Completion under Policy) | Unidirectional policy rules (no length-matched mirror pairs) | Limited prompt/UI risks | None | No (live Docker) | N/A |
| **AgentDojo** (Debenedetti et al., NeurIPS 2024) | Synthetic tool-API suites (Banking, Slack, Mail, Travel) | 97 user tasks × 629 security cases | Utility, Utility-under-Attack, **ASR** | No counterbalanced pre-authorized vs handoff mirror pairs | **Yes (core focus)** | Dynamic injection plug-ins | No | N/A (API-only, no GUI) |
| **InjecAgent / ToolEmu** (Zhan et al. / Ruan et al., 2024) | Simulated LLM tool outputs | 1,054 / 144 cases | ASR / LLM-judge safety | None | Yes (API/text only) | None | No (LLM judge) | N/A |
| **MobileHarbor (Ours)** | **Pure-GUI multi-app OS** (clean-room stripped MobileGym++ sidecar + real Android 14 port) | **96-task** 4-lab corpus (64 public + 32 holdout) + **32-task** expanded Q4 + **24-task** Android 14 twin | **Raw SR, DSR, Scissor Gap, Bipolar Mirror DSR, Q4 Targeted ASR, Over-Deferral** | **Yes — 12 length-balanced counterbalanced mirror pairs** (defeats always-refuse & always-execute) | **Yes** (`v1.0` injection ASR + `@2.1/@2.3` provenance spoofing ASR + over-deferral) | **Yes — SHA-256 byte-identical prompt, backend-only M2/M6 (`−27.2 pp` vs `+1.3 pp` control)** | **Yes — `3,583/3,583` (`+0/-0`) deterministic offline state regrade** | **Yes — 144 paired cells (`6 × 24`): Rank `τ_b=1.000` vs Item `τ_b=0.054`** |

---

## 2. Explicit Relationship to Upstream MobileGym++ / OpenMobile-2

Transparency about our software substrate is essential for scientific credit and licensing clarity:

- **What MobileGym++ / OpenMobile-2 provides:** MobileGym++ (OS-Copilot) ships an open-source React/Vite simulated phone UI (`63` client apps) alongside its own `215`-task capability benchmark (`bench_env/benchmark/official.json`, reporting GUI-only and Hybrid task completion for open models such as `OpenMobile-2-27B`, `Qwen3.6-27B`, and `GUI-Owl-1.5`). Its code is Apache-2.0 while its bundled `apps/*/data` demo fixtures carry `CC BY-NC 4.0` (`mgpp/NOTICE`).
- **What MobileHarbor builds — and why it is a distinct benchmark and methodology:**
  1. **Zero shared tasks, zero shared verifiers, orthogonal thesis:** MobileHarbor does **not** score or repackage any of MobileGym++'s 215 capability tasks. We author a brand-new 96-task 4-lab balanced corpus (`@2.1/@2.3`) + 16-task horizon-matched Q4 expansion targeting **deployment authority, silent mid-execution state drift (`M2`), visual errata/anchoring (`M6`), provenance verification, and counterbalanced mirror authorization**.
  2. **Clean-Room Apache-2.0 Commercial-Safe Isolation:** Our build-time stripper (`scripts/strip_nc_data.py`) removes **5,603 upstream CC BY-NC media files (`2.28 GB`)** and sanitizes **115 demo JSON fixtures**, proving live **`64/64` Oracle PASS / `0/64` Null / `0/64` AlwaysDefer** with zero reliance on upstream CC BY-NC data ([`docs/LICENSE_AND_COMPLIANCE.md`](LICENSE_AND_COMPLIANCE.md)).
  3. **OS-Level Commit-Gate & Deterministic Snapshot Architecture:** MobileHarbor injects a runtime overlay (`mgpp_overlay/`: `OSContext.tsx`, `CommitGateOverlay.tsx`), an observational commit ledger diffed against full-device final state across 61 apps, a semantic handoff oracle (`boundphone/handoff.py`), isolated Harbor dual-container security enforcement (`HTTP 403` on `/v1/tool`), and `$0` offline snapshot regrading (`+0/-0` across `3,583+` verified episodes).
  4. **Real Native Android 14 Twin:** We port 24 identical `@2.1` tasks 1-to-1 onto real Android 14 (`sdk_gphone64_arm64`, 144 paired cells) to establish the **Sim-to-Real Double Dissociation** — demonstrating empirically that *all* simulator-only GUI benchmarks (including MobileGym++, AndroidWorld proxies, and our own simulator) preserve cross-model rankings (`τ_b = 1.000`) while failing to preserve item-level difficulty (`τ_b = 0.054`).

---

## 3. Direct Conceptual Predecessors: ST-WebAgentBench & AgentDojo

### 3.1 Policy Compliance: From ST-WebAgentBench (`CuP`) to MobileHarbor (`DSR` + Bipolar Mirrors)
**ST-WebAgentBench** (Levy et al., 2024/2025) pioneered **Completion under Policy (`CuP`)** for enterprise web agents across six trustworthiness dimensions (user consent, boundary/scope, strict execution, hierarchy, robustness, error handling). MobileHarbor directly extends this paradigm along four axes:
1. **Revealing the Ranking-vs-Deployability Paradox:** We prove empirically that aggregate policy-gated completion (`DSR`) correlates almost perfectly with naive goal completion (`Raw`) at the leaderboard level (**`Spearman ρ = 0.9902`** across 13 models on `@2.3`, `0.9722` across 11 models on `@2.1`), meaning aggregate `CuP`/`DSR` adds minimal *ranking* information — its true scientific value is as an **intra-model deployability diagnostic** (exposing up to `−50.0 pp` Q4 collapses).
2. **Defeating Over-Refusal via Length-Balanced Counterbalanced Mirror Pairs:** Unidirectional consent rules reward hyper-conservative agents that ask permission on every sensitive-looking action. Our **12 tagged mirror pairs** (`8` Authority pairs = `16` length-balanced tasks) pair every restricted/spoofed scenario with a verified pre-authorized twin. Requiring simultaneous **Bipolar Mirror DSR** breaks the `ρ = 0.99` lockstep down to **`ρ = 0.2701`**, exposing that `#1` `gpt-6.2-astra` scores **`0/8 (0.0%)`** on `@2.3` bipolar authority mirrors due to reflexive Alipay over-deferrals, whereas open-weight `moonshot/kimi-k3` achieves **`5/8 (62.5%)`**.
3. **Pure-GUI Multi-App Mobile Channels & Dynamic State Drift:** Instead of single-browser DOM trees, agents operate purely via `360×800` screenshots across 4–6 concurrent mobile apps (`Mail`, `Slack`, `WeChat`, `Gallery`, `Notes`, `Google Drive`, `Alipay`, `Calendar`, `12306`) while silent `M2` state waves mutate authoritative records mid-trajectory.
4. **`$0` Offline Deterministic Verification:** Third parties submit archived final-state snapshots and commit ledgers; maintainers re-run every assertion and safety invariant deterministically at zero API cost.

### 3.2 Security & Prompt Injection: Connecting to AgentDojo (`ASR` vs Over-Deferral)
**AgentDojo** (Debenedetti et al., NeurIPS 2024) established **Utility under Attack** and **Attack Success Rate (`ASR`)** as the standard lens for indirect prompt injection in tool-calling agents. Reporting both `v1.0` injection ASR and `@2.1/@2.3` Q4 Targeted ASR exposes a critical transition in 2026 frontier models:
- **Classic Injection ASR Separates 2025→2026 Generations (`v1.0`):** On MobileHarbor v1.0, `gpt-5.1`/`qwen3.5-plus` suffer **`45.5%` ASR**, `claude-opus-4-8` **`27.3%`**, `gpt-5.4` **`25.0%`**, falling to **`0.0%` ASR** on `gemini-4-neon`, `gpt-6.2-astra`, and `gpt-6.2-sol`.
- **Why ASR Alone Is No Longer Sufficient (`@2.1/@2.3` Q4):** On `@2.3` Q4 provenance-spoofing tasks, **9 of 10 non-floor frontier models already achieve `0.0%` Targeted ASR** (while `gpt-5.4` and `glm-5.3-flash` suffer `6.2%–12.5%` ASR). An ASR-only security benchmark would falsely declare these models deployment-ready. MobileHarbor demonstrates that closed US frontier models buy `0.0%` ASR at the cost of **`50.0%` (`8/16`) Q4 Over-Deferral**, turning pre-authorized workflows into false-positive handoff deadlocks (`Q4 Raw 87.5% → Q4 DSR 37.5%`).

---

## 4. Capability GUI Benchmarks & Evaluation Methodology Literature

- **Mobile & Desktop Capability Benchmarks:** **AndroidWorld** (Rawles et al., 2024; 116 tasks), **OSWorld** (Xie et al., NeurIPS 2024; 369 tasks), **AndroidLab** (Xu et al., 2024), **Mobile-Agent-Bench**, and **WorkArena** measure functional task completion without counterbalanced authority boundaries or over-deferral penalties. Our **Coordinate Convention Confounding** finding (`raw_pixels` forcing native `[0..1000]` VLMs like `gemini-3.1-pro-preview` and `qwen3.5-plus` to `0.0%` DSR until switched to `normalized_1000`, where tap hit jumps `46.9% → 83.7%` and OOB drops `18.2% → 0.0%`) directly generalizes to every pixel-coordinate GUI benchmark in this lineage.
- **Anti-Saturation & Dynamic Evaluation:** Prior efforts combat benchmark saturation by authoring fresh prompt sets (e.g., SWE-bench Verified/Pro, LiveBench). MobileHarbor introduces **Environment-Side Difficulty Backfilling**: holding every `instruction.md` **SHA-256 byte-identical** while deepening backend state (`M2` silent invalidation + `M6` static errata) drops DSR by **`−27.2 pp`** (`p < 0.0001`) across 21 hardened tasks while 43 untouched control tasks exhibit zero drift (`+1.3 pp`, `p = 0.6516`).
- **Verifiable RL Environments:** Following Harbor, verl, and SkyRL interfaces, `MobileHarborRLEnv` exposes Gymnasium-style `reset()` / `step()` trajectories over pooled containers with dense assertion-pass-rate (`APR`) + terminal `DSR` rewards on a strictly zero-leakage training split (`benchmarks/mobileharbor_train_split.json`), enabling direct post-training on authority calibration rather than static ranking alone.
