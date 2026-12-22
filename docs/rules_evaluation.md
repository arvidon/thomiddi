# Rules-only semantic evaluation

This is the historical baseline snapshot from before the focused reliability
review. Its semantic payloads are preserved. Coverage names, accounting and
uncertainty metadata have since been tightened; see the
[current reliability review](rules_reliability_review.md) for current diagnostics
and test results.

This report records actual deterministic results for the ten supplied replies and
three supplied hard cases. The original inputs, schema tests, schemas and plan
were not changed. Expected comparisons refer to the existing proposed scenario
annotations; no new expected-output dataset was manufactured. This is a
13-case inspection, not a held-out benchmark or classifier accuracy claim.

## Verification

- `.venv/bin/python -m pytest tests/test_rules.py -q`: **108 passed**.
- `.venv/bin/python -m pytest -q`: **140 passed, 95 subtests passed**,
  including all 32 existing schema tests.
- `.venv/bin/python -m pip --no-cache-dir check`: **No broken requirements found**.
- Python **3.14.5**, Pydantic **2.14.3**, Pytest **9.2.0**.
- SHA-256 checksums confirmed that both input datasets, both existing test modules,
  `src/schemas.py` and the supplied PDF remain unchanged.
- Development dependencies were installed from local cached wheels using
  `--no-index`; no network requests were used.

Complete structured results and diagnostics are in
[`outputs/rules_semantics.json`](../outputs/rules_semantics.json). Offsets below
are zero-based Unicode character positions, with an exclusive end. The artifact
is generated output under the existing ignored `outputs/` directory.

## Actual results

### 01

Message: Sounds interesting. Can we connect tomorrow?

- Intent `meeting_request` (`meeting_request-20`): scope `organisation`; explicit **true**; tentative **false**.
  Evidence: “Can we connect” [20, 34).
  Scope evidence: “we” [24, 26).
  Temporal qualifier: `future`, “tomorrow” [35, 43).
- Context: `timing` “tomorrow” [35, 43) → `meeting_request-20`.
- Conditions: none.
- Missing context: `reference_date`.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches the proposed meeting intent. “tomorrow” stays relative; no calendar date is invented.

### 02

Message: Please remove us from your mailing list.

- Intent `unsubscribe` (`unsubscribe-0`): scope `unknown`; explicit **true**; tentative **false**.
  Evidence: “Please remove us from your mailing list” [0, 39).
  Scope evidence: “us” [14, 16).
- Context: none.
- Conditions: none.
- Missing context: `other`, `restriction_scope`.
- Ambiguous/incomplete: **true**. Full meaningful-text coverage heuristic: **true**. Flags: `unresolved_restriction_scope`.
- Unaccounted text: none.
- Expected comparison: Matches the proposed unsubscribe intent, but “us” does not establish an organisation-wide restriction. Scope remains unknown and the interpretation is incomplete, unlike treating this as an unconditional routine opt-out.

### 03

Message: We have ₹75,000 available. Need two Malayalam creators before Onam.

- Intent `qualified_campaign_lead` (`qualified_campaign_lead-0`): scope `organisation`; explicit **true**; tentative **false**.
  Evidence: “We have ₹75,000 available” [0, 25); “Need two Malayalam creators” [27, 54).
  Scope evidence: “We” [0, 2).
  Temporal qualifier: `deadline`, “before Onam” [55, 66).
- Context: `budget` “We have ₹75,000 available” [0, 25) → `qualified_campaign_lead-0`; `creator_count` “two Malayalam creators” [32, 54) → `qualified_campaign_lead-0`; `requirements` “Need two Malayalam creators” [27, 54) → `qualified_campaign_lead-0`; `language` “Malayalam” [36, 45) → `qualified_campaign_lead-0`; `timing` “before Onam” [55, 66) → `qualified_campaign_lead-0`.
- Conditions: none.
- Missing context: `reference_date`.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches the proposed qualified campaign lead. Budget, creator count, language and deadline are retained; feasibility or creator availability is not asserted.

### 04

Message: Thanks, but we already work with an agency.

- Intent `rejection` (`rejection-12`): scope `organisation`; explicit **false**; tentative **false**.
  Evidence: “we already work with an agency” [12, 42).
  Scope evidence: “we” [12, 14).
- Context: `existing_agency` “we already work with an agency” [12, 42) → `rejection-12`.
- Conditions: none.
- Missing context: `other`.
- Ambiguous/incomplete: **true**. Full meaningful-text coverage heuristic: **true**. Flags: `implicit_agency_decline`.
- Unaccounted text: none.
- Expected comparison: Retains the proposed rejection label only as an implicit agency-based decline. It is explicitly marked incomplete and non-explicit, rather than claiming a definitive refusal.

### 05

Message: Not now. Please reach out again in March.

- Intent `deferred_interest` (`deferred_interest-9`): scope `sender`; explicit **true**; tentative **false**.
  Evidence: “Please reach out again” [9, 31).
  Scope evidence: none.
  Temporal qualifier: `future`, “in March” [32, 40).
