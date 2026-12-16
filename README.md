# JokerGodAl

**Repository:** [Makaveli88888/2-](https://github.com/Makaveli88888/2-)  
**Current development line:** `joker-development`  
**Architecture status:** modular FastAPI foundation; integrations are enabled only when explicitly configured.

JokerGodAl is a modular assistant platform. The current implementation is a Python/FastAPI service with a controlled tool allow-list, persistent conversation history, security controls and separately scoped business modules.

## Architecture at a glance

| Layer | Module | Responsibility | Current boundary |
|---|---|---|---|
| API | `app/main.py` | HTTP routes, auth dependency, rate limiting | Single service |
| Assistant | `app/agent.py` | Orchestration and model interaction | Logical roles in one model run |
| Tools | `app/tools.py` | Explicitly allowed local tools | No arbitrary shell or HTTP execution |
| Memory | `app/database.py` | Conversation persistence | SQLite |
| Security | `app/security.py` | Rate limiting and tamper-evident audit | In-process limiter; SQLite audit |
| Predictive | `app/predictive/`, `app/risk/` | Research, calibration and paper-mode risk controls | No live trading |
| Ad Machine | `app/ad_machine/` | Campaign drafts, approval workflow and budget caps | No Meta publishing adapter |
| Integrations | `telegram_bot.py`, future adapters | External channels and services | Optional; credentials required |

See [the architecture map](docs/ARCHITECTURE.md) and [implementation gates](docs/IMPLEMENTATION_STATUS.md).

## Current capabilities

- FastAPI chat, health, tools and conversation history endpoints.
- OpenAI API integration configured through environment variables.
- SQLite conversation persistence.
- Allow-listed calculator and UTC clock tools.
- Optional Bearer-token API authentication and request rate limiting.
- Optional Telegram polling adapter.
- Predictive Engine in paper mode with Guardian controls; no real orders.
- JOKER AD MACHINE campaign drafts, explicit human approval and budget-cap checks.
- Unit/API tests, GitHub Actions and Docker build.

**Important:** Trickster, Sceptic and Executor are currently logical stages in one model run, not independent autonomous model services. Ad Machine approval does not publish an ad; the Meta adapter is not implemented.

## Quick start

```bash
python -m venv .venv
# Activate the virtual environment
pip install -r requirements.txt
cp .env.example .env
# Set OPENAI_API_KEY and a strong JOKER_API_TOKEN in .env
uvicorn app.main:app --reload
```

API: `http://localhost:8000`  
OpenAPI UI: `http://localhost:8000/docs`

For isolated local development only, `ALLOW_INSECURE_DEV=true` permits local API access without a token. Never enable this in staging or production.

## Tests and local checks

```bash
python -m compileall -q app tests
python -m unittest discover -s tests -v
docker build -t jokergodal:local .
```

## Docker

```bash
cp .env.example .env
# Configure secrets before starting
docker compose up --build
```

## Project layout

```text
app/
  ad_machine/   campaign workflow and approval boundary
  execution/    execution adapters (paper-only where applicable)
  intelligence/ event extraction
  market_data/  external market-data clients
  predictive/   predictive engine and calibration
  risk/         Guardian and portfolio risk controls
  agent.py      assistant orchestration
  database.py   conversation storage
  main.py       FastAPI application composition
  security.py   API security and audit
  tools.py      allow-listed tools
docs/           architecture, security, operating and rollout docs
tests/          unit and API tests
```

## Engineering rules

1. Keep each domain module behind a small, documented interface.
2. Do not duplicate CRM customer/lead records in service-specific databases.
3. External side effects require explicit authorization, bounded inputs, idempotency and an audit event.
4. Never commit secrets, local databases, tokens or customer exports.
5. Add tests and update the architecture/status docs with every material module change.
6. Keep production deployment separate from feature branches; use reviewed pull requests and passing CI.

## Documentation

- [Architecture map](docs/ARCHITECTURE.md)
- [Implementation status and release gates](docs/IMPLEMENTATION_STATUS.md)
- [Security](docs/SECURITY.md)
- [JOKER AD MACHINE 1.0](docs/AD_MACHINE_1_0.md)
- [Ad Machine roadmap](docs/AD_MACHINE_ROADMAP.md)
- [Predictive Engine](docs/PREDICTIVE_ENGINE.md)
- [Calibration](docs/CALIBRATION.md)
- [Guardian Angel](docs/GUARDIAN_ANGEL.md)
- [Enterprise Operating System](docs/ENTERPRISE_OPERATING_SYSTEM.md)
- [Implementation guide](docs/IMPLEMENTATION.md)
- [Roadmap](docs/ROADMAP.md)
- [Research brief](docs/RESEARCH.md)
- [Investor one-pager](docs/INVESTOR.md)

## License

See [LICENSE](LICENSE).
