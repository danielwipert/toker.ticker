"""Seeded coding-task generation with emitted unit-test cases."""

from __future__ import annotations

from typing import Any

from generator.models import TaskInstance, make_task
from generator.randomness import rng_for

FIELD_SETS = (
    ("sku", "on_hand", "reserved"),
    ("item", "stock", "held"),
    ("code", "available_units", "committed_units"),
)
SUFFIXES = ("atlas", "birch", "cedar", "delta", "ember", "fjord")


def _expected(
    rows: list[dict[str, Any]],
    minimum: int,
    *,
    code_field: str,
    stock_field: str,
    reserved_field: str,
) -> list[dict[str, Any]]:
    selected = []
    for row in rows:
        available = max(int(row.get(stock_field, 0)) - int(row.get(reserved_field, 0)), 0)
        if available >= minimum:
            selected.append({"code": str(row.get(code_field, "")), "available": available})
    return sorted(selected, key=lambda item: (-item["available"], item["code"]))


def generate_coding_task(seed: int) -> TaskInstance:
    rng = rng_for(seed, "coding")
    code_field, stock_field, reserved_field = rng.choice(FIELD_SETS)
    function_name = f"select_ready_{rng.choice(SUFFIXES)}"
    minimum = rng.randint(3, 8)

    reference_solution = (
        f"def {function_name}(rows, minimum):\n"
        "    selected = []\n"
        "    for row in rows:\n"
        f"        available = max(int(row.get({stock_field!r}, 0)) - int(row.get({reserved_field!r}, 0)), 0)\n"
        "        if available >= minimum:\n"
        f"            selected.append({{'code': str(row.get({code_field!r}, '')), 'available': available}})\n"
        "    return sorted(selected, key=lambda item: (-item['available'], item['code']))\n"
    )

    high = minimum + rng.randint(3, 8)
    tied = minimum + rng.randint(1, 3)
    rows = [
        {code_field: "AX-1", stock_field: high + 2, reserved_field: 2},
        {code_field: "BZ-2", stock_field: tied + 1, reserved_field: 1},
        {code_field: "AY-3", stock_field: tied, reserved_field: 0},
        {code_field: "LOW", stock_field: minimum - 1, reserved_field: 0},
        {code_field: "NEG", stock_field: 1, reserved_field: minimum + 2},
    ]
    rng.shuffle(rows)

    cases = [
        {"name": "mixed_and_tied", "arguments": {"rows": rows, "minimum": minimum}},
        {
            "name": "missing_numeric_fields",
            "arguments": {"rows": [{code_field: "MISS"}], "minimum": minimum},
        },
        {"name": "empty_input", "arguments": {"rows": [], "minimum": minimum}},
    ]
    for case in cases:
        args = case["arguments"]
        case["expected"] = _expected(
            args["rows"],
            args["minimum"],
            code_field=code_field,
            stock_field=stock_field,
            reserved_field=reserved_field,
        )

    prompt = f"""Implement this Python function:

    def {function_name}(rows, minimum):

Each row is a dictionary. Its identifier is in `{code_field}`, its physical stock
is in `{stock_field}`, and its committed quantity is in `{reserved_field}`. Treat a
missing numeric field as zero. Compute `available = max(stock - committed, 0)`.
Include rows whose available quantity is at least `minimum`. Return dictionaries
with exactly `code` and `available`, sorted by available descending and then code
ascending. Do not mutate the input.

Return only the function definition. Use only the Python standard library. The
task is self-contained: do not use tools, files, or network access."""

    return make_task(
        category="coding",
        template_id="inventory-selection-v0",
        seed=seed,
        prompt=prompt,
        ground_truth={
            "function_name": function_name,
            "reference_solution": reference_solution,
            "unit_tests": cases,
        },
        metadata={
            "field_names": [code_field, stock_field, reserved_field],
            "reference_solution_lines": len(reference_solution.splitlines()),
        },
    )
