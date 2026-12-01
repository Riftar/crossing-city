"""Write deterministic city policies shared by demos and tests."""

import json
from pathlib import Path


SCENARIOS = [
    {"seed": 42, "steps": 96, "policy": {"households": 48, "capacity": 1, "stagger": 1}},
    {"seed": 42, "steps": 96, "policy": {"households": 48, "capacity": 4, "stagger": 1}},
    {"seed": 42, "steps": 96, "policy": {"households": 48, "capacity": 1, "stagger": 12}},
    {"seed": 7, "steps": 48, "policy": {"households": 1, "capacity": 2, "stagger": 1}},
]


if __name__ == "__main__":
    Path(__file__).with_name("scenarios.json").write_text(
        json.dumps(SCENARIOS, indent=2) + "\n", encoding="utf-8"
    )
