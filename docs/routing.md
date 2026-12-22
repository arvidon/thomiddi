# Conservative deterministic routing

The router selects `rules` or `llm`; it does not call a model, assign a primary
intent, set priority, recommend actions or decide human review. No dependency was
added. The bypass allowlist is exactly `unsubscribe` and `out_of_office`, separate
from the broader capabilities of the rules-only classifier.

## Interface and retention

```python
from src.routing import route_reply

context = route_reply({
    "id": "example",
    "message": "Please unsubscribe me, but contact our marketing head instead.",
})
print(context.decision.model_dump_json(indent=2))
assert context.decision.route == "llm"
assert context.confirmed_restrictions[0].scope == "sender"
```

`RoutingDecision` uses closed string enumerations, consistent with the existing
`Intent` contract. It contains `route`, ordered machine-readable `reasons`,
`candidate_intents` and `confirmed_restriction_ids`. Candidate labels are the
sorted union of semantic labels and broad keyword candidates, not a list of
confirmed intentions. `ambiguous` can appear when the classifier abstains.

`RoutingContext` retains the original `ReplyInput`, existing `Interpretation`,
original diagnostics and decision. Restrictions reference local signal IDs;
the semantic object is not copied into the decision. The `confirmed_restrictions`
property resolves those IDs to the original signals. `route_reply` classifies
once. `determine_route(reply, interpretation, diagnostics)` is the separately
testable, side-effect-free decision function; it does not mutate its arguments.
Invalid input raises the existing `ReplyInput` Pydantic validation error.

The frozen context wrapper is not a deeply immutable security boundary. Future
integration must keep model output separate and must not mutate retained rules
objects. Send `context.reply.message` to Qwen, retain the rules interpretation
and confirmed IDs outside the model response, and reconcile independently.
This phase establishes retention, not the model reconciliation/failure pipeline.
An LLM route does not settle missing facts, authorise contact or remove the need
for human review.

## Six mandatory gates

All rejection reasons are collected in a fixed order. Any failed gate selects
`llm`; there are no confidence scores, percentages or sample-ID branches.

| Gate | Positive evidence and vetoes |
| --- | --- |
| Explicit intent | Require existing `intent_checks.explicit`, a non-tentative approved signal and source-supported narrow evidence. Weak keywords cannot approve bypass. Automated OOO bypass additionally requires an explicit automation declaration, not absence alone. |
| Resolved scope | Require the existing scope check and supported scope evidence; restrictions must be `sender` or the existing collective `organisation` category. Source-derived scope/evidence must agree with the supplied semantic object. |
| No reversal | Existing negation, reported/third-party, hypothetical and quotation/forwarding flags veto bypass. Question punctuation or polite-question forms cannot authorise an approved bypass. “Do not contact me again” remains an affirmative prohibition. |
| No consequential additions | Multiple scoped intentions, conditions, conditional candidates and keyword candidates outside grounded signal/temporal spans veto bypass. Complementary intentions are not labelled contradictions. |
| No missing context | Conversation/reference diagnostics and explicit unresolved fields veto bypass. `other` uncertainty also vetoes, even if the ambiguity boolean is false. Raw OOO return timing may lack `reference_date`: interpreting an absence does not require inventing a calendar date. |
| Approved full-pattern coverage | Require an anchored, original-source full match of the narrow grammar, consistent semantic payload and no unaccounted spans. Recompute the source witness at the boundary rather than trusting a supplied coverage boolean. |

`src/rules.py` owns all linguistic patterns. Its new `inspect_bypass_patterns`
helper reuses the existing opt-out, automation, absence, return and timing
patterns. `src/routing.py` contains no regular expressions or independent language
detector. The helper is also exposed through additive `analyze_reply` diagnostics.

An actual defect found during integration was corrected: merging automation and
absence statements retained only the first clause's owner. Timing in the second
clause was then incorrectly labelled inferred attachment. Context attachment now
also recognises the merged OOO signal's source evidence in that clause. The
thirteen supplied semantic objects are unchanged, including uncertainty fields.
The automation-first regression now passes without an artificial ambiguity veto.

## Narrow grammar and evidence validation

An opt-out full match consists of one existing supported command, optionally
`personally`, with bounded formatting. An OOO full match consists of one to three
existing automation/absence/return units separated by periods or semicolons,
with at most one supported timing phrase in the retained semantic payload. Only
`until`, `on`, `next` and `tomorrow` timing forms are accepted in these units.
The interpretation must include the explicit automation declaration.

At most one `Hi`/`Hello` greeting with punctuation is allowed before the message,
and one exact `Thank you`, `Thanks`, `Best regards` or `Regards` sign-off after it.
Whitespace and bounded punctuation are allowed. Names, arbitrary signatures,
compliments, connector words, emoji and additional sentences are not discarded.
This grammar is deliberately narrower than the baseline lexical allowances.
For example, `Please unsubscribe me. Sounds interesting.` has complete heuristic
span accounting but fails the approved full-message grammar.

