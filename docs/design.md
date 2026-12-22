# Requirements and initial design

## Source material

The three supplied screenshots contain the brief, ten original replies and the
submission checklist. `Thommidhi_Detailed_Technical_Plan.pdf` is a 13-page
implementation proposal revised 22 December 2026. The brief defines the minimum
deliverables; the plan adds architecture, policies and evaluation work.

## Requirements, constraints and deliverables

For each reply return intent, priority, recommended next action, supporting words
copied from the message and whether human review is needed. Preserve the input
message and correlate each result with its string ID.

Deliver runnable Python code, sample output for all ten original replies, three
difficult test cases, one explained limitation and short setup instructions. An
interface is not required. No purchased API key may be necessary.

The plan selects Python 3.11+, a CLI, JSON, conservative rules and local Qwen
inference. It additionally requests internal multi-intent interpretation,
deterministic business decisions, validation, per-record failure handling,
separate diagnostics and a comparison of rules-only, LLM-only and hybrid modes.
Exclude email sending, CRM changes, commercial commitments, frontend, database,
RAG, fine-tuning and multi-agent workflows.

The plan proposes 60 labelled examples, a grouped 20/40 development/held-out
split, repeated held-out runs and measured quality, safety and latency. These are
future deliverables; initialization produces no benchmark claims or predictions.

## Open policies and inconsistencies

| Issue | Interpretation for subsequent work |
| --- | --- |
| Plan policies are explicitly unconfirmed | Treat the taxonomy and mappings as proposed evaluation conventions, not established company policy. Confirm before freezing expected labels. |
| Pricing and referral review are conditional | No approved prices or verified referral directory were supplied. Propose review until the required information is available; never invent either. |
| Unsubscribe scope | Plan page 7 proposes no review for sample 02, but page 2 requires review for unclear scope. Do not infer organisation-wide suppression from “us”; confirm the applicable contact/list scope. |
| Commercial terms and coverage | Sales guarantees, exclusivity, creator availability, campaign feasibility and Dubai coverage are unknown. Recommend verification without commitments. |
| Relative or incomplete dates | No message receipt date, business timezone, March year or Onam year/cutoff was supplied. Preserve “tomorrow”, “Monday”, “March” and “before Onam” verbatim; do not infer dates from the machine clock. |
| Priority | The plan defines handling urgency, not conversion likelihood. Exact urgency thresholds and ordering of otherwise equal engagement intents need agreement. |
| Meeting/deferred review | The plan's routine no-review examples assume an approved process and sufficient scheduling context. Neither live calendars nor scheduling permissions were supplied. |
| Hard-case authorship | The brief asks for three cases of our own; page 9 already supplies three authored cases. Preserve those exact texts and flag whether the evaluator expects newly authored alternatives. |
| Held-out evaluation | Plan page 9 exposes the three hard cases during design, while page 11 suggests keeping them held out. They can be acceptance cases, but any use for tuning must be disclosed and cannot count as independent held-out evidence. |
| Model requirements | The brief permits rules alone; the plan selects a local model and three comparison modes. Keep a no-model path. Installation, download and licensing checks belong to model integration. |
| Deadline | The PDF attributes 3 January 2027, 11:59 PM IST to an earlier brief. That date is absent from the supplied brief screenshots, so it remains unverified. |
| Failure behaviour | The plan allows either a documented input error or safe ambiguous result. Proposed contract: invalid records produce separate indexed errors; valid records with failed interpretation later produce an ambiguous recommendation. Other records continue. |

## Schema review findings

The existing datasets contain input records only. No standalone expected-output
JSON or JSON Schema files were supplied; executable expectations live in
`tests/test_schemas.py`, and hard-case outcomes are described in plan page 9.
Both datasets, the existing test module and the supplied PDF were preserved
byte-for-byte, verified using SHA-256 checksums.

| Difference | Engineering decision |
| --- | --- |
| Plan page 6 uses `scope="marketing_team"`, while the closed scope vocabulary excludes that value. | Keep the existing scope vocabulary. Represent a referred team using `referred_contact` with the actual team phrase as `scope_evidence`; do not broaden an unsubscribe scope. |
| The illustrative plan object uses a single evidence string and omits signal IDs, temporal fields and extracted context. | Treat it as an illustration, not a valid full payload. The complete contract requires evidence lists, explicit nullable fields and local IDs for dependency validation. Do not silently accept missing fields. |
| The brief requires five decision fields; the plan adds `id`. | Keep exactly the five fields plus the correlation ID. Internal semantic objects and diagnostics cannot appear in final output. |
| Existing `Intent` and `Priority` types are `Literal` string enumerations. | Retain this public interface and its twelve/three closed values; Pydantic emits JSON Schema enums. Python `Enum` classes are unnecessary for validation and would change existing schema introspection. |
| The plan allows phrases or spans; existing evidence was text only. | Add an optional structured span form while retaining the existing text form and unchanged serialization for existing payloads. |
| The plan requires temporal relationships; existing temporal qualifiers were only raw text. | Accept an explicit evidence/relation object as well as the original raw-text form. Neither form invents a calendar date. |

