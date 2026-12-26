import json
import subprocess
import sys
import unittest
from pathlib import Path

from checker import check

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"


class CheckerTests(unittest.TestCase):
    def test_examples(self):
        policy = (EXAMPLES / "policy.txt").read_text(encoding="utf-8")
        for name in ("supported", "unsupported", "partial"):
            with self.subTest(name=name):
                answer = (EXAMPLES / f"{name}.txt").read_text(encoding="utf-8")
                result = check(policy, answer)
                self.assertEqual([v.verdict for v in result], [name])
                self.assertEqual(result[0].evidence is None, name == "unsupported")

    def test_multiple_claims_and_contradictions(self):
        policy = "Returns are accepted within 30 days. Shipping fees are not refundable."
        result = check(policy, "Returns are accepted within 60 days; Shipping fees are refundable.")
        self.assertEqual([v.verdict for v in result], ["contradicted", "contradicted"])

    def test_normalization_and_empty_input(self):
        self.assertEqual(check("Shipping fees are not refundable.",
                               "SHIPPING FEES AREN’T REFUNDABLE.")[0].verdict, "supported")
        self.assertEqual(check("Returns are accepted.", "RETURNS are accepted!")[0].verdict,
                         "supported")
        self.assertEqual(check("Policy.", "  "), [])
        self.assertEqual(check("", "Free gifts.")[0].verdict, "unsupported")

    def test_cli(self):
        run = subprocess.run([sys.executable, str(ROOT / "checker.py"),
                              str(EXAMPLES / "policy.txt"), str(EXAMPLES / "supported.txt")],
                             capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(run.stdout)[0]["verdict"], "supported")


if __name__ == "__main__":
    unittest.main()
