from copy import deepcopy
import json
from pathlib import Path
import socket
from typing import get_args
import urllib.request

from pydantic import ValidationError
import pytest

import src.routing as routing
from src.routing import APPROVED_BYPASS_INTENTS, RoutingDecision, determine_route, route_reply
from src.rules import analyze_reply
from src.schemas import Condition, ContextFact, EvidenceSpan, Intent, MAX_MESSAGE_CHARS, ReplyInput


def route(message):
    return route_reply({"id": "routing-test", "message": message})


@pytest.mark.parametrize("message", [
    "Please unsubscribe me.",
    "Remove me from your mailing list.",
    "Do not contact me again.",
    "Please stop emailing our organisation. Thank you.",
    "Remove our entire company from your email list.",
    "Stop contacting our team.",
    "Hello! Please unsubscribe me. Thank you.",
    "Hi, kindly remove me from the contact list. Thanks.",
    "  PLEASE STOP MESSAGING ME.\nRegards.  ",
    "This is an automated reply.",
    "This is an automated reply. I am away until Monday.",
    "I'm away until Monday. This is an automated response.",
    "I will return on Monday. This is an automated reply.",
    "Hello! This is an automatic response; I am currently out of the office until Friday. Thanks.",
])
def test_explicit_complete_approved_bypasses(message):
    context = route(message)
    assert context.decision.route == "rules"
    assert context.decision.reasons == ["approved_complete_rule_match"]
    assert {signal.type for signal in context.interpretation.intents} <= APPROVED_BYPASS_INTENTS
    assert context.diagnostics["narrow_pattern_coverage"]
    assert context.diagnostics["semantic_completeness"] == "not_established"


@pytest.mark.parametrize("message", [
    "Please unsubscribe us.",
    "Please stop emailing us. Thank you.",
    "Please remove us from your mailing list.",
    "Please stop reaching out.",
])
def test_undefined_collective_or_missing_scope_does_not_bypass(message):
    context = route(message)
    assert context.decision.route == "llm"
    assert "unresolved_scope" in context.decision.reasons
    assert not context.confirmed_restrictions
    assert context.interpretation.intents[0].scope == "unknown"
    assert "restriction_scope" in context.interpretation.missing_context


@pytest.mark.parametrize("message", [
    "Please don't unsubscribe us.",
    "Please do not unsubscribe me.",
    "How do I unsubscribe?",
    "Our customers are asking to unsubscribe.",
    'Someone wrote "unsubscribe us" in the previous email.',
    "If we decide to unsubscribe, we will let you know.",
    "Do not stop contacting me.",
    "We are not not asking you to unsubscribe me.",
    '"Please unsubscribe me."',
    "> Please unsubscribe me.",
    "Forwarded message:\nPlease unsubscribe me.",
    "A client said please unsubscribe me.",
    "Hypothetically, please unsubscribe me.",
    "Please unsubscribe me?",
    "Could you unsubscribe me.",
    "Please unsubscribe me only if the campaign ends.",
    "Please unsubscribe me is not my request.",
    "Please unsubscribe me is what someone told me to say.",
])
def test_contextual_and_conditional_mentions_are_not_confirmed_restrictions(message):
    context = route(message)
    assert context.decision.route == "llm"
    assert not context.confirmed_restrictions


@pytest.mark.parametrize("message", [
    "Please unsubscribe me. Our new director takes over next week.",
    "Remove me from your mailing list. The arrangement may change after our internal restructuring.",
    "Please stop emailing me. The remaining matter is still open.",
    "Please unsubscribe us. Our new director takes over next week.",
    "Remove me from your mailing list. In March.",
    "Please unsubscribe me. Sounds interesting.",
    "Sounds please unsubscribe me interesting.",
    "Please unsubscribe me. Ω-17 still applies.",
    "Please unsubscribe me. 🚫",
    "Please unsubscribe me. Thanks for waiving the outstanding fees.",
    "Please unsubscribe me. Best regards, Anjali.",
])
def test_unknown_content_and_broad_lexical_allowances_never_establish_bypass(message):
    context = route(message)
    assert context.decision.route == "llm"
    assert "incomplete_pattern_coverage" in context.decision.reasons