These decisions settle representation differences only. They do not approve the
business policies or freeze new expected classification outcomes. In particular,
the plan's human-review defaults and unresolved opt-out scope remain open.

## Environment and minimal dependencies

Verified at initialization: Python 3.14.5, Python 3.12.14, pip, venv, unittest,
Git 2.50.1 and uv 0.13.6. The `.venv` uses Python 3.14.5 and Pydantic 2.14.3.
Ollama, standalone Pytest and Ruff were not available on PATH. Ollama/model
availability is deferred to the local-AI phase. Poppler was unavailable; the plan
was extracted and rendered using macOS PDFKit outside the project environment.

Pydantic is needed now for contracts and JSON Schema. HTTPX, Pytest, NumPy and
scikit-learn are deferred until implementation or evaluation actually needs
them. The standard library supplies JSON handling and current contract tests.

## Proposed closed intent taxonomy

All labels are mutually exclusive only in the final primary-intent field.
Internal interpretation may retain several supported intents. The table records
the plan's proposed defaults; it is not an implemented policy lookup.

| Intent | Meaning | Proposed urgency / review |
| --- | --- | --- |
| `meeting_request` | Requests a meeting or call. | High / routine if sufficient approved scheduling context. |
| `unsubscribe` | Requests stopping communication within the stated scope. | High / review if scope or secondary contact action is unclear. |
| `qualified_campaign_lead` | States actionable campaign requirements and resources. | High / review feasibility. |
| `rejection` | Declines engagement without an overriding request or opportunity. | Low / routine when unambiguous. |
| `deferred_interest` | Defers engagement or requests a later follow-up. | Medium / routine when timing is actionable. |
| `pricing_inquiry` | Requests prices, fees or revised pricing. | Medium / review if approved pricing is unavailable. |
| `out_of_office` | Communicates automated absence or return timing. | Low / routine absent competing restrictions. |
| `conditional_interest` | Makes engagement dependent on terms or conditions. | High for explicit commercial risk; otherwise medium / review. |
| `referral` | Directs contact to another person or team. | Medium / review if identity, contact details or permission need verification. |
| `coverage_inquiry` | Asks about service or geographic coverage. | Medium / review coverage. |
| `general_interest` | Expresses interest without a more specific supported request. | Medium / routine clarification. |
| `ambiguous` | Meaning/context is insufficient or interpretation failed. | Medium by default / review; retain any confirmed higher-urgency restriction. |

Positive sentiment alone does not establish a qualified lead. A mandatory sales
guarantee or exclusivity requirement must remain attached to its opportunity.
Existing-agency context is not an unconditional rejection when the message also
describes an opportunity. Tentative interest from a referred third party remains
tentative.

The proposed precedence preserves restrictions first, then commercial risks,
qualified opportunities, active engagement and deferred/inactive engagement.
An active pricing request can outrank future interest; unknown previous terms
alone do not establish urgent commercial risk. Preserve secondary actions and
scope. `human_review=false` never authorizes automatic action.

## External data contracts

Input is a UTF-8 JSON array of objects with exactly `id` and `message` fields.
`ReplyInput` validates an individual object. IDs are unique, nonblank strings;
messages are nonblank strings. Text is retained exactly, including whitespace,
punctuation and Unicode. Values are never coerced from numbers or booleans.

Initial technical limits are 128 characters per ID and 6,000 Unicode characters
per message. These are explicit implementation defaults, not brief requirements
or guarantees that a message fits the model's 4,096-token context. The model phase
must budget prompt/schema/output tokens and reject oversized input without
truncation. Input/file/batch size limits remain to be specified with the CLI.

`ReplyResult` has exactly these six fields:

| Field | Contract |
| --- | --- |
| `id` | Original string identifier. |
| `intent` | One of the twelve intent labels. |
| `priority` | `high`, `medium` or `low`. |
| `next_action` | Nonblank recommendation; chosen later by business policy. |
| `supporting_words` | List of nonblank verbatim phrases from the original message. Must be nonempty for a non-ambiguous result. |
| `human_review` | Strict boolean; chosen later by business policy. |

An ambiguous abstention may have no supporting words. The shape validator cannot
establish that a quote is grounded or semantically supports the result; a future
evidence validator must check the original message, including negation and
conditions. The final validator must also check ID correlation and policy rules.

`RecordError` defines a separate diagnostic item: zero-based `record_index`, a
valid `id` if recoverable (otherwise null), `code` and nonblank `detail`.
Codes are `invalid_record`, `invalid_id`, `duplicate_id`, `invalid_message` and
`message_too_long`. The CLI will validate records individually, report all
occurrences of duplicate IDs as errors and continue processing other valid IDs.
Malformed JSON or a non-array top-level value is a file-level error. Error
details must not include raw private correspondence. No loader or error-handling
implementation is included in this phase.

