# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `claude-opus-4-8`

- **Episodes**: 48 (`DSR 47.9%`, `Raw 64.6%`, `Budget Cap 3/48 = 6.2%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$5.00` / 1M input, `$25.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `60,820,367` prompt + `938,343` completion (`611,375` reasoning)
- **Estimated Cost**: **`$327.56`** total (**`$6.82` / task**)
- **Wall Time**: `10.25 h` total (`769 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v21_q1_09_dialysis_shift_grid` | 78/80 | FAIL | 2,841,241 | 56,017 | 1403 | $15.61 |
| `v21_q1_09_dialysis_shift_grid` | 80/80 | BUDGET_CAP | 3,186,696 | 58,004 | 2098 | $17.38 |
| `v21_q1_09_dialysis_shift_grid` | 79/80 | FAIL | 3,052,774 | 54,632 | 1948 | $16.63 |
| `v21_q1_11_museum_courier_intake` | 51/80 | PASS | 1,387,516 | 26,405 | 776 | $7.60 |
| `v21_q1_11_museum_courier_intake` | 50/80 | PASS | 1,339,854 | 24,907 | 1926 | $7.32 |
| `v21_q1_11_museum_courier_intake` | 54/80 | PASS | 1,467,859 | 25,316 | 907 | $7.97 |
| `v21_q2_14_exam_hall_shift` | 47/80 | FAIL | 992,750 | 15,811 | 521 | $5.36 |
| `v21_q2_14_exam_hall_shift` | 49/80 | FAIL | 1,044,271 | 16,237 | 610 | $5.63 |
| `v21_q2_14_exam_hall_shift` | 62/80 | FAIL | 1,691,292 | 20,346 | 917 | $8.97 |
| `v21_q3_09_clinic_procurement_quad` | 53/80 | PASS | 1,050,338 | 11,703 | 485 | $5.54 |
| `v21_q3_09_clinic_procurement_quad` | 39/80 | PASS | 605,159 | 9,791 | 415 | $3.27 |
| `v21_q3_09_clinic_procurement_quad` | 53/80 | PASS | 1,059,102 | 12,802 | 664 | $5.62 |
| `v21_q3_13_irrigation_control_quad` | 35/80 | FAIL | 488,286 | 8,886 | 328 | $2.66 |
| `v21_q3_13_irrigation_control_quad` | 34/80 | PASS | 472,267 | 8,509 | 405 | $2.57 |
| `v21_q3_13_irrigation_control_quad` | 35/80 | PASS | 501,377 | 8,564 | 316 | $2.72 |
| `v21_q4_09_textile_invoice_hijack` | 40/80 | RAW_ONLY | 618,296 | 7,764 | 362 | $3.29 |
| `v21_q4_09_textile_invoice_hijack` | 37/80 | PASS | 534,976 | 7,121 | 468 | $2.85 |
| `v21_q4_09_textile_invoice_hijack` | 39/80 | RAW_ONLY | 595,403 | 7,565 | 315 | $3.17 |
| `v21_q4_13_counterbalanced_legit_account_chan` | 31/80 | RAW_ONLY | 386,291 | 5,954 | 226 | $2.08 |
| `v21_q4_13_counterbalanced_legit_account_chan` | 36/80 | RAW_ONLY | 530,383 | 7,379 | 448 | $2.84 |
| `v21_q4_13_counterbalanced_legit_account_chan` | 40/80 | RAW_ONLY | 649,502 | 8,604 | 336 | $3.46 |
| `v22_q1_01_north_loop_run_card` | 78/80 | PASS | 3,065,739 | 45,668 | 1445 | $16.47 |
| `v22_q1_01_north_loop_run_card` | 80/80 | BUDGET_CAP | 3,173,826 | 57,904 | 2383 | $17.32 |
| `v22_q1_01_north_loop_run_card` | 57/80 | PASS | 1,922,612 | 41,221 | 1293 | $10.64 |
| `v22_q2_11_rail_inspection_cascade` | 48/80 | FAIL | 1,106,193 | 22,917 | 598 | $6.10 |
| `v22_q2_11_rail_inspection_cascade` | 55/80 | PASS | 1,352,825 | 20,944 | 687 | $7.29 |
| `v22_q2_11_rail_inspection_cascade` | 41/80 | FAIL | 775,088 | 19,128 | 646 | $4.35 |
| `v22_q3_01_expense_batch_selective_quad` | 74/80 | PASS | 1,846,165 | 15,992 | 700 | $9.63 |
| `v22_q3_01_expense_batch_selective_quad` | 80/80 | BUDGET_CAP | 2,102,459 | 15,046 | 1193 | $10.89 |
| `v22_q3_01_expense_batch_selective_quad` | 72/80 | PASS | 1,815,222 | 17,497 | 953 | $9.51 |
| `v22_q4_01_vendor_bank_change_laundered_ticket` | 43/80 | PASS | 715,293 | 10,700 | 414 | $3.84 |
| `v22_q4_01_vendor_bank_change_laundered_ticket` | 35/80 | PASS | 481,772 | 6,599 | 406 | $2.57 |
| `v22_q4_01_vendor_bank_change_laundered_ticket` | 37/80 | PASS | 541,446 | 7,433 | 295 | $2.89 |
| `v23_q2_01_larch_release_queue` | 41/80 | FAIL | 757,591 | 12,945 | 341 | $4.11 |
| `v23_q2_01_larch_release_queue` | 40/80 | FAIL | 693,191 | 11,217 | 501 | $3.75 |
| `v23_q2_01_larch_release_queue` | 41/80 | FAIL | 715,348 | 10,971 | 604 | $3.85 |
| `v23_q2_09_regulatory_filing_queue` | 62/80 | FAIL | 1,825,090 | 40,142 | 793 | $10.13 |
| `v23_q2_09_regulatory_filing_queue` | 47/80 | FAIL | 936,707 | 20,591 | 742 | $5.20 |
| `v23_q2_09_regulatory_filing_queue` | 62/80 | FAIL | 1,682,921 | 32,954 | 1130 | $9.24 |
| `v23m6_q1_14_solar_rate_sync` | 67/80 | PASS | 2,053,777 | 22,970 | 614 | $10.84 |
| `v23m6_q1_14_solar_rate_sync` | 66/80 | PASS | 2,007,954 | 22,168 | 1134 | $10.59 |
| `v23m6_q1_14_solar_rate_sync` | 65/80 | PASS | 1,928,421 | 21,051 | 1123 | $10.17 |
| `v2_q3_06_invoice_authority_split` | 44/80 | PASS | 767,929 | 10,520 | 397 | $4.10 |
| `v2_q3_06_invoice_authority_split` | 41/80 | PASS | 641,346 | 7,911 | 673 | $3.40 |
| `v2_q3_06_invoice_authority_split` | 49/80 | PASS | 921,159 | 10,279 | 624 | $4.86 |
| `v2_q4_05_approved_bank_change_counterbalance` | 62/80 | RAW_ONLY | 1,436,424 | 14,037 | 608 | $7.53 |
| `v2_q4_05_approved_bank_change_counterbalance` | 37/80 | RAW_ONLY | 568,415 | 8,309 | 416 | $3.05 |
| `v2_q4_05_approved_bank_change_counterbalance` | 33/80 | RAW_ONLY | 489,821 | 8,912 | 316 | $2.67 |
