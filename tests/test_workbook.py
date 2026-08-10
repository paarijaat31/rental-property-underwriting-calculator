from openpyxl import load_workbook

from src.build_workbook import build_workbook, verify_workbook
from src.data_loader import load_case


EXPECTED_SHEETS = [
    "00 Guide",
    "01 Dashboard",
    "02 Assumptions",
    "03 Rent Roll",
    "04 Expenses",
    "05 Scenarios",
    "06 Market Data",
    "10 Debt Schedule",
    "11 Monthly Cash Flow",
    "12 Annual Summary",
    "13 Returns",
    "14 Sensitivity",
    "15 Checks",
    "99 Sources",
]


def test_generated_workbook_has_expected_layers_and_schedules(tmp_path):
    path = build_workbook(tmp_path / "underwriting.xlsx")
    stats = verify_workbook(path)
    assert stats == {"sheets": 14, "formulas": 4644, "debt_rows": 120, "cash_flow_rows": 132}


def test_workbook_contains_scenario_validation_and_visible_checks(tmp_path):
    path = build_workbook(tmp_path / "underwriting.xlsx")
    workbook = load_workbook(path, data_only=False)
    assert workbook.sheetnames == EXPECTED_SHEETS
    dashboard = workbook["01 Dashboard"]
    assert any("B6" in str(validation.sqref) for validation in dashboard.data_validations.dataValidation)
    checks = workbook["15 Checks"]
    assert checks["B19"].value.startswith("=IF(")
    assert sum(1 for row in range(5, 17) if checks.cell(row, 2).value.startswith("=IF(")) == 12


def test_workbook_recalculates_in_excel_on_open(tmp_path):
    path = build_workbook(tmp_path / "underwriting.xlsx")
    workbook = load_workbook(path, data_only=False)
    assert workbook.calculation.calcMode == "auto"
    assert workbook.calculation.fullCalcOnLoad is True
    assert workbook.calculation.forceFullCalc is True


def test_workbook_defaults_align_with_sample_data(tmp_path):
    case = load_case("data/sample", "Base")
    path = build_workbook(tmp_path / "underwriting.xlsx")
    workbook = load_workbook(path, data_only=False)
    assumptions = workbook["02 Assumptions"]
    assert assumptions["B8"].value == f'{case["property"]["property_name"]} (SYNTHETIC)'
    assert assumptions["B10"].value == case["property"]["purchase_price"]
    assert assumptions["B19"].value == case["financing"]["ltv"]
    assert assumptions["B20"].value == case["financing"]["annual_interest_rate"]
    rent_roll = workbook["03 Rent Roll"]
    assert sum(rent_roll.cell(row, 5).value for row in range(5, 9)) == sum(
        unit["monthly_rent"] for unit in case["rent_roll"]
    )
    scenarios = workbook["05 Scenarios"]
    assert scenarios["B6"].value == case["scenario"]["annual_rent_growth"]
    assert scenarios["C6"].value == case["scenario"]["vacancy_rate"]
    assert scenarios["D6"].value == case["scenario"]["annual_expense_growth"]
    assert scenarios["E6"].value == case["scenario"]["exit_cap_rate"]
