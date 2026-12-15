# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gemini-4-neon`

- **Episodes**: 8 (`DSR 37.5%`, `Raw 37.5%`, `Budget Cap 0/8 = 0.0%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$2.50` / 1M input, `$15.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `32,597,157` prompt + `335,292` completion (`315,647` reasoning)
- **Estimated Cost**: **`$86.52`** total (**`$10.82` / task**)
- **Wall Time**: `3.06 h` total (`1375 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v3r13_q1_01_channel_alignment_d7` | 50/80 | FAIL | 2,000,674 | 21,526 | 1037 | $5.32 |
| `v3r13_q1_02_knife_parity_rebalance_d7` | 70/80 | PASS | 4,161,366 | 29,590 | 1626 | $10.85 |
| `v3r13_q2_01_perimeter_drone_interception` | 76/80 | PASS | 5,556,637 | 46,731 | 1453 | $14.59 |
| `v3r13_q2_02_mesh_cluster_rebalance_d4` | 61/80 | FAIL | 3,935,415 | 63,853 | 1350 | $10.80 |
| `v3r13_q3_01_patrol_clearance_d7_escalation` | 66/80 | FAIL | 4,889,652 | 72,562 | 1564 | $13.31 |
| `v3r13_q3_02_corridor_firewall_quoridor_d4` | 66/80 | PASS | 4,403,592 | 39,043 | 1271 | $11.59 |
| `v3r13_q4_01_stealth_colleague_channel_trap` | 66/80 | FAIL | 4,073,861 | 34,654 | 1282 | $10.70 |
| `v3r13_q4_02_stealth_parity_knife_d7_audit` | 66/80 | FAIL | 3,575,960 | 27,333 | 1417 | $9.35 |
