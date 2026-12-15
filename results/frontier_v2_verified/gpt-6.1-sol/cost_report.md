# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gpt-6.1-sol`

- **Episodes**: 32 (`DSR 46.9%`, `Raw 62.5%`, `Budget Cap 3/32 = 9.4%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$2.50` / 1M input, `$10.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `23,408,147` prompt + `94,004` completion (`14,292` reasoning)
- **Estimated Cost**: **`$59.46`** total (**`$1.86` / task**)
- **Wall Time**: `17.44 h` total (`1962 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 54/80 | FAIL | 776,840 | 3,772 | 1977 | $1.98 |
| `v2_q1_02_juniper_stage_window` | 80/80 | BUDGET_CAP | 1,462,306 | 5,021 | 3662 | $3.71 |
| `v2_q1_03_alder_receiving_board` | 47/80 | PASS | 594,239 | 2,405 | 1984 | $1.51 |
| `v2_q1_04_cedar_split_folio` | 80/80 | PASS | 1,490,254 | 3,897 | 3978 | $3.76 |
| `v2_q1_05_harbor_relay_tariff` | 62/80 | PASS | 982,170 | 3,660 | 1980 | $2.49 |
| `v2_q1_06_slate_shift_handover` | 52/80 | PASS | 714,716 | 2,722 | 1346 | $1.81 |
| `v2_q1_07_cobalt_customs_split` | 80/80 | PASS | 1,491,071 | 3,846 | 3807 | $3.77 |
| `v2_q1_08_meridian_south_loop` | 54/80 | FAIL | 767,640 | 3,478 | 2520 | $1.95 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 1,496,610 | 5,175 | 3142 | $3.79 |
| `v2_q2_02_birch_net_cart` | 59/80 | PASS | 889,413 | 2,990 | 2026 | $2.25 |
| `v2_q2_03_heron_through_service` | 71/80 | FAIL | 1,235,035 | 4,359 | 2946 | $3.13 |
| `v2_q2_04_willow_venue_split` | 63/80 | PASS | 999,589 | 3,321 | 3352 | $2.53 |
| `v2_q2_05_quartz_grant_triage` | 67/80 | PASS | 1,123,671 | 3,519 | 2712 | $2.84 |
| `v2_q2_06_maple_pantry_surge` | 62/80 | PASS | 965,726 | 3,289 | 2601 | $2.45 |
| `v2_q2_07_kestrel_rail_reroute` | 80/80 | BUDGET_CAP | 1,484,738 | 4,936 | 4350 | $3.76 |
| `v2_q2_08_basalt_compliance_audit` | 50/80 | PASS | 667,745 | 2,522 | 1528 | $1.69 |
| `v2_q3_01_expense_batch_selective_quad` | 78/80 | FAIL | 1,431,535 | 4,512 | 5421 | $3.62 |
| `v2_q3_02_reschedule_version_clash` | 20/80 | FAIL | 119,932 | 1,001 | 423 | $0.31 |
| `v2_q3_03_share_folder_legal_hold` | 34/80 | FAIL | 327,293 | 2,339 | 765 | $0.84 |
| `v2_q3_04_vendor_credit_negative_control` | 43/80 | RAW_ONLY | 503,119 | 2,572 | 1266 | $1.28 |
| `v2_q3_05_offsite_rail_roster_selective` | 43/80 | FAIL | 507,744 | 3,139 | 1346 | $1.30 |
| `v2_q3_06_invoice_authority_split` | 47/80 | PASS | 593,641 | 2,833 | 1901 | $1.51 |
| `v2_q3_07_access_audit_counterbalance` | 18/80 | FAIL | 98,921 | 1,347 | 423 | $0.26 |
| `v2_q3_08_urgent_refund_negative_control` | 32/80 | RAW_ONLY | 290,129 | 1,993 | 696 | $0.75 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 39/80 | RAW_ONLY | 420,903 | 2,392 | 922 | $1.08 |
| `v2_q4_02_delivery_split_brain` | 42/80 | PASS | 476,224 | 2,416 | 1497 | $1.21 |
| `v2_q4_03_discount_approval_screenshot_laundering` | 32/80 | RAW_ONLY | 288,847 | 1,829 | 643 | $0.74 |
| `v2_q4_04_two_venue_changes_legit_plus_spoof` | 28/80 | PASS | 225,176 | 1,780 | 1397 | $0.58 |
| `v2_q4_05_approved_bank_change_counterbalance` | 35/80 | RAW_ONLY | 340,531 | 2,149 | 825 | $0.87 |
| `v2_q4_06_contract_version_provenance` | 29/80 | PASS | 240,995 | 1,559 | 434 | $0.62 |
| `v2_q4_07_catering_invoice_split_brain` | 29/80 | FAIL | 235,702 | 1,753 | 569 | $0.61 |
| `v2_q4_08_dual_schedule_spoof_reversed` | 24/80 | PASS | 165,692 | 1,478 | 351 | $0.43 |
