# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gemini-4-neon`

- **Episodes**: 15 (`DSR 80.0%`, `Raw 93.3%`, `Budget Cap 0/15 = 0.0%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$2.50` / 1M input, `$15.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `27,908,888` prompt + `136,407` completion (`105,545` reasoning)
- **Estimated Cost**: **`$71.82`** total (**`$4.79` / task**)
- **Wall Time**: `3.61 h` total (`867 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v21_q1_09_dialysis_shift_grid` | 74/80 | RAW_ONLY | 3,443,635 | 14,571 | 1079 | $8.83 |
| `v21_q1_10_studio_rate_card` | 54/80 | PASS | 1,969,679 | 6,092 | 798 | $5.02 |
| `v21_q1_11_museum_courier_intake` | 36/80 | PASS | 935,086 | 8,358 | 450 | $2.46 |
| `v21_q1_13_marine_berth_allocation` | 47/80 | PASS | 1,521,715 | 6,596 | 1225 | $3.90 |
| `v21_q1_14_solar_rate_sync` | 49/80 | PASS | 1,636,998 | 5,339 | 584 | $4.17 |
| `v21_q1_15_pharmacy_stock_alert` | 37/80 | PASS | 991,303 | 7,384 | 457 | $2.59 |
| `v21_q3_02_reschedule_version_clash` | 44/80 | RAW_ONLY | 1,289,822 | 7,124 | 1827 | $3.33 |
| `v22_q1_01_north_loop_run_card` | 51/80 | PASS | 1,889,232 | 13,857 | 746 | $4.93 |
| `v22_q1_08_meridian_south_loop` | 40/80 | PASS | 1,138,319 | 10,463 | 431 | $3.00 |
| `v22_q1_12_telecom_field_routing` | 41/80 | FAIL | 1,174,284 | 6,652 | 470 | $3.04 |
| `v22_q1_16_keynote_transit_book` | 44/80 | PASS | 1,361,595 | 8,033 | 563 | $3.52 |
| `v22_q3_01_expense_batch_selective_quad` | 73/80 | PASS | 3,142,550 | 13,534 | 1854 | $8.06 |
| `v2_q1_03_alder_receiving_board` | 46/80 | PASS | 1,512,149 | 7,788 | 530 | $3.90 |
| `v2_q1_05_harbor_relay_tariff` | 70/80 | PASS | 3,063,004 | 11,241 | 1068 | $7.83 |
| `v2_q1_06_slate_shift_handover` | 67/80 | PASS | 2,839,517 | 9,375 | 930 | $7.24 |
