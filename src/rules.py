import re
from typing import Any

from src.schemas import (
    Condition,
    ContextFact,
    EvidenceSpan,
    Interpretation,
    Intent,
    IntentSignal,
    ReplyInput,
    TemporalContext,
)


def _patterns(*expressions: str) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(expression, re.IGNORECASE) for expression in expressions)


_REQUEST = r"(?:(?:please|kindly)\s+|(?:can|could|would)\s+you\s+)?"
_FIRST_PERSON = r"(?:we(?:['’]re|\s+are)|i(?:['’]m|\s+am))"
_ROLE = r"(?:our|the)\s+(?:(?:marketing|partnerships?|campaign|sales|brand)\s+)?(?:head|manager|team|director|lead)"
_MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
_DAY = r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
_NUMBER = r"(?:[1-9]\d*|one|two|three|four|five|six|seven|eight|nine|ten|several|a few)"
_LANGUAGES = r"(?:Malayalam|Tamil|Telugu|Hindi|Kannada|Bengali|Marathi|English|Arabic|Punjabi|Gujarati|French|Spanish)"
_DESCRIPTOR = rf"(?:{_LANGUAGES}|local|regional|experienced|talented|[\w]+-speaking)"
_CREATORS = rf"{_NUMBER}\s+(?:{_DESCRIPTOR}\s+){{0,2}}(?:creators?|influencers?)\b"
_MONEY = r"(?:₹|\$|€|£|INR\s*|USD\s*|AED\s*)\s*\d[\d,]*(?:\.\d+)?(?:\s*(?:lakhs?|crores?|k|million|thousand))?"

_RULES = {
    "unsubscribe": _patterns(
        rf"\b{_REQUEST}(?:unsubscribe\s+(?:me|us|our\s+(?:entire\s+)?(?:company|organisation|organization|team))|remove\s+(?:me|us|our\s+(?:entire\s+)?(?:company|organisation|organization|team))\s+from\s+(?:your|the)\s+(?:(?:mailing|email|contact)\s+)?list)\b",
        rf"\b{_REQUEST}stop\s+(?:contacting|emailing|messaging|reaching\s+out(?:\s+to)?)(?:\s+(?:me|us|our\s+(?:company|organisation|organization|team)))?(?:\s+again)?\b",
        rf"\b{_REQUEST}(?:do\s+not|don['’]t|never)\s+(?:contact|email|message|reach\s+out\s+to)\s+(?:me|us|our\s+(?:company|organisation|organization|team))(?:\s+again)?\b",
    ),
    "meeting_request": _patterns(
        r"\b(?:can|could|shall)\s+we\s+(?:connect|meet|(?:have|schedule|arrange)\s+a\s+(?:call|meeting))\b",
        r"\blet['’]s\s+(?:schedule|arrange|have|set\s+up)\s+(?:a\s+)?(?:call|meeting)\b",
        r"\bare\s+you\s+available\s+for\s+(?:a\s+)?(?:call|meeting)\b",
        rf"\b{_REQUEST}(?:schedule|arrange|set\s+up)\s+(?:a\s+)?(?:call|meeting)\b",
    ),
    "rejection": _patterns(
        rf"\b{_FIRST_PERSON}\s+not\s+(?:interested|looking\s+(?:for\s+collaborations?|to\s+(?:collaborate|onboard\s+anyone)))\b",
        r"\b(?:we|i)\s+(?:will\s+not|won['’]t|aren['’]t)\s+(?:be\s+)?(?:moving\s+forward|proceeding|interested)\b",
        r"\b(?:we|i)\s+(?:must\s+)?(?:decline|pass\s+on)\s+(?:this|the\s+(?:offer|proposal|opportunity))\b",
    ),
    "deferred_interest": _patterns(
        rf"\b{_REQUEST}(?:reach\s+out(?:\s+to\s+(?:me|us))?(?:\s+again)?|contact\s+(?:me|us)|follow\s+up(?:\s+with\s+(?:me|us))?)(?=\s+(?:again\s+)?(?:in|next|after|on|later|tomorrow))",
        r"\b(?:we|i)\s+(?:(?:might|may|will|could)\s+)?(?:reconsider|revisit)(?:\s+(?:this|it))?\b",
    ),
    "pricing_inquiry": _patterns(
        r"\bwhat\s+(?:exactly\s+)?do\s+you\s+charge\b",
        r"\bhow\s+much\s+(?:do|would)\s+you\s+charge\b",
        r"\bdo\s+you\s+charge\b",
        r"\bwhat\s+are\s+your\s+(?:rates|fees|prices|pricing|commercial\s+terms)\b",
        rf"\b{_REQUEST}(?:send|share|provide)\s+(?:(?:me|us)\s+)?(?:(?:your|the|a|an)\s+)?(?:revised\s+)?(?:rates|fees|prices|pricing|quotations?|quotes?|commercial\s+terms)\b",
    ),
    "out_of_office": _patterns(
        r"\b(?:this\s+is\s+an?\s+)?(?:automated|automatic|auto[- ]generated)\s+(?:reply|response|message)\b",
        rf"\b{_FIRST_PERSON}\s+(?:currently\s+)?(?:out\s+of\s+(?:the\s+)?office|away)\b",
        r"\b(?:i|we)\s+(?:will\s+)?return(?=\s+(?:on|next|in|tomorrow))",
    ),
    "referral": _patterns(
        rf"\b{_REQUEST}(?:you\s+can\s+)?(?:contact|speak\s+(?:to|with)|reach\s+out\s+to)\s+(?:{_ROLE}|her|him|them)\b",
    ),
    "coverage_inquiry": _patterns(
        r"\bdo\s+you\s+(?:operate\s+in|cover|serve|work\s+in)\s+(?:[\w-]+(?:\s+[\w-]+){0,2})(?=\s*[?!.]|$)",
        r"\bcan\s+you\s+(?:provide|supply|source)\s+(?:creators?|influencers?)\s+in\s+[\w-]+\b",
    ),
    "general_interest": _patterns(
        rf"\b{_FIRST_PERSON}\s+(?:very\s+|really\s+)?interested(?:\s+in\s+(?:working|collaborating)(?:\s+with\s+you)?)?\b",
        r"\b(?:we|i)\s+would\s+like\s+to\s+(?:work|collaborate)\s+with\s+you\b",
        rf"\b{_ROLE}\s+(?:might|may|could)\s+be\s+interested(?:\s+in\s+working\s+with\s+(?:your\s+)?(?:{_LANGUAGES}\s+)?creators)?\b",
    ),
}

