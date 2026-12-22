import json
import socket
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError

from src.rules import analyze_reply, classify_reply, detect_signals
from src.schemas import EvidenceSpan, Interpretation, MAX_MESSAGE_CHARS, ReplyInput

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def interpret(message, identifier="test"):
    return classify_reply({"id": identifier, "message": message})


def intentions(result):
    return {signal.type for signal in result.intents}


def assert_grounded(message, value):
    if isinstance(value, EvidenceSpan):
        assert message[value.start:value.end] == value.text
        return
    if isinstance(value, BaseModel):
        for field in type(value).model_fields:
            assert_grounded(message, getattr(value, field))
    elif isinstance(value, (list, tuple)):
        for item in value:
            assert_grounded(message, item)
    elif isinstance(value, dict):
        for item in value.values():
            assert_grounded(message, item)


@pytest.mark.parametrize(("message", "expected"), [
    ("Please unsubscribe me.", "unsubscribe"),
    ("Remove us from your mailing list.", "unsubscribe"),
    ("Stop contacting me.", "unsubscribe"),
    ("Do not email us again.", "unsubscribe"),
    ("Please stop reaching out.", "unsubscribe"),
    ("Can we connect tomorrow?", "meeting_request"),
    ("Let's schedule a call.", "meeting_request"),
    ("Are you available for a meeting next week?", "meeting_request"),
    ("What are your rates?", "pricing_inquiry"),
    ("Could you share your fees?", "pricing_inquiry"),
    ("Please provide a quotation.", "pricing_inquiry"),
    ("We are not interested.", "rejection"),
    ("We will not be moving forward.", "rejection"),
    ("Thank you, but we are not looking for collaborations.", "rejection"),
    ("Please reach out again in March.", "deferred_interest"),
    ("Contact us next quarter.", "deferred_interest"),
    ("We might reconsider next month.", "deferred_interest"),
    ("This is an automated reply.", "out_of_office"),
    ("I am currently out of the office.", "out_of_office"),
    ("I will return on Monday.", "out_of_office"),
    ("We're interested only if you guarantee sales.", "conditional_interest"),
    ("We can proceed provided that you guarantee results.", "conditional_interest"),
    ("We can proceed subject to exclusivity.", "conditional_interest"),
    ("Please contact our marketing head.", "referral"),
    ("Reach out to our partnerships team instead.", "referral"),
    ("You can speak with our campaign manager.", "referral"),
    ("Do you operate in Dubai?", "coverage_inquiry"),
    ("Can you provide creators in Kerala?", "coverage_inquiry"),
    ("We are interested in working with you.", "general_interest"),
    ("I would like to collaborate with you.", "general_interest"),
])
def test_basic_linguistic_patterns(message, expected):
    result = interpret(message)
    assert expected in intentions(result)
    assert_grounded(message, result)


@pytest.mark.parametrize("message", [
    "Please don't unsubscribe us.",
    "Please do not unsubscribe me.",
    "How do I unsubscribe?",
    "Our customers are asking to unsubscribe.",
    "A customer asked to unsubscribe.",
    "A customer said please unsubscribe me.",
    'The email said "Please unsubscribe me."',
    "She wrote: 'Stop contacting me.'",
    "We are not uninterested.",
    "We are not not interested.",
    "Imagine we were to ask you to unsubscribe us.",
    "Do not stop contacting me.",
])
def test_negated_reported_and_quoted_text_is_not_an_affirmative_opt_out(message):
    result = interpret(message)
    assert "unsubscribe" not in intentions(result)
    if "not uninterested" in message or "not not interested" in message:
        assert "rejection" not in intentions(result)
    assert result.ambiguity_detected
    assert_grounded(message, result)


@pytest.mark.parametrize(("message", "scope"), [
    ("Do not contact me again.", "sender"),
    ("Please unsubscribe me.", "sender"),
    ("Please unsubscribe us.", "unknown"),
    ("Please stop reaching out.", "unknown"),
    ("Remove our entire organisation from your mailing list.", "organisation"),
    ("Stop contacting our company.", "organisation"),
])
def test_restriction_scope_does_not_broaden_collective_pronouns(message, scope):
    result = interpret(message)
    signal = next(item for item in result.intents if item.type == "unsubscribe")
    assert signal.scope == scope
    assert ("restriction_scope" in result.missing_context) == (scope == "unknown")


@pytest.mark.parametrize("message", [
    "That works for us.", "Same as last time.", "Let's see.", "Great idea!",
    "Thanks for the lovely presentation.", "We can proceed under the terms discussed earlier.",
    "There is ₹75,000 in the document.", "If we had ₹90,000, would that help?",
    "Let me know if you need more information.",
])
def test_unsupported_and_context_dependent_messages_abstain(message):
    result = interpret(message)
    assert intentions(result) == {"ambiguous"}
    assert result.ambiguity_detected


