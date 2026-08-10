"""Monthly rental-property underwriting engine.

All business inputs enter through ``load_case``. This module deliberately has no
workbook dependency, making it an independent check on Excel calculations.
"""

from __future__ import annotations

import calendar
import csv
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Union

from .data_loader import load_case
from .debt import LoanTerms, build_amortization_schedule
from .returns import equity_multiple, safe_ratio, xirr
from .validators import ValidationError


@dataclass
class UnderwritingResult:
    scenario: str
    assumptions: Dict[str, Any]
    monthly_cash_flow: List[Dict[str, Any]]
    debt_schedule: List[Dict[str, float]]
    annual_summary: List[Dict[str, Any]]
    metrics: Dict[str, Any]
    checks: List[Dict[str, Any]]
    messages: List[str]


def _month_end(start: date, month_number: int) -> date:
    absolute_month = start.year * 12 + (start.month - 1) + month_number - 1
    year, zero_based_month = divmod(absolute_month, 12)
    month = zero_based_month + 1
    return date(year, month, calendar.monthrange(year, month)[1])


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.casefold()).strip("_")


def _operating_month(case: Mapping[str, Any], month: int) -> Dict[str, Any]:
    scenario = case["scenario"]
    annual_step = (month - 1) // 12
    rent_factor = (1.0 + scenario["annual_rent_growth"]) ** annual_step
    expense_factor = (1.0 + scenario["annual_expense_growth"]) ** annual_step
    gross_potential_rent = sum(row["monthly_rent"] for row in case["rent_roll"]) * rent_factor
    other_income = case["property"]["other_income_monthly"] * rent_factor
    vacancy_credit_loss = gross_potential_rent * scenario["vacancy_rate"]
    collected_rent = gross_potential_rent - vacancy_credit_loss
    effective_gross_income = collected_rent + other_income

    noi_expenses = 0.0
    below_noi_expenses = 0.0
    expense_breakdown: Dict[str, float] = {}
    for expense in case["expenses"]:
        if expense["calculation_basis"] == "FIXED_ANNUAL":
            amount = expense["annual_amount"] / 12.0 * expense_factor
        elif expense["calculation_basis"] == "COLLECTED_RENT":
            amount = collected_rent * expense["percentage_rate"]
        elif expense["calculation_basis"] == "EFFECTIVE_GROSS_INCOME":
            amount = effective_gross_income * expense["percentage_rate"]
        else:  # load_case guards this; retained for direct programmatic callers.
            raise ValidationError(f"Unsupported expense basis: {expense['calculation_basis']}")
        expense_breakdown[f"expense_{_slug(expense['expense_id'])}"] = amount
        if expense["included_in_noi"]:
            noi_expenses += amount
        else:
            below_noi_expenses += amount

    noi = effective_gross_income - noi_expenses
    return {
        "annual_step": annual_step,
        "gross_potential_rent": gross_potential_rent,
        "vacancy_credit_loss": vacancy_credit_loss,
        "collected_rent": collected_rent,
        "other_income": other_income,
        "effective_gross_income": effective_gross_income,
        **expense_breakdown,
        "operating_expenses": noi_expenses,
        "net_operating_income": noi,
        "replacement_reserves_and_below_noi": below_noi_expenses,
    }