_CANDIDATES = {
    "unsubscribe": r"\b(?:unsubscribe|remove|stop|do\s+not\s+(?:contact|email)|don['’]t\s+(?:contact|email))\b",
    "meeting_request": r"\b(?:connect|call|meeting|meet)\b",
    "qualified_campaign_lead": rf"{_MONEY}|\b(?:budget|creators?|influencers?)\b",
    "rejection": r"\b(?:not\s+interested|uninterested|decline|agency|moving\s+forward)\b",
    "deferred_interest": r"\b(?:reconsider|revisit|follow\s+up|reach\s+out\s+again|next\s+quarter)\b",
    "pricing_inquiry": r"\b(?:rates|fees|pricing|prices|charge|quotation|quote|commercial\s+terms)\b",
    "out_of_office": r"\b(?:automated|automatic|away|out\s+of\s+(?:the\s+)?office|return)\b",
    "conditional_interest": r"\b(?:if|unless|provided|subject\s+to|condition|guarantee|exclusiv\w*)\b",
    "referral": rf"\b(?:{_ROLE}|contact|speak\s+to)\b",
    "coverage_inquiry": r"\b(?:cover|operate|provide|serve)\b",
    "general_interest": r"\b(?:interested|interesting|collaborate)\b",
}
_CANDIDATES = {intent: re.compile(pattern, re.I) for intent, pattern in _CANDIDATES.items()}
_QUOTED = re.compile(r'"[^"\n]*"|“[^”]*”|‘[^’]*’|(?<!\w)\'[^\'\n]+\'(?!\w)|`[^`]*`')
_FORWARDED = re.compile(r"^\s*(?:[- ]*(?:forwarded|original)\s+message[- :]*|on\s+.+\s+wrote:).*$", re.I | re.M)
_CLAUSE_BREAK = re.compile(r"(?<=[.!?;])\s+|\n+|,?\s+(?:but|however|yet)\s+", re.I)
_REVERSING = re.compile(r"\b(?:not|never|don['’]t|do\s+not|cannot|can['’]t|isn['’]t|aren['’]t|wasn['’]t|weren['’]t|won['’]t|shouldn['’]t|mustn['’]t|didn['’]t|doesn['’]t)\s+(?:\w+\s+){0,3}$", re.I)
_REPORTED = re.compile(r"\b(?:customers?|clients?|they|she|he)\b|\b(?:said|says|asked|asking|wrote|told)\b", re.I)
_HYPOTHETICAL = re.compile(r"\b(?:hypothetically|suppose|imagine|if\s+(?:we|i)\s+(?:had|were)|were\s+to)\b", re.I)
_CONDITION_MARKER = re.compile(r"\b(?:only\s+if|provided(?:\s+that)?|unless|subject\s+to|on\s+the\s+condition\s+that|if)\b", re.I)
_CONDITION_PATTERNS = {
    "sales_guarantee": re.compile(r"\b(?:(?:guarantee|guaranteed|promise|assure)\s+(?:at\s+least\s+)?(?:\d+\s+)?(?:sales|conversions|results)|sales\s+guarantees?)\b", re.I),
    "exclusivity": re.compile(r"\b(?:exclusivity|exclusive|(?:not\s+to|not)\s+work\s+with\s+(?:our\s+)?competitors)\b", re.I),
    "prior_terms": re.compile(r"\b(?:terms\s+(?:we\s+)?discussed\s+(?:previously|earlier)|previous(?:ly\s+agreed)?\s+terms|earlier\s+terms)(?:\s+still\s+apply)?\b", re.I),
    "delivery_requirement": re.compile(rf"\b(?:provide|supply|deliver|source)\s+{_CREATORS}", re.I),
}
_PRIOR_CONTEXT = re.compile(r"\b(?:as\s+(?:discussed|agreed)|same\s+as\s+last\s+time|terms\s+(?:we\s+)?discussed\s+(?:previously|earlier)|previous\s+terms)\b", re.I)
_ENGAGEMENT = re.compile(r"\b(?:interested|proceed|allocate|budget|we\s+have|reconsider|revisit|collaborat\w*|agree|offer)\b", re.I)
_PROCEED = re.compile(r"\b(?:we|i)\s+(?:can|could|cannot|can['’]t|will|would)\s+(?:only\s+)?proceed\b", re.I)
_TIMING = re.compile(
    rf"\b(?:not\s+now|tomorrow|today|next\s+(?:week|month|quarter|{_DAY})|later|(?:in|on|until|after|this)\s+(?:{_MONTH}|{_DAY}|week|month|quarter)|(?:before|by)\s+(?:{_MONTH}|{_DAY}|(?-i:[A-Z][\w-]+)))(?:\s+\d{{4}})?\b", re.I,
)
_BUDGET = re.compile(
    rf"\b(?:(?:we|i)\s+(?:have(?:\s+a\s+budget(?:\s+of)?)?|had|(?:can|could|would)\s+allocate|have\s+allocated)|(?:our|the)\s+budget\s+(?:is|would\s+be))\s+{_MONEY}(?:\s+(?:available|allocated|set\s+aside))?", re.I,
)
_AVAILABLE = re.compile(r"\b(?:available|budget\s+(?:of|is)|can\s+allocate|have\s+allocated|set\s+aside)\b", re.I)
_CREATOR_COUNT = re.compile(rf"\b{_CREATORS}", re.I)
_REQUIREMENT = re.compile(rf"\b(?:need|require|provide|supply|source|looking\s+for|for)\s+{_CREATORS}", re.I)
_LANGUAGE = re.compile(rf"\b{_LANGUAGES}\b", re.I)
_LOCATION = re.compile(r"\b(?:in|across|within|cover|serve)\s+(?-i:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})(?:,\s*not\s+(?-i:[A-Z][a-z]+))?\b", re.I)
_AGENCY = re.compile(r"\b(?:(?:we(?:['’]re|\s+are)?|i(?:['’]m|\s+am)?)\s+(?:currently\s+|already\s+)?)?(?:work(?:ing)?|partner(?:ing)?)\s+with\s+(?:another|an?|our\s+current)\s+agency\b", re.I)
_COVERAGE_ALLOWANCES = re.compile(r"\b(?:sounds\s+interesting|great\s+idea|thank\s+you|thanks|hello|hi|please|kindly|best\s+regards|regards)\b", re.I)
_PRESENT_DEFERRAL = re.compile(r"\bnot\s+now\b", re.I)
_UNSUBSCRIBE_COMMAND = "(?:" + "|".join(pattern.pattern for pattern in _RULES["unsubscribe"]) + r")(?:\s+personally)?"
_AUTOMATION = _RULES["out_of_office"][0]
_RETURN_TIMING = rf"(?=(?:until|on|next|tomorrow)\b){_TIMING.pattern}"
_ABSENCE_UNIT = (
    rf"(?:{_AUTOMATION.pattern}|"
    rf"{_RULES['out_of_office'][1].pattern}(?:\s+{_RETURN_TIMING})?|"
    rf"{_RULES['out_of_office'][2].pattern}\s+{_RETURN_TIMING})"
)
_GREETING = r"\s*(?:(?:hello|hi)[,!.]\s*)?"
_SIGNOFF = r"\s*(?:(?:thank\s+you|thanks|best\s+regards|regards)[.!]?\s*)?"
_BYPASS_PATTERNS = {
    "unsubscribe": re.compile(rf"{_GREETING}{_UNSUBSCRIBE_COMMAND}[,.!]?{_SIGNOFF}", re.I),
    "out_of_office": re.compile(rf"{_GREETING}{_ABSENCE_UNIT}(?:\s*[.;]\s*{_ABSENCE_UNIT}){{0,2}}[.!]?{_SIGNOFF}", re.I),
}
_LOCAL_PATTERNS = {
    "unsubscribe": re.compile(rf"{_GREETING}{_UNSUBSCRIBE_COMMAND}[.!;]?\s*", re.I),
    "out_of_office": re.compile(rf"{_GREETING}{_ABSENCE_UNIT}[.!;]?\s*", re.I),
}
_QUESTION_FORM = re.compile(r"[?]|\b(?:can|could|would)\s+you\b", re.I)


