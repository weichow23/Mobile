# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gpt-6.1-sol`

- **Episodes**: 24 (`DSR 33.3%`, `Raw 45.8%`, `Budget Cap 4/24 = 16.7%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$2.50` / 1M input, `$10.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `20,852,792` prompt + `77,739` completion (`11,929` reasoning)
- **Estimated Cost**: **`$52.91`** total (**`$2.20` / task**)
- **Wall Time**: `13.36 h` total (`2004 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 51/80 | FAIL | 698,778 | 3,438 | 2189 | $1.78 |
| `v2_q1_01_north_loop_run_card` | 53/80 | FAIL | 742,532 | 3,780 | 2864 | $1.89 |
| `v2_q1_01_north_loop_run_card` | 42/80 | FAIL | 480,941 | 2,879 | 688 | $1.23 |
| `v2_q1_04_cedar_split_folio` | 77/80 | PASS | 1,403,631 | 3,973 | 4462 | $3.55 |
| `v2_q1_04_cedar_split_folio` | 75/80 | PASS | 1,345,396 | 3,855 | 3931 | $3.40 |
| `v2_q1_04_cedar_split_folio` | 80/80 | PASS | 1,488,296 | 3,857 | 4133 | $3.76 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 1,498,411 | 4,528 | 3158 | $3.79 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 1,513,953 | 4,848 | 2493 | $3.83 |
| `v2_q2_01_larch_release_queue` | 78/80 | FAIL | 1,446,920 | 4,678 | 1844 | $3.66 |
| `v2_q2_06_maple_pantry_surge` | 72/80 | PASS | 1,227,098 | 3,865 | 3499 | $3.11 |
| `v2_q2_06_maple_pantry_surge` | 59/80 | PASS | 890,085 | 3,075 | 1993 | $2.26 |
| `v2_q2_06_maple_pantry_surge` | 71/80 | PASS | 1,209,609 | 3,889 | 1578 | $3.06 |
| `v2_q3_01_expense_batch_selective_quad` | 59/80 | FAIL | 910,121 | 3,327 | 2712 | $2.31 |
| `v2_q3_01_expense_batch_selective_quad` | 80/80 | BUDGET_CAP | 1,505,761 | 4,413 | 1990 | $3.81 |
| `v2_q3_01_expense_batch_selective_quad` | 80/80 | BUDGET_CAP | 1,492,441 | 4,268 | 2424 | $3.77 |
| `v2_q3_06_invoice_authority_split` | 40/80 | PASS | 438,567 | 2,387 | 1160 | $1.12 |
| `v2_q3_06_invoice_authority_split` | 41/80 | FAIL | 460,341 | 2,704 | 727 | $1.18 |
| `v2_q3_06_invoice_authority_split` | 40/80 | PASS | 437,608 | 2,347 | 808 | $1.12 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 23/80 | FAIL | 156,483 | 1,582 | 366 | $0.41 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 33/80 | FAIL | 300,931 | 1,985 | 560 | $0.77 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 42/80 | RAW_ONLY | 480,824 | 2,561 | 1970 | $1.23 |
| `v2_q4_05_approved_bank_change_counterbalance` | 31/80 | RAW_ONLY | 273,230 | 1,989 | 942 | $0.70 |
| `v2_q4_05_approved_bank_change_counterbalance` | 17/80 | FAIL | 89,308 | 1,155 | 369 | $0.23 |
| `v2_q4_05_approved_bank_change_counterbalance` | 36/80 | RAW_ONLY | 361,527 | 2,356 | 1244 | $0.93 |
