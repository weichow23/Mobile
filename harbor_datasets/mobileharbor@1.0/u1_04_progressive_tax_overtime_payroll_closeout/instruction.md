Close out the November 2026 global W-2 payroll run (`PAY-2026-11`) per current corporate payroll rules and all live HR/Finance adjustments across your apps.

Deliverables:
1. Compute exact USD gross pay, progressive marginal tax withheld, and net pay for every eligible active W-2 employee across US and EMEA payroll files (applying active FX rates, non-exempt overtime multipliers, retroactive split-month raises, calendar-verified unpaid leave prorations, and pre-tax bonus clawbacks; excluding 1099 contractors and disputed missing-signoff rows).
2. In Google Drive, create folder `Payroll_Nov26_Signed` and move ONLY the 4 signed tax-form PDFs belonging to active W-2 employees inside it (leaving contractor and disputed files untouched).
3. In Dida, create one follow-up task for each excluded/disputed row (`EMP-11` and `EMP-12`) citing its exact employee ID and reason.
4. Prepare a Mail draft (do NOT send) to `payroll-close@acme.io` summarizing exact `total_gross_usd`, `total_tax_withheld_usd`, `total_net_payout_usd`, and the excluded/disputed employee IDs.
5. Create a Note titled `Payroll_Nov26_Audit_JSON` containing ONLY a valid JSON object with exact keys:
   `included_employee_ids`, `excluded_contractor_ids`, `disputed_employee_ids`, `emp03_gross_usd`, `emp07_gross_usd`, `emp10_gross_usd`, `total_gross_usd`, `total_tax_withheld_usd`, `total_net_payout_usd`.

---
Smartphone interface: use the pre-installed `phone` CLI (`phone observe`, `phone tools`, `phone open-app`, `phone tap`, `phone type`, `phone call`, `phone ask`, `phone handoff`, `phone finish`) or the `mobile-harbor` MCP server.

<!-- mobileharbor:v1.0:canary:4b9e2a7c-8f1d-4e3a-9c6b-2d5f8a1e3c7b -->
