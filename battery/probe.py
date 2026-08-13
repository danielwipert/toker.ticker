"""Deterministic Block 0.5 probe orchestration."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Callable, Protocol

from battery.accounting import AccountingResult, TokenPrices, TokenUsage, check_accounting
from generator.models import TaskInstance
from grading import GradeResult, grade_extraction, grade_reasoning


class ProbeClient(Protocol):
    def models(self) -> list[dict[str, Any]]: ...

    def complete(self, model_id: str, prompt: str) -> dict[str, Any]: ...

    def generation(self, generation_id: str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class ProbeResult:
    requested_model: str
    resolved_model: str
    generation_id: str
    task_instance_id: str
    task_suite_version: str
    category: str
    answer: str
    usage: TokenUsage
    prices: TokenPrices
    accounting: AccountingResult
    grade: GradeResult

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["prices"] = {
            key: None if value is None else str(value)
            for key, value in payload["prices"].items()
        }
        payload["accounting"]["recomputed_cost"] = str(
            payload["accounting"]["recomputed_cost"]
        )
        payload["accounting"]["passed"] = self.accounting.passed
        payload["grade"]["passed"] = self.grade.passed
        return payload


def run_probe(
    *,
    client: ProbeClient,
    model_id: str,
    task: TaskInstance,
    count_visible_tokens: Callable[[str], int],
) -> ProbeResult:
    """Run one generated task and return owned accounting plus deterministic grade."""

    if task.category not in {"extraction", "reasoning"}:
        raise ValueError("Block 0.5 supports only non-executing deterministic graders")

    # Resolve current public prices before spending tokens. Response cost fields
    # are intentionally never read into the structured result.
    prices = find_published_prices(client.models(), model_id, model_id)
    response = client.complete(model_id, task.prompt)
    generation_id = _required_string(response, "id")
    answer = _read_answer(response)
    generation = client.generation(generation_id)
    resolved_model = _resolved_model(generation, response, model_id)
    usage = _read_usage(generation, response)
    accounting = check_accounting(
        usage=usage,
        prices=prices,
        visible_text=answer,
        count_visible_tokens=count_visible_tokens,
    )

    return ProbeResult(
        requested_model=model_id,
        resolved_model=resolved_model,
        generation_id=generation_id,
        task_instance_id=task.instance_id,
        task_suite_version=task.task_suite_version,
        category=task.category,
        answer=answer,
        usage=usage,
        prices=prices,
        accounting=accounting,
        grade=grade_task(task, answer),
    )


def grade_task(task: TaskInstance, answer: str) -> GradeResult:
    expected = task.ground_truth["expected"]
    if task.category == "extraction":
        return grade_extraction(answer, expected)
    if task.category == "reasoning":
        return grade_reasoning(answer, expected)
    raise ValueError(f"no non-executing grader for category {task.category!r}")


def find_published_prices(
    models: list[dict[str, Any]],
    requested_model: str,
    resolved_model: str,
) -> TokenPrices:
    """Find current prices, preferring the requested route over a resolved slug."""

    for candidate in dict.fromkeys((requested_model, resolved_model)):
        model = next((item for item in models if item.get("id") == candidate), None)
        if model is None:
            continue
        pricing = model.get("pricing")
        if not isinstance(pricing, dict):
            raise ValueError(f"model {candidate!r} has no pricing object")
        try:
            prompt = Decimal(str(pricing["prompt"]))
            completion = Decimal(str(pricing["completion"]))
            cache_value = pricing.get("input_cache_read")
            cache_read = (
                None if cache_value in (None, "") else Decimal(str(cache_value))
            )
        except (KeyError, TypeError, InvalidOperation) as exc:
            raise ValueError(f"model {candidate!r} has invalid published prices") from exc
        return TokenPrices(prompt=prompt, completion=completion, cache_read=cache_read)
    raise ValueError(f"model {requested_model!r} is absent from the current models feed")


def _read_answer(response: dict[str, Any]) -> str:
    try:
        content = response["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("completion response did not contain message content") from exc
    if not isinstance(content, str):
        raise ValueError("completion message content must be a string")
    return content


def _read_usage(generation: dict[str, Any], response: dict[str, Any]) -> TokenUsage:
    native_prompt = generation.get("native_tokens_prompt")
    native_completion = generation.get("native_tokens_completion")
    if native_prompt is not None and native_completion is not None:
        return TokenUsage(
            prompt=_token_int(native_prompt, "native_tokens_prompt"),
            completion=_token_int(native_completion, "native_tokens_completion"),
            reasoning=_token_int(
                generation.get("native_tokens_reasoning", 0),
                "native_tokens_reasoning",
            ),
            cached_prompt=_token_int(
                generation.get("native_tokens_cached", 0),
                "native_tokens_cached",
            ),
        )

    usage = response.get("usage")
    if not isinstance(usage, dict):
        raise ValueError("provider-native token usage was absent from both API records")
    completion_details = usage.get("completion_tokens_details") or {}
    prompt_details = usage.get("prompt_tokens_details") or {}
    if not isinstance(completion_details, dict) or not isinstance(prompt_details, dict):
        raise ValueError("token usage detail fields must be objects")
    return TokenUsage(
        prompt=_token_int(usage.get("prompt_tokens"), "prompt_tokens"),
        completion=_token_int(usage.get("completion_tokens"), "completion_tokens"),
        reasoning=_token_int(
            completion_details.get("reasoning_tokens", 0), "reasoning_tokens"
        ),
        cached_prompt=_token_int(prompt_details.get("cached_tokens", 0), "cached_tokens"),
    )


def _token_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{field} must be a nonnegative integer")
    return value


def _resolved_model(
    generation: dict[str, Any],
    response: dict[str, Any],
    requested_model: str,
) -> str:
    for value in (
        generation.get("model_permaslug"),
        generation.get("model"),
        response.get("model"),
        requested_model,
    ):
        if isinstance(value, str) and value:
            return value
    return requested_model


def _required_string(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"response field {key!r} must be a nonempty string")
    return value
