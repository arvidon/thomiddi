# Thommidhi outreach reply assistant

A Python decision-support tool for brand outreach replies. The assignment requires
intent, priority, recommended next action, verbatim supporting words and a human
review flag for each reply. It must run without purchasing an API key.

## Current status

The rules-only semantic baseline and conservative deterministic router are
implemented alongside the intent taxonomy and data contracts. They return grounded
multi-intent interpretations, reliability diagnostics and explainable routing
decisions without a model or network access. There is no final business policy,
model integration or CLI yet. Business policies in the technical plan remain
proposals.

The contracts support multiple scoped intents, linked conditions, optional
evidence spans and explicit temporal relations. The final output retains one
primary intent and the five assignment decision fields plus its correlation ID.

## Setup

Python 3.11+ is required. This workspace was initialized with Python 3.14.5;
`.python-version` records the local interpreter series.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Pydantic is the only runtime dependency (`requirements.txt`). Pytest is a
development dependency in `requirements-dev.txt`; it runs both new parametrized
rules tests and the existing unittest schema tests. HTTPX and benchmark libraries
remain deferred. Ollama and model downloads are not required.

The initialization environment could not retrieve Pydantic from the package
index. The isolated virtual environment was populated from existing local wheel
cache contents instead; it does not inherit global site packages. Pytest was
also installed offline from cached wheels for this phase.

## Use the rules classifier

```python
from src.rules import analyze_reply

interpretation, diagnostics = analyze_reply({
    "id": "example",
    "message": "Please unsubscribe me, but contact our marketing head instead.",
})
print(interpretation.model_dump_json(indent=2))
```

`classify_reply(record)` returns only the `Interpretation`. Neither function
sets priority, a final primary intent, a business action or human review. Invalid
inputs raise Pydantic `ValidationError`; unsupported valid text abstains.
See [rules and interface decisions](docs/rules.md).

Diagnostics distinguish source-span accounting from meaning:
`evidence_span_coverage_complete` only describes the selected evidence spans and
exposed lexical allowances. `semantic_completeness` is always `not_established`.
The old `full_coverage` key remains a deprecated compatibility alias. A false
ambiguity flag is not proof of certainty. See the
[focused reliability review](docs/rules_reliability_review.md).

## Use the routing policy

```python
from src.routing import route_reply

context = route_reply({"id": "example", "message": "Please unsubscribe me."})
print(context.decision.model_dump_json(indent=2))
```

Only explicit scoped opt-outs and completely covered automated out-of-office
messages can bypass inference. Every other category routes to `llm`; this is a
decision, not a model call. Narrow full-message checks reuse the classifier's
patterns and do not rely on heuristic coverage. The context retains the original
message, rules interpretation and confirmed restriction IDs even on an LLM route.
Collective `us` remains unresolved and routes to `llm` pending scope policy
clarification; it is never widened to an organisation-wide opt-out.
See [routing contracts and limitations](docs/routing.md) and the
[actual thirteen-record routing report](docs/routing_evaluation.md).

## Files

- `src/schemas.py`: closed intent vocabulary and validated data contracts.
- `src/rules.py`: offline candidate detection and deterministic interpretation.
- `src/routing.py`: deterministic bypass policy and retained routing context.
- `data/sample_replies.json`: all ten original replies, transcribed from the
  supplied inbox screenshot, in their original order with IDs `01` through `10`.
- `data/hard_cases.json`: the three difficult messages from technical-plan page 9,
  with IDs `hard-01` through `hard-03`.
- `docs/design.md`: requirements, taxonomy, contracts and unresolved policies.
- `docs/implementation_checklist.md`: current acceptance checks and future work.
- `tests/test_schemas.py`: contract and fixture validation checks.
- `tests/test_semantic_schemas.py`: multi-intent, dependency, evidence, temporal
  context and malformed-output checks.
- `tests/test_rules.py`: linguistic, grounding, multi-intent and failure regressions.
- `tests/test_rules_reliability.py`: focused coverage and uncertainty regressions.
- `tests/test_routing.py`: routing, source-evidence and retention invariants.
- `docs/rules_evaluation.md`: historical semantic baseline for all thirteen inputs.
- `docs/rules_reliability_review.md`: current accounting guarantees, observed
  weaknesses, inherent limits and integration considerations.
- `outputs/rules_semantics.json`: generated interpretations and diagnostics;
  preserved as the historical baseline.
- `outputs/rules_reliability_review.json`: current sample results and fourteen
  focused probes. Both generated artifacts are ignored by version control.
- `outputs/routing_results.json`: actual decisions, retained signals and
  diagnostics for all thirteen records; also ignored by version control.

The supplied PDF and screenshots remain unchanged in the repository root.
Dataset files contain inputs only and remain unchanged. Proposed labels are
described in the design document; actual results are separate in the evaluation
report and generated output artifact.

The full suite passes 302 tests and 95 subtests on Python 3.14.5, including all
32 existing schema tests, 108 prior rules tests, 30 reliability tests and
132 routing tests. All prior test modules remain unchanged.
All 13 input records conform to `ReplyInput`; `pip check` reports no broken
requirements. The [evaluation report](docs/rules_evaluation.md) documents actual
limitations, including the extra current rejection on hard case 03. The
[reliability review](docs/rules_reliability_review.md) documents stricter current
uncertainty metadata; the thirteen intent/condition/context payloads are unchanged. These are
development checks, not a held-out benchmark.

## Scope and limitation

The eventual tool recommends handling; it does not send messages, update a CRM or
make commercial commitments. No frontend or database is required.

A single reply cannot establish approved prices, service coverage, previous
agreements or availability. Recommendations must identify the necessary
verification and preserve uncertainty. Unfamiliar language, scope or conditional
relationships can also exceed deterministic patterns. Local-model inference,
restriction reconciliation, policy application and benchmarking remain subsequent
phases. The router currently bypasses 1/13 supplied replies; these visible
acceptance cases are not generalisation evidence.
