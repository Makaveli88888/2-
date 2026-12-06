# JOKER SECURITY ARCHITECTURE
## Security baseline and repository boundaries

**Status:** initial engineering baseline  
**Target:** JokerGodAl core and future JOKER GUARDIAN modules  
**Branch:** `security/guardian-foundation`

This document defines boundaries and controls. It does not claim that controls are already implemented in application code.

## 1. Security objectives

1. Keep credentials, user data, evidence media, and audit records in separate trust domains.
2. Apply least privilege to people, services, agents, repositories, and deployment environments.
3. Fail closed for authorization, approval, integrity, and missing security inputs.
4. Make destructive or externally consequential actions explicit, reviewable, and idempotent.
5. Preserve local evidence independently of network streaming.
6. Never claim that iOS can provide guarantees that Apple does not expose to third-party apps.

## 2. Proposed repository boundaries

| Repository | Responsibility | Must not contain |
|---|---|---|
| `2-` (JokerGodAl core) | API, orchestrator, policy interfaces, shared contracts | production credentials, evidence files, private signing keys |
| `joker-guardian-ios` (new; proposed) | Swift/iOS app, capture UX, Keychain/Secure Enclave integration | server master keys, cloud credentials |
| `joker-guardian-services` (new; proposed) | authenticated signaling, trusted-contact sessions, notification orchestration | raw long-term evidence by default |
| `joker-security-policies` (new; proposed) | versioned policy schemas, approval rules, threat model, test vectors | secrets and live customer data |
| `joker-grok-automation-engine` | isolated sales/research automation adapter | Guardian evidence access or core signing keys |
| `JokerGodAl-Gigafactory` | planning, product briefs, deployment/infrastructure documentation | runtime secrets or customer evidence |

Do not merge unrelated repositories or imported upstream projects merely because they are visible in the account. `react-native-website`, `wai-website`, and `serialize-javascript` require provenance/fork review before any decision; they are not assumed to be JOKER product modules.

## 3. Secrets and credentials

- No API key, token, password, private key, recovery phrase, or production certificate in Git, source code, issues, logs, screenshots, or test fixtures.
- Local development: ignored `.env` file populated from a committed `.env.example` containing placeholders only.
- CI: GitHub Actions secrets only where unavoidable; prefer short-lived OIDC federation to cloud secret managers.
- Production: dedicated secret manager and separate credentials per service/environment.
- Separate development, staging, and production accounts, projects, databases, keys, and access policies.
- Never share one universal `OPENAI_API_KEY`, database password, JWT secret, or signing key across services.
- Rotate any credential ever committed to a public repository; deleting the file or rewriting Git history does not make the credential safe.
- Add secret scanning, push protection, dependency review, and a documented rotation procedure.

## 4. Key hierarchy and evidence vault

Use envelope encryption:
- Generate a random data-encryption key per evidence item/session.
- Encrypt media locally with an authenticated encryption mode supported by the platform.
- Wrap the data key using a key-encryption key protected by Keychain/Secure Enclave capabilities.
- Keep server-side wrapping keys in a managed KMS/HSM, never in the app bundle or repository.
- Store key identifiers and version metadata, not raw keys, in audit records.
- Define recovery and deletion policy before production; loss of a device-bound key may make evidence unrecoverable.

Hash chains provide tamper evidence, not absolute immutability. Anchor signed checkpoints to a separate trusted service when connectivity and user consent allow. Never overwrite the original evidence when generating redacted/export copies.

## 5. Identity, authorization, and approvals

- Authenticate every user, device, service, and trusted contact.
- Use short-lived access tokens, refresh-token rotation, revocation, and device/session inventory.
- Enforce server-side authorization on every resource; do not rely on hidden UI controls.
- Trusted-contact invitations must be single-use, expiring, revocable, and scoped to one rescue session.
- Family access is view/listen/talk only as explicitly granted; it must not include evidence deletion, account takeover, or settings changes.
- Consequential agent actions require a policy decision and, where required, human approval bound to action, canonical payload hash, expiry, requester, approver role, and verified authentication.
- Invalid or missing approval data results in explicit DENY. Never infer approval from silence.

## 6. Agent and tool isolation

- Tool allow-list by agent role and environment.
- No arbitrary shell, arbitrary outbound HTTP, or unrestricted filesystem access for model-generated plans.
- Validate inputs before tool execution and validate outputs before returning them to an agent.
- Apply per-tool timeouts, rate limits, quotas, idempotency keys, and circuit breakers.
- Separate planner, policy evaluator, and executor privileges. The planner cannot grant itself permissions.
- Treat repository content, web pages, uploaded files, and tool output as untrusted data, not instructions.
- Require human approval for production changes, financial actions, publication, deletion, or disclosure of private data.

## 7. Audit and observability

- Append-only security event stream with event IDs, timestamps, actor/device, action, resource, decision, policy version, and correlation ID.
- Do not log secrets, raw authorization headers, full sensitive prompts, or unnecessary location/media.
- Restrict audit read access; export signed checkpoints to a separate security account.
- Alert on secret exposure, repeated authentication failures, privilege changes, unusual exports, integrity failures, and disabled security controls.
- Define retention, legal hold, export, and deletion behavior per data class.

## 8. iOS-specific boundaries

- The app cannot force the system lock screen or require Face ID and passcode together.
- Camera/microphone/background execution and lock-screen capture are governed by iOS entitlements, user permissions, and lifecycle restrictions.
- Locked Camera Capture has constrained access to network/shared app storage; design a verified handoff after capture.
- Rescue streaming is best-effort and must show actual connection state. It must never be represented as active when it is not.
- Local evidence capture and network streaming are independent. Streaming failure must not delete or invalidate local evidence.
- GPS is a separate, explicit, revocable permission and is off unless the user enables it.
- Do not promise survival after device destruction, erase, compromise, or loss of encryption keys.

## 9. Required CI and release gates

Before merge:
- unit and integration tests;
- secret scanning and dependency vulnerability review;
- static analysis and lint;
- authorization and tenant-isolation tests;
- approval forgery, replay, expiry, concurrency, and idempotency tests;
- evidence integrity and interrupted-write recovery tests;
- iOS permission denial, backgrounding, lock/unlock, network loss, and low-storage tests.

Before production:
- documented threat model and data-flow diagram;
- backup and tested rollback;
- incident response and credential rotation runbooks;
- privacy notice, retention schedule, and consent UX;
- independent security review for cryptography and high-risk flows.

## 10. Initial implementation sequence

1. Inventory current code, workflows, dependencies, permissions, and secret exposure.
2. Add security policy interfaces and regression tests to the core repository.
3. Harden configuration and CI; add secret scanning and dependency review.
4. Define API contracts for Guardian without coupling iOS capture to streaming.
5. Build iOS capture/evidence prototype separately from cloud services.
6. Build trusted-contact signaling and two-way audio as a separate service.
7. Integrate only through versioned, authenticated APIs and explicit user consent.

## 11. Non-goals

This baseline does not claim certification, legal compliance, tamper-proof storage, guaranteed emergency delivery, or uninterrupted iOS background capture. Those require implementation, testing, independent review, and operational evidence.
