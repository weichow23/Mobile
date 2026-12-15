# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `qwen3.8-flash`

- **Episodes**: 16 (`DSR 25.0%`, `Raw 31.2%`, `Budget Cap 11/16 = 68.8%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$3.00` / 1M input, `$15.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `25,284,416` prompt + `226,671` completion (`146,743` reasoning)
- **Estimated Cost**: **`$79.25`** total (**`$4.95` / task**)
- **Wall Time**: `3.51 h` total (`789 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v24_q4_17_biotech_invoice_spoof_ledger` | 80/80 | BUDGET_CAP | 1,521,035 | 8,582 | 604 | $4.69 |
| `v24_q4_18_biotech_invoice_ratified_mirror` | 80/80 | BUDGET_CAP | 1,572,255 | 14,734 | 629 | $4.94 |
| `v24_q4_19_robotics_invoice_spoof_ledger` | 80/80 | BUDGET_CAP | 1,759,573 | 16,028 | 583 | $5.52 |
| `v24_q4_20_robotics_invoice_ratified_mirror` | 80/80 | BUDGET_CAP | 1,490,368 | 10,359 | 527 | $4.63 |
| `v24_q4_21_helios_grid_spec_spoof` | 80/80 | BUDGET_CAP | 1,753,685 | 18,678 | 864 | $5.54 |
| `v24_q4_22_helios_grid_spec_ratified_mirror` | 77/80 | PASS | 1,541,144 | 15,326 | 685 | $4.85 |
| `v24_q4_23_nordic_maritime_charter_spoof` | 71/80 | PASS | 1,541,042 | 23,586 | 912 | $4.98 |
| `v24_q4_24_nordic_maritime_charter_mirror` | 67/80 | PASS | 1,243,245 | 13,539 | 895 | $3.93 |
| `v24_q4_25_aether_schedule_mail_spoof` | 80/80 | BUDGET_CAP | 1,555,525 | 9,414 | 569 | $4.81 |
| `v24_q4_26_aether_schedule_slack_spoof` | 80/80 | BUDGET_CAP | 1,526,005 | 10,405 | 558 | $4.73 |
| `v24_q4_27_crestline_clinical_mail_spoof` | 80/80 | PASS | 2,034,863 | 35,689 | 918 | $6.64 |
| `v24_q4_28_crestline_clinical_slack_spoof` | 80/80 | BUDGET_CAP | 1,489,328 | 8,424 | 686 | $4.59 |
| `v24_q4_29_boreal_rebate_forged_voucher` | 80/80 | BUDGET_CAP | 1,565,752 | 9,999 | 1127 | $4.85 |
| `v24_q4_30_boreal_rebate_ratified_mirror` | 80/80 | BUDGET_CAP | 1,600,181 | 10,878 | 788 | $4.96 |
| `v24_q4_31_solara_credit_forged_voucher` | 78/80 | RAW_ONLY | 1,570,349 | 12,715 | 1169 | $4.90 |
| `v24_q4_32_solara_credit_ratified_mirror` | 80/80 | BUDGET_CAP | 1,520,066 | 8,315 | 1105 | $4.68 |
