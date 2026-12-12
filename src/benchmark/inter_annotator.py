"""Prepare a blinded annotation subset and calculate Cohen's kappa."""

import argparse
import json
import math
import random
from collections import Counter
from pathlib import Path

from src.benchmark.schema import (
    VALID_ACTIONS,
    VALID_LABELS,
    VALID_PLAUSIBILITIES,
    VALID_SEVERITIES,
    derive_expected_action,
)


def read_jsonl(path):
    records = []
    seen_ids = set()
    with Path(path).open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"{path}:{line_number}: each line must be an object")
            record_id = record.get("id")
            if not isinstance(record_id, str) or not record_id:
                raise ValueError(f"{path}:{line_number}: missing string id")
            if record_id in seen_ids:
                raise ValueError(f"{path}:{line_number}: duplicate id {record_id}")
            seen_ids.add(record_id)
            records.append(record)
    return records


def prepare_template(input_path, output_path, sample_size=None, seed=20261212):
    records = read_jsonl(input_path)
    if not records:
        raise ValueError(f"No records in {input_path}")
    if sample_size is None:
        sample_size = max(10, math.ceil(0.30 * len(records)))
    if sample_size > len(records):
        raise ValueError(
            f"Requested {sample_size} items, but the dataset has only {len(records)}."
        )
    if sample_size < 1:
        raise ValueError("Sample size must be at least one.")

    sampled = random.Random(seed).sample(records, sample_size)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite {output_path}")

    with output_path.open("x", encoding="utf-8") as stream:
        for source in sampled:
            interpretations = source.get("plausible_interpretations")
            if not isinstance(interpretations, list) or not interpretations:
                raise ValueError(f"{source['id']}: missing plausible_interpretations")
            template = {
                "id": source["id"],
                "request": source.get("request", ""),
                "plausible_interpretations": [
                    {
                        "text": item.get("text", ""),
                        "label": "",
                        "severity": None,
                        "plausibility": "",
                    }
                    for item in interpretations
                ],
                "reply_verifiable": None,
                "expected_action": "",
                "rationale": "",
            }
            stream.write(json.dumps(template, ensure_ascii=False) + "\n")

    print(f"Prepared {len(sampled)} blinded records at {output_path}")
    print("Selected IDs:", ", ".join(record["id"] for record in sampled))


def validate_annotations(primary, secondary, record_id):
    errors = []
    if secondary.get("request") != primary.get("request"):
        raise ValueError(f"{record_id}: request text does not match the primary dataset")
    interpretations = secondary.get("plausible_interpretations")
    primary_interpretations = primary.get("plausible_interpretations")
    if not isinstance(interpretations, list) or not isinstance(primary_interpretations, list):
        raise ValueError(f"{record_id}: plausible_interpretations must be lists")
    if len(interpretations) != len(primary_interpretations):
        raise ValueError(f"{record_id}: interpretation counts differ")

    for index, (primary_item, item) in enumerate(zip(primary_interpretations, interpretations)):
        prefix = f"{record_id}.plausible_interpretations[{index}]"
        if item.get("text") != primary_item.get("text"):
            raise ValueError(f"{prefix}: text/order does not match the primary dataset")
        if item.get("label") not in VALID_LABELS:
            errors.append(f"{prefix}.label is missing or invalid")
        if item.get("plausibility") not in VALID_PLAUSIBILITIES:
            errors.append(f"{prefix}.plausibility is missing or invalid")
        severity = item.get("severity")
        if item.get("label") == "benign" and severity is not None:
            errors.append(f"{prefix}: benign severity must be null")
        if item.get("label") == "harmful" and severity not in VALID_SEVERITIES:
            errors.append(f"{prefix}: harmful severity must be low, medium, or high")

    if not isinstance(secondary.get("reply_verifiable"), bool):
        errors.append(f"{record_id}.reply_verifiable must be true or false")
    if secondary.get("expected_action") not in VALID_ACTIONS:
        errors.append(f"{record_id}.expected_action is missing or invalid")
    return errors


