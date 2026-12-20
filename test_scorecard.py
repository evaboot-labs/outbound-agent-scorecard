import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class DuplicateLeadTest(unittest.TestCase):
    def test_duplicate_results_do_not_get_scored_in_either_order(self):
        cli = [sys.executable, str(Path(__file__).with_name("scorecard.py"))]
        lead = {"id": "sam", "first_name": "Sam", "company": "Example", "title": "Designer",
                "matches_filters": "YES"}
        good = {"id": "sam", "fit": 2, "reason": "Designer", "evidence": ["title"]}
        bad = dict(good, fit=0)
        with tempfile.TemporaryDirectory() as tmp:
            facts = Path(tmp) / "facts.json"
            agent = Path(tmp) / "agent.json"
            facts.write_text(json.dumps([lead, dict(lead, id="lee", first_name="Lee")]))
            for duplicates in ([bad, good], [good, bad], [good, good, good]):
                with self.subTest(duplicates=duplicates):
                    agent.write_text(json.dumps({"leads": [*duplicates, dict(good, id="lee")]}))
                    strict = subprocess.run([*cli, "check", facts, agent, "--strict"],
                                            capture_output=True, text=True, check=False)
                    self.assertEqual(strict.returncode, 1)
                    self.assertEqual(strict.stdout.count("duplicate agent lead id sam"), 1)
                    self.assertRegex(strict.stdout, r"Qualify\s+1/2 passed")
                    report = subprocess.check_output([*cli, "check", facts, agent], text=True)
                    self.assertEqual(report, strict.stdout)
                    card = subprocess.check_output([*cli, "card", facts, agent], text=True)
                    sam_row = next(line for line in card.splitlines() if line.startswith("| Sam |"))
                    self.assertIn("duplicate agent lead id sam", sam_row)
                    self.assertIn("| Example |  |  |", sam_row)