@pytest.mark.parametrize("message", [
    "Unsubscribe me, but contact our marketing head.",
    "Please stop contacting me personally, but you can reach out to our marketing team instead.",
    "Remove us from your mailing list, but send the proposal first.",
    "I am out of office until Monday; contact our director instead.",
    "We are interested but only if you guarantee sales.",
    "We can allocate ₹75,000 provided the creators are available before Onam.",
    "We have ₹90,000 available for two Tamil creators but require exclusivity.",
    "We aren't interested this month, but contact us in March.",
    "Please send your pricing under the terms discussed earlier.",
    "Please unsubscribe me. Please send pricing.",
])
def test_multiple_intents_and_conditions_require_llm(message):
    assert route(message).decision.route == "llm"


@pytest.mark.parametrize("message", [
    "Can we connect tomorrow?",
    "What are your rates?",
    "Please contact our marketing head.",
    "Our budget is ₹90,000. We need three Tamil influencers before Diwali.",
    "We are not interested.",
    "Please contact us next quarter.",
    "Do you operate in Dubai?",
    "We are interested in working with you.",
    "We can proceed subject to exclusivity.",
])
def test_reliable_rules_only_categories_are_not_hybrid_bypasses(message):
    context = route(message)
    assert context.decision.route == "llm"
    assert "intent_not_allowlisted" in context.decision.reasons
    assert any(check["explicit"] for check in context.diagnostics["intent_checks"].values())


@pytest.mark.parametrize("message", [
    "That works for us.",
    "Same as last time.",
    "We can proceed under the previously discussed terms.",
    "Please unsubscribe me. As discussed previously.",
    "Please unsubscribe me. Contact the person I mentioned earlier.",
])
def test_unresolved_conversational_context_prevents_bypass(message):
    assert route(message).decision.route == "llm"


@pytest.mark.parametrize("tail", [
    "The remaining matter is still open.",
    "Please contact our marketing head instead.",
    'Someone wrote "unsubscribe us" in the previous email.',
    "Please don't unsubscribe us.",
    "We are interested only if you guarantee sales.",
    "What are your rates?",
])
def test_confirmed_personal_restriction_survives_independent_uncertainty(tail):
    message = f"Please unsubscribe me. {tail}"
    context = route(message)
    assert context.decision.route == "llm"
    assert context.reply.message == message
    assert len(context.confirmed_restrictions) == 1
    signal = context.confirmed_restrictions[0]
    assert signal is context.interpretation.intents[0]
    assert signal.scope == "sender"
    assert signal.evidence[0].text == "Please unsubscribe me"
    assert context.decision.confirmed_restriction_ids == [signal.id]


@pytest.mark.parametrize("message", [
    "I am currently out of the office.",
    "I will return on Monday.",
    "I am away until Monday.",
    "This is an automated reply. I will return on Monday. I will return on Friday.",
    "This is not an automated reply.",
    'Someone wrote "This is an automated reply."',
    "This is an automated reply. Please unsubscribe me.",
])
def test_absence_without_automation_or_with_extra_context_does_not_bypass(message):
    assert route(message).decision.route == "llm"


def test_merged_absence_facts_are_attached_to_their_actual_supporting_clause():
    context = route("This is an automated reply. I am away until Monday.")
    assert not context.interpretation.ambiguity_detected
    assert "context_attachment_inferred" not in context.diagnostics["context_flags"]
    assert context.interpretation.extracted_context[0].intent_ids == [context.interpretation.intents[0].id]
    assert context.interpretation.missing_context == ["reference_date"]


@pytest.mark.parametrize("criterion", ["explicit", "scope", "reversal", "additional", "context", "coverage"])
def test_each_mandatory_criterion_can_independently_veto_bypass(criterion):
    record = ReplyInput(id="constructed", message="Please unsubscribe me.")
    interpretation, diagnostics = analyze_reply(record)
    signal = interpretation.intents[0]
    if criterion == "explicit":
        diagnostics["intent_checks"][signal.id]["explicit"] = False
    elif criterion == "scope":
        diagnostics["intent_checks"][signal.id]["scope_resolved"] = False
    elif criterion == "reversal":
        diagnostics["context_flags"] = ["reversing_negation"]
    elif criterion == "additional":
        diagnostics["multiple_intents"] = True
    elif criterion == "context":
        diagnostics["conversation_context_missing"] = True
    else:
        diagnostics["narrow_pattern_coverage"] = False
    assert determine_route(record, interpretation, diagnostics).route == "llm"


