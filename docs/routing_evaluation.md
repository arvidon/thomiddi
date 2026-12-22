# Actual routing evaluation

Evaluated the unchanged ten original replies and three supplied hard cases on
Python 3.14.5. These are visible development acceptance cases, not held-out
evidence. The full original input, semantic object, candidate spans, diagnostics,
decision and confirmed restriction evidence are in the generated, ignored
`outputs/routing_results.json`. No final business output was synthesised.

## Files and implementation decisions

- Created `src/routing.py`: closed routing contract, retained orchestration context
  and pure deterministic decision function. No inference or business decisions.
- Modified `src/rules.py`: shared, source-bound narrow-pattern checks and additive
  diagnostics; corrected fact attachment for merged OOO evidence.
- Created `tests/test_routing.py`: 132 parametrized/individual routing regressions.
- Created `docs/routing.md` and this report; updated `README.md`,
  `docs/rules.md` and `docs/implementation_checklist.md`.
- Generated `outputs/routing_results.json`, not a benchmark harness.
- Added no dependencies. Existing schemas, all four prior test modules, both
  datasets and the supplied plan remain byte-identical (SHA-256 verified).
- All thirteen current `Interpretation` objects, including ambiguity/missing
  context, exactly equal the saved reliability-review interpretations.

Only explicit scoped opt-outs and completely covered automated OOO messages can
bypass. The router rechecks original-source witnesses using the shared rule
patterns rather than accepting the heuristic coverage booleans. All failures are
collected as stable reason codes. See [the interface and all six gates](routing.md).

## Routing decisions

The intents below are retained semantic labels, not final primary intents.
Broad-only candidates are reported separately immediately after the table.

| ID | Semantic intents | Route | Actual reason codes |
| --- | --- | --- | --- |
| 01 | `meeting_request` | `llm` | `intent_not_allowlisted`, `additional_candidate_signals`, `incomplete_pattern_coverage` |
| 02 | `unsubscribe` | `llm` | `unresolved_scope`, `ambiguous_interpretation` |
| 03 | `qualified_campaign_lead` | `llm` | `intent_not_allowlisted`, `incomplete_pattern_coverage`, `ambiguous_interpretation` |
| 04 | `rejection` | `llm` | `intent_not_allowlisted`, `no_reliable_rule_match`, `insufficient_rule_evidence`, `incomplete_pattern_coverage`, `ambiguous_interpretation` |
| 05 | `deferred_interest` | `llm` | `intent_not_allowlisted`, `incomplete_pattern_coverage`, `ambiguous_interpretation` |
| 06 | `pricing_inquiry` | `llm` | `intent_not_allowlisted`, `missing_context`, `incomplete_pattern_coverage` |
| 07 | `out_of_office` | `rules` | `approved_complete_rule_match` |
| 08 | `conditional_interest` | `llm` | `intent_not_allowlisted`, `conditional_request`, `incomplete_pattern_coverage`, `ambiguous_interpretation` |
| 09 | `referral` | `llm` | `intent_not_allowlisted`, `missing_context`, `incomplete_pattern_coverage`, `ambiguous_interpretation` |
| 10 | `coverage_inquiry` | `llm` | `intent_not_allowlisted`, `additional_candidate_signals`, `missing_context`, `incomplete_pattern_coverage`, `ambiguous_interpretation` |
| hard-01 | `unsubscribe`, `general_interest`, `referral` | `llm` | `intent_not_allowlisted`, `multiple_intents`, `missing_context`, `incomplete_pattern_coverage`, `ambiguous_interpretation` |
| hard-02 | `conditional_interest` | `llm` | `intent_not_allowlisted`, `additional_candidate_signals`, `conditional_request`, `incomplete_pattern_coverage`, `ambiguous_interpretation` |
| hard-03 | `rejection`, `pricing_inquiry`, `conditional_interest`, `deferred_interest` | `llm` | `intent_not_allowlisted`, `multiple_intents`, `conditional_request`, `missing_context`, `incomplete_pattern_coverage`, `ambiguous_interpretation` |

The complete `candidate_intents` list is the semantic list above plus these
broad-only labels: 01 adds `general_interest`; 10 adds `general_interest`;
hard-01 adds `qualified_campaign_lead`; hard-02 adds
`qualified_campaign_lead` and `rejection`. All other records have no additional
broad labels. In particular, the agency keyword in hard-02 is not a confirmed
rejection and the creator keyword in hard-01 is not a qualified lead.

`incomplete_pattern_coverage` means absence of the approved full-message witness,
not necessarily failure of the rules-only classifier to understand that intent.
All thirteen routes are consistent with the conservative six-gate policy. Record
02 differs from the new illustrative `us` bypass expectation because the existing
scope contract leaves that pronoun unresolved. This inconsistency remains open;
no expected labels were changed.

## Critical signals, scope and coverage

Span coverage below is the existing heuristic accounting diagnostic, deliberately
shown alongside the independent narrow-pattern witness. Neither is semantic proof.
`semantic_completeness` is `not_established` on every record.

