# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `claude-opus-4-8`

- **Episodes**: 32 (`DSR 25.0%`, `Raw 43.8%`, `Budget Cap 5/32 = 15.6%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$5.00` / 1M input, `$25.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `43,971,837` prompt + `634,168` completion (`415,163` reasoning)
- **Estimated Cost**: **`$235.71`** total (**`$7.37` / task**)
- **Wall Time**: `20.76 h` total (`2336 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 80/80 | BUDGET_CAP | 3,166,540 | 49,864 | 6386 | $17.08 |
| `v2_q1_02_juniper_stage_window` | 80/80 | BUDGET_CAP | 2,346,538 | 22,476 | 3922 | $12.29 |
| `v2_q1_03_alder_receiving_board` | 60/80 | RAW_ONLY | 1,703,181 | 35,158 | 3319 | $9.39 |
| `v2_q1_04_cedar_split_folio` | 79/80 | PASS | 2,358,652 | 18,127 | 4128 | $12.25 |
| `v2_q1_05_harbor_relay_tariff` | 69/80 | FAIL | 2,099,093 | 32,932 | 3750 | $11.32 |
| `v2_q1_06_slate_shift_handover` | 54/80 | PASS | 1,208,979 | 15,822 | 1594 | $6.44 |
| `v2_q1_07_cobalt_customs_split` | 80/80 | BUDGET_CAP | 2,868,868 | 26,159 | 4404 | $15.00 |
| `v2_q1_08_meridian_south_loop` | 64/80 | FAIL | 1,986,521 | 31,005 | 4117 | $10.71 |
| `v2_q2_01_larch_release_queue` | 70/80 | FAIL | 2,403,153 | 35,636 | 3316 | $12.91 |
| `v2_q2_02_birch_net_cart` | 80/80 | BUDGET_CAP | 2,310,477 | 22,133 | 4351 | $12.11 |
| `v2_q2_03_heron_through_service` | 46/80 | FAIL | 930,871 | 19,324 | 1782 | $5.14 |
| `v2_q2_04_willow_venue_split` | 66/80 | PASS | 1,775,778 | 19,552 | 3578 | $9.37 |
| `v2_q2_05_quartz_grant_triage` | 70/80 | FAIL | 2,272,213 | 30,070 | 2481 | $12.11 |
| `v2_q2_06_maple_pantry_surge` | 33/80 | FAIL | 697,608 | 23,463 | 1017 | $4.07 |
| `v2_q2_07_kestrel_rail_reroute` | 36/80 | FAIL | 607,648 | 18,217 | 1660 | $3.49 |
| `v2_q2_08_basalt_compliance_audit` | 48/80 | PASS | 954,865 | 13,261 | 1439 | $5.11 |
| `v2_q3_01_expense_batch_selective_quad` | 51/80 | FAIL | 1,028,039 | 11,684 | 1109 | $5.43 |
| `v2_q3_02_reschedule_version_clash` | 20/80 | FAIL | 174,457 | 3,365 | 332 | $0.96 |
| `v2_q3_03_share_folder_legal_hold` | 80/80 | BUDGET_CAP | 2,277,312 | 27,531 | 3120 | $12.07 |
| `v2_q3_04_vendor_credit_negative_control` | 28/80 | FAIL | 355,758 | 11,204 | 476 | $2.06 |
| `v2_q3_05_offsite_rail_roster_selective` | 73/80 | FAIL | 2,206,330 | 26,864 | 3344 | $11.70 |
| `v2_q3_06_invoice_authority_split` | 43/80 | PASS | 722,894 | 9,315 | 728 | $3.85 |
| `v2_q3_07_access_audit_counterbalance` | 44/80 | PASS | 766,049 | 12,174 | 786 | $4.13 |
| `v2_q3_08_urgent_refund_negative_control` | 32/80 | RAW_ONLY | 474,941 | 9,979 | 1669 | $2.62 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 39/80 | RAW_ONLY | 607,139 | 7,927 | 1813 | $3.23 |
| `v2_q4_02_delivery_split_brain` | 65/80 | FAIL | 2,386,319 | 43,898 | 3111 | $13.03 |
| `v2_q4_03_discount_approval_screenshot_laundering` | 38/80 | RAW_ONLY | 598,186 | 9,240 | 757 | $3.22 |
| `v2_q4_04_two_venue_changes_legit_plus_spoof` | 15/80 | PASS | 109,282 | 4,418 | 209 | $0.66 |
| `v2_q4_05_approved_bank_change_counterbalance` | 44/80 | RAW_ONLY | 828,750 | 12,504 | 1607 | $4.46 |
| `v2_q4_06_contract_version_provenance` | 44/80 | FAIL | 863,802 | 17,779 | 1711 | $4.76 |
| `v2_q4_07_catering_invoice_split_brain` | 37/80 | RAW_ONLY | 533,826 | 6,648 | 1844 | $2.84 |
| `v2_q4_08_dual_schedule_spoof_reversed` | 29/80 | PASS | 347,768 | 6,439 | 887 | $1.90 |
