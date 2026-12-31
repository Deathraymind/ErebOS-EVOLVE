#!/usr/bin/env python3
"""Compare a Researcher claim ledger with the versioned ground-truth baseline.

This is deterministic reference matching, not semantic fact-checking. It checks
claim IDs, known fact IDs, and reference status. A human/Verifier must still
inspect whether the report's wording is actually supported by the cited facts.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET = ROOT / "knowledge/ground_truth/linux_history.json"


def load_claim_ledger(report_text: str) -> list[dict[str, Any]]:
    """Find the last JSON object with a 'claims' array, fenced or not."""
    # Second pass drops trailing commas, a common small-model mistake.
    for text in (report_text, re.sub(r",(\s*[}\]])", r"\1", report_text)):
        decoder = json.JSONDecoder()
        for match in reversed(list(re.finditer(r"\{", text))):
            try:
                payload, _ = decoder.raw_decode(text, match.start())
            except json.JSONDecodeError:
                continue
            claims = payload.get("claims")
            if isinstance(claims, list):
                usable = [item for item in claims if isinstance(item, dict)]
                if usable:
                    return usable
    raise ValueError("No valid JSON claim ledger found (expected an object with a non-empty 'claims' array).")


def compare_claims(claims: list[dict[str, Any]], dataset: dict[str, Any]) -> dict[str, Any]:
    facts = {
        item["id"]: item
        for item in dataset.get("facts", [])
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    results = []
    used_ids: set[str] = set()

    for index, claim in enumerate(claims, start=1):
        claim_id = str(claim.get("claim_id") or f"claim-{index}")
        text = claim.get("claim")
        refs = claim.get("reference_ids", [])
        if not isinstance(refs, list):
            refs = []

        checks = []
        for ref in refs:
            ref_id = str(ref)
            used_ids.add(ref_id)
            fact = facts.get(ref_id)
            if fact is None:
                checks.append({"reference_id": ref_id, "status": "UNKNOWN_REFERENCE"})
            else:
                checks.append({
                    "reference_id": ref_id,
                    "status": fact.get("status", "unverified").upper(),
                    "reference_claim": fact.get("claim", ""),
                    "subject": fact.get("subject", ""),
                    "source_ids": fact.get("source_ids", [])
                })

        if not refs:
            verdict = "NO_REFERENCE"
        elif any(check["status"] == "UNKNOWN_REFERENCE" for check in checks):
            verdict = "UNKNOWN_REFERENCE"
        elif any(check["status"] != "VERIFIED" for check in checks):
            verdict = "REFERENCE_NOT_VERIFIED"
        else:
            verdict = "REFERENCE_MATCH_ONLY"

        results.append({
            "claim_id": claim_id,
            "claim": text,
            "verdict": verdict,
            "reference_checks": checks
        })

    return {
        "comparison_type": "identifier_and_status_matching_only",
        "semantic_verification_performed": False,
        "claim_count": len(results),
        "claims_with_no_reference": sum(r["verdict"] == "NO_REFERENCE" for r in results),
        "claims_with_unknown_reference": sum(r["verdict"] == "UNKNOWN_REFERENCE" for r in results),
        "claims_using_unverified_or_nonverified_reference": sum(
            r["verdict"] == "REFERENCE_NOT_VERIFIED" for r in results
        ),
        "claims_with_verified_reference_ids": sum(
            r["verdict"] == "REFERENCE_MATCH_ONLY" for r in results
        ),
        "unused_reference_fact_ids": sorted(set(facts) - used_ids),
        "results": results,
        "warning": (
            "A matching verified reference ID does not prove that the report's wording, "
            "context, date interpretation, or causal explanation is correct."
        )
    }


def compare_report(report_path: Path, dataset_path: Path = DEFAULT_DATASET) -> dict[str, Any]:
    report_text = report_path.read_text(encoding="utf-8")
    claims = load_claim_ledger(report_text)
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    return compare_claims(claims, dataset)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    try:
        result = compare_report(args.report, args.dataset)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))

    rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
