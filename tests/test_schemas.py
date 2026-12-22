import json
import unittest
from copy import deepcopy
from pathlib import Path
from typing import get_args

from pydantic import ValidationError

from src.schemas import (
    MAX_ID_CHARS,
    MAX_MESSAGE_CHARS,
    Intent,
    Interpretation,
    RecordError,
    ReplyInput,
    ReplyResult,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class InputContractTests(unittest.TestCase):
    def test_supplied_fixtures_have_unique_ids_and_preserve_text(self):
        datasets = {
            "sample_replies.json": [f"{number:02}" for number in range(1, 11)],
            "hard_cases.json": [f"hard-{number:02}" for number in range(1, 4)],
        }
        all_ids = []
        for filename, expected_ids in datasets.items():
            with self.subTest(filename=filename):
                records = json.loads((PROJECT_ROOT / "data" / filename).read_text())
                self.assertEqual([record["id"] for record in records], expected_ids)
                for record in records:
                    parsed = ReplyInput.model_validate(record)
                    self.assertEqual(parsed.model_dump(), record)
                    all_ids.append(parsed.id)
        self.assertEqual(len(all_ids), len(set(all_ids)))

    def test_whitespace_unicode_and_punctuation_are_preserved(self):
        record = {"id": " 03 ", "message": " \n₹75,000 — മലയാളം; we’re interested.\t"}
        self.assertEqual(ReplyInput.model_validate(record).model_dump(), record)

    def test_blank_or_nonstring_values_are_rejected(self):
        for field in ("id", "message"):
            for value in ("", " \n\t", None, 3, True, [], {}):
                with self.subTest(field=field, value=value):
                    record = {"id": "01", "message": "A reply"} | {field: value}
                    with self.assertRaises(ValidationError):
                        ReplyInput.model_validate(record)

    def test_input_limits_reject_without_truncating(self):
        for field, limit in (("id", MAX_ID_CHARS), ("message", MAX_MESSAGE_CHARS)):
            with self.subTest(field=field):
                record = {"id": "01", "message": "A reply"} | {field: "x" * limit}
                self.assertEqual(getattr(ReplyInput.model_validate(record), field), record[field])
                with self.assertRaises(ValidationError):
                    ReplyInput.model_validate(record | {field: "x" * (limit + 1)})

    def test_input_rejects_missing_and_extra_fields(self):
        for record in ({"id": "01"}, {"id": "01", "message": "Hi", "priority": "high"}):
            with self.subTest(record=record), self.assertRaises(ValidationError):
                ReplyInput.model_validate(record)


class ResultContractTests(unittest.TestCase):
    def setUp(self):
        self.result = {
            "id": "06",
            "intent": "pricing_inquiry",
            "priority": "medium",
            "next_action": "Verify approved pricing.",
            "supporting_words": ["What exactly do you charge?"],
            "human_review": True,
        }

    def test_roundtrip_has_exact_assignment_fields_and_id(self):
        parsed = ReplyResult.model_validate_json(json.dumps(self.result))
        self.assertEqual(parsed.model_dump(), self.result)

    def test_unknown_labels_and_boolean_coercion_are_rejected(self):
        for change in (
            {"intent": "positive"}, {"priority": "urgent"},
            {"human_review": "false"}, {"human_review": 1}, {"diagnostics": {}},
        ):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                ReplyResult.model_validate(self.result | change)

    def test_evidence_required_except_for_ambiguous_abstention(self):
        with self.assertRaises(ValidationError):
            ReplyResult.model_validate(self.result | {"supporting_words": []})
        abstention = self.result | {"intent": "ambiguous", "supporting_words": []}
        self.assertEqual(ReplyResult.model_validate(abstention).supporting_words, [])

    def test_blank_action_and_evidence_are_rejected(self):
        for change in ({"next_action": " \n"}, {"supporting_words": [" "]}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                ReplyResult.model_validate(self.result | change)

    def test_json_schema_exposes_closed_taxonomy(self):
        schema = ReplyResult.model_json_schema()
        self.assertEqual(set(schema["properties"]["intent"]["enum"]), set(get_args(Intent)))
        self.assertEqual(len(get_args(Intent)), 12)
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(set(schema["required"]), set(self.result))


class InterpretationContractTests(unittest.TestCase):
    def setUp(self):
        self.interpretation = {
            "intents": [{
                "id": "opportunity",
                "type": "conditional_interest",
                "scope": "organisation",
                "scope_evidence": "We’re",
                "evidence": ["we could allocate ₹1.5 lakh for two creators"],
                "temporal_qualifier": None,
                "tentative": True,
            }],
            "extracted_context": [{
                "field": "budget",
                "evidence": "could allocate ₹1.5 lakh",
                "intent_ids": ["opportunity"],
            }],
            "conditions": [{
                "type": "sales_guarantee",
                "evidence": "if you guarantee at least 500 sales",
                "mandatory": True,
                "intent_ids": ["opportunity"],
            }],
            "ambiguity_detected": False,
            "missing_context": [],
        }

    def test_raw_context_and_condition_dependencies_survive_roundtrip(self):
        parsed = Interpretation.model_validate_json(json.dumps(self.interpretation))
        self.assertEqual(parsed.model_dump(), self.interpretation)

    def test_unknown_references_and_duplicate_signal_ids_are_rejected(self):
        for target in ("conditions", "extracted_context"):
            with self.subTest(target=target):
                record = deepcopy(self.interpretation)
                record[target][0]["intent_ids"] = ["missing"]
                with self.assertRaises(ValidationError):
                    Interpretation.model_validate(record)
        record = deepcopy(self.interpretation)
        record["intents"].append(deepcopy(record["intents"][0]))
        with self.assertRaises(ValidationError):
            Interpretation.model_validate(record)

    def test_inference_cannot_set_business_decision_fields(self):
        for change in ({"priority": "low"}, {"human_review": False}, {"next_action": "Commit"}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                Interpretation.model_validate(self.interpretation | change)

    def test_signal_requires_evidence_and_condition_requires_dependency(self):
        for target, field in (("intents", "evidence"), ("conditions", "intent_ids")):
            with self.subTest(target=target):
                record = deepcopy(self.interpretation)
                record[target][0][field] = []
                with self.assertRaises(ValidationError):
                    Interpretation.model_validate(record)

    def test_error_contract_can_identify_a_record_without_a_valid_id(self):
        record = {"record_index": 2, "id": None, "code": "invalid_id", "detail": "ID must be a string"}
        self.assertEqual(RecordError.model_validate(record).model_dump(), record)
        for change in ({"record_index": -1}, {"record_index": True}, {"code": "unknown"}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                RecordError.model_validate(record | change)


if __name__ == "__main__":
    unittest.main()
