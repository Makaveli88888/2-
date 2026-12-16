# Implementation status and release gates

Last reviewed: 2026-12-16  
Development scope: JOKER AD MACHINE foundation PR #5

## Verified in repository / CI

- FastAPI application and existing assistant, memory, security, predictive and risk packages.
- Ad Machine campaign registry, request/decision approval endpoints and budget-cap validation.
- Campaign store separated from CRM; CRM lead ID is a reference, not a duplicate record.
- Unit tests for approval, rejection and budget cap.
- GitHub Actions check for PR #5 completed successfully.
- Feature branch and pull request exist; production branch has not been changed by this feature work.

## Not yet production-ready

| Capability | State | Required before production |
|---|---|---|
| Meta Ads publishing | Not implemented | OAuth, account mapping, adapter, idempotency, integration tests |
| Airtable CRM adapter | Not verified/implemented in this module | Confirm actual base/table/field IDs, least-privilege access, record-link validation |
| Multi-tenant authorization | Not complete | Tenant identity, row-level access policy and isolation tests |
| Durable jobs | Not implemented for Ad Machine | Shared queue, retries, dead-letter handling and idempotency |
| Production database | SQLite | Managed PostgreSQL, migrations, backup/restore |
| Distributed rate limit | In-process | Redis-backed shared limiter |
| Monitoring | Partial foundation | Metrics, traces, alerts, incident runbooks |
| Release/deployment | Not performed | Staging validation, canary, rollback and operator approval |

## Release gates

### Gate A — repository hygiene
- CI passes on the feature PR.
- README, architecture and status documents agree with the code.
- No secrets or customer data in commits.
- Domain boundaries and tests are documented.

### Gate B — CRM integration
- Inspect the real Airtable schema and permissions.
- Map only required fields; do not guess field IDs.
- Resolve CRM references and write activity records without duplicating contacts/leads.
- Test read, write, failure and retry behavior.

### Gate C — Meta sandbox
- Register the Meta app and complete required review/permissions.
- Use OAuth with encrypted token storage.
- Bind each workspace to an explicitly authorized ad account.
- Create drafts in a test account; retrieve Insights read-only.
- Verify remote idempotency and approved budget caps.

### Gate D — controlled production
- PostgreSQL, Redis, tenant isolation and secrets manager.
- Security review, dependency scanning and integration tests.
- Explicit human approval for publishing and budget changes.
- Emergency pause, monitoring, backups and tested rollback.
- Staged deployment; no automatic production rollout from a feature branch.

## Non-negotiable invariants

1. No campaign is published by the current code.
2. No ad spend is initiated by the current code.
3. No CRM schema is assumed without inspecting the connected base.
4. Approval is explicit, scoped and capped; it is not equivalent to publication.
5. A green CI check proves the configured tests passed, not that external integrations or production deployment are complete.
