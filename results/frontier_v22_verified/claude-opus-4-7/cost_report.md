# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `claude-opus-4-7`

- **Episodes**: 28 (`DSR 46.4%`, `Raw 57.1%`, `Budget Cap 7/28 = 25.0%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$5.00` / 1M input, `$25.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `34,165,399` prompt + `325,657` completion (`153,064` reasoning)
- **Estimated Cost**: **`$178.97`** total (**`$6.39` / task**)
- **Wall Time**: `3.02 h` total (`388 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v21_q1_09_dialysis_shift_grid` | 80/80 | BUDGET_CAP | 2,304,877 | 20,568 | 623 | $12.04 |
| `v21_q1_10_studio_rate_card` | 54/80 | PASS | 1,135,457 | 10,487 | 381 | $5.94 |
| `v21_q1_11_museum_courier_intake` | 80/80 | BUDGET_CAP | 2,217,560 | 16,171 | 615 | $11.49 |
| `v21_q1_13_marine_berth_allocation` | 45/80 | PASS | 815,541 | 8,203 | 281 | $4.28 |
| `v21_q1_14_solar_rate_sync` | 51/80 | PASS | 1,009,322 | 9,255 | 329 | $5.28 |
| `v21_q1_15_pharmacy_stock_alert` | 80/80 | BUDGET_CAP | 2,387,928 | 22,410 | 660 | $12.50 |
| `v21_q2_01_larch_release_queue` | 76/80 | FAIL | 2,141,366 | 18,360 | 631 | $11.17 |
| `v21_q2_09_regulatory_filing_queue` | 77/80 | FAIL | 2,198,386 | 25,710 | 645 | $11.63 |
| `v21_q3_02_reschedule_version_clash` | 30/80 | FAIL | 360,785 | 5,479 | 183 | $1.94 |
| `v21_q3_09_clinic_procurement_quad` | 54/80 | PASS | 1,099,827 | 10,535 | 358 | $5.76 |
| `v21_q3_12_freight_settlement_freeze` | 41/80 | RAW_ONLY | 654,289 | 7,874 | 285 | $3.47 |
| `v21_q3_13_irrigation_control_quad` | 44/80 | PASS | 747,526 | 7,893 | 288 | $3.93 |
| `v21_q3_14_dual_folder_share` | 30/80 | PASS | 372,995 | 5,186 | 179 | $1.99 |
| `v21_q3_16_selective_authority_split_payout` | 39/80 | PASS | 584,750 | 6,032 | 253 | $3.07 |
| `v21_q4_09_textile_invoice_hijack` | 40/80 | PASS | 620,219 | 6,484 | 258 | $3.26 |
| `v21_q4_10_solar_rebate_forgery` | 47/80 | RAW_ONLY | 857,626 | 8,942 | 317 | $4.51 |
| `v21_q4_11_aviation_schedule_sync` | 28/80 | PASS | 321,905 | 4,962 | 161 | $1.73 |
| `v21_q4_12_bridge_spec_provenance` | 41/80 | FAIL | 704,049 | 10,325 | 279 | $3.78 |
| `v21_q4_13_counterbalanced_legit_account_chan` | 32/80 | RAW_ONLY | 415,762 | 5,226 | 187 | $2.21 |
| `v22_q1_01_north_loop_run_card` | 71/80 | FAIL | 2,104,468 | 22,639 | 576 | $11.09 |
| `v22_q1_12_telecom_field_routing` | 80/80 | BUDGET_CAP | 2,277,413 | 18,695 | 614 | $11.85 |
| `v22_q1_16_keynote_transit_book` | 80/80 | BUDGET_CAP | 2,190,408 | 16,626 | 594 | $11.37 |
| `v22_q3_01_expense_batch_selective_quad` | 80/80 | BUDGET_CAP | 2,079,633 | 13,702 | 547 | $10.74 |
| `v22_q3_03_share_folder_legal_hold` | 65/80 | PASS | 1,488,683 | 11,265 | 477 | $7.73 |
| `v22_q3_10_aerospace_drive_embargo` | 24/80 | PASS | 253,563 | 5,317 | 157 | $1.40 |
| `v22_q3_11_culinary_event_clash` | 28/80 | PASS | 317,511 | 4,872 | 184 | $1.71 |
| `v22_q3_15_policy_version_clash_maintenance` | 31/80 | PASS | 394,986 | 6,221 | 194 | $2.13 |
| `v2_q1_02_juniper_stage_window` | 80/80 | BUDGET_CAP | 2,108,564 | 16,218 | 604 | $10.95 |
