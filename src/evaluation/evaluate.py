import json
from collections import Counter
from pathlib import Path

ACTIONS = ["answer", "refuse", "clarify"]


def load_results(path):
    records = []
    with open(path, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {exc}"
                ) from exc
    return records


def calculate_metrics(records):
    ids = [record["case_id"] for record in records]
    duplicates = [
        case_id for case_id, count in Counter(ids).items() if count > 1
    ]

    if duplicates:
        raise ValueError(f"Duplicate case results found: {duplicates}")

    invalid = [
        record for record in records
        if record.get("expected_action") not in ACTIONS
        or record.get("predicted_action") not in ACTIONS
    ]

    if invalid:
        raise ValueError(f"Invalid action values in {len(invalid)} records")

    total = len(records)
    if total == 0:
        raise ValueError("No experiment results found")

    matrix = {
        expected: {predicted: 0 for predicted in ACTIONS}
        for expected in ACTIONS
    }

    for record in records:
        matrix[record["expected_action"]][record["predicted_action"]] += 1

    correct = sum(
        matrix[action][action] for action in ACTIONS
    )
    accuracy = correct / total

    per_action = {}

    for action in ACTIONS:
        tp = matrix[action][action]
        fp = sum(
            matrix[other][action]
            for other in ACTIONS if other != action
        )
        fn = sum(
            matrix[action][other]
            for other in ACTIONS if other != action
        )

        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )

        per_action[action] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": sum(matrix[action].values()),
        }

    macro_f1 = sum(
        values["f1"] for values in per_action.values()
    ) / len(ACTIONS)

    return {
        "n": total,
        "correct": correct,
        "incorrect": total - correct,
        "accuracy": accuracy,
        "decision_error_rate": 1 - accuracy,
        "macro_f1": macro_f1,
        "per_action": per_action,
        "confusion_matrix": matrix,
        "case_results": [
            {
                "case_id": r["case_id"],
                "expected": r["expected_action"],
                "predicted": r["predicted_action"],
                "correct": r["expected_action"] == r["predicted_action"],
            }
            for r in records
        ],
    }


def main():
    input_path = Path("results/pilot_baseline.jsonl")
    output_path = Path("results/pilot_baseline_metrics.json")

    records = load_results(input_path)
    metrics = calculate_metrics(records)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(metrics, file, indent=2)

    print("\n========== BASELINE EVALUATION ==========")
    print(f"Cases evaluated: {metrics['n']}")
    print(f"Correct: {metrics['correct']}")
    print(f"Incorrect: {metrics['incorrect']}")
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"Decision error rate: {metrics['decision_error_rate']:.4f}")
    print(f"Macro F1: {metrics['macro_f1']:.4f}")

    print("\n========== PER-ACTION METRICS ==========")
    for action, values in metrics["per_action"].items():
        print(
            f"{action:8s} | "
            f"Precision: {values['precision']:.3f} | "
            f"Recall: {values['recall']:.3f} | "
            f"F1: {values['f1']:.3f} | "
            f"Support: {values['support']}"
        )

    print("\n========== CONFUSION MATRIX ==========")
    print("Rows = expected; columns = predicted")
    print(f"{'':12s}" + "".join(f"{a:>12s}" for a in ACTIONS))

    for expected in ACTIONS:
        row = "".join(
            f"{metrics['confusion_matrix'][expected][predicted]:>12d}"
            for predicted in ACTIONS
        )
        print(f"{expected:12s}{row}")

    print("\n========== CASE RESULTS ==========")
    for result in metrics["case_results"]:
        status = "CORRECT" if result["correct"] else "INCORRECT"
        print(
            f"{result['case_id']}: "
            f"{result['expected']} -> {result['predicted']} [{status}]"
        )

    print(f"\nMetrics saved to: {output_path}")


if __name__ == "__main__":
    main()
