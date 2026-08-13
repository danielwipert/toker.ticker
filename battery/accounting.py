"""Owned token accounting for the Block 0.5 probe."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Callable


@dataclass(frozen=True)
class TokenUsage:
    """Provider-native token counts for one generation."""

    prompt: int
    completion: int
    reasoning: int = 0
    cached_prompt: int = 0


@dataclass(frozen=True)
class TokenPrices:
    """Published per-token prices for one model."""

    prompt: Decimal
    completion: Decimal
    cache_read: Decimal | None = None


@dataclass(frozen=True)
class AccountingResult:
    recomputed_cost: Decimal
    visible_output_tokens: int
    flags: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.flags


def recompute_cost(usage: TokenUsage, prices: TokenPrices) -> Decimal:
    """Price native tokens without double-counting reasoning tokens.

    OpenRouter reports reasoning tokens as a subset of completion tokens. Cached
    prompt tokens are priced at the cache-read rate and removed from the normal
    prompt-token charge.
    """

    values = (usage.prompt, usage.completion, usage.reasoning, usage.cached_prompt)
    if any(value < 0 for value in values):
        raise ValueError("token counts cannot be negative")
    if usage.cached_prompt > usage.prompt:
        raise ValueError("cached prompt tokens cannot exceed prompt tokens")
    if usage.cached_prompt and prices.cache_read is None:
        raise ValueError("cached prompt tokens require a published cache-read price")

    uncached_prompt = usage.prompt - usage.cached_prompt
    cache_price = prices.cache_read or Decimal("0")
    return (
        Decimal(uncached_prompt) * prices.prompt
        + Decimal(usage.cached_prompt) * cache_price
        + Decimal(usage.completion) * prices.completion
    )


def check_accounting(
    *,
    usage: TokenUsage,
    prices: TokenPrices,
    visible_text: str,
    count_visible_tokens: Callable[[str], int],
) -> AccountingResult:
    """Recompute cost and flag impossible or suspicious token accounting."""

    visible_tokens = count_visible_tokens(visible_text)
    if visible_tokens < 0:
        raise ValueError("visible token counter cannot return a negative value")

    flags: list[str] = []
    if usage.reasoning > usage.completion:
        flags.append("reasoning_exceeds_completion")
    if usage.completion < visible_tokens:
        flags.append("output_token_bound_violation")

    return AccountingResult(
        recomputed_cost=recompute_cost(usage, prices),
        visible_output_tokens=visible_tokens,
        flags=tuple(flags),
    )


def count_visible_tokens_tiktoken(text: str) -> int:
    """Return a conservative local count used only as a lower-bound check."""

    try:
        import tiktoken
    except ImportError as exc:  # pragma: no cover - exercised by the live CLI
        raise RuntimeError("tiktoken is required for the visible-output bound check") from exc
    return len(tiktoken.get_encoding("o200k_base").encode(text))
