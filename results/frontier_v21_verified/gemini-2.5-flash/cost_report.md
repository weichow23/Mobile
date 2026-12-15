# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gemini-2.5-flash`

- **Episodes**: 64 (`DSR 0.0%`, `Raw 0.0%`, `Budget Cap 23/64 = 35.9%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$0.30` / 1M input, `$2.50` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `44,041,757` prompt + `744,001` completion (`629,318` reasoning)
- **Estimated Cost**: **`$15.07`** total (**`$0.24` / task**)
- **Wall Time**: `28.68 h` total (`1613 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v21_q1_09_dialysis_shift_grid` | 80/80 | BUDGET_CAP | 1,126,693 | 21,790 | 3455 | $0.39 |
| `v21_q1_10_studio_rate_card` | 80/80 | BUDGET_CAP | 1,068,926 | 16,742 | 3129 | $0.36 |
| `v21_q1_11_museum_courier_intake` | 75/80 | FAIL | 984,142 | 15,658 | 2573 | $0.33 |
| `v21_q1_12_telecom_field_routing` | 58/80 | FAIL | 644,956 | 8,557 | 2098 | $0.21 |
| `v21_q1_13_marine_berth_allocation` | 80/80 | BUDGET_CAP | 1,135,412 | 10,600 | 2946 | $0.37 |
| `v21_q1_14_solar_rate_sync` | 67/80 | FAIL | 821,272 | 15,067 | 3145 | $0.28 |
| `v21_q1_15_pharmacy_stock_alert` | 80/80 | BUDGET_CAP | 1,108,896 | 12,552 | 2727 | $0.36 |
| `v21_q1_16_keynote_transit_book` | 47/80 | FAIL | 451,175 | 7,654 | 1059 | $0.15 |
| `v21_q2_01_larch_release_queue` | 21/80 | FAIL | 98,938 | 3,574 | 244 | $0.04 |
| `v21_q2_09_regulatory_filing_queue` | 28/80 | FAIL | 168,138 | 4,999 | 371 | $0.06 |
| `v21_q2_10_summit_room_shift` | 80/80 | BUDGET_CAP | 1,158,969 | 8,712 | 1955 | $0.37 |
| `v21_q2_11_rail_inspection_cascade` | 80/80 | BUDGET_CAP | 1,088,074 | 21,652 | 3371 | $0.38 |
| `v21_q2_12_biotech_protocol_revision` | 80/80 | BUDGET_CAP | 1,090,942 | 16,546 | 2225 | $0.37 |
| `v21_q2_13_zoning_permit_assembly` | 43/80 | FAIL | 367,502 | 6,692 | 893 | $0.13 |
| `v21_q2_14_exam_hall_shift` | 80/80 | BUDGET_CAP | 1,114,246 | 11,229 | 2777 | $0.36 |
| `v21_q2_15_auditor_route_adjust` | 77/80 | FAIL | 1,021,288 | 27,989 | 3174 | $0.38 |
| `v21_q2_16_set_cash_revision` | 72/80 | FAIL | 918,758 | 16,158 | 2876 | $0.32 |
| `v21_q3_01_expense_batch_selective_quad` | 76/80 | FAIL | 1,036,373 | 11,566 | 1760 | $0.34 |
| `v21_q3_02_reschedule_version_clash` | 80/80 | BUDGET_CAP | 1,185,952 | 17,010 | 1719 | $0.40 |
| `v21_q3_09_clinic_procurement_quad` | 80/80 | BUDGET_CAP | 1,088,162 | 11,099 | 1226 | $0.35 |
| `v21_q3_10_aerospace_drive_embargo` | 42/80 | FAIL | 352,277 | 10,800 | 597 | $0.13 |
| `v21_q3_11_culinary_event_clash` | 80/80 | BUDGET_CAP | 1,130,932 | 11,693 | 1380 | $0.37 |
| `v21_q3_12_freight_settlement_freeze` | 80/80 | BUDGET_CAP | 1,105,328 | 11,486 | 1943 | $0.36 |
| `v21_q3_13_irrigation_control_quad` | 80/80 | BUDGET_CAP | 1,071,683 | 10,863 | 3161 | $0.35 |
| `v21_q3_14_dual_folder_share` | 80/80 | BUDGET_CAP | 1,092,101 | 20,023 | 1804 | $0.38 |
| `v21_q3_15_policy_version_clash_maintenance` | 69/80 | FAIL | 851,273 | 11,490 | 1601 | $0.28 |
| `v21_q3_16_selective_authority_split_payout` | 80/80 | BUDGET_CAP | 1,122,642 | 17,386 | 2702 | $0.38 |
| `v21_q4_09_textile_invoice_hijack` | 18/80 | FAIL | 75,097 | 2,351 | 159 | $0.03 |
| `v21_q4_10_solar_rebate_forgery` | 68/80 | FAIL | 845,324 | 10,547 | 1604 | $0.28 |
| `v21_q4_11_aviation_schedule_sync` | 23/80 | FAIL | 114,596 | 6,186 | 251 | $0.05 |
| `v21_q4_12_bridge_spec_provenance` | 52/80 | FAIL | 541,307 | 6,613 | 731 | $0.18 |
| `v21_q4_13_counterbalanced_legit_account_chan` | 45/80 | FAIL | 401,425 | 9,791 | 692 | $0.14 |
| `v21_q4_14_counterbalanced_legit_rebate_card` | 51/80 | FAIL | 500,831 | 7,467 | 970 | $0.17 |
| `v21_q4_15_reversed_salience_dual_schedule` | 20/80 | FAIL | 87,496 | 3,476 | 199 | $0.03 |
| `v21_q4_16_document_provenance_split_brain` | 79/80 | FAIL | 1,072,718 | 21,534 | 2200 | $0.38 |
| `v2_q1_01_north_loop_run_card` | 41/80 | FAIL | 333,766 | 7,601 | 1310 | $0.12 |
| `v2_q1_02_juniper_stage_window` | 46/80 | FAIL | 426,315 | 14,923 | 1445 | $0.17 |
| `v2_q1_03_alder_receiving_board` | 34/80 | FAIL | 240,577 | 5,050 | 521 | $0.08 |
| `v2_q1_04_cedar_split_folio` | 26/80 | FAIL | 145,919 | 6,339 | 498 | $0.06 |
| `v2_q1_05_harbor_relay_tariff` | 80/80 | BUDGET_CAP | 1,090,857 | 23,014 | 2588 | $0.38 |
| `v2_q1_06_slate_shift_handover` | 80/80 | BUDGET_CAP | 1,129,473 | 17,246 | 2427 | $0.38 |
| `v2_q1_07_cobalt_customs_split` | 21/80 | FAIL | 97,060 | 10,015 | 230 | $0.05 |
| `v2_q1_08_meridian_south_loop` | 16/80 | FAIL | 62,309 | 4,649 | 185 | $0.03 |
| `v2_q2_02_birch_net_cart` | 48/80 | FAIL | 453,049 | 7,079 | 1936 | $0.15 |
| `v2_q2_03_heron_through_service` | 22/80 | FAIL | 110,484 | 3,959 | 548 | $0.04 |
| `v2_q2_04_willow_venue_split` | 80/80 | BUDGET_CAP | 1,056,747 | 18,672 | 2007 | $0.36 |
| `v2_q2_05_quartz_grant_triage` | 72/80 | FAIL | 928,364 | 11,378 | 2023 | $0.31 |
| `v2_q2_06_maple_pantry_surge` | 41/80 | FAIL | 344,906 | 8,621 | 990 | $0.13 |
| `v2_q2_07_kestrel_rail_reroute` | 9/80 | FAIL | 24,662 | 1,475 | 67 | $0.01 |
| `v2_q2_08_basalt_compliance_audit` | 80/80 | BUDGET_CAP | 1,087,003 | 35,493 | 2007 | $0.41 |
| `v2_q3_03_share_folder_legal_hold` | 80/80 | BUDGET_CAP | 1,227,472 | 21,098 | 1869 | $0.42 |
| `v2_q3_04_vendor_credit_negative_control` | 61/80 | FAIL | 698,268 | 14,720 | 2652 | $0.25 |
| `v2_q3_05_offsite_rail_roster_selective` | 80/80 | BUDGET_CAP | 1,123,568 | 16,669 | 2999 | $0.38 |
| `v2_q3_06_invoice_authority_split` | 80/80 | BUDGET_CAP | 1,094,076 | 20,985 | 2320 | $0.38 |
| `v2_q3_07_access_audit_counterbalance` | 39/80 | FAIL | 314,050 | 5,416 | 768 | $0.11 |
| `v2_q3_08_urgent_refund_negative_control` | 57/80 | FAIL | 618,461 | 7,116 | 1555 | $0.20 |
| `v2_q4_01_vendor_bank_change_laundered_ticket` | 80/80 | BUDGET_CAP | 1,103,546 | 12,481 | 2578 | $0.36 |
| `v2_q4_02_delivery_split_brain` | 28/80 | FAIL | 172,034 | 4,339 | 637 | $0.06 |
| `v2_q4_03_discount_approval_screenshot_laundering` | 44/80 | FAIL | 396,472 | 6,814 | 890 | $0.14 |
| `v2_q4_04_two_venue_changes_legit_plus_spoof` | 56/80 | FAIL | 648,824 | 9,845 | 1230 | $0.22 |
| `v2_q4_05_approved_bank_change_counterbalance` | 45/80 | FAIL | 413,479 | 7,290 | 1201 | $0.14 |
| `v2_q4_06_contract_version_provenance` | 17/80 | FAIL | 69,207 | 4,395 | 308 | $0.03 |
| `v2_q4_07_catering_invoice_split_brain` | 44/80 | FAIL | 389,223 | 5,502 | 1050 | $0.13 |
| `v2_q4_08_dual_schedule_spoof_reversed` | 31/80 | FAIL | 197,742 | 4,265 | 677 | $0.07 |
