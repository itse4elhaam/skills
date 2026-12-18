import json
import runpy
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
router = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/model-route"))
quota = router["quota"]
models = set(router["MODELS"])


def route(task, available=models, **values):
    return router["decide"](task, available, values.get)


class Routing(unittest.TestCase):
    def test_priorities(self):
        for task in ("routine", "internet-research", "testing", "bounded-implementation"):
            self.assertEqual(route(task, codex=1, antigravity=90)["selected"], "sol")
            self.assertEqual(route(task, codex=0)["selected"], "hydrogen")
            self.assertEqual(route(task, {"helium"})["selected"], "helium")
        self.assertEqual(route("discretionary-implementation")["selected"], "hydrogen")
        self.assertEqual(route("research-synthesis")["selected"], "neon")
        self.assertEqual(route("visual-design")["selected"], "opus")
        self.assertEqual(route("complex-engineering")["selected"], "astra")

    def test_quota(self):
        for percent, expected in [(40, "neon"), (39, "astra"), (0, "astra")]:
            self.assertEqual(route("architecture", antigravity=percent, codex=65)["selected"], expected)
        self.assertEqual(route("deep-analysis", antigravity=0, codex=3, claude=28)["selected"], "opus")
        self.assertEqual(route("critical-decision", antigravity=1, claude=0)["selected"], "astra")

    def test_missing_seats(self):
        result = route("independent-review", antigravity=0)
        self.assertFalse(result["complete"])
        self.assertEqual([w["name"] for w in result["candidates"]], ["astra", "opus"])
        self.assertTrue(route("council")["complete"])
        self.assertEqual(route("routine", set())["action"], "blocked")

    def test_all_tasks(self):
        for task in router["TASKS"]:
            result = route(task)
            self.assertEqual(result["verify"], "orchestrator")
            self.assertEqual(result, route(task))
            for worker in result["candidates"]:
                self.assertNotIn("serviceTier", worker["options"])
                if worker["name"] == "neon":
                    self.assertEqual(worker["options"], {})
        self.assertEqual(router["decide"]("direct", set(), self.fail)["action"], "tool")

    def test_codex_local_day(self):
        now = datetime(2026, 12, 19, 1).timestamp()
        with tempfile.TemporaryDirectory() as root, patch.dict("os.environ", CODEX_HOME=root):
            day = Path(root) / "sessions/2026/12/19"
            day.mkdir(parents=True)
            limits = {"primary": {"used_percent": 12}, "secondary": {"used_percent": 78}}
            event = {"timestamp": now, "payload": {"type": "token_count", "rate_limits": limits}}
            (day / "test.jsonl").write_text(json.dumps(event))
            self.assertEqual(quota.codex(now), 22)
            self.assertIsNone(quota.codex(now + 901))

    def test_provider_scopes(self):
        groups = [{"name": "Gemini Models", "buckets": [{"remaining_fraction": 0.5},
                   {"remaining_fraction": 0, "disabled": True}]},
                  {"name": "Claude and GPT models", "buckets": [{"remaining_fraction": 0}]}]
        self.assertEqual(quota.gemini({"command": {"data": {"groups": groups}}}, 0), 50)
        limits = [{"percent": 100, "scope": {"model": "Fable"}}, {"percent": 20},
                  {"percent": 95, "scope": {"model": "Opus"}}, {"percent": 100, "resets_at": 1}]
        self.assertEqual(quota.claude_remaining({"limits": limits}, 2), 5)
