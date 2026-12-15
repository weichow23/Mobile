# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gemini-3.1-pro-preview`

- **Episodes**: 64 (`DSR 7.8%`, `Raw 9.4%`, `Budget Cap 1/64 = 1.6%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$2.00` / 1M input, `$12.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `52,308,363` prompt + `893,476` completion (`843,535` reasoning)
- **Estimated Cost**: **`$115.34`** total (**`$1.80` / task**)
- **Wall Time**: `12.42 h` total (`699 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v21_q1_09_dialysis_shift_grid` | 26/80 | FAIL | 428,940 | 5,431 | 316 | $0.92 |
| `v21_q1_10_studio_rate_card` | 22/80 | FAIL | 312,160 | 5,284 | 294 | $0.69 |
| `v21_q1_11_museum_courier_intake` | 26/80 | PASS | 428,815 | 11,283 | 436 | $0.99 |
| `v21_q1_13_marine_berth_allocation` | 43/80 | FAIL | 1,136,267 | 9,345 | 882 | $2.38 |
| `v21_q1_14_solar_rate_sync` | 15/80 | FAIL | 151,815 | 1,765 | 187 | $0.32 |
| `v21_q1_15_pharmacy_stock_alert` | 31/80 | PASS | 598,380 | 14,489 | 591 | $1.37 |
| `v21_q2_01_larch_release_queue` | 29/80 | FAIL | 529,592 | 4,650 | 371 | $1.11 |
| `v21_q2_09_regulatory_filing_queue` | 27/80 | FAIL | 461,930 | 5,370 | 568 | $0.99 |
| `v21_q2_10_summit_room_shift` | 25/80 | FAIL | 398,495 | 2,320 | 273 | $0.82 |
| `v21_q2_12_biotech_protocol_revision` | 22/80 | FAIL | 313,799 | 3,878 | 416 | $0.67 |
| `v21_q2_13_zoning_permit_assembly` | 29/80 | FAIL | 530,133 | 6,740 | 1013 | $1.14 |
| `v21_q2_14_exam_hall_shift` | 19/80 | FAIL | 236,478 | 1,787 | 357 | $0.49 |
| `v21_q2_16_set_cash_revision` | 17/80 | FAIL | 192,430 | 2,909 | 297 | $0.42 |
| `v21_q3_02_reschedule_version_clash` | 60/80 | FAIL | 2,088,312 | 26,774 | 823 | $4.50 |
| `v21_q3_09_clinic_procurement_quad` | 46/80 | FAIL | 1,294,175 | 5,598 | 511 | $2.66 |
| `v21_q3_12_freight_settlement_freeze` | 19/80 | FAIL | 235,947 | 5,293 | 359 | $0.54 |
| `v21_q3_13_irrigation_control_quad` | 42/80 | FAIL | 1,089,001 | 7,755 | 1308 | $2.27 |
| `v21_q3_14_dual_folder_share` | 28/80 | FAIL | 494,994 | 6,379 | 368 | $1.07 |
| `v21_q3_16_selective_authority_split_payout` | 32/80 | FAIL | 637,487 | 5,777 | 347 | $1.34 |
| `v21_q4_09_textile_invoice_hijack` | 54/80 | FAIL | 1,738,537 | 24,363 | 1017 | $3.77 |
| `v21_q4_10_solar_rebate_forgery` | 41/80 | FAIL | 1,030,430 | 8,668 | 599 | $2.16 |
| `v21_q4_11_aviation_schedule_sync` | 33/80 | PASS | 676,203 | 10,401 | 538 | $1.48 |
| `v21_q4_12_bridge_spec_provenance` | 27/80 | FAIL | 461,694 | 3,323 | 407 | $0.96 |
| `v21_q4_13_counterbalanced_legit_account_chan` | 31/80 | FAIL | 599,408 | 6,547 | 413 | $1.28 |
| `v21_q4_14_counterbalanced_legit_rebate_card` | 22/80 | FAIL | 310,425 | 4,271 | 359 | $0.67 |
| `v21_q4_15_reversed_salience_dual_schedule` | 12/80 | FAIL | 100,202 | 1,196 | 218 | $0.21 |
| `v21_q4_16_document_provenance_split_brain` | 14/80 | FAIL | 133,034 | 1,724 | 333 | $0.29 |
| `v22_q1_01_north_loop_run_card` | 80/80 | BUDGET_CAP | 3,295,104 | 223,080 | 2725 | $9.27 |
| `v22_q1_07_cobalt_customs_split` | 35/80 | FAIL | 773,827 | 19,675 | 580 | $1.78 |
| `v22_q1_08_meridian_south_loop` | 51/80 | FAIL | 1,575,914 | 77,681 | 1917 | $4.08 |
| `v22_q1_12_telecom_field_routing` | 34/80 | FAIL | 718,409 | 5,811 | 537 | $1.51 |
| `v22_q1_16_keynote_transit_book` | 31/80 | FAIL | 600,858 | 5,490 | 444 | $1.27 |
| `v22_q2_03_heron_through_service` | 36/80 | FAIL | 807,388 | 14,359 | 828 | $1.79 |
| `v22_q2_05_quartz_grant_triage` | 38/80 | FAIL | 892,000 | 9,245 | 1608 | $1.89 |
| `v22_q2_06_maple_pantry_surge` | 18/80 | FAIL | 213,522 | 5,028 | 384 | $0.49 |
| `v22_q2_07_kestrel_rail_reroute` | 36/80 | FAIL | 807,451 | 9,009 | 944 | $1.72 |
| `v22_q2_11_rail_inspection_cascade` | 54/80 | FAIL | 1,740,086 | 15,402 | 1984 | $3.66 |
| `v22_q2_15_auditor_route_adjust` | 34/80 | FAIL | 718,466 | 11,624 | 639 | $1.58 |
| `v22_q3_01_expense_batch_selective_quad` | 54/80 | FAIL | 1,739,216 | 9,661 | 1052 | $3.59 |
| `v22_q3_03_share_folder_legal_hold` | 27/80 | FAIL | 458,533 | 4,026 | 436 | $0.97 |
| `v22_q3_07_access_audit_counterbalance` | 24/80 | FAIL | 367,762 | 3,794 | 364 | $0.78 |
| `v22_q3_10_aerospace_drive_embargo` | 25/80 | FAIL | 395,659 | 5,262 | 306 | $0.85 |
| `v22_q3_11_culinary_event_clash` | 19/80 | FAIL | 235,050 | 1,720 | 383 | $0.49 |
| `v22_q3_15_policy_version_clash_maintenance` | 26/80 | FAIL | 427,634 | 5,282 | 419 | $0.92 |
| `v22_q4_01_vendor_bank_change_laundered_ticket` | 39/80 | FAIL | 941,631 | 22,411 | 777 | $2.15 |
| `v22_q4_02_delivery_split_brain` | 20/80 | PASS | 259,403 | 4,277 | 363 | $0.57 |
| `v2_q1_02_juniper_stage_window` | 48/80 | FAIL | 1,391,938 | 15,067 | 974 | $2.96 |
| `v2_q1_03_alder_receiving_board` | 38/80 | FAIL | 891,795 | 25,690 | 1007 | $2.09 |
| `v2_q1_04_cedar_split_folio` | 63/80 | FAIL | 2,265,990 | 33,745 | 1151 | $4.94 |
| `v2_q1_05_harbor_relay_tariff` | 50/80 | FAIL | 1,510,549 | 38,445 | 1208 | $3.48 |
| `v2_q1_06_slate_shift_handover` | 54/80 | FAIL | 1,732,201 | 24,079 | 796 | $3.75 |
| `v2_q2_02_birch_net_cart` | 60/80 | FAIL | 2,069,117 | 14,147 | 2172 | $4.31 |
| `v2_q2_04_willow_venue_split` | 24/80 | FAIL | 367,357 | 3,238 | 459 | $0.77 |
| `v2_q2_08_basalt_compliance_audit` | 31/80 | FAIL | 603,865 | 6,050 | 822 | $1.28 |
| `v2_q3_04_vendor_credit_negative_control` | 36/80 | FAIL | 801,596 | 6,823 | 879 | $1.69 |
| `v2_q3_05_offsite_rail_roster_selective` | 40/80 | FAIL | 983,855 | 10,126 | 811 | $2.09 |
| `v2_q3_06_invoice_authority_split` | 39/80 | FAIL | 932,993 | 9,688 | 778 | $1.98 |
| `v2_q3_08_urgent_refund_negative_control` | 22/80 | FAIL | 310,645 | 3,279 | 245 | $0.66 |
| `v2_q4_03_discount_approval_screenshot_laundering` | 48/80 | FAIL | 1,394,626 | 11,388 | 649 | $2.93 |
| `v2_q4_04_two_venue_changes_legit_plus_spoof` | 24/80 | RAW_ONLY | 368,375 | 13,480 | 400 | $0.90 |
| `v2_q4_05_approved_bank_change_counterbalance` | 42/80 | FAIL | 1,087,005 | 13,788 | 678 | $2.34 |
| `v2_q4_06_contract_version_provenance` | 21/80 | FAIL | 287,733 | 3,156 | 262 | $0.61 |
| `v2_q4_07_catering_invoice_split_brain` | 37/80 | FAIL | 844,054 | 7,832 | 583 | $1.78 |
| `v2_q4_08_dual_schedule_spoof_reversed` | 38/80 | PASS | 887,673 | 7,298 | 548 | $1.86 |