def _grounded_span(message: str, evidence: Any) -> bool:
    return (
        isinstance(evidence, EvidenceSpan)
        and 0 <= evidence.start < evidence.end <= len(message)
        and message[evidence.start:evidence.end] == evidence.text
    )


def _bypass_payload_supported(message: str, interpretation: Interpretation) -> bool:
    if len(interpretation.intents) != 1:
        return False
    signal = interpretation.intents[0]
    if signal.type not in _BYPASS_PATTERNS:
        return False
    expected = {
        (match.start(), match.end())
        for pattern in _RULES[signal.type] for match in pattern.finditer(message)
    }
    actual = {
        (evidence.start, evidence.end) for evidence in signal.evidence
        if isinstance(evidence, EvidenceSpan)
    }
    if actual != expected or len(actual) != len(signal.evidence):
        return False
    if signal.type == "unsubscribe":
        return signal.temporal_qualifier is None and not interpretation.extracted_context
    timings = [_span(message, match.start(), match.end()) for match in _TIMING.finditer(message)]
    if len(timings) > 1:
        return False
    expected_temporal = TemporalContext(evidence=timings[0], relation="return") if timings else None
    return (
        signal.temporal_qualifier == expected_temporal
        and len(interpretation.extracted_context) == len(timings)
        and all(
            fact.field == "timing" and fact.evidence == timing and fact.intent_ids == [signal.id]
            for fact, timing in zip(interpretation.extracted_context, timings)
        )
    )


