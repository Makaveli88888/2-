# JOKER Ecosystem Integration — audit and integration plan

**Status:** proposal / audit snapshot, not an implemented integration  
**Audit date:** 2026-12-07  
**Reviewed repository:** `Makaveli88888/2-`  
**Target branch for review:** `main`  
**Working branch:** `joker/ecosystem-integration`

## 1. Executive summary

This document records what was verifiably inspected in the accessible repository and defines a safe integration boundary for the wider JOKER ecosystem.

Only `Makaveli88888/2-` was accessible through the connected GitHub session during this audit. The repositories shown in screenshots as `jokerthedon81/Joker_PAY` and `JOKER_GUARDIAN` could not be fetched through that connection (GitHub API returned 404 / not available). Their code, branches, history, CI, permissions, and security posture are therefore **not audited**. They must not be treated as verified modules until access and canonical repository URLs are confirmed.

No source code from the other repositories has been copied, merged, or modified.

## 2. Proposed repository responsibilities

| Repository | Proposed responsibility | Verification state |
|---|---|---|
| `Makaveli88888/2-` | JOKER GOD AI core: API, orchestration, agent policy interfaces, shared contracts, central documentation | Repository and main branch inspected |
| `jokerthedon81/Joker_PAY` | Payment / commercial module, subject to source audit and ownership confirmation | Not accessible to this audit session |
| `JOKER_GUARDIAN` | Security / Guardian module, subject to canonical URL and source audit | Not accessible to this audit session |

These are proposed boundaries, not proof that the three codebases are currently integrated. Keep separate Git histories. Integrate through versioned APIs, schemas, and explicit contracts; do not combine repositories or histories merely because their names are related.

## 3. Verified snapshot of `Makaveli88888/2-`

### Stack and layout

- Python 3.12+ application.
- FastAPI HTTP API.
- OpenAI SDK integration configured through environment variables.
- SQLite conversation store.
- Optional Telegram bot adapter.
- Dockerfile and Docker Compose.
- Mini App skeleton with a separate frontend and FastAPI backend.
- GitHub Actions workflow at `.github/workflows/tests.yml`.

### Agent implementation

The README and architecture document describe Orchestrator, Trickster, Sceptyk, and Executor. The README explicitly states that these are currently logical stages in one model run, not three independent model agents.

The current tool allow-list contains:
- AST-based basic arithmetic calculator;
- UTC current-time function.

The implementation does not expose arbitrary shell execution, arbitrary HTTP access, or external write tools in the inspected `app/tools.py`.

### API and persistence

Inspected endpoints:
- `GET /health`
- `GET /api/tools`
- `POST /api/chat`
- `GET /api/conversations/{conversation_id}`
- `DELETE /api/conversations/{conversation_id}`

Conversation history is stored in SQLite. The inspected schema scopes messages by a caller-provided conversation ID; a separate authenticated user/tenant identity layer is not present in the inspected implementation.

### Mini App / payments

The Mini App README describes a Telegram Stars flow. However, the inspected `miniapp/backend/main.py` returns a mock invoice URL and explicitly says to replace it with Telegram's real invoice-link API. This is a demo scaffold, not verified production payment processing.

### CI and tests

The inspected workflow installs Python dependencies and runs:
`python -m unittest discover -s tests -v`

The inspected test file covers calculator behavior, rejection of a code-like expression, exponent limits, tool allow-list rejection, UTC output, and SQLite history/clear behavior.

The workflow's presence does not prove that tests passed in this audit. No CI run was triggered by this document change.

## 4. Security findings — accessible core only

### Findings requiring remediation or explicit acceptance

1. **API authorization is fail-open when the token is unset.** In `app/main.py`, the authorization dependency returns without rejecting requests if `JOKER_API_TOKEN` is empty. For any non-local deployment, startup should fail or all protected routes should deny access when the required credential is missing.
2. **No production approval service is implemented.** The architecture document lists approvals as a future module. External actions must remain unavailable until approvals are bound to actor, action, canonical payload hash, expiry, and one-time/idempotent execution.
3. **No authenticated tenant boundary is visible in the inspected API.** A caller-supplied conversation ID is not a substitute for authorization and ownership checks.
4. **Mini App invoice generation is mock-only.** Do not enable real value or crediting based on the current mock endpoint. Real Telegram payment updates, signature/platform verification as applicable, duplicate-event handling, and a durable ledger are prerequisites.
5. **CI scope is narrow.** The current workflow runs unit tests only; it does not show secret scanning, dependency review, static analysis, authorization tests, or integration tests.
6. **Branch protection is not enabled on the reviewed repository at audit time.** The GitHub branches response reported `protected: false` for `main` and the listed branches; the repository rulesets endpoint returned an empty list.
7. **Git history secret scanning is not complete.** This review did not run a full historical secret scan. A clean-looking `.env.example` and `.gitignore` do not prove that secrets were never committed. Run Gitleaks or equivalent against all refs/history and rotate any exposed credential.