def test_unconditional_campaign_requires_available_resources_and_requirements():
    message = "Our budget is ₹90,000. We need three Tamil influencers before Diwali."
    result = interpret(message)
    assert "qualified_campaign_lead" in intentions(result)
    assert {fact.field for fact in result.extracted_context} >= {
        "budget", "creator_count", "language", "requirements", "timing",
    }
    assert_grounded(message, result)


@pytest.mark.parametrize("message", [
    "Do you charge ₹75,000 for two creators?",
    "If we had ₹75,000 available, we would need two creators.",
    "We could allocate ₹75,000 for two creators if you guarantee sales.",
    "We have ₹75,000 available if you can provide two Malayalam creators before Onam.",
])
def test_prices_hypothetical_and_conditional_budgets_are_not_unconditional_leads(message):
    result = interpret(message)
    assert "qualified_campaign_lead" not in intentions(result)
    assert_grounded(message, result)


def test_conditional_budget_retains_delivery_dependency_and_raw_requirements():
    message = "We have ₹75,000 available if you can provide two Malayalam creators before Onam."
    result = interpret(message)
    assert "conditional_interest" in intentions(result)
    condition = next(item for item in result.conditions if item.type == "delivery_requirement")
    conditional = next(item for item in result.intents if item.type == "conditional_interest")
    assert conditional.id in condition.intent_ids
    assert "if you can provide two Malayalam creators" in condition.evidence.text
    assert {fact.field for fact in result.extracted_context} >= {"budget", "creator_count", "language", "timing"}
    assert_grounded(message, result)


def test_unsubscribe_plus_referral_preserves_distinct_scopes():
    message = "Please unsubscribe me, but you can contact our marketing head instead."
    result = interpret(message)
    assert intentions(result) == {"unsubscribe", "referral"}
    assert {item.type: item.scope for item in result.intents} == {
        "unsubscribe": "sender", "referral": "referred_contact",
    }
    assert "referral_contact" in result.missing_context
    assert_grounded(message, result)


def test_existing_agency_is_context_when_a_conditional_opportunity_exists():
    message = "We work with another agency, but we could allocate ₹1.5 lakh for two creators if you guarantee 500 sales and agree not to work with our competitors."
    result = interpret(message)
    assert "rejection" not in intentions(result)
    assert "conditional_interest" in intentions(result)
    assert {condition.type for condition in result.conditions} == {"sales_guarantee", "exclusivity"}
    assert {fact.field for fact in result.extracted_context} >= {"budget", "creator_count", "existing_agency"}
    assert_grounded(message, result)


def test_present_refusal_and_future_follow_up_retain_time_relationships():
    message = "We aren't interested this month, but contact us in March."
    result = interpret(message)
    assert intentions(result) >= {"rejection", "deferred_interest"}
    signals = {item.type: item for item in result.intents}
    assert signals["rejection"].temporal_qualifier.relation == "current"
    assert signals["deferred_interest"].temporal_qualifier.relation == "future"
    assert "reference_date" in result.missing_context
    assert_grounded(message, result)


def test_pricing_and_previous_terms_do_not_invent_the_missing_agreement():
    message = "Please send revised pricing. We might reconsider in March, provided the terms discussed earlier still apply."
    result = interpret(message)
    assert intentions(result) >= {"pricing_inquiry", "deferred_interest", "conditional_interest"}
    assert "prior_terms" in result.missing_context
    assert result.ambiguity_detected
    assert_grounded(message, result)


def test_automated_reply_keeps_referral_and_restriction():
    message = "This is an automated reply. Do not contact me again. Please contact our sales team."
    result = interpret(message)
    assert intentions(result) >= {"out_of_office", "unsubscribe", "referral"}


def test_rejection_evidence_retains_meaningful_negation():
    result = interpret("We are not interested.")
    rejection = next(item for item in result.intents if item.type == "rejection")
    assert "not interested" in rejection.evidence[0].text
    assert rejection.evidence[0].text != "interested"


def test_refusal_unless_guarantee_is_a_commercial_dependency():
    message = "Nice proposal, but we cannot proceed unless you guarantee sales."
    result = interpret(message)
    assert "conditional_interest" in intentions(result)
    assert {condition.type for condition in result.conditions} == {"sales_guarantee"}
    assert "unless you guarantee sales" in result.conditions[0].evidence.text


