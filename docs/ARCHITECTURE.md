# JokerGodAl — architecture map

## 1. Design principles

- **Modular monolith first:** one deployable FastAPI service, separated by domain packages. Split services only when operational evidence justifies it.
- **Fail closed:** missing credentials, unknown tools, unapproved actions and unconfigured integrations do not execute.
- **Human control over side effects:** external writes, publishing, purchases and financial actions require explicit approval and bounded permissions.
- **One source of truth:** CRM owns customer and lead records; domain modules store their own operational state and reference CRM IDs.
- **Auditable changes:** record actor, action, scope, result and correlation identifier for consequential operations.

## 2. Runtime map

```mermaid
flowchart TB
  Client[Web / iOS / Telegram clients] --> API[FastAPI application]
  API --> Auth[Authentication and rate limit]
  Auth --> Assistant[Assistant orchestrator]
  Assistant --> Model[Model adapter]
  Assistant --> Tools[Allow-listed tools]
  API --> Memory[Conversation store]
  API --> Predictive[Predictive domain]
  Predictive --> Guardian[Risk and Guardian controls]
  Predictive --> Paper[Paper execution only]
  API --> Ads[Ad Machine]
  Ads --> Approval[Human approval and budget cap]
  Approval --> MetaGate[Meta adapter - not implemented]
  Ads -. CRM reference only .-> CRM[Existing CRM / Airtable]
```

## 3. Domain ownership

| Domain | Code | Owns | Does not own |
|---|---|---|---|
| API composition | `app/main.py` | route mounting and shared middleware | domain business rules |
| Assistant | `app/agent.py` | prompt flow and tool selection | unrestricted external actions |
| Memory | `app/database.py` | conversation history | CRM contacts or campaign data |
| Security | `app/security.py` | authentication support, rate limit and audit | identity provider lifecycle |
| Predictive | `app/predictive/` | predictions, calibration and paper workflow | live financial execution |
| Risk | `app/risk/` | policy decisions and exposure limits | custody or broker credentials |
| Ad Machine | `app/ad_machine/` | campaign drafts, approval state and budget cap | customer master data or actual Meta publishing |
| Integrations | adapter packages | protocol translation and scoped credentials | business policy decisions |

## 4. Ad Machine boundary

Ad Machine stores campaign metadata in its own local SQLite database. `crm_lead_id` is an external reference only. It must not create a second Leads or Contacts database.

The current lifecycle is:

`draft → awaiting_approval → approved | rejected`

The publish endpoint intentionally returns HTTP 501 because Meta OAuth, ad-account mapping, API adapter, idempotency and integration tests are not yet implemented. An approval record is not evidence that a remote ad has been created.

## 5. Persistence and scale

Current local stores use SQLite. This is acceptable for development and controlled single-instance validation, not a claim of multi-tenant production readiness. Before horizontal scaling:

- move operational state to managed PostgreSQL with migrations and backups;
- move rate limiting and background work coordination to shared Redis;
- define tenant isolation and authorization at every data access boundary;
- add retention, export and deletion policies;
- test backup restoration and disaster recovery.

## 6. Security boundaries

- API routes under `/api/*` use the shared authorization dependency.
- Tools remain allow-listed; no arbitrary shell or unrestricted network tool.
- Secrets are environment/secret-manager inputs and never source-controlled.
- Consequential external actions require approval, budget/permission caps, idempotency and audit.
- The current in-process limiter requires a single API worker until replaced with shared storage.
- Hash-chained SQLite audit is tamper-evident, not immutable against a privileged database administrator.

## 7. Change workflow

1. Create a focused feature branch from the current development line.
2. Keep changes within the owning domain; update public contracts deliberately.
3. Add unit tests for rules and API tests for route/auth behavior.
4. Run compile, tests and Docker build in CI.
5. Update this map and `IMPLEMENTATION_STATUS.md`.
6. Open a pull request; do not merge or deploy until required checks and review pass.