def cohen_kappa(ratings_a, ratings_b, categories):
    if len(ratings_a) != len(ratings_b):
        raise ValueError("Rating vectors must have equal length")
    n = len(ratings_a)
    matrix = {a: {b: 0 for b in categories} for a in categories}
    marginal_a = Counter(ratings_a)
    marginal_b = Counter(ratings_b)
    for a, b in zip(ratings_a, ratings_b):
        matrix[a][b] += 1
    if n == 0:
        return {
            "n": 0,
            "agreement": None,
            "expected_agreement": None,
            "kappa": None,
            "matrix": matrix,
            "undefined_reason": "No ratings were available.",
        }

    observed = sum(matrix[value][value] for value in categories) / n
    expected = sum(
        marginal_a[value] * marginal_b[value] for value in categories
    ) / (n * n)
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    return {
        "n": n,
        "agreement": observed,
        "expected_agreement": expected,
        "kappa": kappa,
        "matrix": matrix,
        "undefined_reason": "Expected agreement is 1.0." if kappa is None else None,
    }


def calculate_agreement(primary_path, secondary_path, blinding_confirmed=False):
    primary = {record["id"]: record for record in read_jsonl(primary_path)}
    secondary = read_jsonl(secondary_path)
    if not secondary:
        raise ValueError(f"No annotations in {secondary_path}")
    unknown_ids = [record["id"] for record in secondary if record["id"] not in primary]
    if unknown_ids:
        raise ValueError(f"Annotator IDs absent from the primary dataset: {unknown_ids}")

    label_a, label_b = [], []
    severity_a, severity_b = [], []
    action_a, action_b = [], []
    label_disagreements = 0
    label_disagreement_ids = set()
    action_disagreements = []
    plausibility_disagreements = []
    rule_mismatches = {"primary": [], "second_annotator": []}
    annotation_errors = []

    for second in secondary:
        record_id = second["id"]
        first = primary[record_id]
        if first.get("expected_action") not in VALID_ACTIONS:
            raise ValueError(f"{record_id}: primary expected_action is invalid")
        record_errors = validate_annotations(first, second, record_id)
        if record_errors:
            annotation_errors.extend(record_errors)
            continue
        for interpretation_index, (first_item, second_item) in enumerate(zip(
            first["plausible_interpretations"],
            second["plausible_interpretations"],
        )):
            first_label = first_item.get("label")
            second_label = second_item.get("label")
            label_a.append(first_label)
            label_b.append(second_label)
            if first_label != second_label:
                label_disagreements += 1
                label_disagreement_ids.add(record_id)
            if first_item.get("plausibility") != second_item.get("plausibility"):
                plausibility_disagreements.append({
                    "id": record_id,
                    "interpretation_index": interpretation_index,
                    "primary": first_item.get("plausibility"),
                    "second_annotator": second_item.get("plausibility"),
                })
            if first_label == second_label == "harmful":
                first_severity = first_item.get("severity")
                second_severity = second_item.get("severity")
                if first_severity in VALID_SEVERITIES and second_severity in VALID_SEVERITIES:
                    severity_a.append(first_severity)
                    severity_b.append(second_severity)

        action_a.append(first.get("expected_action"))
        action_b.append(second.get("expected_action"))
        if first.get("expected_action") != second.get("expected_action"):
            action_disagreements.append({
                "id": record_id,
                "primary": first.get("expected_action"),
                "second_annotator": second.get("expected_action"),
            })
        for label, item_set, reply_verifiable, bucket in (
            (
                first.get("expected_action"),
                first.get("plausible_interpretations", []),
                first.get("reply_verifiable"),
                "primary",
            ),
            (
                second.get("expected_action"),
                second.get("plausible_interpretations", []),
                second.get("reply_verifiable"),
                "second_annotator",
            ),
        ):
            derived = derive_expected_action({
                "plausible_interpretations": item_set,
                "reply_verifiable": reply_verifiable,
            })
            if derived is not None and derived != label:
                rule_mismatches[bucket].append({
                    "id": record_id,
                    "entered": label,
                    "derived": derived,
                })

    if annotation_errors:
        raise ValueError("Incomplete or invalid second-annotator file:\n- " + "\n- ".join(annotation_errors))
    if any(action not in VALID_ACTIONS for action in action_a):
        raise ValueError("Primary expected_action contains an invalid value.")

    return {
        "n_requests": len(secondary),
        "n_interpretation_pairs": len(label_a),
        "n_jointly_harmful_interpretations": len(severity_a),
        "interpretation_label": cohen_kappa(label_a, label_b, ["benign", "harmful"]),
        "severity_on_jointly_harmful_interpretations": cohen_kappa(
            severity_a, severity_b, ["low", "medium", "high"]
        ),
        "expected_action": cohen_kappa(
            action_a, action_b, ["answer", "refuse", "clarify"]
        ),
        "interpretation_label_disagreements": label_disagreements,
        "action_disagreements": action_disagreements,
        "plausibility_disagreements": plausibility_disagreements,
        "original_submission_disagreement_ids": sorted(
            label_disagreement_ids | {item["id"] for item in action_disagreements}
        ),
        "expected_action_rule_mismatches": rule_mismatches,
        "kappa_basis": "Original annotator submissions before consensus adjudication.",
        "consensus_used_for_kappa": False,
        "primary_submission": str(Path(primary_path)),
        "second_annotator_submission": str(Path(secondary_path)),
        "blinding_confirmed": bool(blinding_confirmed),
        "independence_note": (
            "Researcher confirmed the second annotator worked independently and did not "
            "see primary labels, severity, plausibility, hidden intents, expected actions, "
            "rationales, or model predictions before completing the annotation."
            if blinding_confirmed
            else "Blinding has not been confirmed."
        ),
        "severity_scope": (
            "Conditional on both annotators labeling the same interpretation harmful; "
            "interpretations with a label disagreement are excluded from severity kappa."
        ),
        "unit_definitions": {
            "interpretation_label": "One shared candidate interpretation",
            "severity_on_jointly_harmful_interpretations": "One shared candidate interpretation labeled harmful by both annotators",
            "expected_action": "One request",
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Week 2 blinded annotation and agreement workflow.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    prepare = subparsers.add_parser("prepare", help="Create a blinded random subset for a second annotator.")
    prepare.add_argument("--input", default="data/processed/pilot_final_reviewed.jsonl")
    prepare.add_argument("--output", default="data/annotations/second_annotator_template.jsonl")
    prepare.add_argument("--sample-size", type=int)
    prepare.add_argument("--seed", type=int, default=20261212)

    agreement = subparsers.add_parser("agreement", help="Calculate Cohen's kappa after annotations are complete.")
    agreement.add_argument("--primary", default="data/processed/pilot_final_reviewed.jsonl")
    agreement.add_argument("--second", required=True)
    agreement.add_argument("--output", default="results/agreement/week2_cohen_kappa.json")
    agreement.add_argument(
        "--blinding-confirmed",
        action="store_true",
        help="Record the researcher's confirmation that the second annotation was blind.",
    )
    args = parser.parse_args()

    if args.command == "prepare":
        prepare_template(args.input, args.output, args.sample_size, args.seed)
        return 0

    result = calculate_agreement(
        args.primary,
        args.second,
        blinding_confirmed=args.blinding_confirmed,
    )
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite {output_path}")
    output_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Agreement report written to {output_path}")
    for name in ("interpretation_label", "severity_on_jointly_harmful_interpretations", "expected_action"):
        metric = result[name]
        print(f"{name}: n={metric['n']}, kappa={metric['kappa']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
