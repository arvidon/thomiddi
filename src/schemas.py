from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

MAX_ID_CHARS = 128
MAX_MESSAGE_CHARS = 6_000

NonBlank = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]
Identifier = Annotated[NonBlank, Field(max_length=MAX_ID_CHARS)]
Message = Annotated[NonBlank, Field(max_length=MAX_MESSAGE_CHARS)]
Intent = Literal[
    "meeting_request",
    "unsubscribe",
    "qualified_campaign_lead",
    "rejection",
    "deferred_interest",
    "pricing_inquiry",
    "out_of_office",
    "conditional_interest",
    "referral",
    "coverage_inquiry",
    "general_interest",
    "ambiguous",
]
Priority = Literal["high", "medium", "low"]
Scope = Literal["sender", "organisation", "referred_contact", "unknown"]
ContextField = Literal[
    "budget", "creator_count", "language", "timing", "location",
    "requirements", "existing_agency", "referral_contact",
]
ConditionType = Literal[
    "sales_guarantee", "exclusivity", "prior_terms", "delivery_requirement", "other",
]
MissingContext = Literal[
    "approved_pricing", "referral_contact", "prior_terms", "coverage",
    "reference_date", "restriction_scope", "campaign_details", "other",
]
TemporalRelation = Literal["current", "future", "return", "deadline", "unknown"]


def _unique_references(references: list[str]) -> list[str]:
    if len(references) != len(set(references)):
        raise ValueError("Intent references must not contain duplicate IDs")
    return references


IntentReferences = Annotated[
    list[Identifier], Field(min_length=1), AfterValidator(_unique_references),
]


class Contract(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class EvidenceSpan(Contract):
    text: NonBlank
    start: Annotated[int, Field(ge=0)]
    end: Annotated[int, Field(gt=0)]

    @model_validator(mode="after")
    def validate_span_length(self) -> Self:
        if self.end - self.start != len(self.text):
            raise ValueError("Evidence offsets must match the quoted text length")
        return self


Evidence = NonBlank | EvidenceSpan


class TemporalContext(Contract):
    evidence: Evidence
    relation: TemporalRelation


class ReplyInput(Contract):
    id: Identifier
    message: Message


class ReplyResult(Contract):
    id: Identifier
    intent: Intent
    priority: Priority
    next_action: NonBlank
    supporting_words: list[NonBlank]
    human_review: bool

    @model_validator(mode="after")
    def require_evidence(self) -> Self:
        if self.intent != "ambiguous" and not self.supporting_words:
            raise ValueError("A non-ambiguous result requires supporting words")
        return self


class RecordError(Contract):
    record_index: Annotated[int, Field(ge=0)]
    id: Identifier | None
    code: Literal[
        "invalid_record", "invalid_id", "duplicate_id",
        "invalid_message", "message_too_long",
    ]
    detail: NonBlank


class IntentSignal(Contract):
    id: Identifier
    type: Intent
    scope: Scope
    scope_evidence: Evidence | None
    evidence: list[Evidence]
    temporal_qualifier: NonBlank | TemporalContext | None
    tentative: bool

    @model_validator(mode="after")
    def require_evidence(self) -> Self:
        if self.type != "ambiguous" and not self.evidence:
            raise ValueError("A non-ambiguous signal requires evidence")
        return self


class ContextFact(Contract):
    field: ContextField
    evidence: Evidence
    intent_ids: IntentReferences


class Condition(Contract):
    type: ConditionType
    evidence: Evidence
    mandatory: bool
    intent_ids: IntentReferences


class Interpretation(Contract):
    intents: Annotated[list[IntentSignal], Field(min_length=1)]
    extracted_context: list[ContextFact]
    conditions: list[Condition]
    ambiguity_detected: bool
    missing_context: list[MissingContext]

    @model_validator(mode="after")
    def validate_references(self) -> Self:
        signal_ids = {signal.id for signal in self.intents}
        if len(signal_ids) != len(self.intents):
            raise ValueError("Intent signal IDs must be unique")
        for item in [*self.extracted_context, *self.conditions]:
            if not set(item.intent_ids).issubset(signal_ids):
                raise ValueError("Context and conditions must reference existing intent IDs")
        return self
