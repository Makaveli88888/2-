"""Offline probability calibration with a chronological holdout.

This module deliberately does not claim that a model is calibrated merely because
an artifact exists. The artifact is emitted only after the holdout gates pass.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Sample:
    forecast_id: str
    timestamp: datetime
    raw_probability: float
    outcome: int


@dataclass(frozen=True)
class CalibrationResult:
    artifact: dict
    passed: bool
    reasons: tuple[str, ...]


def _validate_sample(sample: Sample) -> None:
    if not sample.forecast_id:
        raise ValueError("forecast_id is required")
    if not math.isfinite(sample.raw_probability) or not 0 <= sample.raw_probability <= 1:
        raise ValueError("raw_probability must be finite and in [0, 1]")
    if sample.outcome not in (0, 1):
        raise ValueError("outcome must be 0 or 1")
    if sample.timestamp.tzinfo is None:
        raise ValueError("timestamp must include a timezone")


def load_csv(path: str | Path) -> list[Sample]:
    samples: list[Sample] = []
    seen: set[str] = set()
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"forecast_id", "timestamp", "raw_probability", "outcome"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError("CSV requires forecast_id,timestamp,raw_probability,outcome columns")
        for row in reader:
            forecast_id = (row["forecast_id"] or "").strip()
            if forecast_id in seen:
                raise ValueError(f"duplicate forecast_id: {forecast_id}")
            seen.add(forecast_id)
            sample = Sample(
                forecast_id=forecast_id,
                timestamp=datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")),
                raw_probability=float(row["raw_probability"]),
                outcome=int(row["outcome"]),
            )
            _validate_sample(sample)
            samples.append(sample)
    samples.sort(key=lambda item: item.timestamp)
    return samples


def fit_isotonic(samples: Iterable[Sample]) -> list[dict[str, float]]:
    """Pool-adjacent-violators fit; returns monotone (upper_x, empirical_y) knots."""
    ordered = sorted(samples, key=lambda item: item.raw_probability)
    if not ordered:
        raise ValueError("cannot fit calibration with no samples")
    blocks: list[dict[str, float]] = []
    for sample in ordered:
        x = sample.raw_probability
        if blocks and x == blocks[-1]["upper_x"]:
            block = blocks[-1]
            block["sum_y"] += sample.outcome
            block["count"] += 1
            block["mean_y"] = block["sum_y"] / block["count"]
        else:
            blocks.append({"upper_x": x, "sum_y": float(sample.outcome),
                           "count": 1.0, "mean_y": float(sample.outcome)})
        while len(blocks) >= 2 and blocks[-2]["mean_y"] > blocks[-1]["mean_y"]:
            right = blocks.pop()
            left = blocks.pop()
            count = left["count"] + right["count"]
            total = left["sum_y"] + right["sum_y"]
            blocks.append({"upper_x": right["upper_x"], "sum_y": total,
                           "count": count, "mean_y": total / count})
    # Ensure interpolation covers the full [0, 1] input interval.
    knots = [{"x": 0.0, "y": blocks[0]["mean_y"]}]
    knots.extend({"x": block["upper_x"], "y": block["mean_y"]} for block in blocks)
    if knots[-1]["x"] < 1.0:
        knots.append({"x": 1.0, "y": blocks[-1]["mean_y"]})
    compact: list[dict[str, float]] = []
    for knot in knots:
        if compact and knot["x"] == compact[-1]["x"]:
            compact[-1] = knot
        else:
            compact.append(knot)
    return compact


def apply_isotonic(knots: list[dict[str, float]], probability: float) -> float:
    if not math.isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError("probability must be finite and in [0, 1]")
    if not knots:
        raise ValueError("calibration knots are empty")
    if probability <= knots[0]["x"]:
        return knots[0]["y"]
    for left, right in zip(knots, knots[1:]):
        if probability <= right["x"]:
            width = right["x"] - left["x"]
            if width <= 0:
                return right["y"]
            fraction = (probability - left["x"]) / width
            return min(1.0, max(0.0, left["y"] + fraction * (right["y"] - left["y"])))
    return knots[-1]["y"]


def _metrics(samples: list[Sample], predictions: list[float], bins: int = 10) -> dict:
    count = len(samples)
    brier = sum((p - s.outcome) ** 2 for s, p in zip(samples, predictions)) / count
    ece = 0.0
    bin_rows = []
    for index in range(bins):
        low, high = index / bins, (index + 1) / bins
        members = [(s, p) for s, p in zip(samples, predictions)
                   if low <= p < high or (index == bins - 1 and p == 1.0)]
        if not members:
            continue
        mean_p = sum(p for _, p in members) / len(members)
        observed = sum(s.outcome for s, _ in members) / len(members)
        ece += len(members) / count * abs(mean_p - observed)
        bin_rows.append({"lower": low, "upper": high, "count": len(members),
                         "mean_probability": mean_p, "observed_frequency": observed})
    return {"brier_score": brier, "expected_calibration_error": ece,
            "sample_count": count, "bins": bin_rows}


def calibrate(
    samples: list[Sample], *, min_train_samples: int = 500,
    min_holdout_samples: int = 200, max_brier: float = 0.22,
    max_ece: float = 0.05, max_brier_regression: float = 0.005,
) -> CalibrationResult:
    if len(samples) < min_train_samples + min_holdout_samples:
        raise ValueError("insufficient labelled samples for chronological train/holdout")
    ids: set[str] = set()
    for sample in samples:
        _validate_sample(sample)
        if sample.forecast_id in ids:
            raise ValueError("forecast_id values must be unique")
        ids.add(sample.forecast_id)
    ordered = sorted(samples, key=lambda item: item.timestamp)
    split = int(len(ordered) * 0.8)
    train, holdout = ordered[:split], ordered[split:]
    if len(train) < min_train_samples or len(holdout) < min_holdout_samples:
        raise ValueError("chronological split does not meet minimum sample counts")

    holdout_raw = [s.raw_probability for s in holdout]
    holdout_calibrator = fit_isotonic(train)
    holdout_calibrated = [apply_isotonic(holdout_calibrator, p) for p in holdout_raw]
    raw_metrics = _metrics(holdout, holdout_raw)
    calibrated_metrics = _metrics(holdout, holdout_calibrated)
    reasons = []
    if calibrated_metrics["brier_score"] > max_brier:
        reasons.append("holdout Brier score exceeds configured maximum")
    if calibrated_metrics["expected_calibration_error"] > max_ece:
        reasons.append("holdout ECE exceeds configured maximum")
    if calibrated_metrics["brier_score"] > raw_metrics["brier_score"] + max_brier_regression:
        reasons.append("calibration worsens holdout Brier score beyond allowed tolerance")

    # Final deployment mapping is refit on all data only after the untouched
    # chronological holdout has passed the acceptance gates above.
    final_knots = fit_isotonic(ordered)
    fingerprint_payload = "\n".join(
        f"{s.forecast_id},{s.timestamp.isoformat()},{s.raw_probability:.12g},{s.outcome}"
        for s in ordered
    ).encode("utf-8")
    artifact = {
        "schema_version": 1,
        "model_id": "joker-isotonic-calibration-v1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "validated": not reasons,
        "fit_sample_count": len(ordered),
        "holdout_sample_count": len(holdout),
        "holdout_start": holdout[0].timestamp.isoformat(),
        "holdout_end": holdout[-1].timestamp.isoformat(),
        "data_sha256": hashlib.sha256(fingerprint_payload).hexdigest(),
        "acceptance_gates": {"max_brier": max_brier, "max_ece": max_ece,
                             "max_brier_regression": max_brier_regression,
                             "min_train_samples": min_train_samples,
                             "min_holdout_samples": min_holdout_samples},
        "holdout_metrics": {"raw": raw_metrics, "calibrated": calibrated_metrics},
        "knots": final_knots,
    }
    return CalibrationResult(artifact=artifact, passed=not reasons, reasons=tuple(reasons))


def write_validated_artifact(result: CalibrationResult, output_path: str | Path) -> None:
    if not result.passed or not result.artifact.get("validated"):
        raise ValueError("refusing to write an unvalidated calibration artifact")
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(json.dumps(result.artifact, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(destination)


def load_validated_artifact(path: str | Path) -> dict:
    artifact = json.loads(Path(path).read_text(encoding="utf-8"))
    if artifact.get("schema_version") != 1 or artifact.get("validated") is not True:
        raise ValueError("calibration artifact is absent, unsupported, or not validated")
    knots = artifact.get("knots")
    if not isinstance(knots, list) or len(knots) < 2:
        raise ValueError("calibration artifact has invalid knots")
    previous_x = -1.0
    previous_y = -1.0
    for knot in knots:
        x, y = float(knot["x"]), float(knot["y"])
        if not (0 <= x <= 1 and 0 <= y <= 1 and x >= previous_x and y >= previous_y):
            raise ValueError("calibration artifact knots are not monotone and bounded")
        previous_x, previous_y = x, y
    return artifact
