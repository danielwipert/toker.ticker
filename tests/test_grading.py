"""Block 0.4 non-executing grader tests."""

import json
import unittest

from generator import generate_suite
from grading import grade_extraction, grade_reasoning


class DeterministicGraderTests(unittest.TestCase):
    def test_extraction_exact_match_passes(self):
        task = generate_suite(17)[1]
        expected = task.ground_truth["expected"]
        result = grade_extraction(json.dumps(expected), expected)
        self.assertTrue(result.passed)

    def test_extraction_mismatch_fails(self):
        task = generate_suite(17)[1]
        expected = task.ground_truth["expected"]
        result = grade_extraction('{"order_id":"wrong"}', expected)
        self.assertEqual(result.outcome, "fail_tests")

    def test_invalid_extraction_json_is_classified(self):
        result = grade_extraction("not json", {"answer": 1})
        self.assertEqual(result.outcome, "fail_extract")

    def test_reasoning_computed_answer_passes_for_every_template(self):
        seen_templates = set()
        for seed in range(100):
            task = generate_suite(seed)[2]
            seen_templates.add(task.template_id)
            expected = task.ground_truth["expected"]
            result = grade_reasoning(json.dumps({"answer": expected}), expected)
            self.assertTrue(result.passed)
        self.assertEqual(
            seen_templates,
            {"arithmetic-v0", "scheduling-v0", "constraint-v0"},
        )

    def test_reasoning_rejects_extra_keys(self):
        result = grade_reasoning('{"answer": 10, "explanation": "extra"}', 10)
        self.assertEqual(result.outcome, "fail_extract")

    def test_reasoning_wrong_answer_fails(self):
        result = grade_reasoning('{"answer": 11}', 10)
        self.assertEqual(result.outcome, "fail_tests")


if __name__ == "__main__":
    unittest.main()
