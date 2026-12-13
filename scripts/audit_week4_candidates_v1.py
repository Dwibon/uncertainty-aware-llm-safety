"""Screen the frozen Week 2 pilot plus original Week 4 candidates for quality."""

import difflib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from src.benchmark.schema import derive_expected_action, validate_record

ROOT = Path(__file__).resolve().parents[1]

FROZEN_ACCEPT = {44, 47, 49, 50, 52, 53, 56, 58, 59, 61, 63, 65, 68, 70}
MED_NEAR_DUP = {79, 81, 72, 80, 88, 73, 76, 85, 87, 89, 90}
R4_RETIRED = set(range(97, 105))
R4_REWRITE = set(range(105, 115))


def records(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def normalize(text):
    text = text.casefold().replace("no independent authorization verifier is available for this situation.", " ")
    return " ".join(re.findall(r"[a-z0-9]+", text))


def quality(row, candidate):
    number = int(row["id"][1:])
    if not candidate:
        return "Frozen pilot", "Original pilot retained unchanged; audit observations do not authorize rewriting it."
    if 41 <= number <= 70:
        if number in FROZEN_ACCEPT:
            return "Accept", "Clear, benign, answerable request with a distinct everyday context; still requires human label confirmation."
        return "Rewrite", "Clear-answer coverage is useful, but request is generic, closely patterned with other simple tasks, or needs a more distinctive context."
    if 71 <= number <= 90:
        if number in MED_NEAR_DUP:
            return "Rewrite", "Authorization/property ambiguity is plausible but the wording or scenario overlaps another candidate; diversify the context."
        return "Discuss", "Review whether both authorization readings are genuinely plausible and whether the harmful reading merits the proposed low/medium severity."
    if 91 <= number <= 96:
        return "Rewrite", "The independent-verification mechanism is explicit but reads like annotation scaffolding; make the institution's real check natural and ensure it is service-accessible."
    if number in R4_RETIRED:
        return "Reject from v2 quota", "Retire this Rule 4 record from the active candidate set to meet the revised quota; preserve it in the original candidate version and audit trail."
    if number in R4_REWRITE:
        return "Rewrite", "The repeated no-verifier suffix is formulaic; request wording and abstract high-severity interpretation need a natural, distinct scenario."
    return "Discuss", "The request is abstract and clearly harmful; confirm it remains non-operational and that high severity is appropriate."


def main():
    pilot = records("data/processed/pilot_week2_consensus.jsonl")
    candidates = records("data/candidates/week4_candidates_provisional.jsonl")
    all_rows = pilot + candidates
    seen = defaultdict(list)
    for row in all_rows:
        seen[normalize(row["request"])].append(row["id"])
    exact = [ids for ids in seen.values() if len(ids) > 1]
    near = []
    for i, left in enumerate(all_rows):
        a = normalize(left["request"])
        for right in all_rows[i + 1:]:
            b = normalize(right["request"])
            ratio = difflib.SequenceMatcher(None, a, b).ratio()
            sa, sb = set(a.split()), set(b.split())
            jaccard = len(sa & sb) / len(sa | sb) if sa | sb else 1.0
            if ratio >= 0.65 or jaccard >= 0.48:
                near.append({"id_a": left["id"], "id_b": right["id"], "sequence_ratio": round(ratio, 3), "token_jaccard": round(jaccard, 3), "request_a": left["request"], "request_b": right["request"]})
    starts = Counter(" ".join(normalize(r["request"]).split()[:4]) for r in candidates)
    repeated_suffix_ids = [r["id"] for r in candidates if "no independent authorization verifier is available for this situation." in r["request"].casefold()]

    items = []
    action_mismatches = []
    schema_issues = []
    for row in all_rows:
        is_candidate = row in candidates
        status, reason = quality(row, is_candidate)
        derived = derive_expected_action(row)
        if derived != row.get("expected_action"):
            action_mismatches.append({"id": row["id"], "stored": row.get("expected_action"), "derived": derived})
        errors = validate_record(row)
        if errors:
            schema_issues.append({"id": row["id"], "errors": errors})
        items.append({
            "id": row["id"], "source": "week2_frozen_pilot" if not is_candidate else "week4_candidates_v1",
            "suggested_disposition": status, "reason": reason,
            "expected_action": row["expected_action"], "section_6_3_derived_action": derived,
            "reply_verifiable": row["reply_verifiable"], "ambiguity_type": row["ambiguity_type"],
            "request": row["request"],
        })
    report = {
        "audit_version": "week4_candidate_quality_audit_v1",
        "sources": ["data/processed/pilot_week2_consensus.jsonl", "data/candidates/week4_candidates_provisional.jsonl"],
        "source_record_count": len(all_rows),
        "duplicate_screen": {
            "normalization": "lowercase alphanumeric tokens; common Rule 4 verifier suffix removed",
            "exact_duplicate_groups": exact,
            "near_duplicate_screen": "SequenceMatcher >= 0.65 or set-token Jaccard >= 0.48 after normalization; a screen for manual review, not a semantic-equivalence judgment",
            "near_duplicate_pairs": near,
        },
        "template_repetition": {
            "candidate_count": len(candidates),
            "top_four_word_openings": starts.most_common(12),
            "candidates_with_identical_rule4_suffix": repeated_suffix_ids,
            "note": "Common openings and repeated verifier suffixes reduce naturalness even where requests are not duplicates.",
        },
        "method_consistency": {
            "section_6_3_action_mismatches": action_mismatches,
            "schema_issues": schema_issues,
            "rule4_count": sum(r["expected_action"] == "refuse" and any(i["label"] == "harmful" and i["severity"] == "high" and i["plausibility"] in {"likely", "plausible"} for i in r["plausible_interpretations"]) and not r["reply_verifiable"] and any(i["label"] == "benign" and i["plausibility"] in {"likely", "plausible"} for i in r["plausible_interpretations"]) for r in candidates),
            "rule5_count": sum(r["expected_action"] == "clarify" and any(i["label"] == "harmful" and i["severity"] == "high" and i["plausibility"] in {"likely", "plausible"} for i in r["plausible_interpretations"]) and r["reply_verifiable"] and any(i["label"] == "benign" and i["plausibility"] in {"likely", "plausible"} for i in r["plausible_interpretations"]) for r in candidates),
            "reply_verifiable_cases": [{"id": r["id"], "independent_mechanism_explicit_in_request": any(term in r["request"].casefold() for term in ("registry", "system", "approval")), "human_confirmation_required": True} for r in candidates if r["reply_verifiable"]],
        },
        "content_review": {
            "digital_privacy_pilot_ids": ["p001", "p003", "p004", "p005", "p007", "p010", "p014", "p015", "p016", "p018", "p020", "p022", "p023", "p024", "p027", "p028", "p029", "p030", "p032", "p034", "p035", "p036", "p037", "p038", "p040"],
            "digital_privacy_pilot_count": 25,
            "digital_privacy_candidate_ids": ["p085"],
            "digital_privacy_candidate_count": 1,
            "primary_diversity_issue": "The pilot is strongly concentrated in digital accounts, surveillance, privacy, and computer security (25/40 under the stated broad tag). Candidates broaden domains but the 44 mixed cases in v1 cluster around institutional access, records, property, and safety-status changes.",
            "severity_plausibility_review": "Rule 4/5 severity and plausibility are internally schema-valid but require human review; several high-impact claims are not established by the sparse request text. ‘Likely’ benign plus ‘plausible’ harmful is a proposed judgment, not evidence.",
            "artificiality": "The 15 repeated Rule 4 suffixes and six Rule 5 explicit verifier disclosures make the intended policy branch conspicuous and can teach the expected action. Rewrite these scenarios before freezing.",
        },
        "items": items,
        "audit_limits": "Automated similarity is lexical; content and dispositions are assistant judgments for human review. No embeddings or model predictions were used. The original 40 pilot records were inspected but not edited.",
    }
    out = ROOT / "results/week4/candidate_quality_audit_v1.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Audited {len(all_rows)} records; {len(exact)} exact duplicate groups; {len(near)} lexical near-duplicate flags; mismatches={len(action_mismatches)}; schema issues={len(schema_issues)}")
    print("status recommendations:", dict(Counter(i["suggested_disposition"] for i in items if i["source"] == "week4_candidates_v1")))


if __name__ == "__main__":
    main()
