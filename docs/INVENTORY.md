# JokerGodAl — Security Inventory (Step 1)

**Branch:** `security/guardian-foundation`  
**Status:** skeleton — fill in per-file findings  
**Date:** 2026-12-06  
**Scope:** repo `2-` (JokerGodAl core) at tag/commit of this branch

This file tracks the inventory required by SECURITY_ARCHITECTURE.md §10 step 1.
Five areas: code, workflows, dependencies, permissions, secret exposure.
Each row: file, risk, priority (P0–P3), action. Empty cells = not yet reviewed.

---

## 1. Code surface

| File | Endpoints / entry points | Data accepted | Data logged | Risk | Priority | Action |
|---|---|---|---|---|---|---|
| `app/main.py` | | | | | | |
| `app/agent.py` | | | | | | |
| `app/tools.py` | | | | | | |
| `app/database.py` | | | | | | |
| `app/config.py` | | | | | | |
| `telegram_bot.py` | | | | | | |
| `miniapp/backend/main.py` | | | | | | |

## 2. CI / workflows

| File | Secrets in plaintext | Job permissions | Trigger scope | Risk | Priority | Action |
|---|---|---|---|---|---|---|
| `.github/workflows/tests.yml` | | | | | | |

## 3. Dependencies

| File | Ecosystem | Notable packages | Known CVEs | Risk | Priority | Action |
|---|---|---|---|---|---|---|
| `requirements.txt` | pip | | | | | |
| `miniapp/frontend/package.json` | npm | | | | | |

## 4. Permissions & deployment

| File | What it grants | Exposure | Risk | Priority | Action |
|---|---|---|---|---|---|
| `.env.example` | | | | | |
| `Dockerfile` | | | | | |
| `docker-compose.yml` | | | | | |
| `.gitignore` | | | | | |

## 5. Secret exposure in git history

| Pattern searched | Hits (count) | Locations | Risk | Priority | Action |
|---|---|---|---|---|---|
| API keys / tokens (`sk-`, `ghp_`, `xox`) | | | | | |
| Passwords / connection strings | | | | | |
| Private keys (`BEGIN PRIVATE`) | | | | | |
| Recovery phrases / mnemonics | | | | | |

## Summary

| Area | Rows filled | P0 | P1 | P2 | P3 |
|---|---|---|---|---|---|
| Code | 0/7 | 0 | 0 | 0 | 0 |
| Workflows | 0/1 | 0 | 0 | 0 | 0 |
| Dependencies | 0/2 | 0 | 0 | 0 | 0 |
| Permissions | 0/4 | 0 | 0 | 0 | 0 |
| History | 0/4 | 0 | 0 | 0 | 0 |

**Next:** fill Code rows first — `app/main.py` and `telegram_bot.py` are the highest-exposure entry points.
