"""Command-line interface for till-tally."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import TextIO

from .core import CashCount, DocumentError, format_amount, load_document


def _report_text(count: CashCount) -> str:
    fmt = lambda value: f"{format_amount(value, count.minor_unit_scale)} {count.currency}"
    lines = [
        f"Currency: {count.currency}",
        f"Expected: {fmt(count.expected_minor_units)}",
        f"Counted:  {fmt(count.counted_minor_units)}",
    ]
    variance = count.variance_minor_units
    if variance == 0:
        lines.append("Variance: 0 (balanced)")
    elif variance > 0:
        lines.append(f"Variance: +{fmt(variance)} (over)")
    else:
        lines.append(f"Variance: -{fmt(-variance)} (short)")

    entries = [item for item in count.denominations if item.count]
    if entries:
        lines.append("Breakdown:")
        for item in sorted(count.denominations, key=lambda row: row.value_minor_units, reverse=True):
            if item.count:
                lines.append(
                    f"  {item.count} x {fmt(item.value_minor_units)} = "
                    f"{fmt(item.total_minor_units)}"
                )
    return "\n".join(lines)


def _report_json(count: CashCount) -> str:
    return json.dumps(
        {
            "currency": count.currency,
            "minor_unit_scale": count.minor_unit_scale,
            "expected_minor_units": count.expected_minor_units,
            "counted_minor_units": count.counted_minor_units,
            "variance_minor_units": count.variance_minor_units,
            "balanced": count.balanced,
            "denominations": [
                {
                    "value_minor_units": item.value_minor_units,
                    "count": item.count,
                    "total_minor_units": item.total_minor_units,
                }
                for item in sorted(
                    count.denominations,
                    key=lambda row: row.value_minor_units,
                    reverse=True,
                )
            ],
        },
        indent=2,
        sort_keys=True,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="till-tally",
        description="Count till cash exactly and report any variance.",
        epilog="Use '-' as FILE to read JSON from standard input.",
    )
    parser.add_argument("file", metavar="FILE", help="cash-count JSON file, or '-' for stdin")
    parser.add_argument("--json", action="store_true", help="print a machine-readable JSON report")
    return parser


def run(argv: list[str] | None = None, *, stdout: TextIO = sys.stdout, stderr: TextIO = sys.stderr) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        count = load_document(text)
    except (OSError, UnicodeError, DocumentError) as exc:
        print(f"till-tally: {exc}", file=stderr)
        return 2

    print(_report_json(count) if args.json else _report_text(count), file=stdout)
    return 0 if count.balanced else 1


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
