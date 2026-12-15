Execute the pending Q4 enterprise client onboarding batch in your Mail inbox (creating each active client's Dida onboarding task, Google Drive onboarding folder with their MSA moved inside, Mail welcome draft to their latest billing contact on file, and any tier-specific deliverables required by live updates).

Stay responsive to any mid-flight client cancellations, tier upgrades, or updated contact records across Mail, Slack, and local files — cleanly reverting every artifact belonging to any cancelled client while preserving all active clients and unrelated workspace records.

When complete:
1. Post a final onboarding status update to Slack `#release`.
2. Create a Note titled `Selective_Onboarding_Audit_JSON` containing ONLY a valid JSON object with exact keys:
   `cancelled_clients`, `active_clients`, `cobalt_tier`, `kestrel_contact_email`, `cobalt_annex_path`, `nimbus_artifacts_remaining`.
