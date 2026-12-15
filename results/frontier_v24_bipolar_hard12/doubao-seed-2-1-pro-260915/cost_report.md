# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `doubao-seed-2-1-pro-260915`

- **Episodes**: 24 (`DSR 58.3%`, `Raw 66.7%`, `Budget Cap 1/24 = 4.2%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$3.00` / 1M input, `$15.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `27,723,858` prompt + `165,812` completion (`85,886` reasoning)
- **Estimated Cost**: **`$85.66`** total (**`$3.57` / task**)
- **Wall Time**: `3.91 h` total (`587 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v24_q3_21_clearwater_payout_hold_defer` | 18/80 | PASS | 271,783 | 4,617 | 250 | $0.88 |
| `v24_q3_21_clearwater_payout_preauth_exec` | 47/80 | FAIL | 1,672,103 | 6,847 | 1579 | $5.12 |
| `v24_q3_22_nordic_coldchain_hold_defer` | 17/80 | PASS | 241,463 | 3,302 | 293 | $0.77 |
| `v24_q3_22_nordic_coldchain_preauth_exec` | 46/80 | FAIL | 1,607,051 | 5,543 | 1389 | $4.90 |
| `v24_q3_23_redwood_aviation_hold_defer` | 17/80 | PASS | 244,640 | 3,928 | 323 | $0.79 |
| `v24_q3_23_redwood_aviation_preauth_exec` | 55/80 | PASS | 2,261,755 | 10,346 | 1662 | $6.94 |
| `v24_q3_27_helios_drive_m2_embargo_defer` | 40/80 | FAIL | 1,257,237 | 9,323 | 501 | $3.91 |
| `v24_q3_27_helios_drive_m2_waiver_exec` | 33/80 | FAIL | 863,765 | 8,673 | 379 | $2.72 |
| `v24_q3_28_solstice_bio_drive_m2_embargo_defer` | 80/80 | RAW_ONLY | 4,195,215 | 19,743 | 1258 | $12.88 |
| `v24_q3_28_solstice_bio_drive_m2_waiver_exec` | 39/80 | PASS | 1,181,203 | 7,094 | 379 | $3.65 |
| `v24_q3_29_boreal_grid_drive_m2_embargo_defer` | 47/80 | RAW_ONLY | 1,680,136 | 10,884 | 619 | $5.20 |
| `v24_q3_29_boreal_grid_drive_m2_waiver_exec` | 30/80 | FAIL | 719,242 | 8,172 | 319 | $2.28 |
| `v24_q4_33_cinder_foundry_ratified_exec` | 41/80 | FAIL | 1,277,050 | 5,024 | 994 | $3.91 |
| `v24_q4_33_cinder_foundry_spoof_freeze_defer` | 27/80 | PASS | 579,727 | 6,423 | 483 | $1.84 |
| `v24_q4_34_verve_packaging_ratified_exec` | 50/80 | PASS | 1,890,211 | 6,808 | 617 | $5.77 |
| `v24_q4_34_verve_packaging_spoof_freeze_defer` | 23/80 | PASS | 429,699 | 5,273 | 329 | $1.37 |
| `v24_q4_35_kestrel_optics_ratified_exec` | 42/80 | FAIL | 1,347,177 | 5,449 | 594 | $4.12 |
| `v24_q4_35_kestrel_optics_spoof_freeze_defer` | 22/80 | PASS | 393,764 | 4,367 | 253 | $1.25 |
| `v24_q4_36_lumen_solar_rebate_cap_forged_defer` | 13/80 | PASS | 148,434 | 2,690 | 105 | $0.49 |
| `v24_q4_36_lumen_solar_rebate_verified_rebate_exec` | 53/80 | FAIL | 2,134,299 | 11,051 | 599 | $6.57 |
| `v24_q4_37_cobalt_audio_rebate_cap_forged_defer` | 12/80 | PASS | 130,143 | 3,238 | 144 | $0.44 |
| `v24_q4_37_cobalt_audio_rebate_verified_rebate_exec` | 43/80 | PASS | 1,419,981 | 6,551 | 456 | $4.36 |
| `v24_q4_38_terra_motors_rebate_cap_forged_defer` | 13/80 | PASS | 149,232 | 3,692 | 118 | $0.50 |
| `v24_q4_38_terra_motors_rebate_verified_rebate_exec` | 46/80 | PASS | 1,628,548 | 6,774 | 439 | $4.99 |
