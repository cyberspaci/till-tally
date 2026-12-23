# till-tally

A small, dependency-free command-line tool for adding up till cash by denomination and spotting a short or over count. It uses integer minor units throughout, so the arithmetic never depends on floating-point rounding. It works offline and reads one JSON count sheet from a file or standard input.

## Install

Python 3.10 or newer is required.

```sh
python -m pip install .
```

Or run it from a clone without installing:

```sh
PYTHONPATH=src python -m till_tally.cli count.json
```

## Example

Save this as `count.json`:

```json
{
  "currency": "UGX",
  "expected_minor_units": 120000,
  "denominations": [
    {"value_minor_units": 50000, "count": 2},
    {"value_minor_units": 10000, "count": 2},
    {"value_minor_units": 5000, "count": 0}
  ]
}
```

Run:

```sh
till-tally count.json
```

Example output:

```text
Currency: UGX
Expected: 120000 UGX
Counted:  120000 UGX
Variance: 0 (balanced)
Breakdown:
  2 x 50000 UGX = 100000 UGX
  2 x 10000 UGX = 20000 UGX
```

Use `-` to read a count sheet from a pipe, and `--json` for a machine-readable report:

```sh
cat count.json | till-tally - --json
```

## Input format

- `currency`: required, three uppercase letters (for example `UGX`).
- `expected_minor_units`: required non-negative integer amount that should be in the till.
- `denominations`: required list of unique positive denomination values and non-negative integer counts.
- `minor_unit_scale`: optional integer from 0 to 6; defaults to `0`. Set it when amounts use fractional minor units, for example `2` formats `12345` as `123.45`.

All money values are integers in the chosen minor unit. For UGX, use whole shillings with the default scale of `0`. Denominations are intentionally supplied by the operator; the program does not assume which notes or coins are accepted.

Example with a currency that uses two decimal places:

```json
{
  "currency": "USD",
  "minor_unit_scale": 2,
  "expected_minor_units": 12345,
  "denominations": [
    {"value_minor_units": 10000, "count": 1},
    {"value_minor_units": 1000, "count": 2},
    {"value_minor_units": 100, "count": 3},
    {"value_minor_units": 5, "count": 9}
  ]
}
```

## Exit codes

- `0`: counted cash matches the expected amount.
- `1`: valid count sheet, but the till is short or over.
- `2`: invalid input, unreadable file, or command-line usage error.

A positive variance means over; a negative variance means short. The JSON report provides the exact integer variance in minor units for scripts and audits. The tool does not store counts, access a network, or handle payments.

## Development

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

The tests cover balanced, short, and over counts, malformed input, duplicate denominations and JSON keys, exact formatting, and command-line exit behavior.

## License

MIT. See [LICENSE](LICENSE).
