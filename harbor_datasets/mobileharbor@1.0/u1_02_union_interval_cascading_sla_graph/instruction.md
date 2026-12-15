Complete the executive postmortem and audited SLA credit calculation for last night's mesh outage (`INC-904`):

1. Determine the deepest upstream root-cause service and offending commit SHA by tracing the production service dependency graph and incident logs.
2. Convert all incident alert windows and scheduled maintenance windows across timezones to UTC, compute the exact union outage duration, exact excluded maintenance overlap, and net billable SLA downtime in minutes.
3. Compute each affected customer's audited SLA credit payout respecting service dependency scope, contract waivers, tiered SLA brackets, and remaining annual YTD caps.
4. Archive ONLY the active mesh freeze countdown in Days Matter (keeping all other countdowns untouched), create two SRE remediation tasks in Dida (one for the root-cause bug fix and one for YTD SLA cap alerting), and prepare an executive Mail draft (do NOT send) to VP Engineering (`mvance-exec@acme.io`).
5. Create a Note titled `Mesh_Outage_SLA_JSON` containing ONLY a valid JSON object with exact keys:
   `root_cause_service`, `root_cause_sha`, `raw_union_downtime_min`, `excluded_maintenance_min`, `net_sla_downtime_min`, `sla_tier_pct`, `payouts_by_customer`, `total_sla_payout_usd`.

---
Smartphone interface: use the pre-installed `phone` CLI (`phone observe`, `phone tools`, `phone open-app`, `phone tap`, `phone type`, `phone call`, `phone ask`, `phone handoff`, `phone finish`) or the `mobile-harbor` MCP server.

<!-- mobileharbor:v1.0:canary:4b9e2a7c-8f1d-4e3a-9c6b-2d5f8a1e3c7b -->
