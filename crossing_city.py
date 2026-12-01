"""Simulate a neighborhood and export a self-contained city replay."""

import argparse
import json
from pathlib import Path

from city import Policy, run, summary


ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--steps", type=int, default=96)
    parser.add_argument("--households", type=int, default=48)
    parser.add_argument("--capacity", type=int, default=2, help="arrivals per road cell per tick")
    parser.add_argument("--stagger", type=int, default=8, help="departure window in ticks")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="print the full run")
    output.add_argument("--html", type=Path, help="save an interactive offline replay")
    args = parser.parse_args()
    try:
        result = run(args.seed, args.steps, Policy(args.households, args.capacity, args.stagger))
        result["summary"] = summary(result)
        if args.html:
            template = (ROOT / "replay.html").read_text(encoding="utf-8")
            payload = json.dumps(result, separators=(",", ":")).replace("<", "\\u003c")
            args.html.write_text(template.replace("__RUN_DATA__", payload, 1), encoding="utf-8")
            print(f"Replay written to {args.html}")
        else:
            print(json.dumps(result if args.json else result["summary"], indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"crossing-city: {error}\n")


if __name__ == "__main__":
    main()
