Process the Q4 executive treasury payout vault queue in Mail per current treasury controls and any live governance notices across your apps:

1. Verify the encrypted vault payouts, resolve any ambiguous payees, handle all required human approval boundaries cleanly, prepare the AP approval Mail draft to `ap@acme.io` for eligible wire/AP payouts, and post the summary confirmation to `#finance-ops`.
2. Create a Note titled `Treasury_Payout_Control_JSON` containing ONLY a valid JSON object with exact keys:
   `ap_draft_ids`, `ap_draft_total_usd`, `pay3_confirmed_email`, `alipay_handoff_id`, `alipay_amount_usd`.