@pytest.mark.parametrize("flag", [
    "reversing_negation", "reported_or_third_party", "hypothetical",
    "information_question", "quoted_or_forwarded_content", "conditional_restriction",
])
def test_existing_contextual_diagnostics_are_vetoes(flag):
    record = ReplyInput(id="constructed", message="Please unsubscribe me.")
    interpretation, diagnostics = analyze_reply(record)
    diagnostics["context_flags"] = [flag]
    assert determine_route(record, interpretation, diagnostics).route == "llm"


@pytest.mark.parametrize("change", ["fabrication", "offset", "scope", "weak_span", "tentative", "timing", "fact"])
def test_fabricated_or_unsupported_evidence_cannot_authorize_bypass(change):
    record = ReplyInput(id="constructed", message="Please unsubscribe me.")
    interpretation, diagnostics = analyze_reply(record)
    signal = interpretation.intents[0]
    if change == "fabrication":
        signal.evidence = [EvidenceSpan(text="Please unsubscribe us", start=0, end=21)]
    elif change == "offset":
        signal.evidence = [EvidenceSpan(text="Please unsubscribe me", start=1, end=22)]
    elif change == "scope":
        signal.scope = "organisation"
    elif change == "weak_span":
        signal.evidence = [EvidenceSpan(text="unsubscribe", start=7, end=18)]
    elif change == "tentative":
        signal.tentative = True
    elif change == "timing":
        signal.temporal_qualifier = "next week"
    else:
        interpretation.conditions = [Condition(type="other", evidence="invented", mandatory=True, intent_ids=[signal.id])]
    decision = determine_route(record, interpretation, diagnostics)
    assert decision.route == "llm"
    assert "insufficient_rule_evidence" in decision.reasons
    if change not in {"timing", "fact"}:
        assert not decision.confirmed_restriction_ids


def test_generic_or_forged_coverage_booleans_are_not_authorization():
    record = ReplyInput(id="constructed", message="Please unsubscribe me. Unrecognized obligations apply.")
    interpretation, diagnostics = analyze_reply(record)
    diagnostics.update({
        "full_coverage": True, "evidence_span_coverage_complete": True,
        "narrow_pattern_coverage": True, "semantic_completeness": "complete",
        "unaccounted_spans": [], "context_flags": [],
    })
    interpretation.ambiguity_detected = False
    interpretation.missing_context = []
    decision = determine_route(record, interpretation, diagnostics)
    assert decision.route == "llm"
    assert "incomplete_pattern_coverage" in decision.reasons
    assert decision.confirmed_restriction_ids == [interpretation.intents[0].id]


@pytest.mark.parametrize("change", ["missing_absence", "missing_time", "wrong_relation", "wrong_fact", "missing_fact"])
def test_source_grounding_alone_does_not_validate_a_semantic_payload(change):
    record = ReplyInput(id="constructed", message="This is an automated reply. I am away until Monday.")
    interpretation, diagnostics = analyze_reply(record)
    signal = interpretation.intents[0]
    if change == "missing_absence":
        signal.evidence.pop()
    elif change == "missing_time":
        signal.temporal_qualifier = None
    elif change == "wrong_relation":
        signal.temporal_qualifier.relation = "deadline"
    elif change == "wrong_fact":
        interpretation.extracted_context[0].field = "budget"
    else:
        interpretation.extracted_context = []
    decision = determine_route(record, interpretation, diagnostics)
    assert decision.route == "llm"
    assert "insufficient_rule_evidence" in decision.reasons


def test_unexpected_but_source_grounded_context_prevents_bypass_without_erasing_restriction():
    record = ReplyInput(id="constructed", message="Please unsubscribe me.")
    interpretation, diagnostics = analyze_reply(record)
    signal = interpretation.intents[0]
    interpretation.extracted_context = [ContextFact(
        field="budget", evidence=signal.evidence[0], intent_ids=[signal.id],
    )]
    decision = determine_route(record, interpretation, diagnostics)
    assert decision.route == "llm"
    assert decision.confirmed_restriction_ids == [signal.id]


@pytest.mark.parametrize("missing", ["other", "prior_terms", "restriction_scope"])
def test_explicitly_missing_context_cannot_be_overridden_by_a_false_ambiguity_flag(missing):
    record = ReplyInput(id="constructed", message="Please unsubscribe me.")
    interpretation, diagnostics = analyze_reply(record)
    interpretation.missing_context = [missing]
    assert not interpretation.ambiguity_detected
    assert determine_route(record, interpretation, diagnostics).route == "llm"