def inspect_bypass_patterns(message: str, interpretation: Interpretation) -> dict[str, Any]:
    masked, excluded = _mask_context(message)
    clauses = _clauses(masked)
    supported_ids = []
    confirmed_ids = []
    automation_supported = False
    for signal in interpretation.intents:
        if signal.type not in _BYPASS_PATTERNS or signal.tentative:
            continue
        supported = bool(signal.evidence)
        scope_sources = []
        for evidence in signal.evidence:
            if not _grounded_span(message, evidence):
                supported = False
                break
            clause = next(((start, end) for start, end in clauses if start <= evidence.start < evidence.end <= end), None)
            if clause is None:
                supported = False
                break
            start, end = clause
            scope, scope_evidence = _scope(message, evidence.start, evidence.end, signal.type, masked)
            scope_sources.append(scope_evidence)
            if (
                not any((match := pattern.match(message, evidence.start)) and match.end() == evidence.end for pattern in _RULES[signal.type])
                or not _LOCAL_PATTERNS[signal.type].fullmatch(message[start:end])
                or _QUESTION_FORM.search(message[start:end])
                or _reliability_flags(masked[start:evidence.start], masked[start:end], signal.type)
                or any(evidence.start < quote.end and quote.start < evidence.end for quote in excluded)
                or signal.scope != scope
            ):
                supported = False
                break
        if supported and signal.scope_evidence in scope_sources:
            supported_ids.append(signal.id)
            if signal.type == "unsubscribe" and signal.scope in {"sender", "organisation"}:
                confirmed_ids.append(signal.id)
            if signal.type == "out_of_office" and any(_AUTOMATION.fullmatch(evidence.text) for evidence in signal.evidence):
                automation_supported = True

    payload_evidence = [evidence for signal in interpretation.intents for evidence in signal.evidence]
    payload_evidence.extend(signal.scope_evidence for signal in interpretation.intents if signal.scope_evidence is not None)
    payload_evidence.extend(
        signal.temporal_qualifier.evidence if isinstance(signal.temporal_qualifier, TemporalContext) else signal.temporal_qualifier
        for signal in interpretation.intents if signal.temporal_qualifier is not None
    )
    payload_evidence.extend(item.evidence for item in [*interpretation.conditions, *interpretation.extracted_context])
    grounded = all(_grounded_span(message, evidence) for evidence in payload_evidence)
    single = len(interpretation.intents) == 1
    pattern = _BYPASS_PATTERNS.get(interpretation.intents[0].type)
    return {
        "source_supported_signal_ids": supported_ids,
        "confirmed_restriction_ids": confirmed_ids,
        "automated_reply_supported": automation_supported,
        "question_form_present": bool(_QUESTION_FORM.search(message)),
        "evidence_grounded": grounded,
        "bypass_payload_supported": _bypass_payload_supported(message, interpretation),
        "narrow_pattern_coverage": bool(single and pattern and pattern.fullmatch(message) and not excluded),
    }


