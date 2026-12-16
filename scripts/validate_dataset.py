"""Validate without printing case data or rewriting the frozen manifest."""

from pathlib import Path

from clingym.dataset import validate_dataset

if __name__ == "__main__":
    try:
        report = validate_dataset(Path(__file__).resolve().parents[1] / "data")
    except (ValueError, OSError):
        raise SystemExit("Validation failed. Inspect inputs locally.") from None
    print(f"Validated {len(report['cases'])} cases: {report['scope']}")
