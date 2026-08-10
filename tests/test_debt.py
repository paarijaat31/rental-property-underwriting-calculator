import math

import pytest

from src.debt import LoanTerms, build_amortization_schedule, monthly_payment
from src.validators import ValidationError


def test_payment_matches_hand_worked_mortgage_example():
    # 100,000 * (0.06/12) / (1 - (1 + 0.06/12)^-360)
    assert monthly_payment(100_000, 0.06, 360) == pytest.approx(599.550525, abs=1e-6)


def test_zero_rate_payment_is_straight_line():
    assert monthly_payment(120_000, 0.0, 120) == pytest.approx(1_000)


def test_zero_loan_produces_zero_schedule():
    terms = LoanTerms(0, 0.0675, 360, 120)
    rows = build_amortization_schedule(terms, 12)
    assert len(rows) == 12
    assert all(row["scheduled_payment"] == 0 for row in rows)
    assert rows[-1]["ending_balance"] == 0


def test_balance_matches_independent_closed_form():
    principal = 375_000
    annual_rate = 0.0675
    rows = build_amortization_schedule(LoanTerms(principal, annual_rate, 360, 120), 120)
    rate = annual_rate / 12
    payment = monthly_payment(principal, annual_rate, 360)
    expected = principal * (1 + rate) ** 120 - payment * (((1 + rate) ** 120 - 1) / rate)
    assert rows[-1]["ending_balance"] == pytest.approx(expected, abs=1e-7)
    assert rows[-1]["balloon_balance_due"] == pytest.approx(expected, abs=1e-7)


def test_each_debt_row_rolls_forward():
    rows = build_amortization_schedule(LoanTerms(250_000, 0.055, 360, 120), 120)
    for prior, current in zip(rows, rows[1:]):
        assert current["beginning_balance"] == pytest.approx(prior["ending_balance"])
        assert current["scheduled_payment"] == pytest.approx(
            current["interest"] + current["scheduled_principal"]
        )


def test_interest_only_period_does_not_amortize():
    rows = build_amortization_schedule(LoanTerms(100_000, 0.06, 360, 120, 12), 13)
    assert all(row["scheduled_principal"] == 0 for row in rows[:12])
    assert rows[12]["scheduled_principal"] > 0


def test_small_negative_interest_rate_is_supported():
    payment = monthly_payment(100_000, -0.01, 120)
    assert 0 < payment < 100_000 / 120


def test_schedule_cannot_run_past_maturity():
    with pytest.raises(ValidationError, match="beyond the loan term"):
        build_amortization_schedule(LoanTerms(100_000, 0.06, 360, 12), 13)

