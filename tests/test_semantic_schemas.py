import json
import unittest
from copy import deepcopy
from pathlib import Path
from typing import get_args

from pydantic import ValidationError

from src.schemas import EvidenceSpan, Interpretation, Priority, ReplyResult, TemporalContext

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def span_for(message, quote):
    start = message.index(quote)
    return {"text": quote, "start": start, "end": start + len(quote)}


def signal(identifier, intent, quote, scope, scope_evidence, temporal=None, tentative=False):
    return {
        "id": identifier,
        "type": intent,
        "scope": scope,
        "scope_evidence": scope_evidence,
        "evidence": [quote],
        "temporal_qualifier": temporal,
        "tentative": tentative,
    }


class EvidenceAndTemporalTests(unittest.TestCase):
    def test_unicode_span_uses_character_offsets_and_exclusive_end(self):
        message = "We’re offering ₹75,000 before Onam."
        evidence = span_for(message, "₹75,000")
        parsed = EvidenceSpan.model_validate(evidence)
        self.assertEqual(message[parsed.start:parsed.end], parsed.text)
        self.assertEqual(parsed.model_dump(), evidence)

    def test_malformed_spans_are_rejected(self):
        evidence = {"text": "₹75,000", "start": 10, "end": 17}
        for change in (
            {"start": -1}, {"end": 9}, {"end": 10}, {"end": 18},
            {"start": True}, {"start": "10"}, {"end": 17.0}, {"text": ""},
            {"text": " \t"}, {"source": "invented"},
        ):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                EvidenceSpan.model_validate(evidence | change)
        with self.assertRaises(ValidationError):
            EvidenceSpan.model_validate({"text": "₹75,000", "start": 10})

    def test_temporal_context_preserves_raw_time_without_resolving_a_date(self):
        context = {"evidence": "in March", "relation": "future"}
        self.assertEqual(TemporalContext.model_validate(context).model_dump(), context)

    def test_malformed_temporal_context_is_rejected(self):
        for context in (
            {"evidence": "in March", "relation": "next_year"},
            {"evidence": "in March"},
            {"evidence": 3, "relation": "future"},
            {"evidence": "in March", "relation": "future", "resolved_date": "2027-03-01"},
        ):
            with self.subTest(context=context), self.assertRaises(ValidationError):
                TemporalContext.model_validate(context)


