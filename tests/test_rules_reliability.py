import json
from pathlib import Path

import pytest

from src.rules import analyze_reply
from src.schemas import EvidenceSpan


def analyze(message):
    return analyze_reply({"id": "reliability-review", "message": message})


@pytest.mark.parametrize("message", [
    "Please unsubscribe me. 🚫",
    "Please unsubscribe me. ⚠️",
    "Please unsubscribe me. Ω-17 requires confirmation.",
    "Please unsubscribe me. However.",
    "Please unsubscribe me. Again?",
    "Please unsubscribe me. Instead.",
    "Please unsubscribe me. And.",
])
def test_unexplained_symbols_and_relationship_words_are_retained(message):
    interpretation, diagnostics = analyze(message)
    assert any(item.type == "unsubscribe" and item.scope == "sender" for item in interpretation.intents)
    assert interpretation.ambiguity_detected
    assert not diagnostics["evidence_span_coverage_complete"]
    assert diagnostics["unaccounted_spans"]
    assert "unaccounted_content" in diagnostics["context_flags"]


@pytest.mark.parametrize("message", [
    "Sounds please unsubscribe me interesting.",
    "Great please unsubscribe me idea.",
    "Thank please unsubscribe me you.",
])
def test_allowance_phrases_cannot_be_created_by_blanking_out_matches(message):
    interpretation, diagnostics = analyze(message)
    assert any(item.type == "unsubscribe" for item in interpretation.intents)
    assert interpretation.ambiguity_detected
    assert not diagnostics["evidence_span_coverage_complete"]
    assert not diagnostics["coverage_allowance_spans"]


def test_lexical_allowances_are_auditable_original_source_spans():
    message = "Hello! Please unsubscribe me. Thank you."
    interpretation, diagnostics = analyze(message)
    assert diagnostics["evidence_span_coverage_complete"]
    assert {span.text for span in diagnostics["coverage_allowance_spans"]} == {"Hello", "Thank you"}
    assert diagnostics["semantic_completeness"] == "not_established"
    assert not interpretation.ambiguity_detected
    for span in diagnostics["coverage_allowance_spans"]:
        assert isinstance(span, EvidenceSpan)
        assert message[span.start:span.end] == span.text


def test_unmatched_intervals_cannot_reintroduce_matched_text_between_gaps():
    message = "Unknown Please unsubscribe me trailing."
    interpretation, diagnostics = analyze(message)
    assert any(item.type == "unsubscribe" for item in interpretation.intents)
    assert [span.text for span in diagnostics["unaccounted_spans"]] == ["Unknown", "trailing"]
    for span in diagnostics["unaccounted_spans"]:
        assert message[span.start:span.end] == span.text
        assert "unsubscribe" not in span.text


def test_opaque_condition_is_preserved_without_claiming_its_meaning_is_understood():
    message = "Please unsubscribe me. We are interested only if flibbertigibbet protocols align."
    interpretation, diagnostics = analyze(message)
    assert {item.type for item in interpretation.intents} == {"unsubscribe", "conditional_interest"}
    assert interpretation.conditions[0].type == "other"
    assert "flibbertigibbet protocols align" in interpretation.conditions[0].evidence.text
    assert interpretation.ambiguity_detected
    assert "uninterpreted_condition" in diagnostics["context_flags"]
    assert not diagnostics["evidence_span_coverage_complete"]


def test_unknown_prefix_inside_known_condition_evidence_does_not_count_as_interpreted():
    message = "We are interested only if flibbertigibbet holds and you guarantee sales."
    interpretation, diagnostics = analyze(message)
    assert {item.type for item in interpretation.intents} == {"conditional_interest"}
    assert interpretation.conditions[0].type == "sales_guarantee"
    assert "flibbertigibbet" in interpretation.conditions[0].evidence.text
    assert any("flibbertigibbet" in span.text for span in diagnostics["unaccounted_spans"])
    assert not diagnostics["evidence_span_coverage_complete"]
    assert interpretation.ambiguity_detected


def test_known_conditional_restriction_preserves_its_meaningful_negation():
    message = "We cannot proceed unless you guarantee sales."
    interpretation, diagnostics = analyze(message)
    assert {item.type for item in interpretation.intents} == {"conditional_interest"}
    assert "unless you guarantee sales" in interpretation.conditions[0].evidence.text
    assert diagnostics["evidence_span_coverage_complete"]
    assert diagnostics["semantic_completeness"] == "not_established"


def test_cross_clause_fact_assignment_is_marked_as_an_inference():
    interpretation, diagnostics = analyze("Please unsubscribe me. In March.")
    assert any(item.type == "unsubscribe" for item in interpretation.intents)
    assert any(fact.evidence.text == "In March" for fact in interpretation.extracted_context)
    assert diagnostics["evidence_span_coverage_complete"]
    assert "context_attachment_inferred" in diagnostics["context_flags"]
    assert interpretation.ambiguity_detected


@pytest.mark.parametrize("tail", [
    "Please don't unsubscribe us.",
    '"Please contact our sales team."',
    "A customer asked to unsubscribe.",
    "We are interested only if unknown obligations apply.",
    "Unrecognized contractual obligations still apply.",
])
def test_independent_restriction_survives_uncertainty_elsewhere(tail):
    interpretation, diagnostics = analyze(f"Please unsubscribe me. {tail}")
    assert any(item.type == "unsubscribe" and item.scope == "sender" for item in interpretation.intents)
    assert interpretation.ambiguity_detected
    assert diagnostics["semantic_completeness"] == "not_established"


def test_multiple_fully_matched_requests_are_not_a_semantic_completeness_guarantee():
    interpretation, diagnostics = analyze("Please unsubscribe me. Please send pricing.")
    assert {item.type for item in interpretation.intents} == {"unsubscribe", "pricing_inquiry"}
    assert diagnostics["multiple_intents"]
    assert diagnostics["evidence_span_coverage_complete"]
    assert diagnostics["semantic_completeness"] == "not_established"


@pytest.mark.parametrize("message", [
    "Please unsubscribe us.",
    "We are not interested. We are interested.",
    "Do you cover that?",
])
def test_complete_span_coverage_can_coexist_with_explicit_ambiguity(message):
    interpretation, diagnostics = analyze(message)
    assert diagnostics["evidence_span_coverage_complete"]
    assert interpretation.ambiguity_detected
    assert diagnostics["semantic_completeness"] == "not_established"


@pytest.mark.parametrize("message", [
    "Please unsubscribe me.", "Please unsubscribe me. Unknown words.",
    "Please unsubscribe us.", "Please don't unsubscribe us.",
])
def test_legacy_coverage_field_is_only_an_alias_for_span_accounting(message):
    _, diagnostics = analyze(message)
    assert diagnostics["full_coverage"] == diagnostics["evidence_span_coverage_complete"]
    assert diagnostics["semantic_completeness"] == "not_established"


def test_supplied_messages_do_not_expose_a_semantic_completeness_guarantee():
    root = Path(__file__).resolve().parents[1]
    for filename in ("sample_replies.json", "hard_cases.json"):
        for record in json.loads((root / "data" / filename).read_text()):
            _, diagnostics = analyze(record["message"])
            assert diagnostics["semantic_completeness"] == "not_established"
            assert diagnostics["evidence_span_coverage_complete"] == (not diagnostics["unaccounted_spans"])