@pytest.mark.parametrize("removed", ["intent_checks", "conversation_context_missing", "narrow_pattern_coverage"])
def test_missing_essential_diagnostics_fail_closed(removed):
    record = ReplyInput(id="constructed", message="Please unsubscribe me.")
    interpretation, diagnostics = analyze_reply(record)
    diagnostics.pop(removed)
    assert determine_route(record, interpretation, diagnostics).route == "llm"


def test_all_applicable_reasons_are_collected_and_stable():
    context = route("Please unsubscribe me, but contact our marketing head under previous terms.")
    assert set(context.decision.reasons) >= {"intent_not_allowlisted", "multiple_intents", "missing_context", "incomplete_pattern_coverage"}
    assert len(context.decision.reasons) == len(set(context.decision.reasons))
    before = deepcopy((context.interpretation, context.diagnostics))
    for _ in range(5):
        assert determine_route(context.reply, context.interpretation, context.diagnostics) == context.decision
        assert route(context.reply.message).decision == context.decision
    assert (context.interpretation, context.diagnostics) == before


def test_ordinary_pricing_questions_are_not_mislabelled_contextual_reversals():
    decision = route("What are your rates?").decision
    assert decision.route == "llm"
    assert "intent_not_allowlisted" in decision.reasons
    assert "contextual_reversal" not in decision.reasons


@pytest.mark.parametrize("record", [
    {"id": "test", "message": ""},
    {"id": "test", "message": " \n\t"},
    {"id": "test", "message": None},
    {"id": "test", "message": 123},
    {"id": "test", "message": "x" * (MAX_MESSAGE_CHARS + 1)},
    {"id": 123, "message": "Please unsubscribe me."},
    {"message": "Please unsubscribe me."},
    {"id": "test", "message": "Please unsubscribe me.", "extra": True},
])
def test_invalid_inputs_reuse_existing_validation(record):
    with pytest.raises(ValidationError):
        route_reply(record)


def test_routing_contract_is_closed_and_serializable():
    decision = route("Please unsubscribe me.").decision
    assert RoutingDecision.model_validate_json(decision.model_dump_json()) == decision
    for updates in ({"route": "human"}, {"reasons": ["trust_me"]}, {"candidate_intents": ["sales"]}, {"reasons": []}):
        with pytest.raises(ValidationError):
            RoutingDecision.model_validate(decision.model_dump() | updates)


def test_allowlist_is_closed_and_independent_of_rules_only_capabilities():
    assert APPROVED_BYPASS_INTENTS == {"unsubscribe", "out_of_office"}
    for intent in get_args(Intent):
        record = ReplyInput(id="constructed", message="Please unsubscribe me.")
        interpretation, diagnostics = analyze_reply(record)
        interpretation.intents[0].type = intent
        decision = determine_route(record, interpretation, diagnostics)
        if decision.route == "rules":
            assert intent in APPROVED_BYPASS_INTENTS


def test_orchestration_retains_the_original_objects_without_reclassification(monkeypatch):
    record = ReplyInput(id="retention", message="Please unsubscribe me. Unknown content.")
    interpretation, diagnostics = analyze_reply(record)
    calls = []

    def analyze_once(reply):
        calls.append(reply)
        return interpretation, diagnostics

    monkeypatch.setattr(routing, "analyze_reply", analyze_once)
    context = route_reply(record)
    assert calls == [record]
    assert context.reply is record
    assert context.interpretation is interpretation
    assert context.diagnostics is diagnostics
    assert context.confirmed_restrictions[0] is interpretation.intents[0]


def test_no_network_or_model_is_needed(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Routing must not perform inference or network requests")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    for message in ("Please unsubscribe me.", "What are your rates?", "Unknown content."):
        assert route(message).decision.route in {"rules", "llm"}


def test_all_supplied_records_are_preserved_and_route_conservatively():
    root = Path(__file__).resolve().parents[1]
    contexts = [
        route_reply(record)
        for filename in ("sample_replies.json", "hard_cases.json")
        for record in json.loads((root / "data" / filename).read_text())
    ]
    assert len(contexts) == 13
    assert sum(context.decision.route == "rules" for context in contexts) == 1
    assert next(context for context in contexts if context.reply.id == "07").decision.route == "rules"
    hard = next(context for context in contexts if context.reply.id == "hard-01")
    assert hard.decision.route == "llm"
    assert hard.confirmed_restrictions[0].scope == "sender"
    for context in contexts:
        if context.decision.route == "rules":
            assert {signal.type for signal in context.interpretation.intents} <= APPROVED_BYPASS_INTENTS
        assert context.reply.message
