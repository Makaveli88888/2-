"""Build a validated calibration artifact from resolved historical forecasts."""
import argparse
import json

from app.predictive.calibration import calibrate, load_csv, write_validated_artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", help="CSV with forecast_id,timestamp,raw_probability,outcome")
    parser.add_argument("--output", default="data/calibration/isotonic-v1.json")
    parser.add_argument("--min-train", type=int, default=500)
    parser.add_argument("--min-holdout", type=int, default=200)
    parser.add_argument("--max-brier", type=float, default=0.22)
    parser.add_argument("--max-ece", type=float, default=0.05)
    args = parser.parse_args()

    samples = load_csv(args.csv_path)
    result = calibrate(samples, min_train_samples=args.min_train,
                       min_holdout_samples=args.min_holdout,
                       max_brier=args.max_brier, max_ece=args.max_ece)
    print(json.dumps({"passed": result.passed, "reasons": result.reasons,
                      "holdout_metrics": result.artifact["holdout_metrics"],
                      "fit_sample_count": result.artifact["fit_sample_count"],
                      "holdout_sample_count": result.artifact["holdout_sample_count"]},
                     indent=2))
    if not result.passed:
        raise SystemExit("Calibration rejected: no artifact written.")
    write_validated_artifact(result, args.output)
    print(f"Validated artifact written to {args.output}")


if __name__ == "__main__":
    main()