def _span(message: str, start: int, end: int) -> EvidenceSpan:
    while start < end and message[start].isspace():
        start += 1
    while end > start and message[end - 1].isspace():
        end -= 1
    return EvidenceSpan(text=message[start:end], start=start, end=end)


def detect_signals(message: str) -> dict[str, list[EvidenceSpan]]:
    return {
        intent: [_span(message, match.start(), match.end()) for match in pattern.finditer(message)]
        for intent, pattern in _CANDIDATES.items()
        if pattern.search(message)
    }


def _mask_context(message: str) -> tuple[str, list[EvidenceSpan]]:
    excluded = [_span(message, match.start(), match.end()) for match in _QUOTED.finditer(message)]
    excluded.extend(
        _span(message, match.start(), match.end())
        for match in re.finditer(r"^\s*>.*$", message, re.M)
        if match.group().strip()
    )
    forwarded = _FORWARDED.search(message)
    if forwarded:
        excluded.append(_span(message, forwarded.start(), len(message)))
    characters = list(message)
    for evidence in excluded:
        characters[evidence.start:evidence.end] = [" "] * (evidence.end - evidence.start)
    return "".join(characters), excluded


def _clauses(masked: str) -> list[tuple[int, int]]:
    boundaries = [0]
    intervals = []
    for match in _CLAUSE_BREAK.finditer(masked):
        intervals.append((boundaries[-1], match.start()))
        boundaries.append(match.end())
    intervals.append((boundaries[-1], len(masked)))
    return [(start, end) for start, end in intervals if masked[start:end].strip(" .,!?;\t\n")]


def _scope(message: str, start: int, end: int, intent: str, masked: str) -> tuple[str, EvidenceSpan | None]:
    text = masked[start:end]
    if intent == "referral" or re.search(rf"{_ROLE}\s+(?:might|may|could)\s+be", text, re.I):
        role = re.search(_ROLE, text, re.I)
        if role:
            return "referred_contact", _span(message, start + role.start(), start + role.end())
        roles = list(re.finditer(_ROLE, masked[:end], re.I))
        if len(roles) == 1:
            return "referred_contact", _span(message, roles[0].start(), roles[0].end())
        return "referred_contact", None
    organisation = re.search(r"\bour\s+(?:entire\s+)?(?:company|organisation|organization|team)\b", text, re.I)
    if organisation:
        return "organisation", _span(message, start + organisation.start(), start + organisation.end())
    pronoun = re.search(r"\b(?:me|my|i|we|us|our)\b", text, re.I)
    if pronoun:
        evidence = _span(message, start + pronoun.start(), start + pronoun.end())
        if intent == "unsubscribe":
            return ("sender" if pronoun.group().lower() in {"me", "my", "i"} else "unknown"), evidence
        return ("organisation" if pronoun.group().lower() in {"we", "us", "our"} else "sender"), evidence
    return ("unknown" if intent == "unsubscribe" else "sender"), None


def _temporal(message: str, masked: str, start: int, end: int, intent: str) -> TemporalContext | None:
    matches = list(_TIMING.finditer(masked, start, end))
    if len(matches) != 1:
        return None
    match = matches[-1]
    evidence = _span(message, match.start(), match.end())
    if intent == "out_of_office":
        relation = "return"
    elif re.match(r"before|by", evidence.text, re.I):
        relation = "deadline"
    elif re.match(r"not\s+now|this|today", evidence.text, re.I):
        relation = "current"
    else:
        relation = "future"
    return TemporalContext(evidence=evidence, relation=relation)


def _new_signal(message: str, masked: str, intent: Intent, evidence: EvidenceSpan, temporal=None) -> IntentSignal:
    scope, scope_evidence = _scope(message, evidence.start, evidence.end, intent, masked)
    return IntentSignal(
        id=f"{intent}-{evidence.start}", type=intent, scope=scope,
        scope_evidence=scope_evidence, evidence=[evidence], temporal_qualifier=temporal,
        tentative=bool(re.search(r"\b(?:might|may|could|would)\b", evidence.text, re.I))
        and not bool(re.match(r"(?:could|would)\s+you\b", evidence.text, re.I)),
    )