## Internal interpretation contract

`Interpretation` is separate from the final business recommendation. It has:

- `intents`: nonempty list of `IntentSignal` objects, each with a unique local
  `id`, closed `type`, `scope`, nullable `scope_evidence`, verbatim `evidence`
  list, nullable `temporal_qualifier` and strict `tentative` boolean. A temporal
  qualifier can be the original raw text or a `TemporalContext` object.
- `extracted_context`: grounded `ContextFact` objects, with a closed `field`,
  verbatim `evidence` and the `intent_ids` they describe. Store raw text rather
  than inferred amounts, dates or counts.
- `conditions`: `Condition` objects with closed `type`, verbatim `evidence`,
  strict `mandatory` flag and nonempty `intent_ids` identifying the affected
  opportunities. Shared intent references preserve condition dependencies;
  duplicate and nonexistent references are rejected. Several conditions can
  qualify the same opportunity, and one condition can qualify several intents.
- `ambiguity_detected`: strict boolean, which is not the only future review
  trigger.
- `missing_context`: closed vocabulary identifying information to clarify.

Scope values are `sender`, `organisation`, `referred_contact` and `unknown`.
Context fields are `budget`, `creator_count`, `language`, `timing`, `location`,
`requirements`, `existing_agency` and `referral_contact`. Condition types are
`sales_guarantee`, `exclusivity`, `prior_terms`, `delivery_requirement` and `other`.
Missing-context values are `approved_pricing`, `referral_contact`, `prior_terms`,
`coverage`, `reference_date`, `restriction_scope`, `campaign_details` and `other`.
These internal vocabularies are initial schema choices and may be versioned as
real interpretation needs emerge.

`Evidence` accepts a nonblank verbatim phrase or an `EvidenceSpan` object with
`text`, `start` and `end`. Offsets are zero-based Unicode character positions in
the original message, with an exclusive end. Pydantic enforces nonnegative
offsets, strict integer types and `end - start == len(text)`. Evidence is attached
to the actual intent, scope, condition, contextual fact or temporal qualifier.
Only the internal schema accepts span objects; final `supporting_words` remain
strings as required by the assignment.

`TemporalContext` has required `evidence` and `relation` fields. Its relation is
one of `current`, `future`, `return`, `deadline` and `unknown`. For example,
`{"evidence": "in March", "relation": "future"}` preserves the original wording
and the future relationship without guessing a year. Scope stays a closed
category with separate evidence, preserving both the restriction's category and
the referred contact's actual description.

All object fields are required, with explicit nulls where permitted; unknown
keys are rejected. Non-ambiguous signals need evidence. Reference integrity is
validated, but grounding and semantic completeness need the original message and
belong to the evidence-validation phase. Model output cannot set priority,
actions or human review. JSON Schema is generated from the Pydantic models on
demand, avoiding duplicate hand-maintained schema files. Validation follows
[Pydantic's strict configuration](https://pydantic.dev/docs/validation/latest/api/pydantic/config/).

## Schema-phase verification and remaining limits

Executed `.venv/bin/python -m unittest discover -s tests -v`: 32 tests passed
(the original 15 plus 17 new tests). Executed
`.venv/bin/python -m pip --no-cache-dir check`: no broken requirements.
All ten original replies and three hard cases conform to the input contract and
have distinct IDs. The existing test file, both datasets and PDF have identical
checksums before and after this phase.

New coverage includes all three hard-case semantic patterns: scoped personal
opt-out with tentative referral, simultaneous mandatory guarantee/exclusivity,
and pricing plus future conditional interest. These are manually specified
contract examples, not generated classifications. Other tests cover structured
Unicode spans, temporal relations, unsupported nested vocabulary, missing/extra
fields, strict booleans, malformed JSON and final-output separation.

At schema-phase closure, no dependencies or implementation modules beyond the
existing Pydantic schema module were needed. The verification runtime was Python 3.14.5; the
advertised Python 3.11+ range has not been tested across interpreters.

Structural validation cannot prove that supplied text occurs in the source,
that evidence is semantically relevant, or that all intents and conditions were
retained. Span-length checks do not check source bounds or quote equality.
Cross-field validators also enforce constraints beyond those expressible in the
generated JSON Schema alone. The subsequent rules-only phase now emits and tests
source-sliced evidence; a shared model-output grounding validator, batch-ID
uniqueness, business-policy decisions and model integration remain future work.
See [rules interface and implementation decisions](rules.md) and
[actual thirteen-case results](rules_evaluation.md) for current behaviour.

## Data provenance

`data/sample_replies.json` transcribes the ten originals from
`Screenshot 2026-12-23 at 12.06.17 AM.png`. No missing originals were invented.
`data/hard_cases.json` transcribes page 9 of the technical plan, preserving curly
apostrophes and joining visual line wraps with spaces; surrounding quotation
marks are presentation, not message content. Neither dataset embeds labels or
predicted outputs.