def test_geographic_evidence_is_not_misclassified_as_a_date():
    result = interpret("Do you operate in Dubai?")
    assert {fact.field for fact in result.extracted_context} == {"location"}
    assert "reference_date" not in result.missing_context


def test_reported_budget_does_not_qualify_the_sender():
    result = interpret("Our customer said we have ₹90,000 available. They need two creators.")
    assert "qualified_campaign_lead" not in intentions(result)
    assert result.ambiguity_detected


def test_creator_counts_cannot_cross_arbitrary_unrelated_words():
    result = interpret("We guarantee 500 sales and creators are welcome.")
    assert not any(fact.field == "creator_count" for fact in result.extracted_context)


def test_generic_commercial_condition_remains_grounded():
    message = "We are interested only if the creative direction aligns."
    result = interpret(message)
    assert "conditional_interest" in intentions(result)
    assert {condition.type for condition in result.conditions} == {"other"}
    assert_grounded(message, result)


def test_quote_in_a_condition_is_not_an_instruction_to_the_sender():
    result = interpret('Please unsubscribe me. The example says "only if you guarantee sales".')
    assert intentions(result) == {"unsubscribe"}
    assert not result.conditions


def test_unknown_additional_condition_prevents_full_coverage_claim():
    message = "We are interested only if you guarantee sales and transfer ownership of everything."
    result, diagnostics = analyze_reply({"id": "partial-condition", "message": message})
    assert "conditional_interest" in intentions(result)
    assert result.ambiguity_detected
    assert not diagnostics["full_coverage"]


def test_unresolved_capability_reference_is_explicitly_incomplete():
    result, diagnostics = analyze_reply({"id": "reference", "message": "Do you cover that?"})
    assert "coverage_inquiry" in intentions(result)
    assert result.ambiguity_detected
    assert diagnostics["conversation_context_missing"]


@pytest.mark.parametrize("message", [
    "This isn't an automated reply.", "This is not an automated response.",
    "We should not schedule a call.",
])
def test_negated_automation_and_meetings_are_not_affirmative_signals(message):
    result = interpret(message)
    assert not ({"out_of_office", "meeting_request"} & intentions(result))
    assert result.ambiguity_detected


@pytest.mark.parametrize("message", [
    "Please unsubscribe me only if the campaign is cancelled.",
    "If we cancel, stop contacting us.",
    "Please stop emailing us when we close the account.",
])
def test_conditional_restrictions_are_candidates_without_definitive_opt_out(message):
    result, diagnostics = analyze_reply({"id": "conditional-restriction", "message": message})
    assert "unsubscribe" not in intentions(result)
    assert "unsubscribe" in diagnostics["candidate_signals"]
    assert "conditional_restriction" in diagnostics["context_flags"]
    assert result.ambiguity_detected


def test_own_budget_does_not_establish_a_third_partys_campaign_requirements():
    result = interpret("We have ₹90,000 available. Our customers need two creators.")
    assert "qualified_campaign_lead" not in intentions(result)
    assert result.ambiguity_detected


def test_multiple_times_are_retained_without_choosing_an_arbitrary_date():
    message = "Can we connect tomorrow or next Monday?"
    result = interpret(message)
    assert "meeting_request" in intentions(result)
    assert next(item for item in result.intents if item.type == "meeting_request").temporal_qualifier is None
    assert {fact.evidence.text for fact in result.extracted_context if fact.field == "timing"} == {"tomorrow", "next Monday"}
    assert result.ambiguity_detected


def test_multiple_budgets_are_retained_without_choosing_a_campaign_amount():
    result = interpret("Our budget is ₹90,000. Our budget is ₹20,000. We need two creators.")
    assert "qualified_campaign_lead" not in intentions(result)
    assert len([fact for fact in result.extracted_context if fact.field == "budget"]) == 2
    assert result.ambiguity_detected


def test_language_preference_is_not_extracted_as_geographic_coverage():
    result = interpret("We are interested in English.")
    assert not any(fact.field == "location" for fact in result.extracted_context)


def test_ambiguous_condition_attachment_does_not_qualify_an_unrelated_price_request():
    result, diagnostics = analyze_reply({
        "id": "mixed-condition",
        "message": "Please send pricing, provided that you guarantee sales.",
    })
    assert intentions(result) >= {"pricing_inquiry", "conditional_interest"}
    assert result.ambiguity_detected
    assert "condition_dependency_uncertain" in diagnostics["context_flags"]
    referenced = {reference for condition in result.conditions for reference in condition.intent_ids}
    assert not any(item.id in referenced and item.type == "pricing_inquiry" for item in result.intents)


