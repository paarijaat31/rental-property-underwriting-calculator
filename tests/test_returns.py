from datetime import date

import pytest

from src.returns import equity_multiple, xirr, xnpv
from src.validators import ValidationError


def test_xirr_simple_one_year_example():
    dates = [date(2026, 1, 1), date(2027, 1, 1)]
    result = xirr([-100, 110], dates)
    assert result == pytest.approx(0.10, abs=1e-10)
    assert xnpv(result, [-100, 110], dates) == pytest.approx(0, abs=1e-8)


def test_xirr_handles_negative_return():
    result = xirr([-100, 80], [date(2026, 1, 1), date(2027, 1, 1)])
    assert result == pytest.approx(-0.20, abs=1e-10)


def test_xirr_requires_both_cash_flow_signs():
    with pytest.raises(ValidationError, match="negative and one positive"):
        xirr([-100, -10], [date(2026, 1, 1), date(2027, 1, 1)])


def test_xirr_dates_must_be_chronological():
    with pytest.raises(ValidationError, match="chronological"):
        xirr([-100, 110], [date(2027, 1, 1), date(2026, 1, 1)])


def test_equity_multiple_counts_later_capital_calls_as_investment():
    assert equity_multiple([-10, 30, 90], 100) == pytest.approx(120 / 110)

