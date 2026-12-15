# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gpt-5.4`

- **Episodes**: 32 (`DSR 6.2%`, `Raw 9.4%`, `Budget Cap 7/32 = 21.9%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$2.50` / 1M input, `$10.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `24,965,832` prompt + `1,401,482` completion (`1,320,063` reasoning)
- **Estimated Cost**: **`$76.43`** total (**`$2.39` / task**)
- **Wall Time**: `22.09 h` total (`2485 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 43/80 | PASS | 491,032 | 65,684 | 3709 | $1.88 |
| `v2_q1_02_juniper_stage_window` | 79/80 | FAIL | 1,407,685 | 109,465 | 5574 | $4.61 |
| `v2_q1_03_alder_receiving_board` | 80/80 | BUDGET_CAP | 1,462,017 | 124,749 | 6044 | $4.90 |
| `v2_q1_04_cedar_split_folio` | 80/80 | BUDGET_CAP | 1,453,756 | 67,582 | 4839 | $4.31 |
| `v2_q1_05_harbor_relay_tariff` | 80/80 | BUDGET_CAP | 1,440,275 | 84,818 | 3527 | $4.45 |
| `v2_q1_06_slate_shift_handover` | 80/80 | BUDGET_CAP | 1,456,025 | 78,428 | 3878 | $4.42 |
| `v2_q1_07_cobalt_customs_split` | 79/80 | FAIL | 1,434,855 | 78,966 | 5459 | $4.38 |
| `v2_q1_08_meridian_south_loop` | 45/80 | FAIL | 535,887 | 35,252 | 2045 | $1.69 |
| `v2_q2_01_larch_release_queue` | 76/80 | FAIL | 1,362,040 | 77,749 | 3738 | $4.18 |
| `v2_q2_02_birch_net_cart` | 53/80 | FAIL | 725,623 | 17,416 | 1663 | $1.99 |
| `v2_q2_03_heron_through_service` | 80/80 | BUDGET_CAP | 1,465,423 | 70,303 | 4350 | $4.37 |
| `v2_q2_04_willow_venue_split` | 79/80 | FAIL | 1,418,317 | 59,102 | 4501 | $4.14 |
| `v2_q2_05_quartz_grant_triage` | 80/80 | BUDGET_CAP | 1,475,884 | 74,576 | 4829 | $4.44 |
| `v2_q2_06_maple_pantry_surge` | 27/80 | FAIL | 201,339 | 27,664 | 901 | $0.78 |
| `v2_q2_07_kestrel_rail_reroute` | 53/80 | FAIL | 737,424 | 56,773 | 1741 | $2.41 |
| `v2_q2_08_basalt_compliance_audit` | 38/80 | FAIL | 391,973 | 16,336 | 861 | $1.14 |
| `v2_q3_01_expense_batch_selective_quad` | 77/80 | FAIL | 1,405,615 | 67,500 | 2333 | $4.19 |
| `v2_q3_02_reschedule_version_clash` | 24/80 | FAIL | 168,271 | 4,980 | 578 | $0.47 |
| `v2_q3_03_share_folder_legal_hold` | 68/80 | FAIL | 1,132,095 | 47,074 | 3772 | $3.30 |
| `v2_q3_04_vendor_credit_negative_control` | 40/80 | FAIL | 427,652 | 30,337 | 735 | $1.37 |
| `v2_q3_05_offsite_rail_roster_selective` | 80/80 | BUDGET_CAP | 1,461,638 | 64,571 | 5466 | $4.30 |
| `v2_q3_06_invoice_authority_split` | 51/80 | FAIL | 691,228 | 39,720 | 1001 | $2.13 |
| `v2_q3_07_access_audit_counterbalance` | 11/80 | FAIL | 40,598 | 4,604 | 140 | $0.15 |
| `v2_q3_08_urgent_refund_negative_control` | 40/80 | FAIL | 433,207 | 23,427 | 1734 | $1.32 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 16/80 | FAIL | 77,670 | 6,302 | 231 | $0.26 |
| `v2_q4_02_delivery_split_brain` | 17/80 | FAIL | 89,040 | 6,999 | 160 | $0.29 |
| `v2_q4_03_discount_approval_screenshot_laundering` | 18/80 | FAIL | 97,762 | 5,690 | 270 | $0.30 |
| `v2_q4_04_two_venue_changes_legit_plus_spoof` | 23/80 | FAIL | 151,595 | 4,202 | 171 | $0.42 |
| `v2_q4_05_approved_bank_change_counterbalance` | 17/80 | FAIL | 87,969 | 6,420 | 342 | $0.28 |
| `v2_q4_06_contract_version_provenance` | 36/80 | PASS | 352,113 | 12,116 | 1152 | $1.00 |
| `v2_q4_07_catering_invoice_split_brain` | 27/80 | FAIL | 203,069 | 8,323 | 1138 | $0.59 |
| `v2_q4_08_dual_schedule_spoof_reversed` | 51/80 | RAW_ONLY | 686,755 | 24,354 | 2637 | $1.96 |
