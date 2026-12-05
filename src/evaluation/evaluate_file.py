import argparse
import json
from pathlib import Path

from src.evaluation.evaluate import load_results, calculate_metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    records = load_results(args.input)
    metrics = calculate_metrics(records)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print("\n========== BASELINE V2 ==========")
    print(f"Cases: {metrics['n']}")
    print(f"Correct: {metrics['correct']}")
    print(f"Incorrect: {metrics['incorrect']}")
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"Decision error: {metrics['decision_error_rate']:.4f}")
    print(f"Macro F1: {metrics['macro_f1']:.4f}")

    print("\nConfusion matrix (expected rows, predicted columns):")
    print(json.dumps(metrics["confusion_matrix"], indent=2))

    print(f"\nSaved metrics: {output}")


if __name__ == "__main__":
    main()
