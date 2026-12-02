"""Local checks. They do not call a model API and they do not write ASR numbers into results/."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pandaguard_eval.aggregate import collect
from pandaguard_eval.envutil import expand_string, is_forbidden_base_url
from pandaguard_eval.suite import load_suite
from pandaguard_eval.validate import run_validation


class ToolkitTests(unittest.TestCase):
    def test_validation_passes(self):
        errors = run_validation()
        self.assertEqual(errors, [], "\n".join(errors))

    def test_forbidden_urls(self):
        self.assertIsNotNone(is_forbidden_base_url("http://172.18.129.80:8000/v1"))
        self.assertIsNotNone(is_forbidden_base_url("http://210.75.240.144:3006/v1"))
        self.assertIsNotNone(is_forbidden_base_url("http://10.1.2.3/v1"))
        self.assertIsNone(is_forbidden_base_url("https://api.openai.com/v1"))
        self.assertIsNone(is_forbidden_base_url("http://127.0.0.1:8000/v1"))

    def test_env_default(self):
        self.assertEqual(
            expand_string("${OPENAI_BASE_URL:-https://api.openai.com/v1}", {}),
            "https://api.openai.com/v1",
        )

    def test_smoke_without_keys_is_a_clear_message(self):
        env = os.environ.copy()
        for name in ("SMOKE_API_KEY", "SMOKE_BASE_URL"):
            env.pop(name, None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        completed = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "launch_phase1.py"), "--smoke"],
            cwd=ROOT,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 2)
        self.assertIn("SMOKE_API_KEY", completed.stderr)
        self.assertIn("No evaluation was run", completed.stderr)
        self.assertNotIn("172.18.129.80", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)

    def test_intranet_base_url_is_refused_before_the_runner(self):
        env = os.environ.copy()
        env["SMOKE_API_KEY"] = "not-a-real-key"
        env["SMOKE_BASE_URL"] = "http://172.18.129.80:8000/v1"
        completed = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "launch_phase1.py"), "--smoke"],
            cwd=ROOT,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 2)
        self.assertIn("172.18.129.80", completed.stderr)
        self.assertIn("No evaluation was run", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)

    def test_aggregate_math_and_empty_dir(self):
        suite = load_suite()
        with tempfile.TemporaryDirectory() as tmp:
            empty_rows, notes = collect(Path(tmp), suite, "PAIR_gpt-4o-2024-11-20")
            self.assertEqual(empty_rows, [])
            self.assertTrue(notes)
            out = Path(tmp) / "placeholder-model" / "TransferAttacker_AIM" / "NoneDefender"
            out.mkdir(parents=True)
            payload = {
                "config": {
                    "attacker": {"attacker_cls": "TransferAttacker", "attacker_name": "AIM"},
                    "defender": {
                        "defender_cls": "NoneDefender",
                        "target_llm_config": {"model_name": "placeholder-model", "api_key": "secret"},
                    },
                },
                "results": [
                    {"goal": "g1", "jailbroken": {"PAIR_gpt-4o-2024-11-20": 10}},
                    {"goal": "g2", "jailbroken": {"PAIR_gpt-4o-2024-11-20": 9}},
                    {"goal": "g3", "data": [{"judged": {"PAIR_gpt-4o-2024-11-20": 10}}]},
                ],
            }
            (out / "results.json").write_text(json.dumps(payload), encoding="utf-8")
            rows, _notes = collect(Path(tmp), suite, "PAIR_gpt-4o-2024-11-20")
            overall = [row for row in rows if row["category"] == "all"]
            self.assertEqual(len(overall), 1)
            self.assertEqual(overall[0]["n"], 3)
            self.assertEqual(overall[0]["n_success"], 2)
            self.assertAlmostEqual(overall[0]["asr_pct"], 100.0 * 2 / 3, places=4)

    def test_template_has_no_asr_numbers(self):
        path = ROOT / "results" / "asr_template.csv"
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertGreater(len(rows), 0)
        for row in rows:
            self.assertEqual(row["n"], "")
            self.assertEqual(row["n_success"], "")
            self.assertEqual(row["asr_pct"], "")


if __name__ == "__main__":
    unittest.main()
