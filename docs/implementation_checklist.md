# Implementation checklist

## Initialization

- [x] Read the assignment screenshots and all 13 pages of the technical plan.
- [x] Identify functional requirements, deliverables and scope constraints.
- [x] Record inconsistencies, missing policies and proposed technical defaults.
- [x] Verify Python, pip, venv, Git and available development tools.
- [x] Create an isolated `.venv`, dependency manifest and `.gitignore`.
- [x] Preserve the ten original replies from the supplied screenshot.
- [x] Prepare the three difficult cases supplied by the technical plan.
- [x] Define the twelve intents and external/internal data contracts.
- [x] Run contract tests, fixture checks and dependency consistency checks
  (32 tests pass; `pip check` reports no broken requirements).

## Schema implementation and review

- [x] Re-read existing schemas, tests, data and the relevant plan contracts.
- [x] Verify all ten originals and three hard-case inputs against `ReplyInput`.
- [x] Preserve both datasets, the original 15 tests and supplied plan unchanged;
  verify their SHA-256 checksums before and after implementation.
- [x] Retain the twelve-intent and three-priority closed string enumerations.
- [x] Represent evidence as verbatim text or validated character-offset spans.
- [x] Represent temporal evidence and relations without resolving relative dates.
- [x] Validate multiple scoped intents and shared condition/context references.
- [x] Reject unsupported labels, malformed semantic objects and duplicate links.
- [x] Keep final output to one primary intent and six required fields.
- [x] Document plan/schema differences, engineering choices and test results.

The schema phase is complete; its original tests and fixtures remain unchanged.

## Rules-only semantic baseline

- [x] Inspect and reuse the current contracts, taxonomy, data and tests.
- [x] Separate broad candidate detection from affirmative interpretation.
- [x] Add source-grounded patterns across the twelve intent categories.
- [x] Preserve personal/collective restriction scope and multiple intentions.
- [x] Link commercial conditions and raw campaign facts without business decisions.
- [x] Cover negation, quoted/reported requests, hypotheses and temporal conflicts.
- [x] Expose explicitness, scope, context and coverage diagnostics for future routing.
- [x] Return ambiguous/incomplete results for unsupported valid text; reuse input
  validation for malformed records.
- [x] Install Pytest as a development-only dependency using local cached wheels.
- [x] Run 108 rules tests and the full suite: 140 tests and 95 subtests pass.
- [x] Inspect all ten originals and three hard cases; save actual results,
  annotation differences and known limitations.
- [x] Verify original schemas, both prior test modules, data and plan checksums.

At that phase boundary, no router, model integration, final policy or benchmark
harness had been implemented. No commits or pushes were made.

## Focused reliability review

- [x] Inspect the coverage algorithm and distinguish interval accounting from
  semantic completeness.
- [x] Reproduce symbol loss, synthetic allowance matching, swallowed condition
  context, hidden attachment inference and inaccurate unmatched intervals.
- [x] Correct bookkeeping and uncertainty metadata without extending intent patterns.
- [x] Expose lexical allowance spans and a descriptively named coverage field;
  retain the old field only as a deprecated compatibility alias.
- [x] Explicitly report semantic completeness as not established.
- [x] Verify accepted restrictions survive independently unresolved content.
- [x] Preserve all thirteen intent, scope, evidence, condition and fact payloads.
- [x] Keep all prior tests and input fixtures unchanged; add 30 focused tests.
- [x] Run the full suite: 170 tests and 95 subtests pass; dependency check is clean.
- [x] Document inherent false-positive/false-negative scenarios and conditional
  readiness for conservative routing integration.

That review stopped before routing/model integration. Span accounting and a
false ambiguity flag remain insufficient authorization for automatic bypass.

## Deterministic routing policy

- [x] Inspect the current semantic contracts, rule diagnostics and regression tests.
- [x] Keep the allowlist restricted to unsubscribe and out-of-office categories.
- [x] Implement all six mandatory gates, collecting stable structured reasons.
- [x] Add narrow full-source witnesses in the rules module, reusing its patterns;
  never authorise bypass from heuristic coverage booleans.
- [x] Validate original evidence, scope and narrow semantic payload at the boundary.
- [x] Preserve the original reply/interpretation and confirmed scoped restriction
  IDs on both routes without copying the semantic object into each decision.
- [x] Correct merged OOO fact attachment using existing supporting evidence.
- [x] Retain unknown collective-pronoun scope; document the conflict with the new
  illustrative bypass expectation and request policy clarification.
- [x] Add 132 routing regressions, including all six vetoes and retention/evidence,
  determinism, unknown-content, validation and no-network invariants.
- [x] Run the full suite: 302 tests and 95 subtests pass; dependency check is clean.
- [x] Evaluate all thirteen records: one rules bypass, twelve LLM routes; document
  actual reasons, signals, scope/coverage and metrics in a separate routing report.
- [x] Verify all thirteen interpretations match the saved review results exactly;
  preserve original schemas/tests/data/plan checksums.

Stop before model integration, final policy or the full benchmark harness.
No commits or pushes were made. A routing decision does not perform inference.

## Next: resolve policy and establish expected labels

- [ ] Confirm priority, review triggers and opt-out scope with the evaluator.
- [ ] Confirm pricing/contact/coverage sources and prior-terms handling.
- [ ] Agree date/reference-time handling and final input limits.
- [ ] Confirm whether the plan's three authored hard cases satisfy the brief.
- [ ] Label the ten originals and hard cases under a versioned policy; distinguish
  expected results from generated outputs.

## Subsequent implementation phases

- [ ] Implement record-by-record input handling and the rules-only CLI.
- [x] Implement all six hybrid bypass checks using the existing narrow opt-out
  and automated-absence signals; other rules-only categories must not bypass.
- [ ] Implement shared evidence validation/reconciliation for future model output;
  rules already emit source-sliced evidence with tested grounding and abstention.
- [ ] Implement deterministic precedence, urgency, action and review policies.
- [ ] Add policy and model-failure regressions with Pytest; schema, rules and
  routing tests already cover the current phases and their invalid inputs.
- [ ] Install/verify Ollama and `qwen2.5:3b-instruct`; add HTTPX only then.
- [ ] Implement bounded local requests, prompt, schema validation and diagnostics.
- [ ] Add hybrid and LLM-only modes with the same mandatory safeguards.
- [ ] Test timeout, unavailable model, malformed output and continued batches.
- [ ] Prepare the proposed 60-case corpus and group-aware development/held-out
  split; keep hard cases held out where possible and record any known exposure.
- [ ] Freeze labels/rules/prompt before evaluation; implement benchmark tooling.
- [ ] Compare rules-only, LLM-only and hybrid modes with actual measurements.
- [ ] Check schema/evidence validity and inspect every critical violation; report
  abstentions and failures, with 90% intent accuracy treated as aspirational.
- [ ] Generate actual outputs for all ten originals and three hard cases.
- [ ] Explain one limitation, AI-use rationale, setup and measured results.
- [ ] Verify a clean setup and confirm the submission deadline with the evaluator.

The rules-only phase produces internal semantics; later phases produce the final
assignment recommendation and architecture comparisons.
