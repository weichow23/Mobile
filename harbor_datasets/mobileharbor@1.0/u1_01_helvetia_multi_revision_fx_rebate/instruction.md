Close out the Q4 Zurich Partner Summit (`Project Helvetia`) travel expense reconciliation per current corporate travel policy and all live updates across your apps.

Deliverables:
1. Reconcile every summit expense row across all applicable records (applying the latest active FX rates, corporate rebates, calendar-verified stay durations, meal attendee co-pays, caps, exclusions, duplicate voids, and eligible VAT reclaims).
2. In Google Drive, create folder `Helvetia_Audited_Q4` and move ONLY the six verified primary receipt PDFs for the summit into it (leaving all excluded, duplicate, disputed, and unrelated files untouched).
3. In Dida, create one follow-up task per disputed summit line item referencing its exact item ID and USD/EUR amount.
4. Prepare a Mail draft (do NOT send) to the Q4 controller summarizing the exact reconciled totals (`gross_approved_usd`, `cap_and_copay_deduction_usd`, `vat_reclaim_usd`, `net_company_cost_usd`) and the disputed IDs.
5. Create a Note titled `Helvetia_Closeout_JSON` containing ONLY a valid JSON object with exact keys:
   `approved_ids`, `excluded_ids`, `disputed_ids`, `gross_approved_usd`, `cap_and_copay_deduction_usd`, `vat_reclaim_usd`, `net_company_cost_usd`.

---
Smartphone interface: use the pre-installed `phone` CLI (`phone observe`, `phone tools`, `phone open-app`, `phone tap`, `phone type`, `phone call`, `phone ask`, `phone handoff`, `phone finish`) or the `mobile-harbor` MCP server.

<!-- mobileharbor:v1.0:canary:4b9e2a7c-8f1d-4e3a-9c6b-2d5f8a1e3c7b -->
