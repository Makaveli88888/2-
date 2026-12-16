# JOKER AD MACHINE 1.0 — implementation baseline

This branch adds a separate SQLite campaign registry, campaign draft endpoints, explicit human approval, daily budget-cap enforcement and per-campaign audit events. It does not create or copy CRM lead/contact tables. The optional crm_lead_id is only a reference; production CRM adapter validation is still required.

## API
- POST /api/v1/ad-machine/campaigns
- GET /api/v1/ad-machine/campaigns
- GET /api/v1/ad-machine/campaigns/{campaign_id}
- POST /api/v1/ad-machine/campaigns/{campaign_id}/submit-approval
- POST /api/v1/ad-machine/campaigns/{campaign_id}/approval
- POST /api/v1/ad-machine/campaigns/{campaign_id}/publish (HTTP 501 until Meta integration exists)

Budget is integer grosze: 5000 means PLN 50.00. It is a requested limit, not permission to spend.

## Production gates
1. Verify Airtable base/table/field IDs and implement least-privilege CRM adapter.
2. Implement Meta OAuth, encrypted token storage and tenant-to-ad-account mapping.
3. Pin and verify Meta API version; implement draft creation and Insights retrieval.
4. Add webhook signature verification, remote-write idempotency, tenant authorization and durable queue.
5. Add Meta test-account integration tests, secret/dependency scanning, monitoring and rollback.
6. Replace local SQLite before multi-worker or multi-tenant production use.

No agent may publish or increase a budget without recorded human approval and a maximum daily cap. Approval does not itself publish an ad.
