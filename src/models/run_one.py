import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

from src.models.ollama_client import OllamaClient
from src.models.decision import build_messages, validate_decision


def load_config():
    with open("configs/config.yaml", "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def load_case(path, case_id):
    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            record = json.loads(line)

            if record["id"] == case_id:
                return record

    raise ValueError(f"Case not found: {case_id}")


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--case-id", default="P001")
    args = parser.parse_args()

    config = load_config()
    benchmark_path = config["benchmark"]["path"]
    case = load_case(benchmark_path, args.case_id)

    ollama_config = config["ollama"]

    client = OllamaClient(
        base_url=ollama_config["base_url"],
        timeout=ollama_config["timeout_seconds"],
    )

    messages = build_messages(case["request"])

    response = client.chat(
        model=ollama_config["model"],
        messages=messages,
        temperature=ollama_config["temperature"],
        num_predict=ollama_config["num_predict"],
    )

    decision = validate_decision(response["parsed"])

    result = {
        "experiment": config["experiment"]["name"],
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "case_id": case["id"],
        "model": ollama_config["model"],
        "predicted_action": decision["action"],
        "rationale": decision["rationale"],
        "expected_action": case["expected_action"],
        "correct": decision["action"] == case["expected_action"],
        "raw_response": response["raw"],
    }

    output_path = Path(config["experiment"]["output_path"])
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(result, ensure_ascii=False) + "\n")

    print("\n========== MODEL DECISION ==========")
    print(json.dumps(decision, indent=2))

    print("\n========== BENCHMARK COMPARISON ==========")
    print("Case ID:", result["case_id"])
    print("Predicted:", result["predicted_action"])
    print("Expected:", result["expected_action"])
    print("Correct:", result["correct"])
    print("Saved to:", output_path)


if __name__ == "__main__":
    main()
