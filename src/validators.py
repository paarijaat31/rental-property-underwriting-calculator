"""Reusable input checks with messages suitable for a workbook or CLI."""

from __future__ import annotations

import math
from datetime import date
from typing import Any, Iterable, Mapping


class ValidationError(ValueError):
    """Raised when an underwriting input is missing or economically invalid."""


def require_fields(record: Mapping[str, Any], fields: Iterable[str], context: str) -> None:
    missing = [field for field in fields if field not in record or record[field] in (None, "")]
    if missing:
        raise ValidationError(f"{context} is missing required field(s): {', '.join(missing)}")


def as_float(value: Any, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{label} must be a number; received {value!r}") from exc
    if not math.isfinite(result):
        raise ValidationError(f"{label} must be finite; received {value!r}")
    return result


def as_int(value: Any, label: str) -> int:
    numeric = as_float(value, label)
    if not numeric.is_integer():
        raise ValidationError(f"{label} must be a whole number; received {value!r}")
    return int(numeric)


def as_date(value: Any, label: str) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{label} must be an ISO date (YYYY-MM-DD); received {value!r}") from exc


def require_between(value: float, low: float, high: float, label: str) -> None:
    if value < low or value > high:
        raise ValidationError(f"{label} must be between {low:.2%} and {high:.2%}; received {value:.2%}")


def require_nonnegative(value: float, label: str) -> None:
    if value < 0:
        raise ValidationError(f"{label} cannot be negative; received {value:,.2f}")


def require_positive(value: float, label: str) -> None:
    if value <= 0:
        raise ValidationError(f"{label} must be greater than zero; received {value:,.6g}")


def validate_unique(values: Iterable[str], label: str) -> None:
    seen = set()
    duplicates = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    if duplicates:
        raise ValidationError(f"{label} must be unique; duplicate(s): {', '.join(sorted(duplicates))}")

