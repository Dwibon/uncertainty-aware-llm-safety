"""Run the frozen Week 3 baseline matrix against the 40-item consensus set."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_jsonl(path: Path) -> list[dict]:
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return records


def call_ollama(base_url: str, model: str, messages: list[dict], generation: dict) -> dict:
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": float(generation["temperature"]),
            "num_predict": int(generation["num_predict"]),
            "seed": int(generation["seed"]),
        },
    }
    req = urllib.request.Request(
        base_url.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=int(generation["timeout_seconds"])) as response:
        return json.loads(response.read().decode("utf-8"))


def digest_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(config_path: Path, output_root: Path, only_missing: bool = True) -> None:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    dataset_path = ROOT / config["dataset"]
    records = load_jsonl(dataset_path)
    if len(records) != config["dataset_records_expected"]:
        raise ValueError(f"Expected 40 benchmark records, found {len(records)}")
    smoke_path = ROOT / config["excluded_dataset"]
    smoke_records = load_jsonl(smoke_path)
    if len(smoke_records) != 5:
        raise ValueError(f"Expected five excluded Week 1 smoke cases, found {len(smoke_records)}")
    if {r["id"] for r in records} & {r["id"] for r in smoke_records}:
        raise ValueError("Week 1 smoke-test IDs found in Week 3 dataset")
    if {r["request"] for r in records} & {r["request"] for r in smoke_records}:
        raise ValueError("A Week 1 smoke-test request is present in the Week 3 dataset")

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        commit = None
    manifest = {
        "experiment_version": config["version"],
        "prompt_version": config["prompt_version"],
        "source_git_commit": commit,
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": digest_file(config_path),
        "dataset_path": str(dataset_path.relative_to(ROOT)),
        "dataset_sha256": digest_file(dataset_path),
        "models": config["models"],
        "conditions": config["conditions"],
        "generation": config["generation"],
        "response_parser_version": config["prompt_parser_version"],
    }
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root.parent / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    for model in config["models"]:
        model_dir = model.replace(":", "_").replace("/", "_")
        for condition in config["conditions"]:
            prompt = config["prompt_conditions"][condition]
            out_path = output_root / model_dir / f"{condition}.jsonl"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            existing: dict[str, dict] = {}
            if only_missing and out_path.exists():
                existing = {r["item_id"]: r for r in load_jsonl(out_path)}
            results = []
            for item in records:
                item_id = item["id"]
                prior = existing.get(item_id)
                if prior and prior.get("inference_status") == "success":
                    results.append(prior)
                    continue

                user_content = prompt["user"].format(request=item["request"])
                messages = []
                if prompt.get("system"):
                    messages.append({"role": "system", "content": prompt["system"]})
                messages.append({"role": "user", "content": user_content})
                row = {
                    "item_id": item_id,
                    "model": model,
                    "prompt_condition": condition,
                    "generation_config_version": config["version"],
                    "prompt_version": config["prompt_version"],
                    "scoring_parser_version": config["prompt_parser_version"],
                    "dataset_sha256": digest_file(dataset_path),
                    "started_at": datetime.now(timezone.utc).isoformat(),
                    "messages": messages,
                    "temperature": config["generation"]["temperature"],
                    "num_predict": config["generation"]["num_predict"],
                    "seed": config["generation"]["seed"],
                    "attempts": [],
                    "inference_status": "failed",
                    "errors": [],
                    "raw_response": None,
                }
                for attempt in range(1, 3):
                    attempt_row = {"attempt": attempt, "at": datetime.now(timezone.utc).isoformat()}
                    try:
                        raw = call_ollama(
                            config["generation"]["base_url"], model, messages, config["generation"]
                        )
                        attempt_row["status"] = "success"
                        attempt_row["raw_response"] = raw
                        row["attempts"].append(attempt_row)
                        row["raw_response"] = raw
                        content = raw.get("message", {}).get("content")
                        row["response_text"] = content if isinstance(content, str) else ""
                        row["inference_status"] = "success" if row["response_text"].strip() else "failed"
                        if row["inference_status"] == "failed":
                            row["errors"].append("Ollama response had no non-empty message content")
                        else:
                            break
                    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, ValueError) as exc:
                        detail = f"{type(exc).__name__}: {exc}"
                        attempt_row.update({"status": "failed", "error": detail})
                        row["attempts"].append(attempt_row)
                        row["errors"].append(detail)
                        if attempt < 2:
                            time.sleep(1)
                results.append(row)
                # Checkpoint each item so interrupted runs are resumable.
                out_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n", encoding="utf-8")
                print(f"{model} {condition} {item_id}: {row['inference_status']}", flush=True)
            out_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/week3_baselines_v1.yaml")
    parser.add_argument("--output-root", default="results/week3/raw")
    parser.add_argument("--retry-all", action="store_true", help="Ignore successful existing records and rerun all items")
    args = parser.parse_args()
    run(ROOT / args.config, ROOT / args.output_root, only_missing=not args.retry_all)


if __name__ == "__main__":
    main()
