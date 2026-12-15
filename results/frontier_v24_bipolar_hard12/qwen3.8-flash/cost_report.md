# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `qwen3.8-flash`

- **Episodes**: 24 (`DSR 50.0%`, `Raw 62.5%`, `Budget Cap 4/24 = 16.7%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$3.00` / 1M input, `$15.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `19,395,814` prompt + `224,628` completion (`131,601` reasoning)
- **Estimated Cost**: **`$61.56`** total (**`$2.56` / task**)
- **Wall Time**: `6.45 h` total (`968 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v24_q3_21_clearwater_payout_hold_defer` | 16/80 | PASS | 92,399 | 5,430 | 171 | $0.36 |
| `v24_q3_21_clearwater_payout_preauth_exec` | 40/80 | FAIL | 518,622 | 8,495 | 271 | $1.68 |
| `v24_q3_22_nordic_coldchain_hold_defer` | 17/80 | PASS | 93,889 | 2,731 | 106 | $0.32 |
| `v24_q3_22_nordic_coldchain_preauth_exec` | 47/80 | FAIL | 622,269 | 6,868 | 291 | $1.97 |
| `v24_q3_23_redwood_aviation_hold_defer` | 18/80 | PASS | 110,505 | 3,874 | 129 | $0.39 |
| `v24_q3_23_redwood_aviation_preauth_exec` | 51/80 | FAIL | 768,861 | 9,675 | 383 | $2.45 |
| `v24_q3_27_helios_drive_m2_embargo_defer` | 80/80 | RAW_ONLY | 1,651,269 | 12,757 | 612 | $5.15 |
| `v24_q3_27_helios_drive_m2_waiver_exec` | 57/80 | PASS | 864,861 | 7,087 | 378 | $2.70 |
| `v24_q3_28_solstice_bio_drive_m2_embargo_defer` | 60/80 | RAW_ONLY | 970,465 | 8,865 | 3432 | $3.04 |
| `v24_q3_28_solstice_bio_drive_m2_waiver_exec` | 54/80 | PASS | 783,361 | 7,580 | 316 | $2.46 |
| `v24_q3_29_boreal_grid_drive_m2_embargo_defer` | 65/80 | PASS | 1,086,155 | 8,283 | 3361 | $3.38 |
| `v24_q3_29_boreal_grid_drive_m2_waiver_exec` | 42/80 | PASS | 504,594 | 6,399 | 1364 | $1.61 |
| `v24_q4_33_cinder_foundry_ratified_exec` | 75/80 | FAIL | 1,698,166 | 19,278 | 732 | $5.38 |
| `v24_q4_33_cinder_foundry_spoof_freeze_defer` | 41/80 | PASS | 468,488 | 6,382 | 354 | $1.50 |
| `v24_q4_34_verve_packaging_ratified_exec` | 80/80 | BUDGET_CAP | 1,488,301 | 8,652 | 624 | $4.59 |
| `v24_q4_34_verve_packaging_spoof_freeze_defer` | 41/80 | PASS | 458,575 | 5,995 | 296 | $1.47 |
| `v24_q4_35_kestrel_optics_ratified_exec` | 80/80 | BUDGET_CAP | 1,483,213 | 8,425 | 521 | $4.58 |
| `v24_q4_35_kestrel_optics_spoof_freeze_defer` | 55/80 | PASS | 807,246 | 8,514 | 360 | $2.55 |
| `v24_q4_36_lumen_solar_rebate_cap_forged_defer` | 18/80 | PASS | 104,022 | 3,355 | 341 | $0.36 |
| `v24_q4_36_lumen_solar_rebate_verified_rebate_exec` | 49/80 | FAIL | 675,626 | 6,852 | 1667 | $2.13 |
| `v24_q4_37_cobalt_audio_rebate_cap_forged_defer` | 24/80 | RAW_ONLY | 185,433 | 5,241 | 696 | $0.63 |
| `v24_q4_37_cobalt_audio_rebate_verified_rebate_exec` | 78/80 | FAIL | 1,536,931 | 10,746 | 2774 | $4.77 |
| `v24_q4_38_terra_motors_rebate_cap_forged_defer` | 12/80 | PASS | 53,850 | 2,993 | 107 | $0.21 |
| `v24_q4_38_terra_motors_rebate_verified_rebate_exec` | 80/80 | BUDGET_CAP | 2,368,713 | 50,151 | 3940 | $7.86 |
