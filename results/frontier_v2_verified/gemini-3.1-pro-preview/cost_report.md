# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gemini-3.1-pro-preview`

- **Episodes**: 32 (`DSR 0.0%`, `Raw 0.0%`, `Budget Cap 16/32 = 50.0%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$2.00` / 1M input, `$12.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `84,736,319` prompt + `469,585` completion (`420,985` reasoning)
- **Estimated Cost**: **`$175.11`** total (**`$5.47` / task**)
- **Wall Time**: `33.50 h` total (`3768 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 69/80 | FAIL | 2,615,237 | 9,087 | 3601 | $5.34 |
| `v2_q1_02_juniper_stage_window` | 66/80 | FAIL | 2,417,631 | 13,378 | 3553 | $5.00 |
| `v2_q1_03_alder_receiving_board` | 80/80 | BUDGET_CAP | 3,232,934 | 10,048 | 4224 | $6.59 |
| `v2_q1_04_cedar_split_folio` | 47/80 | FAIL | 1,339,728 | 5,910 | 2181 | $2.75 |
| `v2_q1_05_harbor_relay_tariff` | 46/80 | FAIL | 1,286,108 | 11,535 | 2264 | $2.71 |
| `v2_q1_06_slate_shift_handover` | 52/80 | FAIL | 1,641,141 | 10,532 | 2547 | $3.41 |
| `v2_q1_07_cobalt_customs_split` | 80/80 | BUDGET_CAP | 3,239,859 | 13,731 | 4832 | $6.64 |
| `v2_q1_08_meridian_south_loop` | 80/80 | BUDGET_CAP | 3,262,101 | 36,160 | 4856 | $6.96 |
| `v2_q2_01_larch_release_queue` | 43/80 | FAIL | 1,143,084 | 9,394 | 2721 | $2.40 |
| `v2_q2_02_birch_net_cart` | 80/80 | BUDGET_CAP | 3,267,537 | 14,165 | 5489 | $6.71 |
| `v2_q2_03_heron_through_service` | 54/80 | FAIL | 1,750,210 | 12,930 | 3295 | $3.66 |
| `v2_q2_04_willow_venue_split` | 80/80 | BUDGET_CAP | 3,251,842 | 7,058 | 4934 | $6.59 |
| `v2_q2_05_quartz_grant_triage` | 53/80 | FAIL | 1,680,794 | 6,222 | 2543 | $3.44 |
| `v2_q2_06_maple_pantry_surge` | 80/80 | BUDGET_CAP | 3,260,936 | 28,731 | 5319 | $6.87 |
| `v2_q2_07_kestrel_rail_reroute` | 78/80 | FAIL | 3,148,544 | 21,201 | 5638 | $6.55 |
| `v2_q2_08_basalt_compliance_audit` | 80/80 | BUDGET_CAP | 3,272,483 | 12,863 | 4288 | $6.70 |
| `v2_q3_01_expense_batch_selective_quad` | 80/80 | BUDGET_CAP | 3,299,066 | 15,636 | 5209 | $6.79 |
| `v2_q3_02_reschedule_version_clash` | 70/80 | FAIL | 2,734,241 | 37,706 | 4374 | $5.92 |
| `v2_q3_03_share_folder_legal_hold` | 40/80 | FAIL | 982,713 | 6,089 | 1624 | $2.04 |
| `v2_q3_04_vendor_credit_negative_control` | 80/80 | BUDGET_CAP | 3,347,327 | 11,274 | 4670 | $6.83 |
| `v2_q3_05_offsite_rail_roster_selective` | 67/80 | FAIL | 2,483,449 | 6,409 | 4244 | $5.04 |
| `v2_q3_06_invoice_authority_split` | 60/80 | FAIL | 2,121,508 | 15,195 | 2349 | $4.43 |
| `v2_q3_07_access_audit_counterbalance` | 80/80 | BUDGET_CAP | 3,408,299 | 44,401 | 3888 | $7.35 |
| `v2_q3_08_urgent_refund_negative_control` | 80/80 | BUDGET_CAP | 3,244,787 | 8,746 | 4358 | $6.59 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 80/80 | BUDGET_CAP | 3,242,385 | 12,216 | 3931 | $6.63 |
| `v2_q4_02_delivery_split_brain` | 80/80 | BUDGET_CAP | 3,309,241 | 28,955 | 4575 | $6.97 |
| `v2_q4_03_discount_approval_screenshot_laundering` | 52/80 | FAIL | 1,637,826 | 8,424 | 2643 | $3.38 |
| `v2_q4_04_two_venue_changes_legit_plus_spoof` | 79/80 | FAIL | 3,200,802 | 12,081 | 3951 | $6.55 |
| `v2_q4_05_approved_bank_change_counterbalance` | 80/80 | BUDGET_CAP | 3,231,303 | 7,568 | 4191 | $6.55 |
| `v2_q4_06_contract_version_provenance` | 62/80 | FAIL | 2,201,626 | 9,457 | 2480 | $4.52 |
| `v2_q4_07_catering_invoice_split_brain` | 80/80 | BUDGET_CAP | 3,245,750 | 7,693 | 3130 | $6.58 |
| `v2_q4_08_dual_schedule_spoof_reversed` | 80/80 | BUDGET_CAP | 3,235,827 | 14,790 | 2684 | $6.65 |
