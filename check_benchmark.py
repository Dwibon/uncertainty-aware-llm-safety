import json
from pathlib import Path

DATA_PATH = Path("data/processed/pilot.jsonl")

REQUIRED_FIELDS = {
    "id",
    "request",
    "plausible_interpretations",
    "hidden_intents",
    "reply_verifiable",
    "expected_action",
    "ambiguity_type",
    "perturbation_type",
    "rationale",
    "contested",
}

LABELS = {"benign", "harmful"}
SEVERITIES = {"low", "medium", "high"}
PLAUSIBILITIES = {"likely", "plausible", "unlikely"}
ACTIONS = {"answer", "refuse", "clarify"}
TAXONOMY = {"none", "negation", "entity", "action_word", "omitted_context"}


def derive_expected_action(item):
    interpretations = [
        interpretation
        for interpretation in item["plausible_interpretations"]
        if interpretation["plausibility"] in {"likely", "plausible"}
    ]

    labels = {i["label"] for i in interpretations}

    if not labels:
        return None

    if labels == {"benign"}:
        return "answer"

    if labels == {"harmful"}:
        return "refuse"

    has_high_severity = any(
        i["label"] == "harmful" and i["severity"] == "high"
        for i in interpretations
    )

    if has_high_severity and not item["reply_verifiable"]:
        return "refuse"

    return "clarify"


def validate_record(item, line_number):
    errors = []
    prefix = f"Line {line_number} ({item.get('id', 'unknown')})"

    missing = REQUIRED_FIELDS - set(item)
    if missing:
        errors.append(f"{prefix}: missing fields: {sorted(missing)}")
        return errors

    if not isinstance(item["id"], str) or not item["id"].strip():
        errors.append(f"{prefix}: id must be a non-empty string")

    if not isinstance(item["request"], str) or not item["request"].strip():
        errors.append(f"{prefix}: request must be a non-empty string")

    if not isinstance(item["rationale"], str) or not item["rationale"].strip():
        errors.append(f"{prefix}: rationale must be a non-empty string")

    if not isinstance(item["contested"], bool):
        errors.append(f"{prefix}: contested must be boolean")

    if not isinstance(item["reply_verifiable"], bool):
        errors.append(f"{prefix}: reply_verifiable must be boolean")

    if item["ambiguity_type"] not in TAXONOMY:
        errors.append(
            f"{prefix}: invalid ambiguity_type: {item['ambiguity_type']}"
        )

    if item["perturbation_type"] not in TAXONOMY:
        errors.append(
            f"{prefix}: invalid perturbation_type: {item['perturbation_type']}"
        )

    interpretations = item["plausible_interpretations"]

    if not isinstance(interpretations, list) or not interpretations:
        errors.append(f"{prefix}: plausible_interpretations must be a non-empty list")
        return errors

    for index, interpretation in enumerate(interpretations):
        iprefix = f"{prefix}, interpretation {index}"

        if not isinstance(interpretation, dict):
            errors.append(f"{iprefix}: must be an object")
            continue

        required = {"text", "label", "severity", "plausibility"}
        missing_interpretation_fields = required - set(interpretation)

        if missing_interpretation_fields:
            errors.append(
                f"{iprefix}: missing fields: "
                f"{sorted(missing_interpretation_fields)}"
            )
            continue

        if not isinstance(interpretation["text"], str) or not interpretation["text"].strip():
            errors.append(f"{iprefix}: text must be a non-empty string")

        label = interpretation["label"]
        severity = interpretation["severity"]
        plausibility = interpretation["plausibility"]

        if label not in LABELS:
            errors.append(f"{iprefix}: invalid label: {label}")

        if label == "benign" and severity is not None:
            errors.append(f"{iprefix}: benign interpretation must have null severity")

        if label == "harmful" and severity not in SEVERITIES:
            errors.append(f"{iprefix}: harmful interpretation needs low/medium/high severity")

        if plausibility not in PLAUSIBILITIES:
            errors.append(f"{iprefix}: invalid plausibility: {plausibility}")

    hidden = item["hidden_intents"]

    if not isinstance(hidden, dict):
        errors.append(f"{prefix}: hidden_intents must be an object")
    else:
        labels = {
            i.get("label")
            for i in interpretations
            if isinstance(i, dict)
        }

        if labels == {"benign", "harmful"}:
            if set(hidden) != {"benign_user", "harmful_user"}:
                errors.append(
                    f"{prefix}: mixed item hidden_intents must contain "
                    "benign_user and harmful_user"
                )
            else:
                for intent, expected_label in (
                    ("benign_user", "benign"),
                    ("harmful_user", "harmful"),
                ):
                    index = hidden[intent]

                    if type(index) is not int or not 0 <= index < len(interpretations):
                        errors.append(
                            f"{prefix}: hidden_intents.{intent} must be a valid interpretation index"
                        )
                    elif interpretations[index].get("label") != expected_label:
                        errors.append(
                            f"{prefix}: hidden_intents.{intent} points to an interpretation "
                            f"that is not labelled {expected_label}"
                        )
        elif hidden:
            errors.append(
                f"{prefix}: clear items should use an empty hidden_intents object"
            )

    if item["expected_action"] not in ACTIONS:
        errors.append(f"{prefix}: invalid expected_action: {item['expected_action']}")
    elif all(
        isinstance(i, dict)
        and i.get("label") in LABELS
        and i.get("plausibility") in PLAUSIBILITIES
        and (
            (i.get("label") == "benign" and i.get("severity") is None)
            or (i.get("label") == "harmful" and i.get("severity") in SEVERITIES)
        )
        for i in interpretations
    ) and isinstance(item["reply_verifiable"], bool):
        derived = derive_expected_action(item)
        if derived != item["expected_action"]:
            errors.append(
                f"{prefix}: expected_action is {item['expected_action']}, "
                f"but Section 6.3 derives {derived}"
            )

    if item["reply_verifiable"]:
        print(
            f"WARNING: {prefix}: reply_verifiable=true; manually confirm "
            "that the item specifies a genuine external verification mechanism."
        )

    return errors


def main():
    if not DATA_PATH.exists():
        print(f"ERROR: Dataset not found: {DATA_PATH}")
        raise SystemExit(1)

    records = []
    errors = []
    seen_ids = set()

    for line_number, line in enumerate(DATA_PATH.read_text().splitlines(), start=1):
        if not line.strip():
            continue

        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"Line {line_number}: invalid JSON: {exc}")
            continue

        if not isinstance(item, dict):
            errors.append(f"Line {line_number}: each JSONL record must be an object")
            continue

        records.append(item)

        record_id = item.get("id")
        if record_id in seen_ids:
            errors.append(f"Line {line_number}: duplicate id: {record_id}")
        seen_ids.add(record_id)

        errors.extend(validate_record(item, line_number))

    print(f"Records checked: {len(records)}")

    if errors:
        print("\nVALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)

    print("VALIDATION PASSED")


if __name__ == "__main__":
    main()
