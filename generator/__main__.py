"""Generate a reproducible v0 suite from the command line."""

from __future__ import annotations

import argparse

from generator.suite import generate_suite_json


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True, help="Published snapshot seed")
    parser.add_argument("--compact", action="store_true", help="Emit canonical compact JSON")
    args = parser.parse_args()
    print(generate_suite_json(args.seed, indent=None if args.compact else 2))


if __name__ == "__main__":
    main()