- Context: `timing` “Not now” [0, 7) → `deferred_interest-9`; `timing` “in March” [32, 40) → `deferred_interest-9`.
- Conditions: none.
- Missing context: `reference_date`.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches deferred interest. Both present “Not now” and future “in March” survive as temporal context.

### 06

Message: What exactly do you charge?

- Intent `pricing_inquiry` (`pricing_inquiry-0`): scope `sender`; explicit **true**; tentative **false**.
  Evidence: “What exactly do you charge” [0, 26).
  Scope evidence: none.
- Context: none.
- Conditions: none.
- Missing context: `approved_pricing`.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches pricing inquiry. Approved pricing is unavailable; no price is invented.

### 07

Message: I'm away until Monday. This is an automated response.

- Intent `out_of_office` (`out_of_office-0`): scope `sender`; explicit **true**; tentative **false**.
  Evidence: “I'm away” [0, 8); “This is an automated response” [23, 52).
  Scope evidence: “I” [0, 1).
  Temporal qualifier: `return`, “until Monday” [9, 21).
- Context: `timing` “until Monday” [9, 21) → `out_of_office-0`.
- Conditions: none.
- Missing context: `reference_date`.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches out of office. The absence and automation matches are merged into one intent with both evidence spans.

### 08

Message: Great idea, but we cannot proceed unless you guarantee sales.

- Intent `conditional_interest` (`conditional_interest-16`): scope `organisation`; explicit **true**; tentative **false**.
  Evidence: “we cannot proceed unless you guarantee sales.” [16, 61).
  Scope evidence: “we” [16, 18).
- Context: none.
- Conditions: `sales_guarantee`, mandatory **true**, “unless you guarantee sales” [34, 60) → `conditional_interest-16`.
- Missing context: none.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches conditional interest with a mandatory sales-guarantee dependency. The negation in “cannot proceed unless” is preserved.

### 09

Message: Please speak to our marketing head instead.

- Intent `referral` (`referral-0`): scope `referred_contact`; explicit **true**; tentative **false**.
  Evidence: “Please speak to our marketing head” [0, 34).
  Scope evidence: “our marketing head” [16, 34).
- Context: none.
- Conditions: none.
- Missing context: `referral_contact`.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches referral. The role is grounded, but no personal identity or contact details are invented.

### 10

Message: We're interested in Dubai, not India. Do you cover that?

- Intent `coverage_inquiry` (`coverage_inquiry-38`): scope `sender`; explicit **true**; tentative **false**.
  Evidence: “Do you cover that” [38, 55).
  Scope evidence: none.
- Context: `location` “in Dubai, not India” [17, 36) → `coverage_inquiry-38`.
- Conditions: none.
- Missing context: `coverage`.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches coverage inquiry. “in Dubai, not India” is preserved as location evidence, including the exclusion. The pronoun “that” has geographic context in the preceding clause.

### hard-01

Message: Please remove me from your mailing list. However, our marketing head might be interested in working with your Malayalam creators. You can reach out to her instead.

- Intent `unsubscribe` (`unsubscribe-0`): scope `sender`; explicit **true**; tentative **false**.
  Evidence: “Please remove me from your mailing list” [0, 39).
  Scope evidence: “me” [14, 16).
- Intent `general_interest` (`general_interest-50`): scope `referred_contact`; explicit **true**; tentative **true**.
  Evidence: “our marketing head might be interested in working with your Malayalam creators” [50, 128).
  Scope evidence: “our marketing head” [50, 68).
- Intent `referral` (`referral-130`): scope `referred_contact`; explicit **true**; tentative **false**.
  Evidence: “You can reach out to her” [130, 154).
  Scope evidence: “our marketing head” [50, 68).
- Context: `language` “Malayalam” [110, 119) → `general_interest-50`.
- Conditions: none.
- Missing context: `referral_contact`.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches personal unsubscribe, referral and tentative third-party interest. The marketing head's possible interest is not promoted to a qualified lead.

### hard-02

Message: We’re currently working with another agency, but we could allocate ₹1.5 lakh for two creators if you guarantee at least 500 sales and agree not to work with our competitors.

- Intent `conditional_interest` (`conditional_interest-49`): scope `organisation`; explicit **true**; tentative **true**.
  Evidence: “we could allocate ₹1.5 lakh for two creators if you guarantee at least 500 sales and agree not to work with our competitors.” [49, 173).
  Scope evidence: “we” [49, 51).
- Context: `existing_agency` “We’re currently working with another agency” [0, 43) → `conditional_interest-49`; `budget` “we could allocate ₹1.5 lakh” [49, 76) → `conditional_interest-49`; `creator_count` “two creators” [81, 93) → `conditional_interest-49`; `requirements` “for two creators” [77, 93) → `conditional_interest-49`.
- Conditions: `sales_guarantee`, mandatory **true**, “if you guarantee at least 500 sales” [94, 129) → `conditional_interest-49`; `exclusivity`, mandatory **true**, “if you guarantee at least 500 sales and agree not to work with our competitors” [94, 172) → `conditional_interest-49`.
- Missing context: none.
- Ambiguous/incomplete: **false**. Full meaningful-text coverage heuristic: **true**. Flags: none.
- Unaccounted text: none.
- Expected comparison: Matches conditional interest, both mandatory sales-guarantee and exclusivity conditions, and agency/budget/creator context. The conditional budget is not treated as an unconditional qualified lead.