All bypass evidence requires `EvidenceSpan`, valid source offsets and exact text.
Legacy string evidence remains schema-valid but cannot establish safe bypass.
The checker verifies source-derived scope, all expected narrow signal matches,
and the OOO temporal relation and timing facts. Grounding alone is insufficient:
labelling a real absence phrase as a budget, inventing a temporal relation, or
omitting an absence statement invalidates bypass. Constructed diagnostics cannot
authorise fabricated spans by setting `narrow_pattern_coverage=true`.

## Diagnostic meaning

| New diagnostic | What it establishes |
| --- | --- |
| `source_supported_signal_ids` | The approved signal's source matches a direct local pattern, scope agrees and implemented local safeguards pass. |
| `confirmed_restriction_ids` | A locally supported, non-tentative opt-out has sender/explicit collective scope. Other unknown text elsewhere does not erase it. The router additionally requires the existing explicit/scope checks before retaining it as confirmed. |
| `automated_reply_supported` | A supported signal contains the original automation declaration. |
| `question_form_present` | Question punctuation or a recognised polite-question form occurs, not an independent claim of semantic reversal. The router applies this veto to approved-intent mentions, not ordinary pricing questions. |
| `evidence_grounded` | All supplied evidence has exact original character offsets and text. This alone does not validate the meaning assigned to it. |
| `bypass_payload_supported` | A single approved signal accounts for the expected narrow matches and permitted time facts/relations. This is a constrained structural check, not arbitrary semantic validation. |
| `narrow_pattern_coverage` | The original whole string belongs to the bounded grammar. It does not establish scope, automation, payload consistency or semantic certainty by itself. |

The router never consults `full_coverage` or
`evidence_span_coverage_complete` for authorisation. Existing
`semantic_completeness` remains `not_established`, including for bypasses.
Exact matching, bounds checks, ID retention and repeatability are deterministic.
Interpreting English patterns, role scope, clause boundaries and the assumption
that a narrow literal message is not sarcastic remain linguistic assumptions.

## Reason codes

| Code | Meaning |
| --- | --- |
| `approved_complete_rule_match` | All initial bypass criteria passed; the only success reason. “Complete” refers to the approved pattern, not general semantic certainty. |
| `intent_not_allowlisted` | A supported semantic label is outside the two-category policy. |
| `no_reliable_rule_match` | No non-ambiguous signal has the existing explicit rule check. |
| `insufficient_rule_evidence` | Approved evidence/payload fails source validation, automation is unestablished, or only broad/implicit signals exist. |
| `unresolved_scope` | The restriction/signal scope is unsupported or explicitly missing. |
| `contextual_reversal` | An implemented contextual safeguard or an approved-intent question prevents affirmation. |
| `multiple_intents` | Multiple scoped semantic intentions or the existing diagnostic prevent narrow bypass; this need not be a contradiction. |
| `additional_candidate_signals` | Broad candidates remain outside semantic evidence/attached timing; not a claim that these are confirmed extra intentions. |
| `conditional_request` | A condition or potential conditional signal prevents unconditional bypass. |
| `missing_context` | Conversation diagnostics or explicit unresolved external/prior-context fields require further interpretation/verification. A model cannot manufacture those facts. |
| `incomplete_pattern_coverage` | No approved full-source witness, a missing/negative witness diagnostic or residual content. A well-classified non-allowlisted message also lacks this approved witness. |
| `ambiguous_interpretation` | The existing ambiguity flag, context flags or unspecified `other` missing context signals uncertainty. |

## Scope inconsistency and conservative resolution

The requested examples say `Please unsubscribe us.` and
`Please stop emailing us. Thank you.` should bypass, but the established schema
tests and documented policy deliberately treat collective `us` as unknown scope.
The six mandatory gates require resolved scope. Those examples therefore route
to `llm` in this implementation, with `unresolved_scope`; the existing tests and
data were not rewritten to approve broad suppression. Clarification was requested;
pending a policy decision, there is no inferred organisation-wide opt-out.

Personal commands and explicitly named collective targets can bypass.
`organisation` is the existing coarse collective category: the original
`scope_evidence` still limits the target, such as `our team`; it does not grant
permission to suppress a wider company. Unknown-scope affirmative requests and
tentative/negated candidates remain visible in the original interpretation and
diagnostics, not promoted into confirmed scoped restrictions. Future integration
must preserve these unresolved signals as well.

## Remaining limits and next-phase requirements

Conservative over-routing is intentional: unrecognised greetings/signatures,
bare absence without automation, repeated return times, polite-question opt-outs,
unfamiliar timing, collective pronouns and valid paraphrases outside the grammar
go to `llm`. Within-clause unknown qualifiers can prevent confirmation of an
otherwise likely restriction; the raw signal remains available. In contrast,
an independently supported restriction in a separate clause survives unknown
content, conditions, referrals or questions elsewhere.

Possible false bypasses remain literal-looking sarcasm, mistaken speaker
identity, omitted context external to the reply and meanings outside the English
pattern assumptions. The small visible dataset cannot establish a false-bypass
rate. Neither this policy nor its diagnostics is proof of semantic correctness.
Future evaluation must freeze ground truth before expanding the allowlist or
relaxing the grammar. See [actual routing results](routing_evaluation.md).

Qwen integration, failed-model handling, restriction reconciliation, business
priority/actions, human-review policy and the benchmark harness remain absent.
