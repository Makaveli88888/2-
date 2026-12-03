# JOKER SECURITY v1.0

## API authentication
- Protected `/api/*` routes require `Authorization: Bearer <JOKER_API_TOKEN>`.
- If the server token is missing, protected requests fail closed with HTTP 503.
- The only bypass is `ALLOW_INSECURE_DEV=true`; use it only on an isolated local development machine. Keep it false in staging and production.
- `/health` is intentionally public and reports whether authentication is configured; it does not expose secrets.

## Rate limiting
- API requests are limited by client IP using a sliding 60-second window.
- Default: `API_RATE_LIMIT_PER_MIN=60`; excess requests receive HTTP 429 and an audit event.
- Current limiter is in-process. It is suitable for a single API worker only. Multi-worker or multi-replica deployment must replace it with a shared Redis-backed limiter before scaling.

## Guardian Angel
- The paper-order endpoint evaluates Guardian Angel before passing anything to the paper simulator.
- The current v0.1 predictive signal is explicitly uncalibrated. The API therefore supplies no fabricated confidence score; it supplies 0.0 and Guardian Angel denies the order.
- An explicit `GUARDIAN_MARKET_ALLOWLIST` is also required. Empty allowlist means default deny.
- Paper-order simulations remain separate from real order placement. No live trading endpoint or credential path is added.

## Security audit
- Authentication outcomes, rate-limit denials and Guardian Angel decisions are recorded in SQLite `security_audit`.
- Each record includes the previous record hash and a SHA-256 digest. `SecurityAuditLog.verify_chain()` checks the chain.
- This is tamper-evident, not cryptographically immutable: an administrator with database write access can rewrite the database and recompute the chain. Production deployments should export logs to remote append-only/WORM storage and restrict database permissions.

## Deployment checklist
1. Generate a long random `JOKER_API_TOKEN` and provide it through the deployment secret manager.
2. Keep `ALLOW_INSECURE_DEV=false`.
3. Set a conservative `API_RATE_LIMIT_PER_MIN` appropriate to the deployment.
4. Configure `GUARDIAN_MARKET_ALLOWLIST` only after a market has been reviewed.
5. Keep predictive orders blocked until a separately validated and calibrated confidence pipeline exists.
6. Use one worker while the in-process limiter is active, or deploy a shared limiter before horizontal scaling.
7. Review CI results and inspect audit storage/backup permissions before production rollout.
