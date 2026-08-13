"""Block 0.4 generator acceptance tests."""

import unittest

from generator import GENERATOR_VERSION, TASK_SUITE_VERSION, generate_suite, generate_suite_json
from generator.coding import generate_coding_task
from generator.models import make_task
from generator.validation import validate_coding_reference


class GeneratorAcceptanceTests(unittest.TestCase):
    def test_same_seed_is_byte_for_byte_reproducible(self):
        self.assertEqual(generate_suite_json(42017), generate_suite_json(42017))

    def test_different_seeds_change_instances(self):
        ids_one = [task.instance_id for task in generate_suite(101)]
        ids_two = [task.instance_id for task in generate_suite(102)]
        self.assertNotEqual(ids_one, ids_two)

    def test_suite_contains_three_mvp_categories_in_canonical_order(self):
        suite = generate_suite(7)
        self.assertEqual([task.category for task in suite], ["coding", "extraction", "reasoning"])
        self.assertTrue(all(task.task_suite_version == TASK_SUITE_VERSION for task in suite))
        self.assertTrue(all(task.generator_version == GENERATOR_VERSION for task in suite))

    def test_coding_references_pass_emitted_unit_tests(self):
        for seed in range(20):
            with self.subTest(seed=seed):
                validate_coding_reference(generate_coding_task(seed))

    def test_coding_reference_size_stays_in_narrow_band(self):
        line_counts = [
            generate_coding_task(seed).metadata["reference_solution_lines"]
            for seed in (11, 22, 33, 44, 55)
        ]
        self.assertLessEqual(max(line_counts) - min(line_counts), 2)

    def test_prompts_are_bounded_and_offline(self):
        lengths = {category: [] for category in ("coding", "extraction", "reasoning")}
        for seed in range(30):
            for task in generate_suite(seed):
                self.assertFalse(task.metadata["requires_tools"])
                self.assertFalse(task.metadata["requires_web"])
                self.assertIn("do not use tools, files, or network access", task.prompt.lower())
                lengths[task.category].append(len(task.prompt))
        for category, values in lengths.items():
            with self.subTest(category=category):
                self.assertLess(max(values), min(values) * 2)

    def test_admission_rejects_missing_ground_truth(self):
        with self.assertRaises(ValueError):
            make_task(
                category="reasoning",
                template_id="invalid",
                seed=1,
                prompt="Self-contained task. Do not use tools, files, or network access.",
                ground_truth={},
            )

    def test_admission_rejects_wrong_reasoning_contract(self):
        with self.assertRaisesRegex(ValueError, "expected answer"):
            make_task(
                category="reasoning",
                template_id="invalid",
                seed=1,
                prompt="Self-contained task. Do not use tools, files, or network access.",
                ground_truth={"wrong_key": "still nonempty"},
            )

    def test_admission_rejects_wrong_extraction_contract(self):
        with self.assertRaisesRegex(ValueError, "expected mapping"):
            make_task(
                category="extraction",
                template_id="invalid",
                seed=1,
                prompt="Self-contained task. Do not use tools, files, or network access.",
                ground_truth={"expected": 42},
            )

    def test_admission_rejects_wrong_coding_contract(self):
        with self.assertRaisesRegex(ValueError, "unit_tests"):
            make_task(
                category="coding",
                template_id="invalid",
                seed=1,
                prompt="Self-contained task. Do not use tools, files, or network access.",
                ground_truth={
                    "function_name": "solve",
                    "reference_solution": "def solve(): return 1",
                    "unit_tests": [],
                },
            )


if __name__ == "__main__":
    unittest.main()