def _aggregate_annual(monthly: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    sum_fields = [
        "gross_potential_rent",
        "vacancy_credit_loss",
        "collected_rent",
        "other_income",
        "effective_gross_income",
        "operating_expenses",
        "net_operating_income",
        "replacement_reserves_and_below_noi",
        "scheduled_debt_service",
        "unlevered_cash_flow_before_sale",
        "levered_cash_flow_before_sale",
        "unlevered_cash_flow",
        "levered_cash_flow",
    ]
    years: List[Dict[str, Any]] = []
    for year in sorted({row["hold_year"] for row in monthly}):
        rows = [row for row in monthly if row["hold_year"] == year]
        summary: Dict[str, Any] = {"hold_year": year, "months_in_period": len(rows)}
        for field in sum_fields:
            summary[field] = sum(row[field] for row in rows)
        summary["dscr"] = safe_ratio(summary["net_operating_income"], summary["scheduled_debt_service"])
        summary["ending_loan_balance"] = rows[-1]["ending_loan_balance"]
        years.append(summary)
    return years


def _build_checks(
    monthly: List[Dict[str, Any]],
    debt: List[Dict[str, float]],
    annual: List[Dict[str, Any]],
    metrics: Mapping[str, Any],
) -> List[Dict[str, Any]]:
    operating_variance = max(
        abs(row["net_operating_income"] - (row["effective_gross_income"] - row["operating_expenses"]))
        for row in monthly
    )
    debt_variance = max(
        abs(row["beginning_balance"] - row["scheduled_principal"] - row["ending_balance"])
        for row in debt
    ) if debt else 0.0
    annual_noi_variance = abs(
        sum(row["net_operating_income"] for row in monthly)
        - sum(row["net_operating_income"] for row in annual)
    )
    sale_variance = abs(
        metrics["net_sale_proceeds_to_equity"]
        - (metrics["gross_sale_price"] - metrics["selling_costs"] - metrics["loan_payoff"])
    )
    checks = [
        ("Monthly NOI identity", operating_variance, 0.01),
        ("Debt balance roll-forward", debt_variance, 0.01),
        ("Monthly NOI ties to annual summary", annual_noi_variance, 0.01),
        ("Net sale proceeds identity", sale_variance, 0.01),
    ]
    return [
        {"check": name, "status": "PASS" if variance <= tolerance else "FAIL", "variance": variance, "tolerance": tolerance}
        for name, variance, tolerance in checks
    ]


def run_underwriting(case: Mapping[str, Any]) -> UnderwritingResult:
    """Underwrite a loaded case over its monthly hold period."""
    property_data = case["property"]
    financing = case["financing"]
    scenario = case["scenario"]
    months = property_data["analysis_months"]
    loan_amount = property_data["purchase_price"] * financing["ltv"]
    loan_terms = LoanTerms(
        loan_amount=loan_amount,
        annual_interest_rate=financing["annual_interest_rate"],
        amortization_months=financing["amortization_years"] * 12,
        term_months=financing["term_years"] * 12,
        interest_only_months=financing["interest_only_months"],
    )
    debt = build_amortization_schedule(loan_terms, months=months)

    forward_months = [_operating_month(case, month) for month in range(months + 1, months + 13)]
    forward_noi = sum(row["net_operating_income"] for row in forward_months)
    gross_sale_price = forward_noi / scenario["exit_cap_rate"]
    selling_costs = gross_sale_price * property_data["selling_cost_pct"]
    loan_payoff = debt[-1]["ending_balance"] if debt else 0.0
    unlevered_sale_proceeds = gross_sale_price - selling_costs
    net_sale_proceeds = unlevered_sale_proceeds - loan_payoff

    monthly: List[Dict[str, Any]] = []
    for month in range(1, months + 1):
        operations = _operating_month(case, month)
        debt_row = debt[month - 1]
        unlevered_before_sale = operations["net_operating_income"] - operations["replacement_reserves_and_below_noi"]
        debt_service = debt_row["scheduled_payment"]
        levered_before_sale = unlevered_before_sale - debt_service
        is_sale_month = month == property_data["sale_month"]
        row = {
            "month": month,
            "date": _month_end(property_data["acquisition_date"], month),
            "hold_year": (month - 1) // 12 + 1,
            **operations,
            "scheduled_debt_service": debt_service,
            "interest_expense": debt_row["interest"],
            "scheduled_principal": debt_row["scheduled_principal"],
            "ending_loan_balance": debt_row["ending_balance"],
            "unlevered_cash_flow_before_sale": unlevered_before_sale,
            "levered_cash_flow_before_sale": levered_before_sale,
            "gross_sale_price": gross_sale_price if is_sale_month else 0.0,
            "selling_costs": selling_costs if is_sale_month else 0.0,
            "loan_payoff": loan_payoff if is_sale_month else 0.0,
            "unlevered_sale_proceeds": unlevered_sale_proceeds if is_sale_month else 0.0,
            "levered_sale_proceeds": net_sale_proceeds if is_sale_month else 0.0,
            "unlevered_cash_flow": unlevered_before_sale + (unlevered_sale_proceeds if is_sale_month else 0.0),
            "levered_cash_flow": levered_before_sale + (net_sale_proceeds if is_sale_month else 0.0),
        }
        monthly.append(row)

    annual = _aggregate_annual(monthly)
    closing_costs = property_data["purchase_price"] * property_data["closing_cost_pct"]
    loan_costs = loan_amount * financing["loan_cost_pct"]
    initial_equity = property_data["purchase_price"] - loan_amount + closing_costs + property_data["initial_capex"] + loan_costs
    initial_unlevered_investment = property_data["purchase_price"] + closing_costs + property_data["initial_capex"]
    dates = [property_data["acquisition_date"]] + [row["date"] for row in monthly]
    levered_cash_flows = [-initial_equity] + [row["levered_cash_flow"] for row in monthly]
    unlevered_cash_flows = [-initial_unlevered_investment] + [row["unlevered_cash_flow"] for row in monthly]
    year_one = annual[0]
    dscr_values = [row["dscr"] for row in annual if row["dscr"] is not None]
    messages: List[str] = []
    try:
        levered_irr: Optional[float] = xirr(levered_cash_flows, dates)
    except ValidationError as exc:
        levered_irr = None
        messages.append(f"Levered IRR is not available: {exc}")
    try:
        unlevered_irr: Optional[float] = xirr(unlevered_cash_flows, dates)
    except ValidationError as exc:
        unlevered_irr = None
        messages.append(f"Unlevered IRR is not available: {exc}")

    metrics: Dict[str, Any] = {
        "purchase_price": property_data["purchase_price"],
        "loan_amount": loan_amount,
        "initial_equity": initial_equity,
        "initial_unlevered_investment": initial_unlevered_investment,
        "year_1_gross_potential_rent": year_one["gross_potential_rent"],
        "year_1_effective_gross_income": year_one["effective_gross_income"],
        "year_1_noi": year_one["net_operating_income"],
        "going_in_cap_rate": year_one["net_operating_income"] / property_data["purchase_price"],
        "year_1_debt_service": year_one["scheduled_debt_service"],
        "year_1_dscr": year_one["dscr"],
        "minimum_annual_dscr": min(dscr_values) if dscr_values else None,
        "year_1_pre_tax_equity_cash_flow": year_one["levered_cash_flow_before_sale"],
        "year_1_cash_on_cash_return": year_one["levered_cash_flow_before_sale"] / initial_equity,
        "exit_forward_12_month_noi": forward_noi,
        "gross_sale_price": gross_sale_price,
        "selling_costs": selling_costs,
        "loan_payoff": loan_payoff,
        "net_sale_proceeds_to_equity": net_sale_proceeds,
        "levered_irr": levered_irr,
        "unlevered_irr": unlevered_irr,
        "equity_multiple": equity_multiple(levered_cash_flows[1:], initial_equity),
    }
    dscr_pass = metrics["year_1_dscr"] is None or metrics["year_1_dscr"] >= 1.25
    metrics["meets_current_scenario_hurdles"] = bool(
        dscr_pass
        and metrics["year_1_cash_on_cash_return"] >= 0.07
        and metrics["levered_irr"] is not None
        and metrics["levered_irr"] >= 0.12
        and (scenario["scenario"].casefold() != "downside" or (metrics["minimum_annual_dscr"] or float("inf")) >= 1.0)
    )
    metrics["preliminary_conclusion"] = (
        "PROCEED TO DILIGENCE" if metrics["meets_current_scenario_hurdles"] else "RENEGOTIATE / REVIEW ASSUMPTIONS"
    )
    checks = _build_checks(monthly, debt, annual, metrics)
    return UnderwritingResult(
        scenario=scenario["scenario"],
        assumptions=dict(case),
        monthly_cash_flow=monthly,
        debt_schedule=debt,
        annual_summary=annual,
        metrics=metrics,
        checks=checks,
        messages=messages,
    )


def run_sample(data_directory: Union[str, Path], scenario: str = "Base") -> UnderwritingResult:
    return run_underwriting(load_case(data_directory, scenario=scenario))


def run_all_scenarios(data_directory: Union[str, Path]) -> Dict[str, UnderwritingResult]:
    return {name: run_sample(data_directory, name) for name in ("Downside", "Base", "Upside")}


def portfolio_conclusion(results: Mapping[str, UnderwritingResult]) -> str:
    """Apply the approved base hurdles plus the downside minimum-DSCR guardrail."""
    try:
        base = results["Base"].metrics
        downside = results["Downside"].metrics
    except KeyError as exc:
        raise ValidationError("Portfolio conclusion requires Base and Downside results") from exc
    base_pass = (
        (base["year_1_dscr"] is None or base["year_1_dscr"] >= 1.25)
        and base["year_1_cash_on_cash_return"] >= 0.07
        and base["levered_irr"] is not None
        and base["levered_irr"] >= 0.12
    )
    downside_pass = downside["minimum_annual_dscr"] is None or downside["minimum_annual_dscr"] >= 1.0
    return "PROCEED TO DILIGENCE" if base_pass and downside_pass else "RENEGOTIATE / REVIEW ASSUMPTIONS"


def _write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValidationError(f"Cannot write empty output: {path}")
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def export_outputs(result: UnderwritingResult, output_directory: Union[str, Path]) -> None:
    """Write portable schedules for review outside the workbook."""
    directory = Path(output_directory)
    _write_csv(directory / f"monthly_cash_flow_{result.scenario.casefold()}.csv", result.monthly_cash_flow)
    _write_csv(directory / f"debt_schedule_{result.scenario.casefold()}.csv", result.debt_schedule)
    _write_csv(directory / f"annual_summary_{result.scenario.casefold()}.csv", result.annual_summary)
    _write_csv(
        directory / f"investment_summary_{result.scenario.casefold()}.csv",
        [{"scenario": result.scenario, **result.metrics}],
    )


def main() -> None:
    """Minimal command-line runner used for validation and downloadable CSVs."""
    import argparse

    parser = argparse.ArgumentParser(description="Run the rental-property underwriting model")
    parser.add_argument("--data", default="data/sample", help="Directory containing the five input CSVs")
    parser.add_argument("--scenario", default="Base", choices=("Downside", "Base", "Upside"))
    parser.add_argument("--output", default="outputs", help="Directory for exported schedules")
    args = parser.parse_args()
    result = run_sample(args.data, args.scenario)
    export_outputs(result, args.output)
    print(json.dumps({"scenario": result.scenario, **result.metrics}, indent=2))


if __name__ == "__main__":
    main()
