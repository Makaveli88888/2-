# JOKER Predictive Calibration

## Current safety state

The v0.1 momentum/consensus output is a heuristic and explicitly **not calibrated**. Guardian Angel must continue to deny paper orders from this model. A number named `confidence_heuristic` is not a calibrated probability and must never be copied into `RiskRequest.confidence_calibrated`.

The calibration module is an offline validation pipeline, not proof that the current model has passed. No production calibration artifact is included in this repository.

## Dataset contract

Prepare a CSV containing only forecasts that were recorded before their outcome was known:

```csv
forecast_id,timestamp,raw_probability,outcome
market123-outcome0-2026-01-01T10:00Z,2026-01-01T10:00:00Z,0.63,1
market456-outcome1-2026-01-01T11:00Z,2026-01-01T11:00:00Z,0.42,0
```

- `forecast_id` must be unique and stable.
- `timestamp` must be timezone-aware and represent forecast creation time, not resolution time.
- `raw_probability` must be the exact probability emitted at forecast time.
- `outcome` is 1 only if the precisely defined event/outcome resolved true, otherwise 0.
- Exclude cancelled/invalid markets, ambiguous resolutions, duplicate observations, and forecasts recorded after resolution.
- Keep market identity, outcome identity, forecast horizon and source provenance in the upstream dataset manifest. Do not mix incompatible horizons or event definitions into one calibration cohort.

## Validation procedure

Run:

```bash
python -m app.predictive.calibration_cli historical_forecasts.csv --output data/calibration/isotonic-v1.json
```

The pipeline sorts by forecast timestamp, uses the earliest 80% for isotonic fitting and the latest 20% as a chronological holdout. Defaults require at least 500 training and 200 holdout samples. It reports Brier score and 10-bin expected calibration error (ECE), and rejects the artifact if holdout Brier exceeds 0.22, ECE exceeds 0.05, or Brier worsens against raw forecasts by more than 0.005. These are conservative initial engineering gates and must be reviewed against the event class/base rate before production use.

Only a passing holdout writes a validated artifact. The final mapping is refit on all samples after the untouched holdout passes; the artifact records the holdout metrics and SHA-256 fingerprint of its input data.

## Important limits

- Synthetic unit-test data verifies the algorithm only. It is not production evidence.
- A passing calibration curve does not establish profitable trading or causal predictive power.
- Calibration must be monitored by market category and forecast horizon; drift requires disabling the artifact and retraining.
- Before Guardian Angel can consume this artifact, the API needs a trusted forecast ledger: every paper order must reference an immutable forecast ID, matching market/outcome/horizon, and a validated artifact version. Never accept a client-supplied confidence number as proof.
- Paper-order execution stays default-deny until that end-to-end binding is implemented and tested. Live execution remains disabled.

## Secret configuration

Set `JOKER_API_TOKEN` in the deployment platform's secret/environment-variable manager. Do not commit it, put it in Docker build args, or print it in CI logs. Set `ALLOW_INSECURE_DEV=false`. Generate a fresh token on the deployment host with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Store the output directly as the `JOKER_API_TOKEN` secret. Do not paste it into source files or a public issue.
