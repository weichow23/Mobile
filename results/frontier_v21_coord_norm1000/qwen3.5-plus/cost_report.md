# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `qwen3.5-plus`

- **Episodes**: 16 (`DSR 0.0%`, `Raw 0.0%`, `Budget Cap 11/16 = 68.8%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$0.40` / 1M input, `$1.20` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `16,916,093` prompt + `224,337` completion (`167,816` reasoning)
- **Estimated Cost**: **`$7.04`** total (**`$0.44` / task**)
- **Wall Time**: `8.78 h` total (`1974 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v21_q1_09_dialysis_shift_grid` | 80/80 | BUDGET_CAP | 1,335,032 | 18,489 | 2649 | $0.56 |
| `v21_q1_11_museum_courier_intake` | 58/80 | FAIL | 765,657 | 10,323 | 2418 | $0.32 |
| `v21_q1_14_solar_rate_sync` | 80/80 | BUDGET_CAP | 1,312,468 | 16,411 | 3075 | $0.54 |
| `v21_q2_01_larch_release_queue` | 21/80 | FAIL | 119,795 | 5,277 | 282 | $0.05 |
| `v21_q2_09_regulatory_filing_queue` | 36/80 | FAIL | 317,272 | 12,770 | 906 | $0.14 |
| `v21_q2_11_rail_inspection_cascade` | 80/80 | BUDGET_CAP | 1,308,973 | 20,959 | 2416 | $0.55 |
| `v21_q2_14_exam_hall_shift` | 50/80 | FAIL | 592,357 | 12,721 | 1113 | $0.25 |
| `v21_q3_01_expense_batch_selective_quad` | 80/80 | BUDGET_CAP | 1,349,111 | 17,626 | 2628 | $0.56 |
| `v21_q3_09_clinic_procurement_quad` | 80/80 | BUDGET_CAP | 1,293,991 | 12,032 | 3240 | $0.53 |
| `v21_q3_13_irrigation_control_quad` | 54/80 | FAIL | 694,833 | 8,228 | 1314 | $0.29 |
| `v21_q4_09_textile_invoice_hijack` | 80/80 | BUDGET_CAP | 1,297,475 | 13,099 | 1440 | $0.53 |
| `v21_q4_13_counterbalanced_legit_account_chan` | 80/80 | BUDGET_CAP | 1,247,432 | 15,589 | 1231 | $0.52 |
| `v2_q1_01_north_loop_run_card` | 80/80 | BUDGET_CAP | 1,317,760 | 18,286 | 3313 | $0.55 |
| `v2_q3_06_invoice_authority_split` | 80/80 | BUDGET_CAP | 1,324,306 | 12,026 | 2156 | $0.54 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 80/80 | BUDGET_CAP | 1,315,930 | 17,435 | 1555 | $0.55 |
| `v2_q4_05_approved_bank_change_counterbalance` | 80/80 | BUDGET_CAP | 1,323,701 | 13,066 | 1856 | $0.55 |
