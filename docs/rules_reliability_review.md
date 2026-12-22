# Rules-only reliability review

The review found coverage-accounting defects and misleading implications in the
old diagnostic name. Those defects are fixed without adding intent patterns,
changing schemas, changing existing tests/expected outcomes, or implementing
routing. All thirteen original intent, scope, evidence, condition and extracted
context payloads match the pre-review saved baseline exactly. Reliability flags
and missing-context metadata are intentionally more conservative.

## How coverage is calculated

1. Collect accepted intent-pattern spans, extracted-fact spans, timing spans and
   recognized condition-predicate/marker spans. A large raw condition quote is
   not automatically credited as understood text.
2. Blank those intervals in a same-length copy of the original message. This is
   character-position accounting, not inference of meaning.
3. Find a small lexical allowance list in the **original** message, not in the
   blanked copy. Use only occurrences that do not overlap an accounted interval.
   Expose every such occurrence in `coverage_allowance_spans`.
4. Preserve remaining non-formatting characters as exact source intervals,
   including unfamiliar symbols and emoji. Only whitespace and the finite
   punctuation set `.,!?;:` are excluded from this accounting. That exclusion
   does not mean punctuation has no linguistic meaning.
5. Set `evidence_span_coverage_complete` to whether the residual interval list
   is empty. An unknown condition or inferred cross-clause association can still
   make the interpretation ambiguous even when all characters are accounted for.

Unmatched intervals are joined only across whitespace in the original source;
blanked spans cannot reappear inside an unmatched interval.

## Confirmed implementation defects and corrections

| Finding | Correction |
| --- | --- |
| Emoji/symbol-only residuals were silently discarded by a word-character filter. | Keep non-formatting symbols as residual source spans and flag unaccounted content. |
| An allowance such as “sounds interesting” could be synthesized across a blanked-out matched request. | Match allowances on untouched source text and reject overlap with already accounted intervals. |
| Contrast, conjunction and qualification words were globally removed as “harmless”. | Retain unexplained `but`, `however`, `and`, `again`, `instead` and `anyway`. Do not assume they are irrelevant. |
| A whole raw `other` condition, or unknown prefix preceding a known guarantee, could consume unexplained obligations. | Count only recognized condition predicates and bounded marker/subject scaffolding; preserve the full quote as evidence. Flag `uninterpreted_condition` for opaque `other` conditions. |
| Context facts attached to a different clause's intent without exposing that association as inferred. | Add `context_attachment_inferred`; retain the original facts and references and mark detected ambiguity. |
| Unmatched fragments could be joined across blanked matches, reintroducing matched text into an “unaccounted” quote. | Group only genuinely adjacent residual source intervals. |

The condition-coverage helper uses the same quote/forwarding mask as the main
classifier. Its bounded marker/subject handling is coverage bookkeeping, not a
new intent or semantic interpretation rule.

## Diagnostic names and guarantees

| Field | What it actually establishes |
| --- | --- |
| `evidence_span_coverage_complete` | All residual non-formatting text is accounted for by the selected source spans and explicitly exposed lexical allowances. This is not semantic completeness. |
| `coverage_allowance_spans` | Exact source intervals treated as lexical allowances. Their contextual harmlessness remains an assumption. |
| `unaccounted_spans` | Actual remaining source fragments, including symbols, rather than invented combinations of separated text. |
| `semantic_completeness` | Always `"not_established"`. The classifier makes no general claim of complete language understanding. |
| `ambiguity_detected` | At least one implemented uncertainty detector fired. **False means no detector fired, not certainty.** |
| `full_coverage` | Deprecated compatibility alias for `evidence_span_coverage_complete`; retained so existing callers/tests do not break. New routing code must not consume it as a completeness or bypass guarantee. |

Deterministic guarantees are reproducible computation, Pydantic structural
validation, source-grounded evidence/offsets, explicit residual accounting and
preservation of an already accepted restriction when later uncertainty flags
are added. These are computational guarantees, not guarantees that the chosen
intent, scope, condition dependency or entity type is semantically correct.

Explicitness and scope diagnostics likewise describe the rule's pattern/category
assignment. They are not independently verified facts about all possible readings
of a message. No priority, final action or human-review policy was introduced.

## Observed before/after probes

Before this review, the first six probes below all had `full_coverage=true` and
`ambiguity_detected=false`. Current values are actual executions:

| Probe | Evidence-span coverage | Detected ambiguity | Current observation |
| --- | --- | --- | --- |
| Please unsubscribe me. 🚫 | false | true | Restriction retained; 🚫 is an unmatched symbol. |
| Sounds please unsubscribe me interesting. | false | true | Restriction retained; “Sounds” and “interesting” remain distinct gaps. |
| Please unsubscribe me. However. | false | true | Restriction retained; “However” is no longer discarded. |
| Please unsubscribe me. We are interested only if flibbertigibbet protocols align. | false | true | Restriction retained; the opaque condition is preserved and marked uninterpreted. |
| We are interested only if flibbertigibbet holds and you guarantee sales. | false | true | The guarantee is retained, but its unknown prefix remains unaccounted. |
| Please unsubscribe me. In March. | true | true | Raw March timing is retained; attachment to the opt-out is explicitly inferred. |

