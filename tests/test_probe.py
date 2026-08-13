import json
from decimal import Decimal
import unittest

from battery.probe import find_published_prices, run_probe
from generator.reasoning import generate_reasoning_task


MODEL = "test/model"


class FakeClient:
    def __init__(self, answer: str, *, native_usage: bool = True) -> None:
        self.answer = answer
        self.native_usage = native_usage

    def models(self) -> list[dict]:
        return [
            {
                "id": MODEL,
                "pricing": {
                    "prompt": "0.000001",
                    "completion": "0.000002",
                    "input_cache_read": "0.0000005",
                },
            }
        ]

    def complete(self, model_id: str, prompt: str) -> dict:
        return {
            "id": "gen-1",
            "model": model_id,
            "choices": [{"message": {"content": self.answer}}],
            "usage": {
                "prompt_tokens": 31,
                "completion_tokens": 9,
                "completion_tokens_details": {"reasoning_tokens": 4},
                "prompt_tokens_details": {"cached_tokens": 0},
                "cost": 999,
            },
        }

    def generation(self, generation_id: str) -> dict:
        if not self.native_usage:
            return {"model": MODEL, "total_cost": 999}
        return {
            "model": MODEL,
            "model_permaslug": "test/model-20260813",
            "native_tokens_prompt": 30,
            "native_tokens_completion": 8,
            "native_tokens_reasoning": 5,
            "native_tokens_cached": 0,
            "total_cost": 999,
        }


class ProbeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.task = generate_reasoning_task(5001)
        self.correct_answer = json.dumps({"answer": self.task.ground_truth["expected"]})

    def test_uses_generation_native_counts_and_owned_cost(self) -> None:
        result = run_probe(
            client=FakeClient(self.correct_answer),
            model_id=MODEL,
            task=self.task,
            count_visible_tokens=lambda _: 4,
        )

        self.assertEqual(result.usage.prompt, 30)
        self.assertEqual(result.usage.completion, 8)
        self.assertEqual(result.resolved_model, "test/model-20260813")
        self.assertEqual(result.accounting.recomputed_cost, Decimal("0.000046"))
        self.assertTrue(result.grade.passed)
        self.assertTrue(result.accounting.passed)
        self.assertNotIn("total_cost", json.dumps(result.to_dict()))
        self.assertNotIn('"cost"', json.dumps(result.to_dict()))

    def test_falls_back_to_inline_provider_usage(self) -> None:
        result = run_probe(
            client=FakeClient(self.correct_answer, native_usage=False),
            model_id=MODEL,
            task=self.task,
            count_visible_tokens=lambda _: 4,
        )
        self.assertEqual(result.usage.prompt, 31)
        self.assertEqual(result.usage.completion, 9)
        self.assertEqual(result.usage.reasoning, 4)

    def test_wrong_answer_fails_deterministic_grade(self) -> None:
        result = run_probe(
            client=FakeClient('{"answer": "wrong"}'),
            model_id=MODEL,
            task=self.task,
            count_visible_tokens=lambda _: 4,
        )
        self.assertFalse(result.grade.passed)

    def test_can_resolve_prices_by_canonical_model_slug(self) -> None:
        prices = find_published_prices(
            [{"id": "canonical/model", "pricing": {"prompt": "1", "completion": "2"}}],
            "provider/model:alias",
            "canonical/model",
        )
        self.assertEqual(str(prices.prompt), "1")
        self.assertEqual(str(prices.completion), "2")


if __name__ == "__main__":
    unittest.main()