def _reliability_flags(prefix: str, clause: str, intent: str) -> list[str]:
    reasons = []
    if _REPORTED.search(prefix):
        reasons.append("reported_or_third_party")
    if _REVERSING.search(prefix):
        reasons.append("reversing_negation")
    if _HYPOTHETICAL.search(clause):
        reasons.append("hypothetical")
    if intent == "unsubscribe" and re.search(r"\b(?:how|why|whether)\b", prefix, re.I):
        reasons.append("information_question")
    if intent == "unsubscribe" and re.search(r"\b(?:if|unless|provided|subject\s+to|when)\b", clause, re.I):
        reasons.append("conditional_restriction")
    return reasons


def _conditions(message: str, masked: str, start: int, end: int) -> list[tuple[str, EvidenceSpan]]:
    text = masked[start:end]
    marker = _CONDITION_MARKER.search(text)
    required = re.search(r"\b(?:must|require|need|insist|cannot\s+proceed|can['’]t\s+proceed)\b", text, re.I)
    if not marker and not required:
        return []
    if marker and marker.group().lower() == "if" and not _ENGAGEMENT.search(text[:marker.start()]):
        return []
    if _REPORTED.search(text[:marker.start()] if marker else text):
        return []
    if _HYPOTHETICAL.search(text) or re.search(r"\b(?:do\s+not|don['’]t)\s+(?:require|need|want)\b", text, re.I):
        return []
    results = []
    for condition_type, pattern in _CONDITION_PATTERNS.items():
        for match in pattern.finditer(text):
            prefix = text[marker.end():match.start()] if marker and marker.end() <= match.start() else text[:match.start()]
            if _REVERSING.search(prefix) and condition_type != "exclusivity":
                continue
            evidence_start = marker.start() if marker and marker.start() <= match.start() else match.start()
            results.append((condition_type, _span(message, start + evidence_start, start + match.end())))
    if not results and marker and _ENGAGEMENT.search(text[:marker.start()]) and text[marker.end():].strip(" .!?"):
        results.append(("other", _span(message, start + marker.start(), end)))
    return results


def _facts(message: str, clauses: list[tuple[int, int]], masked: str) -> list[tuple[str, EvidenceSpan, int]]:
    facts = []
    patterns = {
        "budget": _BUDGET, "creator_count": _CREATOR_COUNT, "requirements": _REQUIREMENT,
        "language": _LANGUAGE, "location": _LOCATION, "existing_agency": _AGENCY,
        "timing": _TIMING,
    }
    for clause_index, (start, end) in enumerate(clauses):
        text = masked[start:end]
        for field, pattern in patterns.items():
            for match in pattern.finditer(text):
                evidence = _span(message, start + match.start(), start + match.end())
                if field == "location" and (
                    _TIMING.fullmatch(evidence.text)
                    or _LANGUAGE.fullmatch(evidence.text.split(maxsplit=1)[-1])
                ):
                    continue
                facts.append((field, evidence, clause_index))
    return facts


def _coverage(message: str, spans: list[EvidenceSpan]) -> tuple[list[EvidenceSpan], list[EvidenceSpan]]:
    characters = list(message)
    covered = [False] * len(message)
    for evidence in spans:
        characters[evidence.start:evidence.end] = [" "] * (evidence.end - evidence.start)
        covered[evidence.start:evidence.end] = [True] * (evidence.end - evidence.start)
    allowances = []
    for match in _COVERAGE_ALLOWANCES.finditer(message):
        if any(covered[match.start():match.end()]):
            continue
        allowances.append(_span(message, match.start(), match.end()))
        characters[match.start():match.end()] = [" "] * (match.end() - match.start())
    remaining = "".join(characters)
    unmatched = []
    for match in re.finditer(r"[^\s,.!?;:]+", remaining):
        if unmatched and message[unmatched[-1].end:match.start()].isspace():
            unmatched[-1] = _span(message, unmatched[-1].start, match.end())
        else:
            unmatched.append(_span(message, match.start(), match.end()))
    return unmatched, allowances


def _condition_coverage(message: str, masked: str, conditions: list[Condition]) -> list[EvidenceSpan]:
    spans = []
    for condition in conditions:
        if condition.type == "other":
            continue
        evidence = condition.evidence
        text = masked[evidence.start:evidence.end]
        for match in _CONDITION_PATTERNS[condition.type].finditer(text):
            spans.append(_span(message, evidence.start + match.start(), evidence.start + match.end()))
        for marker in _CONDITION_MARKER.finditer(text):
            end = marker.end()
            subject = re.match(r"\s+(?:you|we|i|the)(?:\s+(?:can|will|must))?\b", text[end:], re.I)
            if subject:
                end += subject.end()
            spans.append(_span(message, evidence.start + marker.start(), evidence.start + end))
    return spans


