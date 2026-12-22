from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import Field

from src.rules import analyze_reply, inspect_bypass_patterns
from src.schemas import (
    Contract,
    EvidenceSpan,
    Identifier,
    Interpretation,
    Intent,
    IntentSignal,
    ReplyInput,
    TemporalContext,
)

APPROVED_BYPASS_INTENTS: frozenset[Intent] = frozenset({"unsubscribe", "out_of_office"})
Route = Literal["rules", "llm"]
RoutingReason = Literal[
    "approved_complete_rule_match",
    "intent_not_allowlisted",
    "no_reliable_rule_match",
    "insufficient_rule_evidence",
    "unresolved_scope",
    "contextual_reversal",
    "multiple_intents",
    "additional_candidate_signals",
    "conditional_request",
    "missing_context",
    "incomplete_pattern_coverage",
    "ambiguous_interpretation",
]


class RoutingDecision(Contract):
    route: Route
    reasons: Annotated[list[RoutingReason], Field(min_length=1)]
    candidate_intents: list[Intent]
    confirmed_restriction_ids: list[Identifier]


@dataclass(frozen=True)
class RoutingContext:
    reply: ReplyInput
    interpretation: Interpretation
    diagnostics: dict[str, Any]
    decision: RoutingDecision

    @property
    def confirmed_restrictions(self) -> tuple[IntentSignal, ...]:
        retained = set(self.decision.confirmed_restriction_ids)
        return tuple(signal for signal in self.interpretation.intents if signal.id in retained)


def _unaccounted_candidates(interpretation: Interpretation, diagnostics: dict[str, Any]) -> bool:
    supported = [evidence for signal in interpretation.intents for evidence in signal.evidence if isinstance(evidence, EvidenceSpan)]
    supported.extend(
        signal.temporal_qualifier.evidence
        for signal in interpretation.intents
        if isinstance(signal.temporal_qualifier, TemporalContext)
        and isinstance(signal.temporal_qualifier.evidence, EvidenceSpan)
    )
    return any(
        not isinstance(candidate, EvidenceSpan)
        or not any(evidence.start <= candidate.start < candidate.end <= evidence.end for evidence in supported)
        for candidates in diagnostics.get("candidate_signals", {}).values()
        for candidate in candidates
    )


def determine_route(
    reply: ReplyInput | dict[str, Any],
    interpretation: Interpretation,
    diagnostics: dict[str, Any],
) -> RoutingDecision:
    record = ReplyInput.model_validate(reply)
    proof = inspect_bypass_patterns(record.message, interpretation)
    signals = [signal for signal in interpretation.intents if signal.type != "ambiguous"]
    approved = [signal for signal in signals if signal.type in APPROVED_BYPASS_INTENTS]
    checks = diagnostics.get("intent_checks", {})
    flags = set(diagnostics.get("context_flags", []))
    reliable = [signal for signal in signals if checks.get(signal.id, {}).get("explicit") is True]
    reasons: list[RoutingReason] = []

    if any(signal.type not in APPROVED_BYPASS_INTENTS for signal in signals):
        reasons.append("intent_not_allowlisted")
    if not reliable:
        reasons.append("no_reliable_rule_match")
    if (
        any(signal not in reliable or signal.id not in proof["source_supported_signal_ids"] for signal in approved)
        or not proof["evidence_grounded"]
        or (approved and len(interpretation.intents) == 1 and not proof["bypass_payload_supported"])
        or (not reliable and diagnostics.get("candidate_signals"))
        or (any(signal.type == "out_of_office" for signal in approved) and not proof["automated_reply_supported"])
    ):
        reasons.append("insufficient_rule_evidence")
    if "restriction_scope" in interpretation.missing_context or any(
        signal.scope not in {"sender", "organisation"}
        or checks.get(signal.id, {}).get("scope_resolved") is not True
        or (signal.type == "unsubscribe" and signal.scope_evidence is None)
        for signal in approved
    ):
        reasons.append("unresolved_scope")
    if (proof["question_form_present"] and (
        approved or APPROVED_BYPASS_INTENTS.intersection(diagnostics.get("candidate_signals", {}))
    )) or flags & {
        "reversing_negation", "reported_or_third_party", "hypothetical",
        "information_question", "quoted_or_forwarded_content",
    }:
        reasons.append("contextual_reversal")
    if len({(signal.type, signal.scope) for signal in signals}) > 1 or diagnostics.get("multiple_intents") is True:
        reasons.append("multiple_intents")
    if _unaccounted_candidates(interpretation, diagnostics):
        reasons.append("additional_candidate_signals")
    if interpretation.conditions or "conditional_restriction" in flags or "conditional_interest" in diagnostics.get("candidate_signals", {}):
        reasons.append("conditional_request")
    if (
        diagnostics.get("conversation_context_missing") is not False
        or set(interpretation.missing_context) - {"reference_date", "restriction_scope", "other"}
    ):
        reasons.append("missing_context")
    if (
        not proof["narrow_pattern_coverage"]
        or diagnostics.get("narrow_pattern_coverage") is not True
        or diagnostics.get("unaccounted_spans")
    ):
        reasons.append("incomplete_pattern_coverage")
    if interpretation.ambiguity_detected or flags or "other" in interpretation.missing_context:
        reasons.append("ambiguous_interpretation")
    if not approved and not reasons:
        reasons.append("no_reliable_rule_match")

    confirmed = [
        signal.id for signal in approved
        if signal.id in proof["confirmed_restriction_ids"]
        and checks.get(signal.id, {}).get("explicit") is True
        and checks.get(signal.id, {}).get("scope_resolved") is True
    ]
    candidates = sorted(
        {signal.type for signal in interpretation.intents}
        | set(diagnostics.get("candidate_signals", {}))
    )
    return RoutingDecision(
        route="llm" if reasons else "rules",
        reasons=reasons or ["approved_complete_rule_match"],
        candidate_intents=candidates,
        confirmed_restriction_ids=confirmed,
    )


def route_reply(reply: ReplyInput | dict[str, Any]) -> RoutingContext:
    record = ReplyInput.model_validate(reply)
    interpretation, diagnostics = analyze_reply(record)
    decision = determine_route(record, interpretation, diagnostics)
    return RoutingContext(record, interpretation, diagnostics, decision)