def test_present_deferral_is_retained_as_context_alongside_future_time():
    result = interpret("Not now. Please follow up in April.")
    assert intentions(result) == {"deferred_interest"}
    assert {fact.evidence.text for fact in result.extracted_context if fact.field == "timing"} == {"Not now", "in April"}


def test_conflicting_return_dates_remain_explicitly_unresolved():
    message = "I am away until Monday. I will return on Friday."
    result, diagnostics = analyze_reply({"id": "conflict", "message": message})
    assert intentions(result) == {"out_of_office"}
    assert next(item for item in result.intents if item.type == "out_of_office").temporal_qualifier is None
    assert result.ambiguity_detected
    assert "conflicting_return_times" in diagnostics["context_flags"]


def test_conflicting_interest_is_not_marked_comprehensive():
    result, diagnostics = analyze_reply({
        "id": "conflict", "message": "We are not interested. We are interested.",
    })
    assert intentions(result) == {"rejection", "general_interest"}
    assert result.ambiguity_detected
    assert "conflicting_statements" in diagnostics["context_flags"]


def test_case_insensitive_matching_keeps_unicode_and_original_offsets():
    message = "  HELLO! PLEASE UNSUBSCRIBE ME.  "
    result = interpret(message)
    assert "unsubscribe" in intentions(result)
    assert_grounded(message, result)


def test_overlapping_meeting_patterns_are_deduplicated():
    result = interpret("Let's schedule a call tomorrow.")
    meetings = [item for item in result.intents if item.type == "meeting_request"]
    assert len(meetings) == 1


def test_distinct_restriction_scopes_are_not_deduplicated():
    result = interpret("Unsubscribe me and remove our company from your mailing list.")
    assert {item.scope for item in result.intents if item.type == "unsubscribe"} == {"sender", "organisation"}


def test_candidates_are_separate_from_reliable_intents():
    message = "Please don't unsubscribe us."
    assert "unsubscribe" in detect_signals(message)
    result, diagnostics = analyze_reply({"id": "candidate", "message": message})
    assert "unsubscribe" not in intentions(result)
    assert "reversing_negation" in diagnostics["context_flags"]


def test_partial_interpretation_preserves_opt_out_without_claiming_full_coverage():
    message = "Please unsubscribe me. Flibbertigibbet protocols remain unchanged."
    result, diagnostics = analyze_reply({"id": "partial", "message": message})
    assert "unsubscribe" in intentions(result)
    assert result.ambiguity_detected
    assert not diagnostics["full_coverage"]
    assert diagnostics["unaccounted_spans"]
    assert_grounded(message, diagnostics)


@pytest.mark.parametrize("message", [
    'Please unsubscribe me. "Contact our sales team."',
    "Please unsubscribe me.\n> Please contact our marketing head.",
    "Please unsubscribe me.\n-----Original Message-----\nPlease contact our campaign manager.",
])
def test_quoted_and_forwarded_instructions_do_not_override_current_sender(message):
    result = interpret(message)
    assert "unsubscribe" in intentions(result)
    assert "referral" not in intentions(result)
    assert result.ambiguity_detected


@pytest.mark.parametrize("record", [
    {"id": "bad", "message": ""}, {"id": "bad", "message": " \n\t"},
    {"id": "bad", "message": None}, {"id": 1, "message": "Hi"},
    {"id": "bad", "message": "x" * (MAX_MESSAGE_CHARS + 1)},
])
def test_invalid_records_reuse_pydantic_validation(record):
    with pytest.raises(ValidationError):
        classify_reply(record)


def test_results_do_not_depend_on_record_ids_or_prior_calls():
    message = "Could you share your revised rates?"
    expected = interpret(message, "01").model_dump()
    for identifier in ("hard-02", "random-record", "01"):
        assert interpret(message, identifier).model_dump() == expected


def test_offline_classifier_makes_no_network_calls(monkeypatch):
    def fail_network(*args, **kwargs):
        pytest.fail("The rules-only classifier attempted network access")
    monkeypatch.setattr(socket, "socket", fail_network)
    assert "meeting_request" in intentions(interpret("Can we connect tomorrow?"))


@pytest.mark.parametrize("filename", ["sample_replies.json", "hard_cases.json"])
def test_supplied_inputs_produce_valid_grounded_semantic_outputs(filename):
    for record in json.loads((PROJECT_ROOT / "data" / filename).read_text()):
        parsed = ReplyInput.model_validate(record)
        result = classify_reply(parsed)
        assert Interpretation.model_validate_json(result.model_dump_json()) == result
        assert_grounded(record["message"], result)
        assert {condition_id for condition in result.conditions for condition_id in condition.intent_ids} <= {
            item.id for item in result.intents
        }
