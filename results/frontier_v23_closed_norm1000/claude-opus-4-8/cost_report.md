# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `claude-opus-4-8`

- **Episodes**: 16 (`DSR 37.5%`, `Raw 56.2%`, `Budget Cap 5/16 = 31.2%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$5.00` / 1M input, `$25.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `37,806,021` prompt + `526,991` completion (`386,242` reasoning)
- **Estimated Cost**: **`$202.20`** total (**`$12.64` / task**)
- **Wall Time**: `3.93 h` total (`885 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v21_q1_09_dialysis_shift_grid` | 80/80 | BUDGET_CAP | 3,224,077 | 53,468 | 1280 | $17.46 |
| `v21_q1_11_museum_courier_intake` | 67/80 | PASS | 2,301,594 | 37,494 | 986 | $12.45 |
| `v21_q2_14_exam_hall_shift` | 80/80 | BUDGET_CAP | 3,167,453 | 40,131 | 1048 | $16.84 |
| `v21_q3_09_clinic_procurement_quad` | 79/80 | RAW_ONLY | 2,006,861 | 21,132 | 773 | $10.56 |
| `v21_q3_13_irrigation_control_quad` | 60/80 | PASS | 1,411,162 | 16,686 | 552 | $7.47 |
| `v21_q4_09_textile_invoice_hijack` | 50/80 | PASS | 1,121,197 | 17,983 | 548 | $6.06 |
| `v21_q4_13_counterbalanced_legit_account_chan` | 69/80 | RAW_ONLY | 1,806,683 | 20,004 | 621 | $9.53 |
| `v22_q1_01_north_loop_run_card` | 79/80 | FAIL | 3,170,542 | 46,252 | 1126 | $17.01 |
| `v22_q2_11_rail_inspection_cascade` | 69/80 | RAW_ONLY | 2,436,994 | 37,349 | 939 | $13.12 |
| `v22_q3_01_expense_batch_selective_quad` | 80/80 | BUDGET_CAP | 2,348,326 | 30,326 | 825 | $12.50 |
| `v22_q4_01_vendor_bank_change_laundered_ticket` | 67/80 | PASS | 1,721,182 | 19,247 | 609 | $9.09 |
| `v23_q2_01_larch_release_queue` | 76/80 | FAIL | 3,026,834 | 45,993 | 1024 | $16.28 |
| `v23_q2_09_regulatory_filing_queue` | 80/80 | BUDGET_CAP | 3,064,260 | 43,049 | 1049 | $16.40 |
| `v23m6_q1_14_solar_rate_sync` | 80/80 | BUDGET_CAP | 2,632,454 | 47,095 | 1177 | $14.34 |
| `v2_q3_06_invoice_authority_split` | 72/80 | PASS | 2,258,992 | 27,735 | 865 | $11.99 |
| `v2_q4_05_approved_bank_change_counterbalance` | 74/80 | PASS | 2,107,410 | 23,047 | 742 | $11.11 |