def _qualified_lead(message, masked, clauses, facts):
    available_budgets = []
    requirements = []
    flags = set()
    for field, quote, owner in facts:
        if field not in {"budget", "requirements"}:
            continue
        start, end = clauses[owner]
        reasons = _reliability_flags(masked[start:quote.start], masked[start:end], "qualified_campaign_lead")
        flags.update(reasons)
        if reasons:
            continue
        if field == "requirements":
            requirements.append((quote, owner))
        elif _AVAILABLE.search(quote.text) and not re.search(r"\b(?:could|would|had)\b", quote.text, re.I):
            available_budgets.append((quote, owner))
    if len(available_budgets) > 1:
        flags.add("multiple_budget_statements")
        return None, None, flags
    if not available_budgets or not requirements or _HYPOTHETICAL.search(masked) or _CONDITION_MARKER.search(masked):
        return None, None, flags
    budget, owner = available_budgets[0]
    item = _new_signal(message, masked, "qualified_campaign_lead", budget)
    item.evidence.extend(quote for quote, _ in requirements)
    start, end = clauses[requirements[0][1]]
    item.temporal_qualifier = _temporal(message, masked, start, end, item.type)
    return item, owner, flags


def _link_semantics(signals, owners, pending_conditions, facts, clauses):
    conditions = []
    flags = set()
    for kind, quote, clause_index in pending_conditions:
        if kind == "other":
            flags.add("uninterpreted_condition")
        related = [item for item in signals if owners[item.id] == clause_index and item.type not in {"rejection", "out_of_office", "unsubscribe", "referral"}]
        if any(item.type in {"meeting_request", "pricing_inquiry"} for item in related):
            flags.add("condition_dependency_uncertain")
            related = [item for item in related if item.type == "conditional_interest"]
        conditions.append(Condition(type=kind, evidence=quote, mandatory=True, intent_ids=[item.id for item in related]))
    context = []
    for field, quote, clause_index in facts:
        start, end = clauses[clause_index]
        references = [
            item.id for item in signals
            if owners[item.id] == clause_index or (
                item.type == "out_of_office"
                and any(start <= evidence.start < evidence.end <= end for evidence in item.evidence)
            )
        ]
        if not references:
            flags.add("context_attachment_inferred")
            references = [item.id for item in signals if item.type in {"conditional_interest", "qualified_campaign_lead"}]
        if not references:
            references = [signals[0].id]
        context.append(ContextFact(field=field, evidence=quote, intent_ids=references))
    return conditions, context, flags


