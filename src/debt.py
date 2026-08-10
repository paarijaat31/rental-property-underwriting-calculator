"""Fixed-rate mortgage calculations kept independent from the Excel formulas."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .validators import ValidationError, require_between, require_nonnegative, require_positive


@dataclass(frozen=True)
class LoanTerms:
    loan_amount: float
    annual_interest_rate: float
    amortization_months: int
    term_months: int
    interest_only_months: int = 0

    def validate(self) -> None:
        require_nonnegative(self.loan_amount, "Loan amount")
        # Negative nominal rates are mathematically supported, but a monthly rate
        # at or below -100% makes an amortization formula undefined.
        if self.annual_interest_rate <= -12:
            raise ValidationError("Annual interest rate must be greater than -1200%")
        require_positive(self.amortization_months, "Amortization months")
        require_positive(self.term_months, "Loan term months")
        require_between(self.interest_only_months / self.term_months, 0.0, 1.0, "Interest-only share of term")
        if self.interest_only_months >= self.term_months and self.loan_amount > 0:
            raise ValidationError("Interest-only months must be shorter than the loan term")


def monthly_payment(principal: float, annual_rate: float, amortization_months: int) -> float:
    """Return a positive, end-of-month level payment (Excel PMT equivalent)."""
    require_nonnegative(principal, "Loan amount")
    require_positive(amortization_months, "Amortization months")
    if principal == 0:
        return 0.0
    monthly_rate = annual_rate / 12.0
    if monthly_rate <= -1:
        raise ValidationError("Monthly interest rate must be greater than -100%")
    if abs(monthly_rate) < 1e-14:
        return principal / amortization_months
    denominator = 1.0 - (1.0 + monthly_rate) ** (-amortization_months)
    if abs(denominator) < 1e-14:
        raise ValidationError("Loan payment is undefined for the supplied rate and amortization")
    return principal * monthly_rate / denominator


def build_amortization_schedule(terms: LoanTerms, months: Optional[int] = None) -> List[Dict[str, float]]:
    """Create the scheduled monthly P&I roll-forward, without treating payoff as DSCR debt service.

    The ending balance in the maturity month is separately labeled ``balloon_balance_due``.
    That balance is paid from sale proceeds in the property model.
    """
    terms.validate()
    months = terms.term_months if months is None else months
    require_positive(months, "Schedule months")
    if months > terms.term_months:
        raise ValidationError("Schedule cannot extend beyond the loan term without refinance assumptions")

    balance = terms.loan_amount
    amortizing_payment = monthly_payment(balance, terms.annual_interest_rate, terms.amortization_months)
    monthly_rate = terms.annual_interest_rate / 12.0
    rows: List[Dict[str, float]] = []

    for month in range(1, months + 1):
        beginning = balance
        interest = beginning * monthly_rate
        if month <= terms.interest_only_months:
            payment = interest
            principal = 0.0
        else:
            # Recast at the end of an IO period over the original amortization term.
            if month == terms.interest_only_months + 1 and terms.interest_only_months:
                amortizing_payment = monthly_payment(beginning, terms.annual_interest_rate, terms.amortization_months)
            payment = amortizing_payment
            principal = payment - interest
            # Protect against floating point overpayment on fully amortizing loans.
            if principal > beginning:
                principal = beginning
                payment = interest + principal
        ending = max(0.0, beginning - principal)
        balance = ending
        rows.append(
            {
                "month": month,
                "beginning_balance": beginning,
                "scheduled_payment": payment,
                "interest": interest,
                "scheduled_principal": principal,
                "ending_balance": ending,
                "balloon_balance_due": ending if month == terms.term_months else 0.0,
            }
        )
    return rows
