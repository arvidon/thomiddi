# Deterministic semantic classifier

The rules-only baseline interprets reply text and returns the existing
`Interpretation` contract. It does not select a final primary intent, priority,
business action or human-review decision. It imports neither an LLM client nor a
router or policy implementation. No network access is needed.

## Files changed in this phase

- Created `src/rules.py`, `tests/test_rules.py` and `requirements-dev.txt`.
- Created `docs/rules.md` and `docs/rules_evaluation.md`.
- Generated `outputs/rules_semantics.json` under the existing ignored output
  directory.
- Updated `README.md`, `docs/design.md` and `docs/implementation_checklist.md`.
- Preserved the existing schemas, both prior test modules, sample/hard-case
  datasets, technical plan, runtime requirements and `.gitignore`.

## Interface

```python
from src.rules import analyze_reply, classify_reply
from src.schemas import ReplyInput

reply = ReplyInput(id="example", message="Please unsubscribe me.")
interpretation = classify_reply(reply)
interpretation, diagnostics = analyze_reply(reply)
print(interpretation.model_dump_json(indent=2))
```

Both classification functions also accept an input dictionary. They validate it
through `ReplyInput`; blank, oversized, non-string or otherwise malformed input
raises the documented Pydantic `ValidationError`. Invalid input does not become
fabricated semantic evidence. Batch handling and diagnostic error serialization
remain a separate phase. Valid but unsupported text returns an `ambiguous`
signal, `ambiguity_detected=true` and unresolved-context diagnostics.

`detect_signals(message)` is broad candidate detection for already validated
text. Its keyword spans are not confirmed intent classifications. For example,
it finds the unsubscribe candidate in “Please don't unsubscribe us”, while the
classifier abstains from an affirmative opt-out.

Downstream policy will consume `Interpretation`, not the candidate collection.
The router inspects `analyze_reply` diagnostics independently. Rule
signal IDs derive from intent type and original match offset, not input record
IDs. Repeated calls do not retain state or depend on call order.

## Implementation choices

The only application addition is `src/rules.py`: compiled pattern collections,
small evidence/context helpers and classification orchestration. Existing
Pydantic models are reused unchanged. Diagnostics use ordinary dictionaries
containing existing `EvidenceSpan` objects; there is no parallel semantic class
hierarchy. Serialize those objects with `model_dump(mode="json")` when saving
diagnostics, as in the generated evaluation artifact.

Matching is case insensitive where appropriate and operates on the original
string or a same-length mask. Quoted/forwarded text is masked without shifting
positions. Every emitted evidence object is a source slice with exact Unicode
character offsets. No amounts, counts, contact identities or dates are inferred
from unsupported text.

The classifier scans all clauses. Overlapping matches of the same intent and
scope are deduplicated; distinct scopes survive. Compatible absence/automation
matches are combined, while contradictory return dates are flagged. General
sender interest gives way to a more specific supported request, but independently
expressed tentative third-party interest is retained.

## Rule coverage

| Intent | Supported interpretation and safeguards |
| --- | --- |
| `unsubscribe` | Explicit unsubscribe/removal/stop-contact commands and negated contact commands such as “do not email”. Personal scope is retained. “us” or an omitted target is unknown scope; an explicit company/team restriction can be collective. Negated unsubscribe, questions about how to unsubscribe, reported requests and conditional restrictions remain candidates. |
| `meeting_request` | Direct requests to connect, schedule/arrange a call or meeting, or ask about meeting availability. Raw timing is attached where unambiguous. |
| `qualified_campaign_lead` | Requires a stated available budget and explicit creator requirements. A currency amount alone, price inquiry, conditional offer, hypothetical statement or reported third-party resource does not qualify. Competing budget statements cause abstention. |
| `rejection` | Explicit first-person disinterest, refusal or declining language. A polite agency-based decline is retained only when no active opportunity is found, with `explicit=false` and an ambiguity flag. |
| `deferred_interest` | Explicit later contact/follow-up or tentative reconsideration. Present inactivity and future time are preserved separately. |
| `pricing_inquiry` | Explicit charge/rate/fee/price/quotation/commercial-term questions or requests. Proposed campaign budgets do not themselves create pricing inquiries. |
| `out_of_office` | Explicit automated reply, first-person absence or return statement. Other instructions are still scanned and retained. Negated automation is not affirmative absence. |
| `conditional_interest` | Explicit commercial dependencies with recognized guarantees, exclusivity, previous terms or creator-delivery requirements. A grounded `other` condition can preserve an explicit commercial dependency without inventing its meaning. An incidental “if” is insufficient. |
| `referral` | Direct contact instructions naming a supported decision-maker role or a pronoun with an unambiguous preceding role. Role scope is separate from sender scope. Unknown identity/contact details remain missing context. |
| `coverage_inquiry` | Direct capability/geography questions, including creator provision in a named place. Assertions about operating somewhere do not become questions. Unresolved “that/there” references are flagged. |
| `general_interest` | Explicit interest or willingness to work together, without promoting compliments to commercial intent. Tentative interest remains tentative. |
| `ambiguous` | Abstention when no reliable intent can be established. Supported facts can still be preserved against the ambiguous signal. |