Independent opt-outs followed by a negated opt-out, quotation, third-party report,
unknown condition or unknown sentence remain in the interpretation. The extra
content is flagged instead of deleting the accepted restriction. Both requests
in “Please unsubscribe me. Please send pricing.” survive; its span coverage is
complete, `multiple_intents=true`, but semantic completeness is still not
established. Known negation such as “cannot proceed unless you guarantee sales”
continues to retain its condition and meaningful negation.

## Current supplied-message diagnostics

Intent/condition/context payloads are unchanged for every row. Metadata changes
must not be read as changed expected answers.

| ID | Evidence-span coverage | Detected ambiguity | Observed flags |
| --- | --- | --- | --- |
| 01 | true | false | none |
| 02 | true | true | `unresolved_restriction_scope` |
| 03 | true | true | `context_attachment_inferred` |
| 04 | false | true | `implicit_agency_decline`, `unaccounted_content` |
| 05 | true | true | `context_attachment_inferred` |
| 06 | true | false | none |
| 07 | true | false | none |
| 08 | false | true | `unaccounted_content` |
| 09 | false | true | `unaccounted_content` |
| 10 | true | true | `context_attachment_inferred` |
| hard-01 | false | true | `unaccounted_content` |
| hard-02 | false | true | `context_attachment_inferred`, `unaccounted_content` |
| hard-03 | false | true | `unaccounted_content`, `unresolved_conversation` |

The earlier [thirteen-case report](rules_evaluation.md) and
`outputs/rules_semantics.json` remain historical pre-review results. Current
structured interpretations, diagnostics and fourteen review probes are saved in
[`outputs/rules_reliability_review.json`](../outputs/rules_reliability_review.json).
Generated outputs are ignored by version control and are not test prerequisites.

## Inherent limits preserved rather than patched with more patterns

**Potential false positives:** A fully matched “Please unsubscribe me?” still
produces an opt-out with no detected ambiguity. Whether it is a direct request,
a quoted echo without recognized delimiters, or a contextual question is not
proved by lexical accounting. Sarcasm, indirect reporting, unsupported quotation
formats and mistaken geographic entity types can also fool the interpretation.
“Do you cover Warranty?” is fully covered, but a capitalized noun is not proof
of a geographic location. These remain heuristic interpretation limits.

**Potential false negatives:** “Would you mind taking my address off your list?”
is a plausible opt-out paraphrase that currently abstains. The same-clause
“Please unsubscribe me, and if we had funding we might reconsider” also abstains
because broad conditional/hypothetical safeguards cannot establish independent
scope. Its opt-out candidate remains available in diagnostics, but there is no
confirmed restriction in the semantic output. No new sentence-splitting or
paraphrase exceptions were added to conceal these limits.

**Conservative coverage false negatives:** Clear referrals ending in “instead”,
known conditions joined by “and agree”, and obvious cross-clause campaign facts
can now have incomplete coverage or an uncertainty flag. Those words and links
are no longer silently assumed harmless/settled. This increases abstention/model
work in exchange for avoiding an unjustified certainty claim; it does not remove
the supported semantic signals.

Source occurrence and exact offsets do not prove relevant evidence. Recognized
spans can still encode the wrong role, scope, negation relationship or attachment.
The allowance vocabulary and finite punctuation exclusion also remain assumptions
about text accounting. Exhaustive semantic completeness cannot be obtained by
extending this regex collection.

## Tests and integration readiness

- Baseline before changes: **140 tests passed, 95 subtests passed**.
- `.venv/bin/python -m pytest tests/test_rules_reliability.py -q`:
  **30 passed**.
- `.venv/bin/python -m pytest -q`:
  **170 passed, 95 subtests passed**.
- `.venv/bin/python -m pip --no-cache-dir check`:
  **No broken requirements found**.
- One-off comparison against all thirteen saved baseline results confirmed
  unchanged intents, scopes, evidence, temporal qualifiers, conditions and facts.
- Hash checks confirmed unchanged schemas, both original schema test modules,
  the entire prior rules test module and both input datasets. No dependencies
  were added and no previous test assertions were relaxed.

The classifier is ready to be consumed as a **conservative signal source** by a
future router. It is not a semantic-completeness oracle or an independently safe
automatic-bypass gate. Routing must assess the original message, scope, contextual
hazards, competing requests, missing context and residual text together; initial
bypass must remain limited to eligible explicit opt-outs and automated absence
messages. A true accounting flag or false ambiguity flag alone must never grant
bypass. Uncertain candidates and accepted restrictions must remain accessible for
later reconciliation. Routing and LLM integration were not implemented.
