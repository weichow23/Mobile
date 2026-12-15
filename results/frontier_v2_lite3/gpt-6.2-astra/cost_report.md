# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gpt-6.2-astra`

- **Episodes**: 24 (`DSR 50.0%`, `Raw 75.0%`, `Budget Cap 3/24 = 12.5%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$5.00` / 1M input, `$20.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `20,605,846` prompt + `80,600` completion (`12,668` reasoning)
- **Estimated Cost**: **`$104.64`** total (**`$4.36` / task**)
- **Wall Time**: `15.13 h` total (`2270 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 52/80 | PASS | 703,934 | 3,289 | 2201 | $3.59 |
| `v2_q1_01_north_loop_run_card` | 73/80 | PASS | 1,274,145 | 5,299 | 4052 | $6.48 |
| `v2_q1_01_north_loop_run_card` | 54/80 | PASS | 758,691 | 3,170 | 994 | $3.86 |
| `v2_q1_04_cedar_split_folio` | 75/80 | PASS | 1,345,248 | 3,782 | 5114 | $6.80 |
| `v2_q1_04_cedar_split_folio` | 68/80 | PASS | 1,154,897 | 3,504 | 4048 | $5.84 |
| `v2_q1_04_cedar_split_folio` | 71/80 | PASS | 1,235,878 | 3,844 | 3874 | $6.26 |
| `v2_q2_01_larch_release_queue` | 79/80 | FAIL | 1,438,754 | 5,028 | 3537 | $7.29 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 1,474,152 | 4,943 | 3348 | $7.47 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 1,485,144 | 5,124 | 2249 | $7.53 |
| `v2_q2_06_maple_pantry_surge` | 42/80 | PASS | 466,308 | 2,104 | 1259 | $2.37 |
| `v2_q2_06_maple_pantry_surge` | 46/80 | PASS | 554,237 | 2,258 | 2079 | $2.82 |
| `v2_q2_06_maple_pantry_surge` | 66/80 | PASS | 1,063,567 | 3,440 | 1439 | $5.39 |
| `v2_q3_01_expense_batch_selective_quad` | 73/80 | FAIL | 1,269,878 | 4,372 | 3623 | $6.44 |
| `v2_q3_01_expense_batch_selective_quad` | 80/80 | BUDGET_CAP | 1,480,897 | 5,124 | 2124 | $7.51 |
| `v2_q3_01_expense_batch_selective_quad` | 78/80 | FAIL | 1,410,671 | 6,488 | 2735 | $7.18 |
| `v2_q3_06_invoice_authority_split` | 39/80 | PASS | 416,109 | 2,231 | 1569 | $2.13 |
| `v2_q3_06_invoice_authority_split` | 42/80 | PASS | 475,079 | 2,582 | 708 | $2.43 |
| `v2_q3_06_invoice_authority_split` | 39/80 | PASS | 417,010 | 2,117 | 1138 | $2.13 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 35/80 | RAW_ONLY | 339,874 | 1,956 | 1315 | $1.74 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 35/80 | RAW_ONLY | 336,314 | 1,931 | 1466 | $1.72 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 39/80 | RAW_ONLY | 414,123 | 2,116 | 1454 | $2.11 |
| `v2_q4_05_approved_bank_change_counterbalance` | 37/80 | RAW_ONLY | 371,603 | 1,953 | 843 | $1.90 |
| `v2_q4_05_approved_bank_change_counterbalance` | 32/80 | RAW_ONLY | 286,965 | 1,723 | 1386 | $1.47 |
| `v2_q4_05_approved_bank_change_counterbalance` | 40/80 | RAW_ONLY | 432,368 | 2,222 | 1916 | $2.21 |
