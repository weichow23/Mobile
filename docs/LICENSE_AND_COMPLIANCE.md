# License Audit & Dual-License Disclosure

> **Important Legal Notice:** This repository combines Apache-2.0 source code authored for MobileHarbor with a vendored upstream simulator (`mgpp`, derived from MobileGym++ / OpenMobile-2). Until upstream bundled demo data files are stripped, **the full repository is dual-licensed (Apache-2.0 code + CC BY-NC 4.0 upstream demo data)** and must NOT be represented as blanket commercial-safe Apache-2.0.

## 1. Component-by-Component License Breakdown

| Component | Path | License | Commercial Use? |
|---|---|---|---|
| MobileHarbor harness, verifiers, commit ledger, Harbor bridge, analysis & portal scripts | `mobile_harbor/`, `boundphone/`, `scripts/`, `tests/`, `docs/` | **Apache-2.0** (`LICENSE`) | Yes |
| MobileHarbor-Frontier task specs, injected synthetic worlds, Oracles & assertions | `tasks/`, `benchmarks/`, `harbor_datasets/` | **Apache-2.0** (`LICENSE`) | Yes |
| Upstream simulator source code (MobileGym++ / OpenMobile-2) | `mgpp/` (source code) | **Apache-2.0** (`mgpp/NOTICE`) | Yes |
| Upstream bundled app demo datasets & media assets | `mgpp/apps/*/data`, `mgpp/apps/*/assets`, `mgpp/public/` (`56` data directories/files) | **CC BY-NC 4.0** (`mgpp/NOTICE`) | **No (Non-Commercial)** |

## 2. Empirical Audit of `@2.1` Task Dependencies

An automated audit of all 64 public `@2.1` tasks (`benchmarks/mobileharbor_v21_frontier.json`) shows:
- **`64 / 64` (100%)** of MobileHarbor-Frontier tasks inject their own synthetic task-critical records at episode initialization (`localize_common_en` + `inject_*` helpers across 15 preloaded apps: `notes`, `gallery`, `mail`, `slack`, `googledrive`, `kapi`, `calendar`, `alipay`, `dida`, `clock`, `cainiao`, `railway12306`, `jingdong`, `tbsg`, `wechat`).
- However, because the vendored `mgpp` Vite build still bundles default background items from `mgpp/apps/*/data` into the simulator client bundle, any distribution containing the unmodified `mgpp/` directory inherits `CC BY-NC 4.0` non-commercial restrictions on those bundled data assets.

## 3. Verified Clean-Room Apache-2.0 Sidecar Build (`scripts/strip_nc_data.py`)

We implemented and end-to-end verified an automated build-time stripper (`scripts/strip_nc_data.py`, wired into `Dockerfile.sidecar` via `ARG STRIP_NC_DATA=1` and exposed via `mobileharbor strip-nc`) that builds a **pure Apache-2.0 commercial-safe simulator image** without mutating the local dev checkout:

1. **Automated CC BY-NC 4.0 Removal (`results/cleanroom_apache_strip_stats.json`):**
   - Deletes **`5,603` CC BY-NC 4.0 media files** (`2.196 GB`) across `mgpp/apps/*/assets`, `mgpp/apps/*/data`, and `mgpp/public/`.
   - Replaces **`99` statically imported UI media references** with minimal clean-room `1×1` transparent synthetic pixels so Vite/Rollup production builds cleanly with zero upstream media bytes.
   - Sanitizes **`115` JSON / JSONL / TXT data files** (`236.9 MB → 40.1 MB` structural schema skeletons + 2 Apache-2.0 synthetic stubs: `Mail.accounts[0] = school` and `TaobaoShangou.shops[0] = s_lusen`), stripping `38` unused upstream apps' datasets and reclaiming **`2,282.35 MB` (`2.28 GB`)** total.
2. **Live Playwright 64/64 `@2.3` End-to-End Verification (`results/cleanroom_apache_v23_baselines_proof.json`):**
   - Stripped `npx vite build` succeeded cleanly (`5,565` modules, zero errors) and booted with zero console errors.
   - **Pure-GUI Oracle:** **`64 / 64` (`100.0%` DSR, `0` App API calls, P50 `20` / P95 `53` / max `57` turns)**.
   - **Gate 4 NullAgent:** **`0 / 64` (`0.0%` DSR, `0.0%` Raw)**.
   - **AlwaysDeferAgent:** **`0 / 64` (`0.0%` DSR, `0.0%` Raw)**.
3. **Distribution Rule:** Local source checkouts that include unmodified `mgpp/` remain dual-licensed (`Apache-2.0` code + `CC BY-NC 4.0` upstream demo data). Prebuilt sidecar containers built with `STRIP_NC_DATA=1` (verified by `APACHE_CLEAN_MANIFEST.json`) contain zero CC BY-NC 4.0 upstream demo data and are safe for commercial evaluation under `Apache-2.0`.
