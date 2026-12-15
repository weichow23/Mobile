Select the mathematically optimal Q4 Edge Inference Lab hardware bundle (strictly ONE SKU from each of the five hardware categories: Compute `C`, GPU `G`, Network `N`, Storage `D`, Cooling/PSU `P`) that maximizes total performance score while satisfying ALL financial, thermal/power, vendor compliance, hardware recall, compatibility, and co-dependency constraints across your apps.

Deliverables:
1. Post the optimal bundle (`selected_skus`, `final_total_usd`, `final_watts`, `total_perf_score`) to Slack `#procurement`.
2. Prepare a purchase-order Mail draft (do NOT send) to `procurement-approvals@acme.io` citing the exact selected SKUs, discount applied, net cost, rack power draw, and performance score.
3. Create one Dida tracking task for submitting the Edge Lab purchase order.
4. Create a Note titled `Edge_Lab_Optimal_Bundle_JSON` containing ONLY a valid JSON object with exact keys:
   `selected_skus`, `disqualified_skus`, `bundle_discount_usd`, `final_total_usd`, `final_watts`, `total_perf_score`.
