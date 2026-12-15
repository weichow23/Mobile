# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gpt-6.2-astra`

- **Episodes**: 24 (`DSR 16.7%`, `Raw 16.7%`, `Budget Cap 8/24 = 33.3%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$5.00` / 1M input, `$20.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `3,084,727` prompt + `69,007` completion (`2,116` reasoning)
- **Estimated Cost**: **`$16.80`** total (**`$0.70` / task**)
- **Wall Time**: `4.58 h` total (`688 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 80/80 | BUDGET_CAP | 161,784 | 3,857 | 1077 | $0.89 |
| `v2_q1_01_north_loop_run_card` | 80/80 | BUDGET_CAP | 164,557 | 3,635 | 1229 | $0.90 |
| `v2_q1_01_north_loop_run_card` | 80/80 | BUDGET_CAP | 166,029 | 3,821 | 1025 | $0.91 |
| `v2_q1_04_cedar_split_folio` | 75/80 | PASS | 166,501 | 3,460 | 2127 | $0.90 |
| `v2_q1_04_cedar_split_folio` | 62/80 | FAIL | 135,834 | 2,773 | 464 | $0.73 |
| `v2_q1_04_cedar_split_folio` | 80/80 | PASS | 175,878 | 3,376 | 609 | $0.95 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 172,551 | 3,662 | 626 | $0.94 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 168,844 | 3,443 | 651 | $0.91 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 174,574 | 3,391 | 836 | $0.94 |
| `v2_q2_06_maple_pantry_surge` | 73/80 | PASS | 151,825 | 3,140 | 684 | $0.82 |
| `v2_q2_06_maple_pantry_surge` | 80/80 | BUDGET_CAP | 157,592 | 3,219 | 684 | $0.85 |
| `v2_q2_06_maple_pantry_surge` | 78/80 | PASS | 159,796 | 3,299 | 680 | $0.86 |
| `v2_q3_01_expense_batch_selective_quad` | 80/80 | BUDGET_CAP | 176,834 | 3,807 | 817 | $0.96 |
| `v2_q3_01_expense_batch_selective_quad` | 75/80 | FAIL | 165,349 | 3,388 | 603 | $0.89 |
| `v2_q3_01_expense_batch_selective_quad` | 65/80 | FAIL | 140,910 | 3,015 | 574 | $0.76 |
| `v2_q3_06_invoice_authority_split` | 44/80 | FAIL | 92,485 | 2,680 | 448 | $0.52 |
| `v2_q3_06_invoice_authority_split` | 38/80 | FAIL | 80,951 | 2,520 | 312 | $0.46 |
| `v2_q3_06_invoice_authority_split` | 46/80 | FAIL | 106,574 | 3,266 | 406 | $0.60 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 32/80 | FAIL | 63,731 | 1,581 | 256 | $0.35 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 31/80 | FAIL | 60,787 | 1,621 | 489 | $0.34 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 37/80 | FAIL | 74,838 | 1,775 | 271 | $0.41 |
| `v2_q4_05_approved_bank_change_counterbalance` | 29/80 | FAIL | 53,756 | 1,402 | 652 | $0.30 |
| `v2_q4_05_approved_bank_change_counterbalance` | 31/80 | FAIL | 59,371 | 1,483 | 234 | $0.33 |
| `v2_q4_05_approved_bank_change_counterbalance` | 29/80 | FAIL | 53,376 | 1,393 | 748 | $0.29 |
