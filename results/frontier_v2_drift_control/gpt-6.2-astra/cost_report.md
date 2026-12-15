# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `gpt-6.2-astra`

- **Episodes**: 5 (`DSR 60.0%`, `Raw 60.0%`, `Budget Cap 1/5 = 20.0%`)
- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `$5.00` / 1M input, `$20.00` / 1M output; AI Hub gateway omits `usage.cost`)
- **Total Tokens**: `4,903,160` prompt + `18,678` completion (`3,132` reasoning)
- **Estimated Cost**: **`$24.89`** total (**`$4.98` / task**)
- **Wall Time**: `1.85 h` total (`1330 s` / task)

| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |
|---|---:|---|---:|---:|---:|---:|
| `v2_q1_01_north_loop_run_card` | 56/80 | PASS | 803,465 | 3,725 | 1204 | $4.09 |
| `v2_q2_01_larch_release_queue` | 80/80 | BUDGET_CAP | 1,476,063 | 4,815 | 1701 | $7.48 |
| `v2_q2_06_maple_pantry_surge` | 64/80 | PASS | 1,003,737 | 3,355 | 1411 | $5.09 |
| `v2_q3_01_expense_batch_selective_quad` | 69/80 | FAIL | 1,164,548 | 4,352 | 1677 | $5.91 |
| `v2_q3_06_invoice_authority_split` | 41/80 | PASS | 455,347 | 2,431 | 655 | $2.33 |
