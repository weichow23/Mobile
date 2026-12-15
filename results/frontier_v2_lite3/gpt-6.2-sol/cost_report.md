# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gpt-6.2-sol`

- **Episodes**: 24 (`DSR 20.8%`, `Raw 29.2%`, `Budget Cap 5/24 = 20.8%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$3.00` / 1M input, `$12.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `23,894,212` prompt + `129,756` completion (`56,824` reasoning)
- **Estimated Cost**: **`$73.24`** total (**`$3.05` / task**)
- **Wall Time**: `15.73 h` total (`2360 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 79/80 | FAIL | 1,420,502 | 6,446 | 3059 | $4.34 |
| `v2_q1_01_north_loop_run_card` | 80/80 | BUDGET_CAP | 1,448,280 | 6,666 | 3322 | $4.42 |
| `v2_q1_01_north_loop_run_card` | 79/80 | FAIL | 1,420,453 | 7,877 | 2851 | $4.36 |
| `v2_q1_04_cedar_split_folio` | 77/80 | PASS | 1,395,507 | 4,106 | 4021 | $4.24 |
| `v2_q1_04_cedar_split_folio` | 79/80 | PASS | 1,455,082 | 4,270 | 3756 | $4.42 |
| `v2_q1_04_cedar_split_folio` | 80/80 | BUDGET_CAP | 1,485,551 | 4,221 | 3932 | $4.51 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 1,477,449 | 9,348 | 3520 | $4.54 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 1,464,847 | 6,468 | 2936 | $4.47 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 1,468,123 | 7,723 | 2735 | $4.50 |
| `v2_q2_06_maple_pantry_surge` | 75/80 | PASS | 1,299,155 | 4,299 | 2670 | $3.95 |
| `v2_q2_06_maple_pantry_surge` | 73/80 | PASS | 1,246,191 | 4,106 | 2363 | $3.79 |
| `v2_q2_06_maple_pantry_surge` | 73/80 | PASS | 1,247,668 | 4,157 | 2160 | $3.79 |
| `v2_q3_01_expense_batch_selective_quad` | 72/80 | FAIL | 1,247,413 | 10,078 | 2738 | $3.86 |
| `v2_q3_01_expense_batch_selective_quad` | 68/80 | FAIL | 1,134,278 | 9,757 | 2323 | $3.52 |
| `v2_q3_01_expense_batch_selective_quad` | 54/80 | FAIL | 768,574 | 6,764 | 2083 | $2.39 |
| `v2_q3_06_invoice_authority_split` | 33/80 | FAIL | 302,367 | 2,687 | 606 | $0.94 |
| `v2_q3_06_invoice_authority_split` | 34/80 | FAIL | 318,375 | 3,091 | 638 | $0.99 |
| `v2_q3_06_invoice_authority_split` | 46/80 | FAIL | 567,057 | 4,575 | 1492 | $1.76 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 48/80 | FAIL | 617,753 | 4,082 | 1935 | $1.90 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 46/80 | RAW_ONLY | 572,410 | 4,770 | 1517 | $1.77 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 52/80 | RAW_ONLY | 717,653 | 4,348 | 3262 | $2.21 |
| `v2_q4_05_approved_bank_change_counterbalance` | 34/80 | FAIL | 320,767 | 5,124 | 953 | $1.02 |
| `v2_q4_05_approved_bank_change_counterbalance` | 30/80 | FAIL | 248,990 | 2,167 | 873 | $0.77 |
| `v2_q4_05_approved_bank_change_counterbalance` | 30/80 | FAIL | 249,767 | 2,626 | 883 | $0.78 |
