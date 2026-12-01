import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from city import DAY, MAP, ROADS, Policy, route_between, run, summary


ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = json.loads((ROOT / "fixtures/scenarios.json").read_text())


def scenario(index):
    entry = SCENARIOS[index]
    return run(entry["seed"], entry["steps"], Policy(**entry["policy"]))


class CityTests(unittest.TestCase):
    def test_pressure_changes_the_route_and_paths_stay_on_roads(self):
        start, end = (2, 2), (10, 2)
        straight = list(route_between(start, end, {}))
        alternate = list(route_between(start, end, {(6, 2): 25}))
        self.assertEqual(len(straight), 8)
        self.assertNotIn((6, 2), alternate)
        self.assertEqual(alternate[-1], end)
        for first, second in zip([start] + alternate, alternate):
            self.assertIn(second, ROADS)
            self.assertEqual(sum(abs(a - b) for a, b in zip(first, second)), 1)

    def test_household_conservation_throughout_the_run(self):
        result = scenario(0)
        self.assertEqual(result, scenario(0))
        self.assertEqual(len(result["frames"]), 97)
        self.assertEqual(result["map"], MAP)
        last_trips = 0
        for frame in result["frames"]:
            self.assertEqual(frame["on_road"] + frame["at_work"] + frame["at_home"], 48)
            self.assertEqual(frame["on_road"], sum(cell[2] for cell in frame["traffic"]))
            self.assertEqual(frame["queued"], sum(cell[3] for cell in frame["traffic"]))
            self.assertGreaterEqual(frame["trips"], last_trips)
            self.assertEqual(frame["budget"], 200 + 4 * frame["work_arrivals"] - 6 * (frame["tick"] // DAY))
            last_trips = frame["trips"]
        self.assertGreater(last_trips, 100)

    def test_road_throughput_and_stagger_can_reduce_peak_queues(self):
        single, expanded, staggered = (summary(scenario(index)) for index in (0, 1, 2))
        self.assertGreater(single["peak_queue"], expanded["peak_queue"])
        self.assertGreater(single["peak_queue"], staggered["peak_queue"])
        self.assertGreater(single["average_trip_ticks"], expanded["average_trip_ticks"])

    def test_one_commuter_completes_a_round_trip(self):
        result = scenario(3)
        self.assertEqual(result["frames"][-1]["trips"], 2)
        self.assertEqual(result["frames"][-1]["at_home"], 1)
        self.assertEqual(summary(result)["peak_queue"], 0)
        self.assertEqual(summary(result)["budget"], 192)

    def test_cli_exports_replay_and_rejects_bad_policy(self):
        with TemporaryDirectory() as temp:
            output = Path(temp) / "run.html"
            command = [sys.executable, "crossing_city.py"]
            subprocess.run(command + ["--steps", "4", "--html", str(output)],
                           cwd=ROOT, check=True, capture_output=True)
            document = output.read_text()
            self.assertIn('"steps":4', document)
            self.assertNotIn("__RUN_DATA__", document)
            result = subprocess.run(command + ["--stagger", "0"], cwd=ROOT,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("stagger", result.stderr)
