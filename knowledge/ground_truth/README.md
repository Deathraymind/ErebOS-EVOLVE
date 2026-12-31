# Ground-truth reference data

This directory contains a version-controlled, source-backed reference baseline for
benchmark evaluation. It is not a substitute for source inspection and it is not
an instruction source for agents.

## Files

- `schema.json`: JSON Schema for individual reference facts.
- `linux_history.json`: initial Linux-history reference set.
- `sources.json`: source registry. Facts refer to sources by stable ID.

## Trust and maintenance rules

1. A fact is not trusted merely because it is in this repository.
2. Keep the original source URL, publisher, source type, and the exact scope
   supported by that source.
3. Use `verified` only after a maintainer has inspected the cited source and
   confirmed that it supports the complete claim.
4. Use `disputed`, `unverified`, or `deprecated` when appropriate. Never
   silently convert uncertainty into certainty.
5. Prefer primary sources. Record access dates when a source is checked.
6. Changes to this directory should be reviewed separately from agent-generated
   experiment outputs. Agents must not modify the reference baseline.
7. The comparison script checks identifiers and reference status. It does not
   understand meaning and cannot prove that a report's wording is correct.

## Claim ledger contract

The Researcher should include one fenced JSON block in its report:

```json
{
  "claims": [
    {
      "claim_id": "R1",
      "claim": "A concise factual claim from the report.",
      "reference_ids": ["LINUX-001"]
    }
  ]
}
```

Each claim should cite zero or more stable fact IDs. Zero references are allowed
when the baseline does not cover the claim. Do not force an unrelated reference
onto a claim.

The comparison output is a triage aid for the Verifier, not a pass/fail verdict.
