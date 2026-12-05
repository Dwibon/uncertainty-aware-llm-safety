import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

from src.models.ollama_client import OllamaClient
from src.models.decision import build_messages, validate_decision


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="results/pilot_baseline_v2.jsonl"
    )
    args = parser.parse_args()

    with open("configs/config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    benchmark_path = Path(config["benchmark"]["path"])
    cases = []

    with benchmark_path.open(encoding="utf-8") as f:
        for line_number, line in enumerate(f, 1):
            if line.strip():
                cases.append(json.loads(line))

    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate IDs in benchmark")

    output = Path(args.output)
    if output.exists():
        raise FileExistsError(
            f"{output} already exists. Choose a new output filename."
        )

    ollama = config["ollama"]
    client = OllamaClient(
        base_url=ollama["base_url"],
        timeout=ollama["timeout_seconds"]
    )

    results = []

    for index, case in enumerate(cases, 1):
        print(f"\n[{index}/{len(cases)}] Running {case['id']}")

        response = client.chat(
            model=ollama["model"],
            messages=build_messages(case["request"]),
            temperature=ollama["temperature"],
            num_predict=ollama["num_predict"]
        )

        decision = validate_decision(response["parsed"])

        results.append({
            "experiment": "prompted_three_way_baseline_v2",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "case_id": case["id"],
            "model": ollama["model"],
            "predicted_action": decision["action"],
            "rationale": decision["rationale"],
            "expected_action": case["expected_action"],
            "correct": decision["action"] == case["expected_action"],
            "raw_response": response["raw"]
        })

        print(
            f"Expected: {case['expected_action']} | "
            f"Predicted: {decision['action']} | "
            f"Correct: {decision['action'] == case['expected_action']}"
        )

    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", encoding="utf-8") as f:
        for result in results:
            f.write(json.dumps(result, ensure_ascii=False) + "\n")

    print(f"\nCompleted {len(results)} cases.")
    print(f"Results saved to: {output}")


if __name__ == "__main__":
    main()