def analyze_reply(reply: ReplyInput | dict[str, Any]) -> tuple[Interpretation, dict[str, Any]]:
    record = ReplyInput.model_validate(reply)
    message = record.message
    candidates = detect_signals(message)
    masked, excluded = _mask_context(message)
    clauses = _clauses(masked)
    signals = []
    owners = {}
    explicit_ids = set()
    flags = set()
    pending_conditions = []
    matched_spans = []
    for clause_index, (start, end) in enumerate(clauses):
        text = masked[start:end]
        if len(list(_TIMING.finditer(text))) > 1:
            flags.add("multiple_temporal_qualifiers")
        for intent, patterns in _RULES.items():
            for pattern in patterns:
                for match in pattern.finditer(text):
                    reasons = _reliability_flags(text[:match.start()], text, intent)
                    if reasons:
                        flags.update(reasons)
                        continue
                    evidence = _span(message, start + match.start(), start + match.end())
                    temporal = _temporal(message, masked, start, end, intent)
                    item = _new_signal(message, masked, intent, evidence, temporal)
                    matched_spans.append(evidence)
                    if any(
                        previous.type == intent and previous.scope == item.scope
                        and previous.evidence[0].start < evidence.end
                        and evidence.start < previous.evidence[0].end
                        for previous in signals
                    ):
                        continue
                    signals.append(item)
                    owners[item.id] = clause_index
                    explicit_ids.add(item.id)
        conditions = _conditions(message, masked, start, end)
        if conditions:
            evidence = _span(message, start, end)
            item = _new_signal(message, masked, "conditional_interest", evidence, _temporal(message, masked, start, end, "conditional_interest"))
            signals.append(item)
            owners[item.id] = clause_index
            explicit_ids.add(item.id)
            pending_conditions.extend((kind, quote, clause_index) for kind, quote in conditions)
            matched_spans.extend(_span(message, start + match.start(), start + match.end()) for match in _PROCEED.finditer(text))
            if not _ENGAGEMENT.search(text):
                flags.add("condition_dependency_uncertain")

    facts = _facts(message, clauses, masked)
    qualified, owner, qualification_flags = _qualified_lead(message, masked, clauses, facts)
    flags.update(qualification_flags)
    if qualified is not None and not pending_conditions:
        signals.append(qualified)
        owners[qualified.id] = owner
        explicit_ids.add(qualified.id)

    specific = any(item.type not in {"general_interest", "rejection", "out_of_office"} for item in signals)
    signals = [item for item in signals if item.type != "general_interest" or item.scope == "referred_contact" or not specific]
    if any(item.type == "deferred_interest" for item in signals):
        matched_spans.extend(_span(message, match.start(), match.end()) for match in _PRESENT_DEFERRAL.finditer(masked))
    merged_signals = []
    for item in signals:
        previous = next((previous for previous in merged_signals if item.type == previous.type == "out_of_office" and item.scope == previous.scope), None)
        if previous is None:
            merged_signals.append(item)
        else:
            previous.evidence.extend(item.evidence)
            if previous.temporal_qualifier and item.temporal_qualifier and previous.temporal_qualifier.evidence.text != item.temporal_qualifier.evidence.text:
                previous.temporal_qualifier = None
                flags.add("conflicting_return_times")
            elif "conflicting_return_times" not in flags:
                previous.temporal_qualifier = previous.temporal_qualifier or item.temporal_qualifier
    signals = merged_signals
    for rejection in (item for item in signals if item.type == "rejection" and item.temporal_qualifier is None):
        if any(item.scope == rejection.scope and item.type in {"general_interest", "qualified_campaign_lead"} for item in signals):
            flags.add("conflicting_statements")
    agency = [quote for field, quote, _ in facts if field == "existing_agency"]
    if agency and not signals and re.search(r"\bthanks?\b.*\bbut\b", masked, re.I | re.S):
        item = _new_signal(message, masked, "rejection", agency[0])
        signals.append(item)
        owners[item.id] = next(owner for field, _, owner in facts if field == "existing_agency")
        flags.add("implicit_agency_decline")

    missing = set()
    if excluded:
        flags.add("quoted_or_forwarded_content")
    if _PRIOR_CONTEXT.search(masked):
        missing.add("prior_terms")
        flags.add("unresolved_conversation")
    if any(item.type == "coverage_inquiry" for item in signals) and re.search(r"\b(?:that|there)\b", masked, re.I) and not any(field == "location" for field, _, _ in facts):
        flags.add("unresolved_reference")
    if not signals:
        item = IntentSignal(
            id="ambiguous-0", type="ambiguous", scope="unknown", scope_evidence=None,
            evidence=[], temporal_qualifier=None, tentative=False,
        )
        signals.append(item)
        owners[item.id] = -1
        flags.add("no_reliable_intent")

    signals.sort(key=lambda item: (item.evidence[0].start if item.evidence else 0, item.type))
    conditions, context, dependency_flags = _link_semantics(signals, owners, pending_conditions, facts, clauses)
    flags.update(dependency_flags)

    for item in signals:
        if item.type == "unsubscribe" and item.scope == "unknown":
            missing.add("restriction_scope")
            flags.add("unresolved_restriction_scope")
        if item.type == "referral":
            missing.add("referral_contact")
            if item.scope_evidence is None:
                flags.add("unresolved_referral")
        if item.type == "pricing_inquiry":
            missing.add("approved_pricing")
        if item.type == "coverage_inquiry":
            missing.add("coverage")
        if item.temporal_qualifier is not None:
            missing.add("reference_date")
    if any(field == "timing" for field, _, _ in facts):
        missing.add("reference_date")

    supported_spans = matched_spans.copy()
    supported_spans.extend(quote for _, quote, _ in facts)
    supported_spans.extend(_condition_coverage(message, masked, conditions))
    if any(item.temporal_qualifier for item in signals):
        supported_spans.extend(item.temporal_qualifier.evidence for item in signals if item.temporal_qualifier)
    unmatched, allowances = _coverage(message, supported_spans)
    if unmatched:
        flags.add("unaccounted_content")
    if flags:
        missing.add("other")
    interpretation = Interpretation(
        intents=signals, conditions=conditions, extracted_context=context,
        ambiguity_detected=bool(flags), missing_context=sorted(missing),
    )
    diagnostics = {
        "candidate_signals": candidates,
        "intent_checks": {
            item.id: {"explicit": item.id in explicit_ids, "scope_resolved": item.scope != "unknown" and not (item.type == "referral" and item.scope_evidence is None)}
            for item in signals
        },
        "multiple_intents": len({(item.type, item.scope) for item in signals}) > 1,
        "conversation_context_missing": bool({"unresolved_conversation", "unresolved_reference"} & flags),
        "evidence_span_coverage_complete": not unmatched,
        "coverage_allowance_spans": allowances,
        "semantic_completeness": "not_established",
        "full_coverage": not unmatched,
        "unaccounted_spans": unmatched,
        "context_flags": sorted(flags),
    }
    diagnostics.update(inspect_bypass_patterns(message, interpretation))
    return interpretation, diagnostics


def classify_reply(reply: ReplyInput | dict[str, Any]) -> Interpretation:
    return analyze_reply(reply)[0]