class MultiIntentSemanticTests(unittest.TestCase):
    def setUp(self):
        records = json.loads((PROJECT_ROOT / "data" / "hard_cases.json").read_text())
        self.messages = {record["id"]: record["message"] for record in records}
        self.semantic = {
            "intents": [
                signal(
                    "pricing", "pricing_inquiry", "Could you send your revised pricing anyway?",
                    "organisation", "We’re",
                ),
                signal(
                    "later", "deferred_interest", "We might reconsider in March",
                    "organisation", "We’re", temporal="in March", tentative=True,
                ),
                signal(
                    "terms", "conditional_interest",
                    "provided the terms we discussed previously still apply",
                    "organisation", "We’re", temporal="in March", tentative=True,
                ),
            ],
            "extracted_context": [{
                "field": "timing",
                "evidence": "not looking to onboard anyone this quarter",
                "intent_ids": ["later"],
            }],
            "conditions": [{
                "type": "prior_terms",
                "evidence": "provided the terms we discussed previously still apply",
                "mandatory": True,
                "intent_ids": ["later", "terms"],
            }],
            "ambiguity_detected": True,
            "missing_context": ["prior_terms", "approved_pricing"],
        }

    def test_multiple_intents_and_shared_condition_dependencies_are_preserved(self):
        parsed = Interpretation.model_validate_json(json.dumps(self.semantic))
        self.assertEqual(parsed.model_dump(), self.semantic)
        self.assertEqual(len(parsed.intents), 3)
        self.assertEqual(parsed.conditions[0].intent_ids, ["later", "terms"])

    def test_structured_evidence_scope_and_temporal_context_are_preserved(self):
        message = self.messages["hard-03"]
        record = deepcopy(self.semantic)
        for intent in record["intents"]:
            intent["evidence"] = [span_for(message, quote) for quote in intent["evidence"]]
            intent["scope_evidence"] = span_for(message, intent["scope_evidence"])
            if intent["temporal_qualifier"] is not None:
                intent["temporal_qualifier"] = {
                    "evidence": span_for(message, intent["temporal_qualifier"]),
                    "relation": "future",
                }
        for item in [*record["conditions"], *record["extracted_context"]]:
            item["evidence"] = span_for(message, item["evidence"])
        self.assertEqual(Interpretation.model_validate(record).model_dump(), record)

    def test_personal_opt_out_and_tentative_referral_keep_distinct_scopes(self):
        record = {
            "intents": [
                signal(
                    "stop", "unsubscribe", "Please remove me from your mailing list.",
                    "sender", "me",
                ),
                signal(
                    "contact", "referral", "You can reach out to her instead.",
                    "referred_contact", "our marketing head",
                ),
                signal(
                    "interest", "general_interest", "might be interested",
                    "referred_contact", "our marketing head", tentative=True,
                ),
            ],
            "extracted_context": [],
            "conditions": [],
            "ambiguity_detected": False,
            "missing_context": ["referral_contact"],
        }
        self.assertEqual(Interpretation.model_validate(record).model_dump(), record)

    def test_multiple_mandatory_conditions_remain_attached_to_one_opportunity(self):
        record = {
            "intents": [signal(
                "opportunity", "conditional_interest", "we could allocate ₹1.5 lakh for two creators",
                "organisation", "We’re", tentative=True,
            )],
            "extracted_context": [{
                "field": "budget", "evidence": "could allocate ₹1.5 lakh",
                "intent_ids": ["opportunity"],
            }],
            "conditions": [
                {
                    "type": "sales_guarantee", "evidence": "if you guarantee at least 500 sales",
                    "mandatory": True, "intent_ids": ["opportunity"],
                },
                {
                    "type": "exclusivity", "evidence": "agree not to work with our competitors",
                    "mandatory": True, "intent_ids": ["opportunity"],
                },
            ],
            "ambiguity_detected": False,
            "missing_context": [],
        }
        self.assertEqual(Interpretation.model_validate(record).model_dump(), record)

    def test_unsupported_nested_vocabularies_are_rejected(self):
        changes = (
            ("intents", "type", "positive"),
            ("intents", "scope", "marketing_team"),
            ("conditions", "type", "discount_approved"),
            ("extracted_context", "field", "approved_budget"),
        )
        for target, field, value in changes:
            with self.subTest(target=target, field=field):
                record = deepcopy(self.semantic)
                record[target][0][field] = value
                with self.assertRaises(ValidationError):
                    Interpretation.model_validate(record)
        with self.assertRaises(ValidationError):
            Interpretation.model_validate(self.semantic | {"missing_context": ["invented"]})

    def test_missing_and_malformed_semantic_fields_are_rejected(self):
        records = [self.semantic | {"intents": []}, self.semantic | {"intents": "pricing"}]
        for field in self.semantic:
            record = deepcopy(self.semantic)
            del record[field]
            records.append(record)
        for target in ("intents", "conditions", "extracted_context"):
            record = deepcopy(self.semantic)
            record[target][0]["unexpected"] = "extra"
            records.append(record)
        for record in records:
            with self.subTest(record=record), self.assertRaises(ValidationError):
                Interpretation.model_validate(record)

    def test_boolean_flags_do_not_coerce_strings_or_numbers(self):
        for value in ("true", 1, None):
            for target, field in (("intents", "tentative"), ("conditions", "mandatory")):
                with self.subTest(target=target, value=value):
                    record = deepcopy(self.semantic)
                    record[target][0][field] = value
                    with self.assertRaises(ValidationError):
                        Interpretation.model_validate(record)
            with self.subTest(field="ambiguity_detected", value=value):
                with self.assertRaises(ValidationError):
                    Interpretation.model_validate(self.semantic | {"ambiguity_detected": value})

    def test_duplicate_and_empty_dependency_lists_are_rejected(self):
        for target in ("conditions", "extracted_context"):
            for references in ([], ["later", "later"], ["missing"]):
                with self.subTest(target=target, references=references):
                    record = deepcopy(self.semantic)
                    record[target][0]["intent_ids"] = references
                    with self.assertRaises(ValidationError):
                        Interpretation.model_validate(record)

    def test_malformed_json_and_nonobject_outputs_are_rejected(self):
        for payload in ("{", "null", "[]", '"pricing_inquiry"'):
            with self.subTest(payload=payload), self.assertRaises(ValidationError):
                Interpretation.model_validate_json(payload)

    def test_semantic_json_schema_has_no_business_recommendation_fields(self):
        schema = Interpretation.model_json_schema()
        self.assertTrue({"EvidenceSpan", "TemporalContext"}.issubset(schema["$defs"]))
        for definition in [schema, *schema["$defs"].values()]:
            self.assertFalse(definition["additionalProperties"])
            self.assertTrue(
                {"priority", "next_action", "human_review"}.isdisjoint(definition["properties"])
            )


class FinalOutputShapeTests(unittest.TestCase):
    def setUp(self):
        self.result = {
            "id": "hard-03", "intent": "pricing_inquiry", "priority": "medium",
            "next_action": "Verify previous terms and approved revised pricing; plan March follow-up.",
            "supporting_words": ["revised pricing", "in March", "terms we discussed previously"],
            "human_review": True,
        }

    def test_priority_is_a_closed_string_enumeration(self):
        self.assertEqual(set(get_args(Priority)), {"high", "medium", "low"})
        for priority in get_args(Priority):
            record = self.result | {"priority": priority}
            self.assertEqual(ReplyResult.model_validate(record).model_dump(), record)

    def test_final_intent_must_be_single_and_internal_fields_cannot_leak(self):
        for change in (
            {"intent": ["pricing_inquiry", "deferred_interest"]},
            {"intents": []}, {"conditions": []}, {"supporting_words": "revised pricing"},
            {"supporting_words": [{"text": "pricing", "start": 0, "end": 7}]},
        ):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                ReplyResult.model_validate(self.result | change)

    def test_every_required_final_field_must_be_present(self):
        for field in self.result:
            with self.subTest(field=field):
                record = self.result.copy()
                del record[field]
                with self.assertRaises(ValidationError):
                    ReplyResult.model_validate(record)


if __name__ == "__main__":
    unittest.main()
