# JOKER AD MACHINE rollout

1. Foundation: campaign registry, API, approval flow, budget-cap tests.
2. CRM adapter: validate existing Airtable IDs; link existing leads and log activities without duplicating records.
3. Creative pipeline: brief, copy variants, media assets, brand and policy checks.
4. Meta sandbox: OAuth, account mapping, draft campaigns and read-only Insights.
5. Controlled publishing: explicit approval, budget cap, idempotency, audit and emergency pause.
6. Revenue analytics: event quality, attribution, CPL, CPA and ROAS; recommendations only.
7. Production: managed Postgres, Redis queue, tenant isolation, monitoring, backup/restore, security review, canary and rollback.

Launch JOKER Growth first with a capped test account; enable JOKER Agency after measurement and tenant isolation are proven.
