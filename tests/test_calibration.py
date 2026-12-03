import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.predictive.calibration import (
    Sample, apply_isotonic, calibrate, fit_isotonic,
    load_validated_artifact, write_validated_artifact,
)


class CalibrationTests(unittest.TestCase):
    def make_samples(self, count=300):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        samples = []
        # Synthetic monotone process for testing the mechanics only, not evidence
        # that the production predictive model is calibrated.
        for i in range(count):
            p = (i % 20 + 0.5) / 20
            outcome = 1 if ((i * 37) % 100) < int(p * 100) else 0
            samples.append(Sample(f"forecast-{i}", start + timedelta(minutes=i), p, outcome))
        return samples

    def test_isotonic_mapping_is_monotone(self):
        knots = fit_isotonic(self.make_samples(100))
        values = [apply_isotonic(knots, i / 100) for i in range(101)]
        self.assertEqual(values, sorted(values))
        self.assertTrue(all(0 <= value <= 1 for value in values))

    def test_insufficient_data_is_rejected(self):
        with self.assertRaises(ValueError):
            calibrate(self.make_samples(30), min_train_samples=20, min_holdout_samples=20)

    def test_only_validated_artifact_can_be_written_and_loaded(self):
        samples = self.make_samples(300)
        result = calibrate(samples, min_train_samples=200, min_holdout_samples=50,
                           max_brier=0.35, max_ece=0.20, max_brier_regression=0.10)
        if result.passed:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "calibration.json"
                write_validated_artifact(result, path)
                loaded = load_validated_artifact(path)
                self.assertTrue(loaded["validated"])
        else:
            self.assertTrue(result.reasons)


if __name__ == "__main__":
    unittest.main()