### Existing security baseline

A separate branch, `security/guardian-foundation`, contains `docs/SECURITY_ARCHITECTURE.md` and `docs/INVENTORY.md`. The security architecture document explicitly describes itself as a baseline and says it does not claim that controls are already implemented. The inventory is a skeleton with unfilled findings. These documents should be reconciled into the default branch through their own reviewed PR; their existence is not evidence that the controls have been implemented.

## 5. Git history and branch observations

- Default branch: `main`.
- At audit time, the main head returned by GitHub was `a847091ca666beaa8264a04734999bc09fac598f`.
- Existing branches included `feature/joker-os-v1`, `joker-development`, `main`, and `security/guardian-foundation`.
- An existing open PR #3 targets `main` from `joker-development`; it was not modified by this work.
- The reviewed repository is public. Do not store credentials, private signing keys, customer evidence, or production data in it.

This is a snapshot of the refs and recent commits returned by GitHub, not a complete forensic audit of every historical blob or every fork.

## 6. Integration architecture

Use the following logical dependency direction:

```text
JOKER GOD MODE — operational protocol / policy
                 |
                 v
JOKER AI CORE — orchestration, identity context, approvals, audit contracts
          |                         |
          v                         v
JOKER_PAY — payment adapter     JOKER_GUARDIAN — security adapter
          |                         |
          +------ versioned APIs ---+
```

The diagram is a target architecture, not a statement that these services currently communicate.

### Mandatory integration contracts

- Each service owns its data and credentials.
- No shared universal API key, database password, JWT secret, or signing key.
- Service-to-service authentication uses short-lived credentials and explicit audience/scope.
- Every externally consequential action carries an idempotency key and a canonical payload hash.
- Policy evaluation and execution are separate privileges; an agent cannot grant itself permission.
- Missing, invalid, expired, replayed, or mismatched approval data results in DENY.
- Audit events record actor, service, action, resource, decision, policy version, correlation ID, and timestamp without logging secrets.
- Guardian evidence/media access is not exposed to payment or general-purpose agents.
- Payment events are verified and deduplicated before ledger changes.
- No automatic production writes, deployments, payments, deletions, or PR merges.

## 7. Required next steps before code-level integration

1. Grant the GitHub connection read access to the canonical `Joker_PAY` and `JOKER_GUARDIAN` repositories, or provide their confirmed owner/name URLs and ensure they are available to the integration.
2. Audit each repository independently: default branch, recent and relevant history, source tree, CI, dependencies, permissions, secret exposure, tests, and current open PRs.
3. Confirm whether the security baseline branch should be merged into `main`; do not silently cherry-pick or overwrite it.
4. Define versioned OpenAPI / JSON Schema contracts for identity, approvals, audit events, payment events, and Guardian status.
5. Harden core authorization to fail closed and add tenant-isolation tests before exposing write-capable tools.
6. Add secret scanning, dependency review, static analysis, and CI permission minimization.
7. Implement GitHub App write access separately with repository-only installation, short-lived installation tokens, branch prefix allow-list `joker/`, no force push, no branch deletion, and PR-only workflow.
8. Require human review before merging any PR or applying production changes.

## 8. Explicit non-claims

- No cross-repository code integration has been performed.
- No Guardian or Joker_PAY source code has been audited.
- No full historical secret scan has been completed.
- No local tests, iOS build, production deployment, or payment flow was executed by this audit.
- No branch protection was configured by this change.
- No pull request has been merged.

## 9. Review checklist

- [ ] Canonical URLs and access confirmed for Joker_PAY and JOKER_GUARDIAN.
- [ ] Independent audits completed for both repositories.
- [ ] Repository boundaries and owners approved.
- [ ] API and event schemas reviewed.
- [ ] Fail-closed auth and tenant isolation implemented and tested.
- [ ] Approval, idempotency, replay protection, and audit implemented and tested.
- [ ] Secret and dependency scanning enabled.
- [ ] Branch protection and required checks enabled.
- [ ] Human review completed before merge.
