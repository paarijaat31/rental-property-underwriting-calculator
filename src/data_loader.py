"""Load and type the deliberately small, auditable CSV input layer."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List, Mapping, Union

from .validators import (
    ValidationError,
    as_date,
    as_float,
    as_int,
    require_fields,
    require_nonnegative,
    require_positive,
    validate_unique,
)

PathLike = Union[str, Path]


def _read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        raise ValidationError(f"Required input file was not found: {path}")
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValidationError(f"Input file has no data rows: {path}")
    return rows


def _to_bool(value: Any, label: str) -> bool:
    normalized = str(value).strip().lower()
    if normalized in {"true", "yes", "1"}:
        return True
    if normalized in {"false", "no", "0"}:
        return False
    raise ValidationError(f"{label} must be TRUE or FALSE; received {value!r}")


def load_case(data_directory: PathLike, scenario: str = "Base") -> Dict[str, Any]:
    """Load one property case and one named scenario from the sample schema."""
    directory = Path(data_directory)
    property_rows = _read_csv(directory / "property.csv")
    rent_rows = _read_csv(directory / "rent_roll.csv")
    expense_rows = _read_csv(directory / "expenses.csv")
    financing_rows = _read_csv(directory / "financing.csv")
    scenario_rows = _read_csv(directory / "scenarios.csv")

    if len(property_rows) != 1:
        raise ValidationError("property.csv must contain exactly one property row")
    if len(financing_rows) != 1:
        raise ValidationError("financing.csv must contain exactly one financing row")

    raw_property = property_rows[0]
    require_fields(
        raw_property,
        [
            "property_id",
            "purchase_price",
            "closing_cost_pct",
            "initial_capex",
            "acquisition_date",
            "analysis_months",
            "sale_month",
            "selling_cost_pct",
            "other_income_monthly",
        ],
        "Property",
    )
    property_data: Dict[str, Any] = dict(raw_property)
    for field in ("purchase_price", "closing_cost_pct", "initial_capex", "selling_cost_pct", "other_income_monthly"):
        property_data[field] = as_float(raw_property[field], f"Property {field}")
    for field in ("analysis_months", "sale_month"):
        property_data[field] = as_int(raw_property[field], f"Property {field}")
    property_data["acquisition_date"] = as_date(raw_property["acquisition_date"], "Acquisition date")

    require_positive(property_data["purchase_price"], "Purchase price")
    require_nonnegative(property_data["initial_capex"], "Initial capital work")
    require_nonnegative(property_data["other_income_monthly"], "Monthly other income")
    if not 0 <= property_data["closing_cost_pct"] <= 1:
        raise ValidationError("Closing cost percentage must be between 0% and 100%")
    if not 0 <= property_data["selling_cost_pct"] <= 1:
        raise ValidationError("Selling cost percentage must be between 0% and 100%")
    require_positive(property_data["analysis_months"], "Analysis months")
    if property_data["sale_month"] != property_data["analysis_months"]:
        raise ValidationError("This basic model requires sale_month to equal analysis_months")

    typed_rents: List[Dict[str, Any]] = []
    for index, row in enumerate(rent_rows, start=2):
        require_fields(row, ["property_id", "unit_id", "monthly_rent"], f"Rent roll row {index}")
        if row["property_id"] != property_data["property_id"]:
            raise ValidationError(f"Rent roll row {index} references an unknown property_id")
        rent = as_float(row["monthly_rent"], f"Monthly rent on row {index}")
        require_nonnegative(rent, f"Monthly rent on row {index}")
        typed = dict(row)
        typed["monthly_rent"] = rent
        typed["bedrooms"] = as_int(row["bedrooms"], f"Bedrooms on row {index}") if row.get("bedrooms") else None
        typed_rents.append(typed)
    validate_unique((row["unit_id"] for row in typed_rents), "Rent-roll unit IDs")

    allowed_bases = {"FIXED_ANNUAL", "COLLECTED_RENT", "EFFECTIVE_GROSS_INCOME"}
    typed_expenses: List[Dict[str, Any]] = []
    for index, row in enumerate(expense_rows, start=2):
        require_fields(row, ["expense_id", "expense_name", "calculation_basis", "included_in_noi"], f"Expense row {index}")
        if row["calculation_basis"] not in allowed_bases:
            raise ValidationError(
                f"Expense row {index} has unsupported calculation_basis {row['calculation_basis']!r}"
            )
        typed = dict(row)
        typed["annual_amount"] = as_float(row.get("annual_amount", 0) or 0, f"Annual expense on row {index}")
        typed["percentage_rate"] = as_float(row.get("percentage_rate", 0) or 0, f"Expense rate on row {index}")
        typed["included_in_noi"] = _to_bool(row["included_in_noi"], f"included_in_noi on row {index}")
        require_nonnegative(typed["annual_amount"], f"Annual expense on row {index}")
        if not 0 <= typed["percentage_rate"] <= 1:
            raise ValidationError(f"Expense rate on row {index} must be between 0% and 100%")
        typed_expenses.append(typed)
    validate_unique((row["expense_id"] for row in typed_expenses), "Expense IDs")

    raw_financing = financing_rows[0]
    require_fields(
        raw_financing,
        ["property_id", "ltv", "annual_interest_rate", "amortization_years", "term_years", "loan_cost_pct", "interest_only_months"],
        "Financing",
    )
    if raw_financing["property_id"] != property_data["property_id"]:
        raise ValidationError("Financing references an unknown property_id")
    financing: Dict[str, Any] = dict(raw_financing)
    for field in ("ltv", "annual_interest_rate", "loan_cost_pct"):
        financing[field] = as_float(raw_financing[field], f"Financing {field}")
    for field in ("amortization_years", "term_years", "interest_only_months"):
        financing[field] = as_int(raw_financing[field], f"Financing {field}")
    if not 0 <= financing["ltv"] <= 1:
        raise ValidationError("Loan-to-value ratio must be between 0% and 100%")
    if not 0 <= financing["loan_cost_pct"] <= 1:
        raise ValidationError("Loan cost percentage must be between 0% and 100%")
    require_positive(financing["amortization_years"], "Amortization years")
    require_positive(financing["term_years"], "Loan term years")
    if financing["term_years"] * 12 < property_data["analysis_months"]:
        raise ValidationError("Loan term ends before sale; add refinance assumptions or shorten the hold")

    matching = [row for row in scenario_rows if row.get("scenario", "").casefold() == scenario.casefold()]
    if len(matching) != 1:
        available = ", ".join(row.get("scenario", "") for row in scenario_rows)
        raise ValidationError(f"Scenario {scenario!r} was not found. Available scenarios: {available}")
    selected: Dict[str, Any] = dict(matching[0])
    for field in ("vacancy_rate", "annual_rent_growth", "annual_expense_growth", "exit_cap_rate"):
        selected[field] = as_float(selected[field], f"Scenario {field}")
    if not 0 <= selected["vacancy_rate"] <= 1:
        raise ValidationError("Vacancy rate must be between 0% and 100%")
    if selected["annual_rent_growth"] <= -1:
        raise ValidationError("Annual rent growth must be greater than -100%")
    if selected["annual_expense_growth"] <= -1:
        raise ValidationError("Annual expense growth must be greater than -100%")
    require_positive(selected["exit_cap_rate"], "Exit cap rate")

    return {
        "property": property_data,
        "rent_roll": typed_rents,
        "expenses": typed_expenses,
        "financing": financing,
        "scenario": selected,
        "source_files": [str(directory / name) for name in ("property.csv", "rent_roll.csv", "expenses.csv", "financing.csv", "scenarios.csv")],
    }

