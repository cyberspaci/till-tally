import json
import unittest

from till_tally.core import DocumentError, format_amount, load_document


def doc(expected=120000, denominations=None):
    denominations = denominations if denominations is not None else [
        {"value_minor_units": 50000, "count": 2},
        {"value_minor_units": 10000, "count": 2},
    ]
    return json.dumps({
        "currency": "UGX",
        "expected_minor_units": expected,
        "denominations": denominations,
    })


class CashCountTests(unittest.TestCase):
    def test_balanced_count_uses_exact_integer_arithmetic(self):
        result = load_document(doc())
        self.assertEqual(result.counted_minor_units, 120000)
        self.assertEqual(result.variance_minor_units, 0)
        self.assertTrue(result.balanced)

    def test_short_and_over_variances(self):
        short = load_document(doc(expected=130000))
        over = load_document(doc(expected=110000))
        self.assertEqual(short.variance_minor_units, -10000)
        self.assertEqual(over.variance_minor_units, 10000)
        self.assertFalse(short.balanced)
        self.assertFalse(over.balanced)

    def test_zero_count_is_allowed_and_zero_expected_balances(self):
        result = load_document(doc(expected=0, denominations=[
            {"value_minor_units": 50000, "count": 0}
        ]))
        self.assertEqual(result.counted_minor_units, 0)
        self.assertTrue(result.balanced)

    def test_invalid_documents_fail_closed(self):
        invalid = [
            "[]",
            '{"currency":"usd","expected_minor_units":0,"denominations":[]}',
            '{"currency":"UGX","expected_minor_units":true,"denominations":[]}',
            '{"currency":"UGX","expected_minor_units":0.5,"denominations":[]}',
            '{"currency":"UGX","expected_minor_units":0,"denominations":[{"value_minor_units":0,"count":1}]}',
            '{"currency":"UGX","expected_minor_units":0,"denominations":[{"value_minor_units":1000,"count":-1}]}',
            '{"currency":"UGX","expected_minor_units":0,"denominations":[{"value_minor_units":1000,"count":1},{"value_minor_units":1000,"count":2}]}',
            '{"currency":"UGX","expected_minor_units":0,"denominations":[],"extra":1}',
            '{"currency":"UGX","expected_minor_units":0,"expected_minor_units":1,"denominations":[]}',
            '{"currency":"UGX","expected_minor_units":0,"minor_unit_scale":true,"denominations":[]}',
        ]
        for payload in invalid:
            with self.subTest(payload=payload), self.assertRaises(DocumentError):
                load_document(payload)

    def test_minor_unit_formatting_never_uses_float(self):
        self.assertEqual(format_amount(12345, 2), "123.45")
        self.assertEqual(format_amount(-5, 2), "-0.05")
        self.assertEqual(format_amount(500, 0), "500")

    def test_duplicate_json_keys_inside_nested_object_are_rejected(self):
        payload = '{"currency":"UGX","expected_minor_units":0,"denominations":[{"value_minor_units":1000,"count":1,"count":2}]}'
        with self.assertRaisesRegex(DocumentError, "duplicate JSON key"):
            load_document(payload)


if __name__ == "__main__":
    unittest.main()