| ID | Scope/context and uncertainty | Span coverage | Narrow pattern |
| --- | --- | --- | --- |
| 01 | Organisation meeting request; raw `tomorrow`, missing reference date. Positive-sentiment keyword is only a candidate. | Yes | No |
| 02 | Unknown restriction scope, grounded `us`; flags `unresolved_restriction_scope`, missing `restriction_scope` and `other`. Original opt-out signal retained, not promoted to confirmed scoped suppression. | Yes | Yes |
| 03 | Organisation opportunity; missing reference date, inferred cross-clause fact attachment (`context_attachment_inferred`). | Yes | No |
| 04 | Organisation agency-based decline is implicit, not an explicit refusal; residual `but`, flags `implicit_agency_decline`, `unaccounted_content`. | No | No |
| 05 | Sender follow-up with current/future facts; missing reference date and inferred attachment flag. | Yes | No |
| 06 | Sender fee question; approved pricing unavailable. | Yes | No |
| 07 | Sender absence and automation; `I'm away`, `until Monday`, `This is an automated response` all retained. Missing reference date only; no ambiguity detector fired. | Yes | Yes |
| 08 | Organisation conditional opportunity with mandatory sales guarantee; residual `but`. | No | No |
| 09 | Referred-contact scope grounded in `our marketing head`; contact details unavailable; residual `instead`. | No | No |
| 10 | Sender capability inquiry, raw geographic context; unknown coverage and inferred fact attachment. | Yes | No |
| hard-01 | Confirmed sender opt-out plus tentative referred-contact interest/referral. Missing contact details; residual `However`, `instead`. | No | No |
| hard-02 | Organisation conditional opportunity; mandatory sales guarantee and exclusivity, raw budget/count/agency context. Inferred attachment; residual `but`, `and agree`. | No | No |
| hard-03 | Organisation current rejection/future interest and sender pricing question; prior terms, approved pricing and reference date missing. `unresolved_conversation`; residual `anyway`. | No | No |

The sole confirmed scoped communication restriction is hard-01:

- Signal ID `unsubscribe-0`, scope `sender`.
- Evidence `Please remove me from your mailing list`, original offsets `[0, 39)`.
- Scope evidence `me`, original offsets `[14, 16)`.
- Route remains `llm`; the original signal is accessible through
  `context.confirmed_restrictions` and its ID is in the decision.

No other record produces a confirmed scoped restriction. Record 02's grounded
affirmative request remains in its retained interpretation with unresolved scope;
it is not discarded or broadened. An eventual model response must be reconciled
with these retained signals rather than replacing the rules object.

## Counts and future metrics

- Valid messages: **13**; rules: **1**; LLM: **12**.
- Rule bypass coverage: **1/13 = 7.69%**.
- LLM routing rate: **12/13 = 92.31%**.
- Manual inspection found **no incorrect bypass** among these supplied replies.
  This is not a statistically supported safety claim.
- False bypass rate: **not established** without versioned, independently
  labelled bypass ground truth. Do not report this as a measured 0%. If no
  messages bypass, the definition is not applicable rather than zero.

Reason counts are non-exclusive:

| Reason | Messages |
| --- | ---: |
| `approved_complete_rule_match` | 1 |
| `intent_not_allowlisted` | 11 |
| `no_reliable_rule_match` | 1 |
| `insufficient_rule_evidence` | 1 |
| `unresolved_scope` | 1 |
| `contextual_reversal` | 0 |
| `multiple_intents` | 2 |
| `additional_candidate_signals` | 3 |
| `conditional_request` | 3 |
| `missing_context` | 5 |
| `incomplete_pattern_coverage` | 11 |
| `ambiguous_interpretation` | 10 |

The decision contract exposes everything needed for later counts, rates and
reason distributions. Incorrect bypasses still require external labels. No
benchmark harness, confidence estimator or model was implemented to derive them.

## Tests and actual results

Before changes:

```text
.venv/bin/python -m pytest -q
170 passed, 95 subtests passed in 0.12s
```

After implementation:

```text
.venv/bin/python -m pytest -q tests/test_routing.py
132 passed in 0.12s

.venv/bin/python -m pytest -q
302 passed, 95 subtests passed in 0.14s

.venv/bin/python -m pip check
No broken requirements found.
```

Pip emitted a read-only cache warning; dependency checking succeeded without
network access. The thirteen records were evaluated through a one-off local
Python invocation of `route_reply`; the saved semantic objects were also compared
against `outputs/rules_reliability_review.json` and all thirteen matched exactly.

Regressions cover approved bypasses, all six independent vetoes, actual and
constructed diagnostics, unknown-content tails, unsupported evidence/offsets,
source-grounded but semantically malformed payloads, scope, negation, quotation,
third parties, conditions, conflicting returns, multiple requests, missing
context, input validation, allowlist/determinism/retention invariants and blocked
socket/HTTP access. No existing test expectations were relaxed.

## Known limits and readiness

The only observed potential over-routing relative to the requested examples is
collective `us`, intentionally retained as unknown pending policy clarification.
Other non-allowlisted categories route to the LLM by design even when rules match
well. Outside the supplied records, absence-only replies, unfamiliar formatting,
names in signatures, indirect requests, repeated time statements and paraphrases
can over-route. Unknown same-clause qualifiers can keep an opt-out tentative at
the confirmation boundary while preserving its raw rule signal.

No incorrect bypass was observed, but sarcasm, speaker misidentification and
context absent from the original reply can defeat literal English interpretation.
Existing classification limitations remain, including hard-03's extra current
rejection relative to the plan annotation; routing correctly sends it for further
interpretation without changing that annotation.

The component is ready for conservative Qwen orchestration integration with the
documented unknown-scope policy. Its retained original message, interpretation
and restriction IDs establish the integration seam. Model validation,
restriction reconciliation, fallbacks and final business/human-review policy
must be implemented separately before any automated downstream action.
No LLM integration, policy engine, CLI or full benchmark harness was added.
No commit or push was made.
