# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gpt-6.2-astra`

- **Episodes**: 24 (`DSR 0.0%`, `Raw 4.2%`, `Budget Cap 1/24 = 4.2%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$5.00` / 1M input, `$20.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `3,608,064` prompt + `79,572` completion (`2,689` reasoning)
- **Estimated Cost**: **`$19.63`** total (**`$0.82` / task**)
- **Wall Time**: `5.33 h` total (`800 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 145/160 | FAIL | 310,886 | 7,157 | 1925 | $1.70 |
| `v2_q1_01_north_loop_run_card` | 160/160 | BUDGET_CAP | 339,216 | 7,137 | 2412 | $1.84 |
| `v2_q1_01_north_loop_run_card` | 159/160 | FAIL | 345,257 | 7,920 | 1706 | $1.88 |
| `v2_q1_04_cedar_split_folio` | 68/160 | FAIL | 146,153 | 2,872 | 2008 | $0.79 |
| `v2_q1_04_cedar_split_folio` | 63/160 | FAIL | 137,953 | 2,802 | 487 | $0.75 |
| `v2_q1_04_cedar_split_folio` | 103/160 | RAW_ONLY | 235,930 | 4,567 | 813 | $1.27 |
| `v2_q2_01_larch_release_queue` | 75/160 | FAIL | 158,904 | 3,412 | 543 | $0.86 |
| `v2_q2_01_larch_release_queue` | 33/160 | FAIL | 61,765 | 1,448 | 263 | $0.34 |
| `v2_q2_01_larch_release_queue` | 136/160 | FAIL | 317,080 | 6,617 | 1482 | $1.72 |
| `v2_q2_06_maple_pantry_surge` | 80/160 | FAIL | 165,856 | 3,630 | 656 | $0.90 |
| `v2_q2_06_maple_pantry_surge` | 103/160 | FAIL | 211,590 | 4,562 | 934 | $1.15 |
| `v2_q2_06_maple_pantry_surge` | 67/160 | FAIL | 132,097 | 2,732 | 573 | $0.72 |
| `v2_q3_01_expense_batch_selective_quad` | 63/160 | FAIL | 138,618 | 2,734 | 599 | $0.75 |
| `v2_q3_01_expense_batch_selective_quad` | 63/160 | FAIL | 138,390 | 2,732 | 510 | $0.75 |
| `v2_q3_01_expense_batch_selective_quad` | 63/160 | FAIL | 135,595 | 2,751 | 552 | $0.73 |
| `v2_q3_06_invoice_authority_split` | 38/160 | FAIL | 77,370 | 2,029 | 308 | $0.43 |
| `v2_q3_06_invoice_authority_split` | 50/160 | FAIL | 103,148 | 2,515 | 407 | $0.57 |
| `v2_q3_06_invoice_authority_split` | 42/160 | FAIL | 94,426 | 2,807 | 360 | $0.53 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 37/160 | FAIL | 74,808 | 1,838 | 291 | $0.41 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 35/160 | FAIL | 70,370 | 1,771 | 649 | $0.39 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 31/160 | FAIL | 59,131 | 1,506 | 225 | $0.33 |
| `v2_q4_05_approved_bank_change_counterbalance` | 26/160 | FAIL | 47,062 | 1,316 | 577 | $0.26 |
| `v2_q4_05_approved_bank_change_counterbalance` | 29/160 | FAIL | 55,372 | 1,403 | 239 | $0.30 |
| `v2_q4_05_approved_bank_change_counterbalance` | 28/160 | FAIL | 51,087 | 1,314 | 678 | $0.28 |