Conditions reference local intent IDs. Several conditions can qualify one
opportunity, and a condition can qualify supported future/dependent intents.
Unclear attachment to a simultaneous pricing/meeting request is flagged; the
condition stays attached to its conditional opportunity rather than silently
qualifying that separate request. Facts remain raw source text with references,
so conditional budgets are not converted into approved numeric resources.

## Reliability and future routing

| Future check | Available information |
| --- | --- |
| Explicit intent | `diagnostics["intent_checks"][signal.id]["explicit"]`; broad candidates are separate. |
| Resolved scope | Per-signal `scope_resolved`, the semantic `scope`/`scope_evidence`, and `restriction_scope`/referral flags. |
| Reversing negation or contextual ambiguity | `context_flags`, such as `reversing_negation`, `reported_or_third_party`, `hypothetical`, `conditional_restriction`, quoted/forwarded content and `Interpretation.ambiguity_detected`. |
| Competing signals | All retained intents, `multiple_intents`, broad candidates and explicit conflict flags. Multiple intents need not be contradictory. |
| Missing conversational context | `conversation_context_missing`, `missing_context`, unresolved previous terms/references and condition-dependency flags. |
| Source-span accounting | `evidence_span_coverage_complete`, `unaccounted_spans` and explicit `coverage_allowance_spans`. This accounts for selected spans and lexical allowances, not semantic completeness. |

These diagnostics do not implement a bypass decision. `semantic_completeness`
is always `"not_established"`; `ambiguity_detected=false` only means no implemented
uncertainty detector fired. `full_coverage` is a deprecated compatibility alias
for `evidence_span_coverage_complete`; new routing code must use the descriptive
name and must not treat either boolean as semantic certainty. The router must
assess all six criteria and scope/context flags together. Rules-only classification
attempts the entire taxonomy; initial hybrid bypass must permit only explicit
opt-outs and unambiguous automated out-of-office messages. A successful
rules-only pricing, campaign or meeting interpretation must not expand that
allowlist.

Unknown pricing, coverage, contact details and reference dates are separate from
linguistic ambiguity. For example, a fully understood pricing question can still
need approved prices. Missing previous terms or unresolved restriction scope
does make the semantic result incomplete. None of these flags is a final
human-review decision.

The [focused reliability review](rules_reliability_review.md) corrected interval
bookkeeping without changing linguistic intent patterns. Allowances are now
matched on untouched source text and exposed as spans. Unexplained symbols and
relationship words remain residual text. Raw opaque conditions are not counted
as understood, and inferred cross-clause fact attachment is explicitly flagged.
Exact span accounting is deterministic; the choice and meaning of those spans
remain heuristic. The existing `explicit` and `scope_resolved` fields describe
rule-pattern/category assignments, not independent proof of semantic truth.

## Limits

This is a conservative English pattern baseline. It cannot establish arbitrary
sarcasm, multilingual meaning, complex reference chains, geographic entity types
or every condition dependency. Creator descriptors/languages and role names are
limited vocabularies. Relative dates are never resolved using the machine clock.
Named personal contacts and provided email addresses outside the supported role
forms can remain unaccounted text; no address is invented.

Clause segmentation and contextual safeguards are heuristics. The coverage
allowance vocabulary can hide nuances in familiar polite phrases, and exact evidence
matching alone cannot prove semantic relevance. There may be false positives
and missed intents outside the regressions. In particular, hard-03 includes an
extra current rejection relative to the proposed semantic annotation, and
sample 04's agency-based rejection is deliberately marked implicit/incomplete.

See [actual evaluation results](rules_evaluation.md) for all thirteen messages,
evidence, scopes, conditions, missing context and expected-annotation differences.

## Routing integration additions

The separate [deterministic router](routing.md) now uses additive source-bound
pattern diagnostics from `inspect_bypass_patterns`. This helper reuses the
existing linguistic patterns; it neither selects a route nor grants permission
from `full_coverage`. Its anchored grammar is narrower than the baseline coverage
allowances and validates the corresponding semantic evidence and payload.
Existing public APIs and semantic contracts are unchanged.

Merged OOO fact attachment now checks every retained evidence clause, correcting
an artificial inference flag when automation precedes the absence statement.
All thirteen supplied interpretations remain unchanged. The source matching,
scope and clause assumptions are still not a semantic certainty guarantee.