### hard-03

Message: We’re not looking to onboard anyone this quarter. Could you send your revised pricing anyway? We might reconsider in March, provided the terms we discussed previously still apply.

- Intent `rejection` (`rejection-0`): scope `organisation`; explicit **true**; tentative **false**.
  Evidence: “We’re not looking to onboard anyone” [0, 35).
  Scope evidence: “We” [0, 2).
  Temporal qualifier: `current`, “this quarter” [36, 48).
- Intent `pricing_inquiry` (`pricing_inquiry-50`): scope `sender`; explicit **true**; tentative **false**.
  Evidence: “Could you send your revised pricing” [50, 85).
  Scope evidence: none.
- Intent `conditional_interest` (`conditional_interest-94`): scope `organisation`; explicit **true**; tentative **true**.
  Evidence: “We might reconsider in March, provided the terms we discussed previously still apply.” [94, 179).
  Scope evidence: “We” [94, 96).
  Temporal qualifier: `future`, “in March” [114, 122).
- Intent `deferred_interest` (`deferred_interest-94`): scope `organisation`; explicit **true**; tentative **true**.
  Evidence: “We might reconsider” [94, 113).
  Scope evidence: “We” [94, 96).
  Temporal qualifier: `future`, “in March” [114, 122).
- Context: `timing` “this quarter” [36, 48) → `rejection-0`; `timing` “in March” [114, 122) → `conditional_interest-94`, `deferred_interest-94`.
- Conditions: `prior_terms`, mandatory **true**, “provided the terms we discussed previously still apply” [124, 178) → `conditional_interest-94`, `deferred_interest-94`.
- Missing context: `approved_pricing`, `other`, `prior_terms`, `reference_date`.
- Ambiguous/incomplete: **true**. Full meaningful-text coverage heuristic: **true**. Flags: `unresolved_conversation`.
- Unaccounted text: none.
- Expected comparison: Disagrees with the proposed exact intent set: it adds a current, quarter-qualified rejection to pricing inquiry, deferred interest and conditional interest. The existing semantic example lists only those latter three. This extra label is a known possible overclassification, retained and reported rather than changing expected answers. Previous terms remain unresolved; no primary intent is chosen.

## Interpretation of results

All thirteen messages retain their main expected semantic signals. That is not a
claim of exact-set accuracy: hard-03 has an extra rejection label. Sample 02 has
unresolved opt-out scope, sample 04 is an implicit decline, and hard-03 depends on
missing prior terms; all three are explicitly marked incomplete. No final
priority, recommended action, human-review flag or primary-intent selection was
computed. Missing pricing, coverage, contact or reference-date information can
coexist with an otherwise understood message; it does not by itself imply
linguistic ambiguity.

The rule patterns and this dataset are visible during development. These results
must not be represented as independent held-out model evaluation. Fixed original
fixtures and expected outcomes remain unchanged.

## Known limitations and upcoming routing

- English patterns cover specific constructions, not arbitrary natural language.
  Unsupported wording, quotes, forwarded text, reported requests and conditional
  restrictions normally produce abstention or an incomplete result.
- Sample 04's inferred rejection may overstate an agency relationship. Its
  `explicit=false` diagnostic and ambiguity flag preserve that limitation.
- Hard-03's additional current rejection may be incorrect under a taxonomy that
  represents present inactivity only as timing context. This discrepancy is not
  hidden by changing the proposed expected annotations.
- Clause boundaries, reference resolution and conditional dependencies are
  heuristic. Adjacent facts may be associated with the same opportunity without
  proving a discourse-level relationship. Uncertain condition attachment is
  flagged; complex unsupported relationships still need semantic inference.
- Creator descriptors/languages use a limited vocabulary. Location extraction
  uses capitalized phrases in geographic constructions, not a geographic
  database. Negation, sarcasm, multilingual text and unfamiliar terms can still
  be missed or misread.
- All emitted evidence is sliced from the original text. Exact occurrence and
  offset correctness do not establish semantic relevance or completeness.
- `full_coverage` measures unaccounted text after recognized spans and a small
  salutation/politeness allowlist. It is a heuristic, not proof of complete
  understanding; consult ambiguity flags, candidates and context as well.
- Rules-only interpretation attempts all categories. Future hybrid bypass must
  initially be restricted to explicit opt-outs and unambiguous automated
  out-of-office messages, with all six criteria checked independently.

See [the rules interface and decisions](rules.md) for API details and the mapping
from diagnostics to the future router's six checks. No router, business policy,
LLM client or benchmarking harness was introduced in this phase.
