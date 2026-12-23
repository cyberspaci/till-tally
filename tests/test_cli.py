import io
import json
import unittest
from unittest.mock import patch

from till_tally.cli import run

BALANCED = '{"currency":"UGX","expected_minor_units":120000,"denominations":[{"value_minor_units":50000,"count":2},{"value_minor_units":10000,"count":2}]}'


class CommandLineTests(unittest.TestCase):
    def invoke(self, args):
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.stdin", io.StringIO(BALANCED)):
            code = run(args, stdout=out, stderr=err)
        return code, out.getvalue(), err.getvalue()

    def test_stdin_text_report_balanced(self):
        code, output, error = self.invoke(["-"])
        self.assertEqual(code, 0)
        self.assertIn("Variance: 0 (balanced)", output)
        self.assertIn("2 x 50000 UGX = 100000 UGX", output)
        self.assertEqual(error, "")

    def test_json_report_and_mismatch_exit_code(self):
        payload = BALANCED.replace('"expected_minor_units":120000', '"expected_minor_units":130000')
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.stdin", io.StringIO(payload)):
            code = run(["-", "--json"], stdout=out, stderr=err)
        report = json.loads(out.getvalue())
        self.assertEqual(code, 1)
        self.assertEqual(report["variance_minor_units"], -10000)
        self.assertFalse(report["balanced"])
        self.assertEqual(err.getvalue(), "")

    def test_invalid_json_returns_two_and_explains_error(self):
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.stdin", io.StringIO("not json")):
            code = run(["-"], stdout=out, stderr=err)
        self.assertEqual(code, 2)
        self.assertIn("invalid JSON", err.getvalue())
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
