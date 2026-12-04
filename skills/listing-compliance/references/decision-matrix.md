# Decision matrix

The status is computed by `DecisionAggregator` in
`src/novacomply/domain/decision.py`. It is short-circuit and fixed; the LLM has
no status field.

## Inputs

- `rule_findings` — deterministic rules from the active market pack.
- `semantic_contexts` — LLM findings plus the program's evidence check.
- `trademark_findings` — real-register matches from the trademark scanner.
- `degradations` — dependency failure codes.

## Order

1. **High-risk hard rule → `block`.**
   Only a `hard_rule` with `risk=high` can block unconditionally. A dependency
   failure is appended as a note but cannot downgrade it.

2. **Any degradation → `manual_review`.**
   Codes: `retrieval_unavailable`, `llm_timeout`,
   `llm_schema_failed_twice`, `llm_model_unavailable`,
   `llm_tool_budget_exhausted`, `trademark_unavailable`.

3. **Semantic block.** All four must hold:
   - `source_type = semantic`
   - `risk = high`
   - `confidence >= 0.85`
   - citation is valid: `citation_id` exists in the retrieved chunks,
     `policy_id` matches the chunk, and `quote` is a verbatim substring
   - the policy's `risk_action` is `block` or `mandatory_block`

4. **Trademark match → `manual_review`.**
   A high or medium trademark finding sets a review reason. A register match is
   evidence, not a legal ruling, so it never auto-blocks.

5. **Other ambiguity → `manual_review`.**
   - a medium-risk hard rule;
   - a semantic high-risk finding that misses any block condition;
   - a semantic medium-risk finding;
   - a semantic finding with invalid evidence;
   - a rule and semantic finding on the same field that disagree.

6. **Otherwise → `pass`.**
   Low-risk suggestions may still be returned as findings.

## Evidence validation

A semantic finding is only usable if:

- `citation_id` is in the retrieved policy chunks;
- `citation.policy_id` equals the chunk's `policy_id`;
- `quote` is a verbatim substring of the chunk text, with whitespace folded.

If verification fails, the finding stays in the report but forces
`manual_review`. This is the expected behavior: a conclusion that "looks
sourced" but isn't must not pass.

## Degradation codes

| Code | Trigger | Result |
|---|---|---|
| `retrieval_unavailable` | no policy index or retrieval raised | `manual_review` |
| `llm_timeout` | model call timed out | `manual_review` |
| `llm_schema_failed_twice` | first output and one repair both invalid | `manual_review` |
| `llm_model_unavailable` | connection error, HTTP ≥ 400, empty body | `manual_review` |
| `llm_tool_budget_exhausted` | reserved for agentic tool budgets | `manual_review` |
| `trademark_unavailable` | live register lookup failed | `manual_review` |

## Coverage ledger

`element_review` is **not** a second decision. It reports, per checklist item,
whether content was provided, which lanes ran, and whether the item is automated,
partial, manual or out of scope. A `partial` or `manual_required` item does not
change the status by itself; the fixed matrix above still decides
`pass` / `block` / `manual_review`.

A `finding_count` on a container item (title, A+) counts findings on that field.
A `finding_count` on a dimension item (medical, absolute, contact) only counts
findings from that dimension's lanes/rules; it does not borrow a trademark
finding just because both sit on the title.

## Non-negotiable rules

- The LLM schema has no `status` field; `extra="forbid"` rejects it.
- A failed dependency never produces `pass`.
- A trademark high risk never produces `block` on its own.
- A hard-rule `block` is never downgraded by a later failure.
