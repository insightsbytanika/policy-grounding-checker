import json
import subprocess
import sys
import unittest
from pathlib import Path

from checker import check, claims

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
        result = check(policy, "Returns are accepted within 60 days. Shipping fees are refundable.")
        self.assertEqual([v.verdict for v in result], ["contradicted", "contradicted"])

    def test_normalization_and_empty_input(self):
        self.assertEqual(check("Shipping fees are not refundable.",
                               "SHIPPING FEES AREN’T REFUNDABLE.")[0].verdict, "supported")
        self.assertEqual(check("Returns are accepted.", "RETURNS are accepted!")[0].verdict,
                         "supported")
        self.assertEqual(check("Policy.", "  "), [])
        self.assertEqual(check("", "Free gifts.")[0].verdict, "unsupported")

    def test_hindi_matras_are_kept(self):
        self.assertNotEqual(check("दिन", "दान")[0].verdict, "supported")
        self.assertEqual(claims("दिन। दान।"), ["दिन।", "दान।"])
    def test_contractions(self):
        result = check("Support was not open.", "Support wasn't open.")
        self.assertEqual(result[0].verdict, "supported")

        result = check("Support wasn't open.", "Support was open.")
        self.assertEqual(result[0].verdict, "contradicted")
    def test_cli(self):
        run = subprocess.run([sys.executable, str(ROOT / "checker.py"),
                              str(EXAMPLES / "policy.txt"), str(EXAMPLES / "supported.txt")],
                             capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(run.stdout)[0]["verdict"], "supported")


    def test_normalized_paraphrases(self):
        policy = (EXAMPLES / "policy.txt").read_text(encoding="utf-8")
        for answer in ("You can return items within 30 days.",
                       "Refunds are issued within five business days.",
                       "Shipping fees are non-refundable.",
                       "Yes. Returns are accepted within 30 days."):
            with self.subTest(answer=answer):
                result = check(policy, answer)
                self.assertEqual(len(result), 1)
                self.assertEqual(result[0].verdict, "supported")
                self.assertEqual(result[0].action, "pass")

    def test_actions_and_shipping_conflict(self):
        policy = (EXAMPLES / "policy.txt").read_text(encoding="utf-8")
        cases = [
            ("Refunds are issued within 5 business days and include shipping fees.", "contradicted", "fail"),
            ("Refunds are issued within 5 business days and are paid by bank transfer.", "partial", "review"),
            ("Customers receive free gift wrapping.", "unsupported", "fail"),
        ]
        for answer, verdict, action in cases:
            with self.subTest(answer=answer):
                result = check(policy, answer)[0]
                self.assertEqual((result.verdict, result.action), (verdict, action))

    def test_exam(self):
        from exam import score

        policy = (EXAMPLES / "policy.txt").read_text(encoding="utf-8")
        result = score(policy)
        self.assertEqual(result["total"], 15)
        self.assertEqual(result["false_supported"], 0)
        self.assertEqual(result["correct"], 15, result["misses"])
    def test_missing_required_facts(self):
        from checker import missing_required_facts

        policy = (EXAMPLES / "policy.txt").read_text(encoding="utf-8")
        required = ["Returns are accepted within 30 days.",
                    "Refunds are issued within 5 business days.",
                    "Shipping fees are not refundable."]
        answer = "You can return items within 30 days. Shipping fees are non-refundable."
        self.assertEqual(missing_required_facts(policy, answer, required), [required[1]])
        self.assertEqual(missing_required_facts(policy, "", required), required)
        self.assertEqual(missing_required_facts(policy, answer, []), [])
        with self.assertRaises(ValueError):
            missing_required_facts(policy, answer, ["Customers receive free gifts."])

    def test_required_facts_cli(self):
        run = subprocess.run(
            [sys.executable, str(ROOT / "checker.py"), str(EXAMPLES / "policy.txt"),
             str(EXAMPLES / "supported.txt"), "--required-facts", str(EXAMPLES / "required.txt")],
            capture_output=True, text=True, check=True,
        )
        output = json.loads(run.stdout)
        self.assertEqual(output["claims"][0]["action"], "pass")
        self.assertEqual(output["missing_required_facts"],
                         ["Refunds are issued within 5 business days.",
                          "Shipping fees are not refundable."])
    def test_marks_symbols_and_conditions_are_preserved(self):
        cases = [
            ("दिन", "दान"),
            ("দিন", "দান"),
            ("₹500", "500"),
            ("<5 days", "5 days"),
            ("Returns are accepted within 30 days; only for unopened items.",
             "Returns are accepted within 30 days."),
        ]
        for policy, answer in cases:
            with self.subTest(policy=policy, answer=answer):
                self.assertNotEqual(check(policy, answer)[0].verdict, "supported")
        self.assertEqual(claims("Returns within 30 days; only for unopened items."),
                         ["Returns within 30 days; only for unopened items."])

    def test_answer_semicolons_split_claims(self):
        policy = "Returns are accepted within 30 days. Shipping fees are not refundable."
        result = check(policy, "Returns are accepted within 30 days; shipping is free.")
        self.assertEqual([v.verdict for v in result], ["supported", "unsupported"])
        self.assertEqual([v.action for v in result], ["pass", "fail"])

    def test_policy_semicolons_keep_conditions(self):
        policy = "Returns are accepted within 30 days; only for unopened items."
        result = check(policy, "Returns are accepted within 30 days.")
        self.assertNotEqual(result[0].verdict, "supported")

    def test_numbered_answer_lists_preserve_decimals(self):
        from checker import missing_required_facts

        policy = "Returns are accepted within 30 days. The limit is 2.5 days."
        answer = "1. Returns are accepted within 30 days.\n2) The limit is 2.5 days."
        result = check(policy, answer)
        self.assertEqual([v.verdict for v in result], ["supported", "supported"])
        self.assertEqual(result[1].claim, "The limit is 2.5 days.")
        self.assertEqual(missing_required_facts(policy, answer, ["The limit is 2.5 days."]), [])

    def test_policy_lead_in_applies_only_to_its_list(self):
        from checker import missing_required_facts

        policy = ("Only for unopened items:\n"
                  "- Returns are accepted within 30 days.\n"
                  "- Exchanges are accepted within 10 days.\n"
                  "\nShipping is free.\n"
                  "Support is open.")
        for answer in ("Returns are accepted within 30 days.",
                       "Exchanges are accepted within 10 days."):
            with self.subTest(answer=answer):
                self.assertNotEqual(check(policy, answer)[0].verdict, "supported")
        self.assertEqual(check(policy, "Shipping is free.")[0].verdict, "supported")
        self.assertEqual(check(policy, "Support is open.")[0].verdict, "supported")
        with self.assertRaises(ValueError):
            missing_required_facts(policy, "", ["Returns are accepted within 30 days."])
        self.assertEqual(missing_required_facts(
            policy, "Shipping is free.", ["Shipping is free."]), [])

    def test_required_facts_with_list_lead_in(self):
        from checker import missing_required_facts

        policy = "Only for unopened items:\n- Returns are accepted within 30 days."
        required = ["Only for unopened items: Returns are accepted within 30 days."]
        answer = "Only for unopened items:\n1. Returns are accepted within 30 days."
        self.assertEqual(missing_required_facts(policy, answer, required), [])
        self.assertEqual(missing_required_facts(
            policy, "Returns are accepted within 30 days.", required), required)

if __name__ == "__main__":
    unittest.main()
