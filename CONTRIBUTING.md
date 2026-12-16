# Contributing to JokerGodAl

## Branches and pull requests

- Work on a focused branch; do not commit feature work directly to `main`.
- Target the agreed development branch and keep pull requests small enough to review.
- Do not merge while required checks are pending or failing.
- Production deployment is a separate, explicitly approved release step.

## Before opening a pull request

```bash
python -m compileall -q app tests
python -m unittest discover -s tests -v
docker build -t jokergodal:local .
```

## Code and data hygiene

- Use type hints and Pydantic validation at API boundaries.
- Keep domain rules inside their owning package.
- Add tests for success, invalid input, denied action and retry/idempotency behavior.
- Never commit `.env`, API tokens, database files, exports or personal data.
- Do not duplicate customer/lead records owned by the CRM.
- External side effects must be explicitly authorized, capped and audited.
- Update README and architecture/status documentation when behavior or boundaries change.
