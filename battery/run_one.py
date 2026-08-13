"""Run the Block 0.5 thesis probe against one or all three original models."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from battery.accounting import count_visible_tokens_tiktoken
from battery.openrouter import OpenRouterClient
from battery.probe import run_probe
from generator.reasoning import generate_reasoning_task


THREE_MODEL_PROBE = (
    "nvidia/nemotron-3-super-120b-a12b:free",
    "poolside/laguna-xs-2.1",
    "qwen/qwen3-coder-30b-a3b-instruct",
)
DEFAULT_SEED = 5001


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    models = parser.add_mutually_exclusive_group(required=True)
    models.add_argument("--model", help="one OpenRouter model id")
    models.add_argument(
        "--three-models",
        action="store_true",
        help="run the three-model roster recorded in the decision log",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--out", type=Path, help="optional structured JSON output path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    _load_dotenv_if_available()
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        print("OPENROUTER_API_KEY is not set", file=sys.stderr)
        return 2

    model_ids = THREE_MODEL_PROBE if args.three_models else (args.model,)
    task = generate_reasoning_task(args.seed)
    client = OpenRouterClient(api_key)
    results = [
        run_probe(
            client=client,
            model_id=model_id,
            task=task,
            count_visible_tokens=count_visible_tokens_tiktoken,
        ).to_dict()
        for model_id in model_ids
    ]
    payload = {"task": task.to_dict(), "results": results}
    rendered = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


def _load_dotenv_if_available() -> None:
    """Honor the documented local `.env` workflow without making help depend on it."""

    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


if __name__ == "__main__":
    raise SystemExit(main())
