from decimal import Decimal
import unittest

from battery.accounting import TokenPrices, TokenUsage, check_accounting, recompute_cost


class AccountingTests(unittest.TestCase):
    def test_recomputes_recorded_poolside_probe_cost(self) -> None:
        usage = TokenUsage(prompt=77, completion=1178, reasoning=949)
        prices = TokenPrices(
            prompt=Decimal("0.00000006"),
            completion=Decimal("0.00000012"),
        )

        self.assertEqual(recompute_cost(usage, prices), Decimal("0.00014598"))

    def test_reasoning_tokens_are_not_double_counted(self) -> None:
        prices = TokenPrices(prompt=Decimal("1"), completion=Decimal("2"))
        self.assertEqual(
            recompute_cost(TokenUsage(prompt=3, completion=5, reasoning=4), prices),
            Decimal("13"),
        )

    def test_cached_prompt_tokens_use_cache_read_price(self) -> None:
        usage = TokenUsage(prompt=10, completion=2, cached_prompt=4)
        prices = TokenPrices(
            prompt=Decimal("2"),
            completion=Decimal("3"),
            cache_read=Decimal("0.5"),
        )
        self.assertEqual(recompute_cost(usage, prices), Decimal("20.0"))

    def test_cached_tokens_require_cache_price(self) -> None:
        with self.assertRaisesRegex(ValueError, "cache-read"):
            recompute_cost(
                TokenUsage(prompt=10, completion=2, cached_prompt=4),
                TokenPrices(prompt=Decimal("2"), completion=Decimal("3")),
            )

    def test_output_token_bound_violation_flags_row(self) -> None:
        result = check_accounting(
            usage=TokenUsage(prompt=10, completion=2),
            prices=TokenPrices(prompt=Decimal("0"), completion=Decimal("0")),
            visible_text="visible answer",
            count_visible_tokens=lambda _: 3,
        )
        self.assertFalse(result.passed)
        self.assertIn("output_token_bound_violation", result.flags)

    def test_reasoning_greater_than_completion_flags_row(self) -> None:
        result = check_accounting(
            usage=TokenUsage(prompt=10, completion=2, reasoning=3),
            prices=TokenPrices(prompt=Decimal("0"), completion=Decimal("0")),
            visible_text="x",
            count_visible_tokens=lambda _: 1,
        )
        self.assertFalse(result.passed)
        self.assertIn("reasoning_exceeds_completion", result.flags)


if __name__ == "__main__":
    unittest.main()
