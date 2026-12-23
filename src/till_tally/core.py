"""Pure cash-counting and input-validation logic for till-tally."""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any


class DocumentError(ValueError):
    """Raised when an input document is invalid or ambiguous."""


@dataclass(frozen=True)
class Denomination:
    value_minor_units: int
    count: int

    @property
    def total_minor_units(self) -> int:
        return self.value_minor_units * self.count


@dataclass(frozen=True)
class CashCount:
    currency: str
    expected_minor_units: int
    denominations: tuple[Denomination, ...]
    minor_unit_scale: int = 0

    @property
    def counted_minor_units(self) -> int:
        return sum(item.total_minor_units for item in self.denominations)

    @property
    def variance_minor_units(self) -> int:
        return self.counted_minor_units - self.expected_minor_units

    @property
    def balanced(self) -> bool:
        return self.variance_minor_units == 0


def _is_int(value: Any) -> bool:
    """bool is an int subclass, but is never a valid money/count value."""
    return isinstance(value, int) and not isinstance(value, bool)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DocumentError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def load_document(text: str) -> CashCount:
    """Parse and validate a UTF-8 JSON document into a cash count."""
    try:
        document = json.loads(text, object_pairs_hook=_unique_object)
    except DocumentError:
        raise
    except (json.JSONDecodeError, TypeError) as exc:
        raise DocumentError(f"invalid JSON: {exc}") from exc

    if not isinstance(document, dict):
        raise DocumentError("top level must be a JSON object")

    allowed = {"currency", "expected_minor_units", "minor_unit_scale", "denominations"}
    unknown = sorted(set(document) - allowed)
    if unknown:
        raise DocumentError(f"unknown top-level field(s): {', '.join(unknown)}")

    currency = document.get("currency")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise DocumentError("currency must be a three-letter uppercase code, such as UGX")

    expected = document.get("expected_minor_units")
    if not _is_int(expected) or expected < 0:
        raise DocumentError("expected_minor_units must be a non-negative integer")

    scale = document.get("minor_unit_scale", 0)
    if not _is_int(scale) or not 0 <= scale <= 6:
        raise DocumentError("minor_unit_scale must be an integer from 0 to 6")

    raw_denominations = document.get("denominations")
    if not isinstance(raw_denominations, list):
        raise DocumentError("denominations must be a JSON array")

    denominations: list[Denomination] = []
    seen_values: set[int] = set()
    for index, item in enumerate(raw_denominations):
        label = f"denominations[{index}]"
        if not isinstance(item, dict):
            raise DocumentError(f"{label} must be an object")
        if set(item) != {"value_minor_units", "count"}:
            raise DocumentError(
                f"{label} must contain exactly value_minor_units and count"
            )
        value = item["value_minor_units"]
        count = item["count"]
        if not _is_int(value) or value <= 0:
            raise DocumentError(f"{label}.value_minor_units must be a positive integer")
        if not _is_int(count) or count < 0:
            raise DocumentError(f"{label}.count must be a non-negative integer")
        if value in seen_values:
            raise DocumentError(f"duplicate denomination value: {value}")
        seen_values.add(value)
        denominations.append(Denomination(value, count))

    return CashCount(currency, expected, tuple(denominations), scale)


def format_amount(minor_units: int, scale: int) -> str:
    """Format integer minor units without floating-point arithmetic."""
    sign = "-" if minor_units < 0 else ""
    amount = abs(minor_units)
    if scale == 0:
        return f"{sign}{amount}"
    divisor = 10**scale
    whole, fractional = divmod(amount, divisor)
    return f"{sign}{whole}.{fractional:0{scale}d}"
