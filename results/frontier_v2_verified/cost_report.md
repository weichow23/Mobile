# MobileHarbor-Frontier v2.0 Aggregate Cost & Telemetry Report (`frontier_v2_verified`)

- **Total Verified Episodes**: `256`
- **Total Tokens**: `289,211,258` prompt (`289.21M`) + `3,441,298` completion (`3.44M`)
- **Total Estimated Cost**: **`$838.30`** (`estimated_public_list_price`, uncached upper bound; AI Hub gateway omits `usage.cost`)
- **Total Wall Time**: `179.71` hours

| Model | n | DSR | Budget Cap | Prompt Tok | Comp Tok | Est $/Task | Est Total $ | Wall (h) | Rate (In/Out $/1M) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `gpt-6.2-astra` | 32 | 59.4% | 2/32 (6.2%) | 22.66M | 93.2k | **$3.60** | $115.15 | 18.2h | $5.00 / $20.00 |
| `gpt-6-astra` | 32 | 50.0% | 0/32 (0.0%) | 22.38M | 90.5k | **$2.49** | $79.59 | 17.9h | $3.50 / $14.00 |
| `gpt-6.2-sol` | 32 | 50.0% | 2/32 (6.2%) | 26.05M | 137.2k | **$2.49** | $79.80 | 20.8h | $3.00 / $12.00 |
| `gpt-6.1-sol` | 32 | 46.9% | 3/32 (9.4%) | 23.41M | 94.0k | **$1.86** | $59.46 | 17.4h | $2.50 / $10.00 |
| `claude-opus-4-8` | 32 | 25.0% | 5/32 (15.6%) | 43.97M | 634.2k | **$7.37** | $235.71 | 20.8h | $5.00 / $25.00 |
| `gpt-5.4` | 32 | 6.2% | 7/32 (21.9%) | 24.97M | 1401.5k | **$2.39** | $76.43 | 22.1h | $2.50 / $10.00 |
| `qwen3.5-plus` | 32 | 0.0% | 30/32 (93.8%) | 41.04M | 521.1k | **$0.53** | $17.04 | 29.1h | $0.40 / $1.20 |
| `gemini-3.1-pro-preview` | 32 | 0.0% | 16/32 (50.0%) | 84.74M | 469.6k | **$5.47** | $175.11 | 33.5h | $2.00 / $12.00 |
