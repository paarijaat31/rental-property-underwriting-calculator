"""Investment return metrics, including a dependency-free XIRR solver."""

from __future__ import annotations

import math
from datetime import date
from typing import Iterable, List, Optional, Sequence

from .validators import ValidationError


def xnpv(rate: float, cash_flows: Sequence[float], dates: Sequence[date]) -> float:
    if len(cash_flows) != len(dates) or not cash_flows:
        raise ValidationError("XNPV requires equally sized, non-empty cash-flow and date lists")
    if rate <= -1:
        raise ValidationError("XNPV rate must be greater than -100%")
    origin = dates[0]
    return sum(value / ((1.0 + rate) ** ((when - origin).days / 365.0)) for value, when in zip(cash_flows, dates))


def xirr(cash_flows: Sequence[float], dates: Sequence[date], guess: float = 0.10) -> float:
    """Solve dated IRR by bracketing in log(1 + rate) space and bisection.

    Scanning the transformed domain is slower than Newton's method but is stable
    around very negative returns and does not require SciPy. If multiple roots
    exist, the root closest to ``guess`` is returned.
    """
    if len(cash_flows) != len(dates) or not cash_flows:
        raise ValidationError("XIRR requires equally sized, non-empty cash-flow and date lists")
    if not any(value < 0 for value in cash_flows) or not any(value > 0 for value in cash_flows):
        raise ValidationError("XIRR requires at least one negative and one positive cash flow")
    if any(dates[index] < dates[index - 1] for index in range(1, len(dates))):
        raise ValidationError("XIRR dates must be in chronological order")

    def transformed_npv(x_value: float) -> float:
        rate = math.exp(x_value) - 1.0
        try:
            return xnpv(rate, cash_flows, dates)
        except (OverflowError, ZeroDivisionError):
            return math.copysign(math.inf, cash_flows[-1])

    x_min = math.log(1e-9)  # rate just above -100%
    x_max = math.log(1_000_001.0)  # permits very high but finite IRRs
    steps = 1600
    previous_x = x_min
    previous_value = transformed_npv(previous_x)
    brackets = []
    exact_roots = []

    for index in range(1, steps + 1):
        current_x = x_min + (x_max - x_min) * index / steps
        current_value = transformed_npv(current_x)
        if math.isfinite(current_value) and abs(current_value) < 1e-10:
            exact_roots.append(current_x)
        if (
            math.isfinite(previous_value)
            and math.isfinite(current_value)
            and previous_value * current_value < 0
        ):
            brackets.append((previous_x, current_x))
        previous_x, previous_value = current_x, current_value

    target_x = math.log1p(max(guess, -0.999999999))
    candidates: List[float] = [math.exp(root) - 1.0 for root in exact_roots]
    for low, high in brackets:
        low_value = transformed_npv(low)
        for _ in range(200):
            middle = (low + high) / 2.0
            middle_value = transformed_npv(middle)
            if abs(middle_value) < 1e-8 or high - low < 1e-13:
                low = high = middle
                break
            if low_value * middle_value <= 0:
                high = middle
            else:
                low = middle
                low_value = middle_value
        candidates.append(math.exp((low + high) / 2.0) - 1.0)

    if not candidates:
        raise ValidationError("XIRR did not converge to a real solution for these cash flows")
    return min(candidates, key=lambda rate: abs(math.log1p(rate) - target_x))


def safe_ratio(numerator: float, denominator: float) -> Optional[float]:
    return None if abs(denominator) < 1e-12 else numerator / denominator


def equity_multiple(distributions: Iterable[float], invested_equity: float) -> Optional[float]:
    flows = list(distributions)
    total_invested = invested_equity + sum(-value for value in flows if value < 0)
    return safe_ratio(sum(value for value in flows if value > 0), total_invested)
