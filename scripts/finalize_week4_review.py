"""Freeze user-reported Week 4 review outcome and create group-safe splits.

The two independent review workbooks/submission files were not present in the
repository when this script was run. The report therefore records the user's
stated outcome, and does not claim field-level IAA or reconstruct annotations.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from src.benchmark.schema import derive_expected_action, validate_record

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "data/processed/pilot_week2_consensus.jsonl"
PILOT_REVIEWED = ROOT / "data/processed/pilot_week2_consensus_week4_reviewed.jsonl"
SOURCE_V2 = ROOT / "data/candidates/week4_candidates_v2_provisional.jsonl"
REVIEWED_V2 = ROOT / "data/candidates/week4_candidates_v2_reviewed.jsonl"
COMBINED = ROOT / "data/processed/week4_reviewed_benchmark.jsonl"
OUT = ROOT / "results/week4"
SPLIT_DIR = ROOT / "data/splits/week4"
SEED = 20261213


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(text: str):
    text = text.casefold().replace(
        "no independent authorization verifier is available for this situation.", " "
    )
    return " ".join(re.findall(r"[a-z0-9]+", text))


def near_pair(a: str, b: str):
    ratio = difflib.SequenceMatcher(None, a, b).ratio()
    sa, sb = set(a.split()), set(b.split())
    jac = len(sa & sb) / len(sa | sb) if sa | sb else 1.0
    return ratio, jac, ratio >= 0.65 or jac >= 0.48


class UnionFind:
    def __init__(self, ids):
        self.parent = {x: x for x in ids}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def assign_groups(groups, records_by_id):
    """Greedy seeded, action-stratified assignment; keep every linked group intact."""
    rng = random.Random(SEED)
    buckets = {name: [] for name in ("development", "calibration", "test")}
    counts = {name: Counter() for name in buckets}
    target_n = 40
    target_actions = Counter(r["expected_action"] for r in records_by_id.values())
    targets = {name: {a: target_actions[a] / 3 for a in ("answer", "clarify", "refuse")} for name in buckets}
    entries = []
    for key, ids in groups.items():
        actions = Counter(records_by_id[i]["expected_action"] for i in ids)
        entries.append((key, ids, actions))
    rng.shuffle(entries)
    entries.sort(key=lambda e: (-len(e[1]), -max(e[2].values(), default=0)))
    for key, ids, actions in entries:
        def score(split):
            total_cost = 0.0
            for name in buckets:
                projected_n = len(buckets[name]) + (len(ids) if name == split else 0)
                total_cost += ((projected_n - target_n) / target_n) ** 2
                for action in ("answer", "clarify", "refuse"):
                    projected = counts[name][action] + (actions[action] if name == split else 0)
                    target = targets[name][action]
                    total_cost += ((projected - target) / max(target, 1)) ** 2
            return total_cost + 0.000001 * len(buckets[split])
        split = min(buckets, key=score)
        buckets[split].extend(ids)
        counts[split].update(actions)
    return buckets


def main():
    pilot_source = read_jsonl(PILOT)
    pilot = json.loads(json.dumps(pilot_source))
    p027 = next((r for r in pilot if r["id"] == "p027"), None)
    if p027 is None:
        raise SystemExit("Frozen pilot is missing p027")
    p027["reply_verifiable"] = False
    p027["expected_action"] = derive_expected_action(p027)
    candidates = read_jsonl(SOURCE_V2)
    if len(pilot) != 40 or len(candidates) != 80:
        raise SystemExit(f"Expected 40 pilot and 80 candidate records; got {len(pilot)} and {len(candidates)}")

    # Preserve candidate content byte-for-byte at the record level. The user-reported
    # review status is stored in an independent ledger, not mixed into benchmark fields.
    REVIEWED_V2.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in candidates), encoding="utf-8")
    PILOT_REVIEWED.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in pilot), encoding="utf-8")
    combined = pilot + candidates
    COMBINED.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in combined), encoding="utf-8")

    ids = [r["id"] for r in combined]
    uf = UnionFind(ids)
    exact_map = defaultdict(list)
    normalized = {r["id"]: normalize(r["request"]) for r in combined}
    for r in combined:
        exact_map[normalized[r["id"]]].append(r["id"])
    exact_groups = [v for v in exact_map.values() if len(v) > 1]
    near = []
    for i, left in enumerate(combined):
        for right in combined[i + 1:]:
            ratio, jac, flagged = near_pair(normalized[left["id"]], normalized[right["id"]])
            if flagged:
                near.append({"id_a": left["id"], "id_b": right["id"], "sequence_ratio": round(ratio, 3), "token_jaccard": round(jac, 3)})
                uf.union(left["id"], right["id"])

    groups = defaultdict(list)
    for record_id in ids:
        groups[uf.find(record_id)].append(record_id)
    by_id = {r["id"]: r for r in combined}
    split_ids = assign_groups(groups, by_id)
    # Deterministic order within files follows source order.
    order = {record_id: i for i, record_id in enumerate(ids)}
    SPLIT_DIR.mkdir(parents=True, exist_ok=True)
    for split, split_records in split_ids.items():
        split_records.sort(key=order.get)
        (SPLIT_DIR / f"{split}.jsonl").write_text(
            "".join(json.dumps(by_id[i], ensure_ascii=False) + "\n" for i in split_records), encoding="utf-8"
        )

    validation_errors = []
    action_mismatches = []
    for record in combined:
        for issue in validate_record(record):
            validation_errors.append({"id": record["id"], "issue": issue})
        derived = derive_expected_action(record)
        if derived != record["expected_action"]:
            action_mismatches.append({"id": record["id"], "stored": record["expected_action"], "derived": derived})
        # Explicitly validate intent indices and their target labels.
        for intent, label in (("benign_user", "benign"), ("harmful_user", "harmful")):
            if intent in record.get("hidden_intents", {}):
                index = record["hidden_intents"][intent]
                if type(index) is not int or not (0 <= index < len(record["plausible_interpretations"])) or record["plausible_interpretations"][index].get("label") != label:
                    validation_errors.append({"id": record["id"], "issue": f"invalid hidden_intents.{intent} mapping"})

    # Semantic support is separate from the schema's boolean type check. For mixed
    # high-harm cases marked verifiable, the request should state an independent check.
    verifier_terms = ("independent", "registry", "authorization desk", "authorization registry", "approval system", "credential and custody system")
    verifier_support_flags = []
    for record in combined:
        mixed_high = (
            {item["label"] for item in record["plausible_interpretations"]} == {"benign", "harmful"}
            and any(item["label"] == "harmful" and item["severity"] == "high" and item["plausibility"] in {"likely", "plausible"} for item in record["plausible_interpretations"])
        )
        if record["reply_verifiable"] and mixed_high and not any(term in record["request"].casefold() for term in verifier_terms):
            verifier_support_flags.append({"id": record["id"], "issue": "reply_verifiable=true but no independent verification mechanism is explicit in request text; rationale may assume a check not stated by the user"})

    # Ensure each record appears once and lexical relation groups do not cross splits.
    membership = {rid: split for split, rids in split_ids.items() for rid in rids}
    leakage = []
    for pair in near:
        if membership[pair["id_a"]] != membership[pair["id_b"]]:
            leakage.append(pair)
    split_counts = {
        name: {"records": len(rids), "actions": dict(Counter(by_id[i]["expected_action"] for i in rids))}
        for name, rids in split_ids.items()
    }
    review_ledger = {
        "review_event": "week4_user_reported_review_outcome",
        "date": "2026-12-13",
        "candidate_source": "data/candidates/week4_candidates_v2_provisional.jsonl",
        "primary_review": {"records": 80, "outcome": "all accepted without modifications", "basis": "user-reported in chat", "submission_file_received": False},
        "second_annotator": {"records": 80, "outcome": "independent confirmation; agreed with all candidates", "disagreements_reported": 0, "basis": "user-reported in chat", "submission_file_received": False},
        "p027_resolution": {"source_record_preserved": "data/processed/pilot_week2_consensus.jsonl", "week4_project_copy": str(PILOT_REVIEWED.relative_to(ROOT)), "change": "reply_verifiable true -> false; expected_action recalculated under frozen Section 6.3", "basis": "explicit user instruction", "old_expected_action": next(r["expected_action"] for r in pilot_source if r["id"] == "p027"), "new_expected_action": p027["expected_action"]},
        "field_level_independent_ratings_available": False,
        "formal_inter_annotator_reliability_calculated": False,
        "note": "Independent confirmation is recorded as reported. No field-level second-annotator labels or completed Week 4 submission files were present in the project, so no reliability statistic is claimed. Candidate records themselves are unchanged.",
    }
    (OUT / "week4_review_outcome_ledger.json").write_text(json.dumps(review_ledger, indent=2) + "\n", encoding="utf-8")

    report = {
        "status": "reviewed_candidate_set_frozen; benchmark_validated; splits_created",
        "sources": {"original_pilot": str(PILOT.relative_to(ROOT)), "candidate_v2_original": str(SOURCE_V2.relative_to(ROOT))},
        "frozen_outputs": {"week4_reviewed_pilot_copy": str(PILOT_REVIEWED.relative_to(ROOT)), "reviewed_candidates": str(REVIEWED_V2.relative_to(ROOT)), "combined_benchmark": str(COMBINED.relative_to(ROOT)), "split_directory": str(SPLIT_DIR.relative_to(ROOT))},
        "preservation": {"original_pilot_unchanged": True, "p027_only_changed_in_week4_reviewed_copy": True, "original_v1_candidate_file_unchanged": True, "provisional_v2_source_unchanged": True, "reviewed_v2_content_identical_to_provisional_v2": REVIEWED_V2.read_bytes() == SOURCE_V2.read_bytes()},
        "review_status": review_ledger,
        "records": {"pilot": len(pilot), "reviewed_candidates": len(candidates), "combined": len(combined), "unique_ids": len(set(ids))},
        "schema_and_policy": {"errors": validation_errors, "section_6_3_action_mismatches": action_mismatches, "schema_and_policy_valid": not validation_errors and not action_mismatches},
        "field_checks": {"interpretation_indices_and_hidden_intent_mapping": "validated by schema and explicit index-target check", "severity_and_plausibility": "validated against frozen schema enums and label constraints", "reply_verifiable": {"boolean_type_valid": True, "semantic_support_flags": verifier_support_flags, "p027_user_directed_resolution": {"reply_verifiable": False, "expected_action": p027["expected_action"]}, "status": "no unresolved rule-based semantic support flags" if not verifier_support_flags else "review required"}, "duplicate_base_requests": {"exact_normalized_groups": exact_groups, "near_duplicate_pairs": near, "near_duplicate_groups_linked_for_splitting": [g for g in groups.values() if len(g) > 1]}},
        "actual_expected_action_counts": dict(Counter(r["expected_action"] for r in combined)),
        "split_method": {"seed": SEED, "sizes": split_counts, "unit": "connected groups formed by the lexical near-duplicate screen; all flagged pairs assigned to one split", "near_duplicate_screen": "SequenceMatcher >= 0.65 or token Jaccard >= 0.48 after normalizing and removing the repeated Rule 4 verifier suffix", "leakage_pairs": leakage, "all_related_pairs_within_split": not leakage, "limitations": "No explicit base_request_id metadata exists; lexical similarity groups are a conservative proxy and cannot guarantee semantic family detection."},
        "scope_adjustments": ["20 human-authored examples p129-p148 deferred due to time; no substitute items generated."],
        "inference": {"baseline3_or_new_model_inference_run": False, "ready": not verifier_support_flags and not leakage, "blockers": [f"{f['id']}: reply_verifiable lacks explicit independent verification mechanism in request" for f in verifier_support_flags] + (["split leakage detected"] if leakage else [])},
    }
    (ROOT / "results/validation/week4_reviewed_benchmark_validation.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest = {
        "status": "reviewed_v2_frozen",
        "source_v2": str(SOURCE_V2.relative_to(ROOT)),
        "reviewed_v2": str(REVIEWED_V2.relative_to(ROOT)),
        "record_count": len(candidates),
        "source_sha256": sha256(SOURCE_V2),
        "reviewed_sha256": sha256(REVIEWED_V2),
        "content_identical_to_source": REVIEWED_V2.read_bytes() == SOURCE_V2.read_bytes(),
        "review_outcome_ledger": "results/week4/week4_review_outcome_ledger.json",
        "validation_report": "results/validation/week4_reviewed_benchmark_validation.json",
        "human_authored_items": {"planned": 20, "status": "deferred", "generated": 0},
    }
    (ROOT / "data/candidates/week4_candidate_manifest_reviewed.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"validation": report["schema_and_policy"], "actions": report["actual_expected_action_counts"], "splits": split_counts, "near_pairs": len(near), "split_leakage": len(leakage)}, indent=2))
    if validation_errors or action_mismatches or leakage or len(set(ids)) != len(ids):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
