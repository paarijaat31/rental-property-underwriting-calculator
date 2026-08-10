"""Build the Excel-first Rental Property Underwriting Calculator.

Run from the repository root:

    python3 src/build_workbook.py

The generated workbook intentionally keeps business assumptions and calculations
visible.  Excel formulas, rather than Python-computed values, drive the debt,
property cash flow, returns, sensitivities, and checks.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / "workbook" / "rental_underwriting.xlsx"

# Centralized, clearly synthetic defaults. These are illustrative underwriting
# inputs, not claims about a specific property or market.
SAMPLE = {
    "property_name": "Oak Street Fourplex (SYNTHETIC)",
    "market": "Columbus, Ohio",
    "purchase_price": 500_000,
    "closing_cost_pct": 0.02,
    "initial_capex": 20_000,
    "units": 4,
    "acquisition_date": date(2026, 1, 1),
    "hold_years": 10,
    "ltv": 0.75,
    "interest_rate": 0.0675,
    "amort_years": 30,
    "loan_term_years": 10,
    "loan_cost_pct": 0.01,
    "io_months": 0,
    "other_income_monthly": 100,
    "management_fee": 0.08,
    "repairs_pct": 0.05,
    "reserve_pct": 0.05,
    "selling_cost_pct": 0.02,
    "min_dscr": 1.25,
    "min_coc": 0.07,
    "min_irr": 0.12,
    "min_downside_dscr": 1.00,
}

NAVY = "17365D"
BLUE = "2F75B5"
LIGHT_BLUE = "D9EAF7"
PALE_BLUE = "EAF3F8"
GREEN = "70AD47"
LIGHT_GREEN = "E2F0D9"
RED = "C00000"
LIGHT_RED = "FCE4D6"
GOLD = "FFC000"
LIGHT_GOLD = "FFF2CC"
GRAY = "667085"
LIGHT_GRAY = "E7E6E6"
WHITE = "FFFFFF"
BLACK = "1F2937"

thin_gray = Side(style="thin", color="B7C3D0")
border = Border(left=thin_gray, right=thin_gray, top=thin_gray, bottom=thin_gray)


def _fill(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def title(ws, text: str, end_col: int = 8) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_col)
    c = ws.cell(1, 1, text)
    c.fill = _fill(NAVY)
    c.font = Font(color=WHITE, bold=True, size=18)
    c.alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 30


def subtitle(ws, text: str, row: int = 2, end_col: int = 8) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=end_col)
    c = ws.cell(row, 1, text)
    c.font = Font(color=GRAY, italic=True, size=10)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[row].height = 28


def section(ws, row: int, text: str, end_col: int = 4) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=end_col)
    c = ws.cell(row, 1, text)
    c.fill = _fill(BLUE)
    c.font = Font(color=WHITE, bold=True)
    c.alignment = Alignment(vertical="center")


def table_header(ws, row: int, start_col: int, headers: list[str]) -> None:
    for col, value in enumerate(headers, start_col):
        c = ws.cell(row, col, value)
        c.fill = _fill(NAVY)
        c.font = Font(color=WHITE, bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border
    ws.row_dimensions[row].height = 30


def style_input(cell, number_format: str | None = None) -> None:
    cell.fill = _fill(LIGHT_GOLD)
    cell.font = Font(color=BLACK)
    cell.border = border
    if number_format:
        cell.number_format = number_format


def style_formula(cell, number_format: str | None = None) -> None:
    cell.fill = _fill(PALE_BLUE)
    cell.font = Font(color=BLACK)
    cell.border = border
    if number_format:
        cell.number_format = number_format


def set_widths(ws, widths: dict[str, float]) -> None:
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def add_percent_validation(ws, cells: str, allow_zero: bool = True) -> None:
    op = "between"
    lower = 0 if allow_zero else 0.000001
    dv = DataValidation(type="decimal", operator=op, formula1=str(lower), formula2="1")
    dv.error = "Enter a percentage between 0% and 100%."
    dv.errorTitle = "Invalid percentage"
    dv.prompt = "Enter as a percentage, for example 5%."
    dv.promptTitle = "Percentage input"
    dv.showErrorMessage = True
    dv.showInputMessage = True
    ws.add_data_validation(dv)
    dv.add(cells)


def build_guide(ws) -> None:
    title(ws, "Rental Property Underwriting Calculator", 8)
    subtitle(ws, "Excel-first, formula-driven teaching model | Sample property and values are explicitly synthetic", 2, 8)
    section(ws, 4, "How to use this workbook", 8)
    steps = [
        "1. Select Base, Downside, or Upside on 01 Dashboard.",
        "2. Replace yellow input cells on 02 Assumptions, 03 Rent Roll, and 04 Expenses.",
        "3. Review monthly property cash flow and debt schedules; blue cells contain formulas.",
        "4. Read the decision metrics and conclusion on 01 Dashboard; inspect sensitivity, not only the base case.",
        "5. Confirm every item on 15 Checks says PASS before relying on the output.",
    ]
    for i, step in enumerate(steps, 5):
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=8)
        ws.cell(i, 1, step).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[i].height = 24

    section(ws, 11, "Workbook map", 8)
    table_header(ws, 12, 1, ["Sheet", "Layer", "Purpose"])
    rows = [
        ("01 Dashboard", "Presentation", "Scenario, key metrics, conclusion, and decision-useful chart"),
        ("02 Assumptions", "Assumptions", "Property, financing, operating, exit, and hurdle inputs"),
        ("03 Rent Roll", "Raw inputs", "Unit-level monthly rent assumptions"),
        ("04 Expenses", "Raw inputs", "Recurring fixed operating expenses"),
        ("05 Scenarios", "Transformations", "Upside/base/downside controls and selected values"),
        ("06 Market Data", "Raw/reference", "Public-data links and usage cautions; not silently used"),
        ("10 Debt Schedule", "Calculations", "Monthly amortization, balloon/payoff, and balance"),
        ("11 Monthly Cash Flow", "Calculations", "132 months: 120-month hold plus forward exit NOI"),
        ("12 Annual Summary", "Calculations", "Annual operating statement and debt coverage"),
        ("13 Returns", "Calculations", "Cap rate, DSCR, CoC, equity multiple, and IRR"),
        ("14 Sensitivity", "Decision support", "Exit value and DSCR stress tests"),
        ("15 Checks", "Controls", "Visible data, accounting, and model-integrity checks"),
        ("99 Sources", "Documentation", "Source log, as-of dates, and limitations"),
    ]
    for r, row in enumerate(rows, 13):
        for c, v in enumerate(row, 1):
            ws.cell(r, c, v).border = border
            ws.cell(r, c).alignment = Alignment(wrap_text=True, vertical="top")

    section(ws, 28, "Color convention and key definitions", 8)
    items = [
        (LIGHT_GOLD, "Yellow", "User-editable assumption"),
        (PALE_BLUE, "Blue", "Formula / linked calculation"),
        (LIGHT_GREEN, "Green", "Passing check or threshold"),
        (LIGHT_RED, "Red", "Failing check or threshold"),
    ]
    for r, (color, label, desc) in enumerate(items, 29):
        ws.cell(r, 1, label).fill = _fill(color)
        ws.cell(r, 1).border = border
        ws.cell(r, 2, desc)
    definitions = [
        "NOI excludes debt service, replacement reserves, capital expenditures, depreciation, and income taxes.",
        "DSCR = NOI / scheduled principal and interest; it measures debt-payment cushion.",
        "Cash-on-cash = Year-1 pre-tax equity cash flow / initial equity invested.",
        "Levered IRR uses monthly equity cash flows, including net sale proceeds and loan payoff.",
        "This is an educational pre-tax model, not appraisal, lending, tax, legal, or investment advice.",
    ]
    for i, d in enumerate(definitions, 34):
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=8)
        ws.cell(i, 1, d).alignment = Alignment(wrap_text=True)
    set_widths(ws, {"A": 24, "B": 20, "C": 80, "D": 14, "E": 14, "F": 14, "G": 14, "H": 14})
    ws.freeze_panes = "A4"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:H39"


def build_assumptions(ws) -> None:
    title(ws, "Assumptions", 6)
    subtitle(ws, "Yellow cells are editable. The Dashboard scenario and resolved values remain visible here.", 2, 6)
    section(ws, 4, "Scenario control", 4)
    ws["A5"] = "Selected scenario"
    ws["B5"] = "='01 Dashboard'!B6"
    style_formula(ws["B5"])
    ws["B5"].comment = Comment("Controls rent growth, vacancy, expense growth, and exit cap rate.", "OpenAI")

    section(ws, 7, "Property and acquisition", 4)
    props = [
        (8, "Property name", SAMPLE["property_name"], "Text"),
        (9, "Market", SAMPLE["market"], "Text"),
        (10, "Purchase price", SAMPLE["purchase_price"], "$#,##0"),
        (11, "Closing costs (% price)", SAMPLE["closing_cost_pct"], "0.0%"),
        (12, "Initial capital work", SAMPLE["initial_capex"], "$#,##0"),
        (13, "Number of units", SAMPLE["units"], "0"),
        (14, "Acquisition date", SAMPLE["acquisition_date"], "mmm d, yyyy"),
        (15, "Hold period (years)", SAMPLE["hold_years"], "0"),
        (16, "Sale month", "=B15*12", "0"),
    ]
    for r, label, value, fmt in props:
        ws.cell(r, 1, label)
        ws.cell(r, 2, value)
        (style_formula if isinstance(value, str) and value.startswith("=") else style_input)(ws.cell(r, 2), fmt)

    section(ws, 18, "Financing", 4)
    finance = [
        (19, "Loan-to-value", SAMPLE["ltv"], "0.0%"),
        (20, "Fixed annual interest rate", SAMPLE["interest_rate"], "0.00%"),
        (21, "Amortization (years)", SAMPLE["amort_years"], "0"),
        (22, "Loan term (years)", SAMPLE["loan_term_years"], "0"),
        (23, "Loan costs (% loan)", SAMPLE["loan_cost_pct"], "0.0%"),
        (24, "Interest-only months", SAMPLE["io_months"], "0"),
        (25, "Loan amount", "=B10*B19", "$#,##0"),
    ]
    for r, label, value, fmt in finance:
        ws.cell(r, 1, label)
        ws.cell(r, 2, value)
        (style_formula if isinstance(value, str) and value.startswith("=") else style_input)(ws.cell(r, 2), fmt)

    section(ws, 27, "Operating assumptions", 4)
    ops = [
        (28, "Other income / month", SAMPLE["other_income_monthly"], "$#,##0"),
        (29, "Selected annual rent growth", "='05 Scenarios'!B12", "0.0%"),
        (30, "Selected economic vacancy", "='05 Scenarios'!C12", "0.0%"),
        (31, "Selected annual expense growth", "='05 Scenarios'!D12", "0.0%"),
        (32, "Management fee (% collected rent)", SAMPLE["management_fee"], "0.0%"),
        (33, "Repairs (% EGI)", SAMPLE["repairs_pct"], "0.0%"),
        (34, "Replacement reserve (% EGI)", SAMPLE["reserve_pct"], "0.0%"),
    ]
    for r, label, value, fmt in ops:
        ws.cell(r, 1, label)
        ws.cell(r, 2, value)
        (style_formula if isinstance(value, str) and value.startswith("=") else style_input)(ws.cell(r, 2), fmt)

    section(ws, 36, "Exit assumptions", 4)
    exits = [
        (37, "Selected exit cap rate", "='05 Scenarios'!E12", "0.00%"),
        (38, "Selling costs (% gross sale)", SAMPLE["selling_cost_pct"], "0.0%"),
    ]
    for r, label, value, fmt in exits:
        ws.cell(r, 1, label)
        ws.cell(r, 2, value)
        (style_formula if isinstance(value, str) and value.startswith("=") else style_input)(ws.cell(r, 2), fmt)

    section(ws, 40, "Decision hurdles", 4)
    hurdles = [
        (41, "Minimum Year-1 DSCR", SAMPLE["min_dscr"], "0.00x"),
        (42, "Minimum Year-1 cash-on-cash", SAMPLE["min_coc"], "0.0%"),
        (43, "Minimum levered IRR", SAMPLE["min_irr"], "0.0%"),
        (44, "Minimum downside DSCR", SAMPLE["min_downside_dscr"], "0.00x"),
    ]
    for r, label, value, fmt in hurdles:
        ws.cell(r, 1, label)
        ws.cell(r, 2, value)
        style_input(ws.cell(r, 2), fmt)

    notes = {
        "B10": "Total acquisition price before closing costs and capital work.",
        "B19": "Loan amount equals purchase price times LTV; financing is modeled monthly.",
        "B29": "Growth changes at the start of each analysis year, not every month.",
        "B34": "Replacement reserve is below NOI and reduces equity cash flow.",
        "B37": "Gross sale value equals the next 12 months of NOI divided by this cap rate.",
    }
    for addr, note in notes.items():
        ws[addr].comment = Comment(note, "OpenAI")

    # Data validation and meaningful prompts.
    for cells in ["B11", "B19:B20", "B23", "B32:B34", "B38", "B42:B43"]:
        add_percent_validation(ws, cells)
    add_percent_validation(ws, "B37", allow_zero=False)
    for cell_range, lower, upper, message in [
        ("B10", 1, 100000000, "Purchase price must be greater than zero."),
        ("B13", 1, 10000, "Enter a whole number of units between 1 and 10,000."),
        ("B15", 1, 30, "Hold period must be 1 to 30 years."),
        ("B21:B22", 1, 50, "Loan years must be between 1 and 50."),
        ("B24", 0, 600, "Interest-only months must be between 0 and 600."),
    ]:
        dv = DataValidation(type="whole" if cell_range != "B10" else "decimal", operator="between", formula1=str(lower), formula2=str(upper))
        dv.error = message
        dv.errorTitle = "Invalid input"
        dv.showErrorMessage = True
        ws.add_data_validation(dv)
        dv.add(cell_range)

    for r in range(5, 45):
        ws.cell(r, 1).font = Font(bold=True if r in (5, 8, 19, 28, 37, 41) else False, color=BLACK)
    set_widths(ws, {"A": 36, "B": 24, "C": 15, "D": 15, "E": 15, "F": 15})
    ws.freeze_panes = "A4"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:D44"


def build_rent_roll(ws) -> None:
    title(ws, "Rent Roll", 7)
    subtitle(ws, "Synthetic starting rents. Economic vacancy is modeled separately; occupancy is informational.", 2, 7)
    table_header(ws, 4, 1, ["Unit ID", "Unit Type", "Beds", "Baths", "Monthly Rent", "Occupied?", "Data Label"])
    rents = [
        ("Unit 1", "2BR/1BA", 2, 1, 1500, "Yes", "SYNTHETIC"),
        ("Unit 2", "2BR/1BA", 2, 1, 1500, "Yes", "SYNTHETIC"),
        ("Unit 3", "2BR/1BA", 2, 1, 1500, "Yes", "SYNTHETIC"),
        ("Unit 4", "2BR/1BA", 2, 1, 1500, "Yes", "SYNTHETIC"),
    ]
    for r, values in enumerate(rents, 5):
        for c, value in enumerate(values, 1):
            ws.cell(r, c, value)
            style_input(ws.cell(r, c), "$#,##0" if c == 5 else None)
    # Blank input capacity for a user to expand to 20 units.
    for r in range(9, 25):
        for c in range(1, 8):
            style_input(ws.cell(r, c), "$#,##0" if c == 5 else None)
    ws["A26"] = "Total monthly market rent"
    ws["E26"] = "=SUM(E5:E24)"
    style_formula(ws["E26"], "$#,##0")
    ws["A27"] = "Entered units"
    ws["E27"] = '=COUNTIF(A5:A24,"?*")'
    style_formula(ws["E27"], "0")
    ws["A28"] = "Unit count check"
    ws["E28"] = '=IF(E27=\'02 Assumptions\'!B13,"PASS","FAIL: entered units do not equal assumption")'
    style_formula(ws["E28"])
    ws["E28"].comment = Comment("Blank rent cells are treated as zero, then flagged on 15 Checks.", "OpenAI")

    dv_occ = DataValidation(type="list", formula1='"Yes,No"')
    dv_occ.error = "Choose Yes or No."
    dv_occ.showErrorMessage = True
    ws.add_data_validation(dv_occ)
    dv_occ.add("F5:F24")
    dv_rent = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0")
    dv_rent.error = "Monthly rent cannot be negative. Use zero only for a truly non-revenue unit."
    dv_rent.showErrorMessage = True
    ws.add_data_validation(dv_rent)
    dv_rent.add("E5:E24")
    ws.conditional_formatting.add("E28", CellIsRule(operator="equal", formula=['"PASS"'], fill=_fill(LIGHT_GREEN)))
    ws.conditional_formatting.add("E28", FormulaRule(formula=['LEFT(E28,4)="FAIL"'], fill=_fill(LIGHT_RED)))
    set_widths(ws, {"A": 15, "B": 18, "C": 10, "D": 10, "E": 16, "F": 14, "G": 18})
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = "A4:G24"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:G28"


def build_expenses(ws) -> None:
    title(ws, "Operating Expenses", 6)
    subtitle(ws, "Fixed recurring expenses grow annually. Management, repairs, and reserves are separately modeled as percentages.", 2, 6)
    table_header(ws, 4, 1, ["Expense", "Annual Amount", "Frequency", "Included in NOI?", "Data Label", "Notes"])
    expenses = [
        ("Property tax", 8400, "Annual", "Yes", "SYNTHETIC", "Confirm with county records for a real property."),
        ("Insurance", 2400, "Annual", "Yes", "SYNTHETIC", "Obtain an investment-property quote."),
        ("Owner-paid utilities", 4800, "Annual", "Yes", "SYNTHETIC", "Exclude tenant-paid utilities."),
        ("Administrative / misc.", 1200, "Annual", "Yes", "SYNTHETIC", "Bookkeeping, licenses, and miscellaneous."),
    ]
    for r, values in enumerate(expenses, 5):
        for c, value in enumerate(values, 1):
            ws.cell(r, c, value)
            style_input(ws.cell(r, c), "$#,##0" if c == 2 else None)
    for r in range(9, 15):
        for c in range(1, 7):
            style_input(ws.cell(r, c), "$#,##0" if c == 2 else None)
    ws["A16"] = "Total fixed annual operating expenses"
    ws["B16"] = "=SUM(B5:B14)"
    style_formula(ws["B16"], "$#,##0")
    ws["A17"] = "Monthly starting amount"
    ws["B17"] = "=B16/12"
    style_formula(ws["B17"], "$#,##0")
    dv_amount = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0")
    dv_amount.error = "Expense amount cannot be negative."
    dv_amount.showErrorMessage = True
    ws.add_data_validation(dv_amount)
    dv_amount.add("B5:B14")
    dv_yn = DataValidation(type="list", formula1='"Yes,No"')
    ws.add_data_validation(dv_yn)
    dv_yn.add("D5:D14")
    set_widths(ws, {"A": 26, "B": 18, "C": 14, "D": 18, "E": 16, "F": 48})
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = "A4:F14"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:F17"


def build_scenarios(ws) -> None:
    title(ws, "Scenario Controls", 6)
    subtitle(ws, "Edit the scenario table if desired; the selected row flows through the model.", 2, 6)
    table_header(ws, 4, 1, ["Scenario", "Rent Growth", "Vacancy", "Expense Growth", "Exit Cap Rate", "Interpretation"])
    scenarios = [
        ("Upside", 0.04, 0.03, 0.025, 0.06, "Stronger operations and tighter exit pricing"),
        ("Base", 0.03, 0.05, 0.03, 0.065, "Approved central case"),
        ("Downside", 0.015, 0.08, 0.04, 0.0725, "Slower rents, more vacancy, faster costs, softer exit"),
    ]
    for r, values in enumerate(scenarios, 5):
        for c, value in enumerate(values, 1):
            ws.cell(r, c, value)
            style_input(ws.cell(r, c), "0.0%" if c in (2, 3, 4) else "0.00%" if c == 5 else None)
    section(ws, 10, "Resolved values used by formulas", 6)
    table_header(ws, 11, 1, ["Selected Scenario", "Rent Growth", "Vacancy", "Expense Growth", "Exit Cap Rate"])
    ws["A12"] = "='02 Assumptions'!B5"
    style_formula(ws["A12"])
    for col in range(2, 6):
        letter = get_column_letter(col)
        ws.cell(12, col, f"=IFERROR(INDEX({letter}$5:{letter}$7,MATCH($A12,$A$5:$A$7,0)),NA())")
        style_formula(ws.cell(12, col), "0.0%" if col in (2, 3, 4) else "0.00%")
    ws["A14"] = "Why scenarios matter"
    ws["B14"] = "The same purchase and loan can pass in Base but fail when vacancy rises and the exit cap rate expands."
    ws.merge_cells("B14:F15")
    ws["B14"].alignment = Alignment(wrap_text=True, vertical="top")
    for cell_range in ["B5:E7"]:
        add_percent_validation(ws, cell_range)
    set_widths(ws, {"A": 20, "B": 18, "C": 16, "D": 18, "E": 18, "F": 52})
    ws.freeze_panes = "A4"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:F15"


def build_market_data(ws) -> None:
    title(ws, "Market Data — Public Reference Layer", 8)
    subtitle(ws, "No public benchmark is silently substituted for property-specific diligence. Source links are reference-only unless a value is explicitly entered.", 2, 8)
    table_header(ws, 4, 1, ["Metric", "Geography", "Value", "Period", "Status", "Source", "Use in Model", "Caution"])
    rows = [
        ("Gross rent distributions (ACS)", "Columbus, OH", "Not imported", "2024 ACS 5-year", "PUBLIC REFERENCE", "https://www.census.gov/data/developers/data-sets/acs-5year.html", "No direct use", "Area estimates are not a rent comp."),
        ("Rental vacancy rate", "United States", "7.3%", "2026 Q2", "PUBLIC SNAPSHOT", "https://fred.stlouisfed.org/series/RRVRUSQ156N", "Context only", "National context is not property-specific vacancy."),
        ("CPI-U rent of primary residence", "United States", "447.397", "2026-06", "PUBLIC SNAPSHOT", "https://api.bls.gov/publicAPI/v2/timeseries/data/", "Context only", "Historical inflation is not a property rent forecast."),
        ("30-year fixed mortgage average", "United States", "6.69%", "2026-08-06", "PUBLIC SNAPSHOT", "https://www.freddiemac.com/pmms", "Context only", "Conforming owner-occupied survey is not an investment loan quote."),
    ]
    for r, row in enumerate(rows, 5):
        for c, value in enumerate(row, 1):
            ws.cell(r, c, value)
            ws.cell(r, c).border = border
            ws.cell(r, c).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(r, 6).hyperlink = row[5]
        ws.cell(r, 6).style = "Hyperlink"
        ws.row_dimensions[r].height = 62
    ws["A11"] = "Diligence reminder"
    ws["B11"] = "For a real acquisition, replace synthetic assumptions with leases, trailing-12-month financials, tax records, an insurance quote, utility bills, lender terms, inspection findings, and defensible sales/rent comps."
    ws.merge_cells("B11:H13")
    ws["B11"].alignment = Alignment(wrap_text=True, vertical="top")
    set_widths(ws, {"A": 28, "B": 20, "C": 16, "D": 16, "E": 20, "F": 42, "G": 18, "H": 42})
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = "A4:H8"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:H13"


def build_debt_schedule(ws) -> None:
    title(ws, "Monthly Debt Amortization", 9)
    subtitle(ws, "Scheduled principal and interest plus the remaining balance payoff at the earlier of sale or loan maturity.", 2, 9)
    table_header(ws, 4, 1, ["Month", "Date", "Beginning Balance", "Scheduled Payment", "Interest", "Principal", "Balloon / Payoff", "Ending Balance", "Cumulative Principal"])
    for month in range(1, 121):
        r = 4 + month
        ws.cell(r, 1, month)
        ws.cell(r, 2, f"=EDATE('02 Assumptions'!$B$14,A{r}-1)")
        ws.cell(r, 3, "='02 Assumptions'!$B$25" if month == 1 else f"=H{r-1}")
        # Supports zero-interest and interest-only inputs. After IO, payment is
        # based on the original balance and full amortization term.
        ws.cell(r, 4, f"=IF(C{r}<=0,0,IF(A{r}<='02 Assumptions'!$B$24,C{r}*'02 Assumptions'!$B$20/12,IF('02 Assumptions'!$B$20=0,MIN(C{r},'02 Assumptions'!$B$25/('02 Assumptions'!$B$21*12)),MIN(C{r}+C{r}*'02 Assumptions'!$B$20/12,-PMT('02 Assumptions'!$B$20/12,'02 Assumptions'!$B$21*12,'02 Assumptions'!$B$25)))))")
        ws.cell(r, 5, f"=C{r}*'02 Assumptions'!$B$20/12")
        ws.cell(r, 6, f"=MAX(0,D{r}-E{r})")
        ws.cell(r, 7, f"=IF(A{r}=MIN('02 Assumptions'!$B$16,'02 Assumptions'!$B$22*12),MAX(0,C{r}-F{r}),0)")
        ws.cell(r, 8, f"=MAX(0,C{r}-F{r}-G{r})")
        ws.cell(r, 9, f"='02 Assumptions'!$B$25-H{r}")
        for c in range(1, 10):
            ws.cell(r, c).border = border
            if c == 1:
                ws.cell(r, c).number_format = "0"
            elif c == 2:
                ws.cell(r, c).number_format = "mmm-yy"
            else:
                ws.cell(r, c).number_format = "$#,##0.00;[Red]($#,##0.00);-"
    ws["C5"].comment = Comment("Beginning loan balance = purchase price × LTV.", "OpenAI")
    ws["D5"].comment = Comment("PMT uses monthly rate and amortization months. Interest-only support is explicit.", "OpenAI")
    ws["G5"].comment = Comment("Remaining balance is repaid at the earlier of sale month or loan maturity.", "OpenAI")
    set_widths(ws, {"A": 9, "B": 13, "C": 20, "D": 19, "E": 17, "F": 17, "G": 19, "H": 19, "I": 20})
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = "A4:I124"
    ws.sheet_view.showGridLines = False
    ws.print_title_rows = "1:4"
    ws.print_area = "A1:I124"


def build_monthly_cash_flow(ws) -> None:
    title(ws, "Monthly Property and Equity Cash Flow", 24)
    subtitle(ws, "Months 1–120 are investor hold cash flows; months 121–132 exist only to calculate forward NOI for the month-120 sale.", 2, 24)
    headers = [
        "Month", "Date", "Analysis Year", "Gross Potential Rent", "Other Income", "Gross Potential Income",
        "Vacancy / Credit Loss", "Effective Gross Income", "Property Tax", "Insurance", "Utilities", "Admin / Misc.",
        "Management", "Repairs", "Total Operating Expenses", "NOI", "Replacement Reserve", "Scheduled Debt Service",
        "Pre-Sale Equity CF", "Gross Sale Value", "Selling Costs", "Loan Payoff", "Net Sale Proceeds", "Levered Equity CF",
    ]
    table_header(ws, 4, 1, headers)
    for month in range(1, 133):
        r = 4 + month
        year = (month - 1) // 12 + 1
        ws.cell(r, 1, month)
        ws.cell(r, 2, f"=EDATE('02 Assumptions'!$B$14,A{r}-1)")
        ws.cell(r, 3, f"=ROUNDUP(A{r}/12,0)")
        ws.cell(r, 4, f"='03 Rent Roll'!$E$26*(1+'02 Assumptions'!$B$29)^(C{r}-1)")
        ws.cell(r, 5, f"='02 Assumptions'!$B$28*(1+'02 Assumptions'!$B$29)^(C{r}-1)")
        ws.cell(r, 6, f"=D{r}+E{r}")
        ws.cell(r, 7, f"=-D{r}*'02 Assumptions'!$B$30")
        ws.cell(r, 8, f"=F{r}+G{r}")
        growth = f"*(1+'02 Assumptions'!$B$31)^(C{r}-1)"
        ws.cell(r, 9, f"='04 Expenses'!$B$5/12{growth}")
        ws.cell(r, 10, f"='04 Expenses'!$B$6/12{growth}")
        ws.cell(r, 11, f"='04 Expenses'!$B$7/12{growth}")
        # Includes admin row plus any user-added fixed expenses in rows 9:14.
        ws.cell(r, 12, f"=SUM('04 Expenses'!$B$8:$B$14)/12{growth}")
        ws.cell(r, 13, f"=(D{r}+G{r})*'02 Assumptions'!$B$32")
        ws.cell(r, 14, f"=H{r}*'02 Assumptions'!$B$33")
        ws.cell(r, 15, f"=SUM(I{r}:N{r})")
        ws.cell(r, 16, f"=H{r}-O{r}")
        ws.cell(r, 17, f"=H{r}*'02 Assumptions'!$B$34")
        ws.cell(r, 18, f"=IF(A{r}<=120,INDEX('10 Debt Schedule'!$D$5:$D$124,A{r}),0)")
        ws.cell(r, 19, f"=P{r}-Q{r}-R{r}")
        # Sale price uses months 121–132 forward NOI. Kept explicit, with gross
        # sale, costs, payoff, and net proceeds in separate columns.
        ws.cell(r, 20, f"=IF(A{r}='02 Assumptions'!$B$16,SUM($P$125:$P$136)/'02 Assumptions'!$B$37,0)")
        ws.cell(r, 21, f"=-T{r}*'02 Assumptions'!$B$38")
        ws.cell(r, 22, f"=IF(A{r}<='02 Assumptions'!$B$16,-INDEX('10 Debt Schedule'!$G$5:$G$124,A{r}),0)")
        ws.cell(r, 23, f"=T{r}+U{r}+V{r}")
        ws.cell(r, 24, f"=IF(A{r}<='02 Assumptions'!$B$16,S{r}+W{r},0)")
        for c in range(1, 25):
            ws.cell(r, c).border = border
            if c in (1, 3):
                ws.cell(r, c).number_format = "0"
            elif c == 2:
                ws.cell(r, c).number_format = "mmm-yy"
            else:
                ws.cell(r, c).number_format = "$#,##0.00;[Red]($#,##0.00);-"
        if month > 120:
            for c in range(1, 25):
                ws.cell(r, c).fill = _fill(LIGHT_GRAY)
    ws["P5"].comment = Comment("NOI = effective gross income − operating expenses. It excludes reserves and debt service.", "OpenAI")
    ws["T124"].comment = Comment("Gross sale value = forward 12-month NOI / selected exit cap rate.", "OpenAI")
    ws["X124"].comment = Comment("Levered cash flow includes operating cash, selling costs, and loan payoff.", "OpenAI")
    widths = {"A": 9, "B": 13, "C": 12}
    for col in range(4, 25):
        widths[get_column_letter(col)] = 18
    set_widths(ws, widths)
    ws.freeze_panes = "D5"
    ws.auto_filter.ref = "A4:X136"
    ws.sheet_view.showGridLines = False
    ws.print_title_rows = "1:4"
    ws.print_area = "A1:X136"


def build_annual_summary(ws) -> None:
    title(ws, "Annual Summary", 14)
    subtitle(ws, "Years 1–10 represent the hold; Forward Exit NOI is the next 12 months used to estimate sale value.", 2, 14)
    headers = ["Year", "Gross Potential Rent", "Other Income", "Vacancy", "Effective Gross Income", "Operating Expenses", "NOI", "Reserves", "Debt Service", "Pre-Sale Equity CF", "Gross Sale", "Net Sale Proceeds", "Total Equity CF", "DSCR"]
    table_header(ws, 4, 1, headers)
    for year in range(1, 12):
        r = 4 + year
        ws.cell(r, 1, "Forward Exit NOI" if year == 11 else f"Year {year}")
        criteria = year
        mappings = {2: "D", 3: "E", 4: "G", 5: "H", 6: "O", 7: "P", 8: "Q", 9: "R", 10: "S", 11: "T", 12: "W", 13: "X"}
        for c, src_col in mappings.items():
            ws.cell(r, c, f'=SUMIF(\'11 Monthly Cash Flow\'!$C$5:$C$136,{criteria},\'11 Monthly Cash Flow\'!${src_col}$5:${src_col}$136)')
        ws.cell(r, 14, f'=IFERROR(G{r}/I{r},"N/M")')
        for c in range(1, 15):
            ws.cell(r, c).border = border
            ws.cell(r, c).number_format = "0.00x" if c == 14 else "$#,##0;[Red]($#,##0);-" if c > 1 else "General"
        if year == 11:
            for c in range(1, 15):
                ws.cell(r, c).fill = _fill(LIGHT_GRAY)
    ws["A17"] = "Interpretation"
    ws["B17"] = "Compare NOI with debt service to understand coverage. Compare total equity cash flow with initial equity to understand investor distributions, but inspect timing through IRR."
    ws.merge_cells("B17:N18")
    ws["B17"].alignment = Alignment(wrap_text=True, vertical="top")
    set_widths(ws, {"A": 20, **{get_column_letter(c): 18 for c in range(2, 15)}})
    ws.freeze_panes = "B5"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:N18"


def build_returns(ws) -> None:
    title(ws, "Returns and Investment Decision", 12)
    subtitle(ws, "Pre-tax metrics. Initial equity includes down payment, closing costs, capital work, and loan fees.", 2, 12)
    section(ws, 4, "Sources and uses", 4)
    sources = [
        (5, "Purchase price", "='02 Assumptions'!B10"),
        (6, "Closing costs", "='02 Assumptions'!B10*'02 Assumptions'!B11"),
        (7, "Initial capital work", "='02 Assumptions'!B12"),
        (8, "Loan amount", "=-'02 Assumptions'!B25"),
        (9, "Loan fees", "='02 Assumptions'!B25*'02 Assumptions'!B23"),
        (10, "Initial equity invested", "=SUM(B5:B9)"),
    ]
    for r, label, formula in sources:
        ws.cell(r, 1, label)
        ws.cell(r, 2, formula)
        style_formula(ws.cell(r, 2), "$#,##0")

    section(ws, 12, "Investment metrics", 4)
    metrics = [
        (13, "Year-1 NOI", "='12 Annual Summary'!G5", "$#,##0"),
        (14, "Going-in cap rate", "=IFERROR(B13/'02 Assumptions'!B10,NA())", "0.00%"),
        (15, "Year-1 DSCR", "=IFERROR('12 Annual Summary'!G5/'12 Annual Summary'!I5,NA())", "0.00x"),
        (16, "Year-1 cash-on-cash", "=IFERROR('12 Annual Summary'!J5/B10,NA())", "0.00%"),
        (17, "Gross sale value", "=INDEX('11 Monthly Cash Flow'!T5:T124,'02 Assumptions'!B16)", "$#,##0"),
        (18, "Net sale proceeds to equity", "=INDEX('11 Monthly Cash Flow'!W5:W124,'02 Assumptions'!B16)", "$#,##0"),
        (19, "Equity multiple", "=IFERROR(SUM('11 Monthly Cash Flow'!X5:X124)/B10,NA())", "0.00x"),
        (20, "Levered XIRR", "=IFERROR(XIRR(I5:I125,K5:K125),NA())", "0.00%"),
        (21, "Unlevered XIRR", "=IFERROR(XIRR(J5:J125,K5:K125),NA())", "0.00%"),
        (22, "Downside minimum annual DSCR", "=MIN(N5:N14)", "0.00x"),
    ]
    for r, label, formula, fmt in metrics:
        ws.cell(r, 1, label)
        ws.cell(r, 2, formula)
        style_formula(ws.cell(r, 2), fmt)
    ws["B20"].comment = Comment("XIRR uses the dated monthly cash flows and is independently reproduced in Python.", "OpenAI")

    section(ws, 24, "Decision", 6)
    ws["A25"] = "Conclusion"
    ws["B25"] = '=IF(COUNTIF(\'15 Checks\'!$B$5:$B$16,"PASS")<12,"MODEL ERROR",IF(AND(B15>=\'02 Assumptions\'!B41,B16>=\'02 Assumptions\'!B42,B20>=\'02 Assumptions\'!B43,B22>=\'02 Assumptions\'!B44),"PROCEED TO DILIGENCE",IF(AND(B15>=1,B20>0),"RENEGOTIATE / REVIEW","DOES NOT MEET HURDLES")))'
    style_formula(ws["B25"])
    ws.merge_cells("B25:F25")
    ws["B25"].alignment = Alignment(horizontal="center")
    ws["A26"] = "Rule"
    ws["B26"] = "Proceed only if Base Year-1 DSCR, CoC, levered IRR, and downside DSCR all meet approved hurdles. This is a screening result, not a final investment recommendation."
    ws.merge_cells("B26:F28")
    ws["B26"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.conditional_formatting.add("B25:F25", FormulaRule(formula=['B25="PROCEED TO DILIGENCE"'], fill=_fill(LIGHT_GREEN)))
    ws.conditional_formatting.add("B25:F25", FormulaRule(formula=['OR(B25="MODEL ERROR",B25="DOES NOT MEET HURDLES")'], fill=_fill(LIGHT_RED)))
    ws.conditional_formatting.add("B25:F25", FormulaRule(formula=['B25="RENEGOTIATE / REVIEW"'], fill=_fill(LIGHT_GOLD)))

    # Transparent audit cash-flow bridge used by the two IRR formulas.
    table_header(ws, 4, 8, ["Month", "Levered CF for XIRR", "Unlevered CF for XIRR", "Date", "Downside Year", "Downside NOI", "Downside DSCR"])
    for month in range(0, 121):
        r = 5 + month
        ws.cell(r, 8, month)
        if month == 0:
            ws.cell(r, 9, "=-$B$10")
            ws.cell(r, 10, "=-('02 Assumptions'!B10+'02 Assumptions'!B10*'02 Assumptions'!B11+'02 Assumptions'!B12)")
            ws.cell(r, 11, "='02 Assumptions'!B14")
        else:
            cash_row = 4 + month
            ws.cell(r, 9, f"='11 Monthly Cash Flow'!X{cash_row}")
            ws.cell(r, 10, f"='11 Monthly Cash Flow'!P{cash_row}-'11 Monthly Cash Flow'!Q{cash_row}+'11 Monthly Cash Flow'!T{cash_row}+'11 Monthly Cash Flow'!U{cash_row}")
            ws.cell(r, 11, f"=EOMONTH('02 Assumptions'!B14,H{r}-1)")
        for c in range(8, 12):
            ws.cell(r, c).border = border
            ws.cell(r, c).number_format = "0" if c == 8 else "mmm d, yyyy" if c == 11 else "$#,##0.00;[Red]($#,##0.00);-"
    # Independently calculate all ten downside annual DSCR values so the
    # investment guardrail is based on the minimum, not just Year 1.
    for year in range(1, 11):
        r = 4 + year
        ws.cell(r, 12, year)
        rent = f"('03 Rent Roll'!$E$26*(1+'05 Scenarios'!$B$7)^(L{r}-1))"
        other = f"('02 Assumptions'!$B$28*(1+'05 Scenarios'!$B$7)^(L{r}-1))"
        collected = f"({rent}*(1-'05 Scenarios'!$C$7))"
        egi = f"({collected}+{other})"
        fixed = f"('04 Expenses'!$B$16*(1+'05 Scenarios'!$D$7)^(L{r}-1))"
        ws.cell(r, 13, f"=12*{egi}-{fixed}-12*{collected}*'02 Assumptions'!$B$32-12*{egi}*'02 Assumptions'!$B$33")
        ws.cell(r, 14, f"=IFERROR(M{r}/SUM(INDEX('10 Debt Schedule'!$D$5:$D$124,(L{r}-1)*12+1):INDEX('10 Debt Schedule'!$D$5:$D$124,L{r}*12)),NA())")
        for c in range(12, 15):
            ws.cell(r, c).border = border
            ws.cell(r, c).number_format = "0" if c == 12 else "$#,##0" if c == 13 else "0.00x"
    set_widths(ws, {"A": 30, "B": 24, "C": 13, "D": 13, "E": 13, "F": 16, "G": 4, "H": 10, "I": 22, "J": 23, "K": 17, "L": 16, "M": 20, "N": 19})
    ws.freeze_panes = "H5"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:F28"


def build_sensitivity(ws) -> None:
    title(ws, "Sensitivity Analysis", 10)
    subtitle(ws, "Two direct decision questions: What is exit value under rent-growth/cap-rate changes, and what happens to Year-1 DSCR under vacancy/rate stress?", 2, 10)
    section(ws, 4, "Gross sale value sensitivity ($)", 7)
    ws["A5"] = "Exit Cap ↓ / Rent Growth →"
    rent_growths = [0.01, 0.02, 0.03, 0.04, 0.05]
    exit_caps = [0.055, 0.06, 0.065, 0.07, 0.075]
    for c, value in enumerate(rent_growths, 2):
        ws.cell(5, c, value)
        ws.cell(5, c).number_format = "0.0%"
        ws.cell(5, c).fill = _fill(LIGHT_GOLD)
        ws.cell(5, c).border = border
    for r, cap in enumerate(exit_caps, 6):
        ws.cell(r, 1, cap)
        ws.cell(r, 1).number_format = "0.0%"
        ws.cell(r, 1).fill = _fill(LIGHT_GOLD)
        ws.cell(r, 1).border = border
        for c in range(2, 7):
            # Starting rent and other income grow for 10 years to the forward
            # year; fixed and variable expenses use selected expense assumptions.
            col = get_column_letter(c)
            rent = f"('03 Rent Roll'!$E$26*(1+{col}$5)^10)"
            other = f"('02 Assumptions'!$B$28*(1+{col}$5)^10)"
            collected = f"({rent}*(1-'02 Assumptions'!$B$30))"
            egi = f"({collected}+{other})"
            formula = (
                f"=((12*{egi}-'04 Expenses'!$B$16*(1+'02 Assumptions'!$B$31)^10"
                f"-12*{collected}*'02 Assumptions'!$B$32-12*{egi}*'02 Assumptions'!$B$33)/$A{r})"
            )
            ws.cell(r, c, formula)
            style_formula(ws.cell(r, c), "$#,##0")

    section(ws, 13, "Year-1 DSCR sensitivity (x)", 7)
    ws["A14"] = "Vacancy ↓ / Interest Rate →"
    rates = [0.05, 0.06, 0.0675, 0.075, 0.085]
    vacancies = [0.03, 0.05, 0.08, 0.10, 0.12]
    for c, value in enumerate(rates, 2):
        ws.cell(14, c, value)
        ws.cell(14, c).number_format = "0.00%"
        ws.cell(14, c).fill = _fill(LIGHT_GOLD)
        ws.cell(14, c).border = border
    for r, vacancy in enumerate(vacancies, 15):
        ws.cell(r, 1, vacancy)
        ws.cell(r, 1).number_format = "0.0%"
        ws.cell(r, 1).fill = _fill(LIGHT_GOLD)
        ws.cell(r, 1).border = border
        for c in range(2, 7):
            col = get_column_letter(c)
            collected = f"('03 Rent Roll'!$E$26*12*(1-$A{r}))"
            egi = f"({collected}+'02 Assumptions'!$B$28*12)"
            noi = f"({egi}-'04 Expenses'!$B$16-{collected}*'02 Assumptions'!$B$32-{egi}*'02 Assumptions'!$B$33)"
            debt = f"(-PMT({col}$14/12,'02 Assumptions'!$B$21*12,'02 Assumptions'!$B$25)*12)"
            ws.cell(r, c, f"=IFERROR({noi}/{debt},NA())")
            style_formula(ws.cell(r, c), "0.00x")
    ws.conditional_formatting.add("B15:F19", CellIsRule(operator="lessThan", formula=["'02 Assumptions'!$B$41"], fill=_fill(LIGHT_RED)))
    ws.conditional_formatting.add("B15:F19", CellIsRule(operator="greaterThanOrEqual", formula=["'02 Assumptions'!$B$41"], fill=_fill(LIGHT_GREEN)))
    ws["A22"] = "Interpretation"
    ws["B22"] = "Cap-rate expansion can overwhelm several years of rent growth. Higher vacancy and debt cost compress lender coverage; cells below the DSCR hurdle are red."
    ws.merge_cells("B22:G24")
    ws["B22"].alignment = Alignment(wrap_text=True, vertical="top")
    set_widths(ws, {"A": 30, "B": 18, "C": 18, "D": 18, "E": 18, "F": 18, "G": 18, "H": 14, "I": 14, "J": 14})
    ws.freeze_panes = "B5"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:G24"


def build_checks(ws) -> None:
    title(ws, "Model Checks", 7)
    subtitle(ws, "Every check must say PASS. Failures point to missing inputs, broken links, or calculation inconsistencies.", 2, 7)
    table_header(ws, 4, 1, ["Check", "Status", "Measured Value", "Tolerance / Rule", "Why It Matters", "Suggested Fix"])
    checks = [
        ("Unit count ties", '=IF(\'03 Rent Roll\'!E27=\'02 Assumptions\'!B13,"PASS","FAIL")', "='03 Rent Roll'!E27-'02 Assumptions'!B13", "0", "Rent roll completeness", "Enter one row per unit or update unit count."),
        ("All entered units have rent", '=IF(COUNT(\'03 Rent Roll\'!E5:E24)=\'02 Assumptions\'!B13,"PASS","FAIL")', "=COUNT('03 Rent Roll'!E5:E24)", "Equals units", "Prevents missing rent being silently treated as zero", "Enter a nonnegative rent for every unit."),
        ("Purchase price positive", '=IF(\'02 Assumptions\'!B10>0,"PASS","FAIL")', "='02 Assumptions'!B10", "> $0", "Required denominator", "Enter a positive purchase price."),
        ("Exit cap positive", '=IF(\'02 Assumptions\'!B37>0,"PASS","FAIL")', "='02 Assumptions'!B37", "> 0%", "Prevents divide-by-zero sale value", "Enter a positive exit cap rate."),
        ("Vacancy within range", '=IF(AND(\'02 Assumptions\'!B30>=0,\'02 Assumptions\'!B30<=1),"PASS","FAIL")', "='02 Assumptions'!B30", "0% to 100%", "Revenue realism", "Correct scenario vacancy."),
        ("NOI identity", '=IF(ABS(SUM(\'11 Monthly Cash Flow\'!H5:H124)-SUM(\'11 Monthly Cash Flow\'!O5:O124)-SUM(\'11 Monthly Cash Flow\'!P5:P124))<0.01,"PASS","FAIL")', "=SUM('11 Monthly Cash Flow'!H5:H124)-SUM('11 Monthly Cash Flow'!O5:O124)-SUM('11 Monthly Cash Flow'!P5:P124)", "$0.01", "NOI must equal EGI less operating expenses", "Inspect monthly NOI formulas."),
        ("Debt roll-forward", '=IF(ABS(SUM(\'10 Debt Schedule\'!F5:F124)+SUM(\'10 Debt Schedule\'!G5:G124)+\'10 Debt Schedule\'!H124-\'02 Assumptions\'!B25)<0.01,"PASS","FAIL")', "=SUM('10 Debt Schedule'!F5:F124)+SUM('10 Debt Schedule'!G5:G124)+'10 Debt Schedule'!H124-'02 Assumptions'!B25", "$0.01", "Principal plus ending balance must equal original loan", "Inspect debt schedule principal/payoff formulas."),
        ("Loan repaid at sale/maturity", '=IF(INDEX(\'10 Debt Schedule\'!H5:H124,MIN(\'02 Assumptions\'!B16,\'02 Assumptions\'!B22*12))<0.01,"PASS","FAIL")', "=INDEX('10 Debt Schedule'!H5:H124,MIN('02 Assumptions'!B16,'02 Assumptions'!B22*12))", "$0.01", "Avoids overstating equity proceeds", "Check sale month and maturity inputs."),
        ("Annual NOI ties monthly", '=IF(ABS(SUM(\'12 Annual Summary\'!G5:G14)-SUM(\'11 Monthly Cash Flow\'!P5:P124))<0.01,"PASS","FAIL")', "=SUM('12 Annual Summary'!G5:G14)-SUM('11 Monthly Cash Flow'!P5:P124)", "$0.01", "Presentation must tie to detail", "Inspect annual SUMIF formulas."),
        ("Sale proceeds identity", '=IF(ABS(SUM(\'11 Monthly Cash Flow\'!W5:W124)-SUM(\'11 Monthly Cash Flow\'!T5:T124)-SUM(\'11 Monthly Cash Flow\'!U5:U124)-SUM(\'11 Monthly Cash Flow\'!V5:V124))<0.01,"PASS","FAIL")', "=SUM('11 Monthly Cash Flow'!W5:W124)-SUM('11 Monthly Cash Flow'!T5:T124)-SUM('11 Monthly Cash Flow'!U5:U124)-SUM('11 Monthly Cash Flow'!V5:V124)", "$0.01", "Net sale must include costs and payoff", "Inspect sale columns T:W."),
        ("IRR has sign change", '=IF(AND(MIN(\'13 Returns\'!I5:I125)<0,MAX(\'13 Returns\'!I5:I125)>0),"PASS","FAIL")', "=MIN('13 Returns'!I5:I125)", "Negative and positive CF", "IRR is undefined without a sign change", "Review initial equity and operating/sale cash flows."),
        ("Scenario resolves", '=IF(COUNT(\'05 Scenarios\'!B12:E12)=4,"PASS","FAIL")', "=COUNT('05 Scenarios'!B12:E12)", "4 values", "Prevents invalid selector errors", "Choose a listed scenario."),
    ]
    for r, row in enumerate(checks, 5):
        for c, value in enumerate(row, 1):
            ws.cell(r, c, value)
            ws.cell(r, c).border = border
            ws.cell(r, c).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(r, 3).number_format = "$#,##0.00;[Red]($#,##0.00);-" if r not in (8, 9, 16) else "0.00"
        ws.row_dimensions[r].height = 42
    ws.conditional_formatting.add("B5:B16", CellIsRule(operator="equal", formula=['"PASS"'], fill=_fill(LIGHT_GREEN)))
    ws.conditional_formatting.add("B5:B16", CellIsRule(operator="equal", formula=['"FAIL"'], fill=_fill(LIGHT_RED)))
    ws["A19"] = "Overall model status"
    ws["B19"] = '=IF(COUNTIF(B5:B16,"PASS")=ROWS(B5:B16),"PASS — model checks clear","FAIL — resolve checks before use")'
    style_formula(ws["B19"])
    ws.merge_cells("B19:D19")
    ws.conditional_formatting.add("B19:D19", FormulaRule(formula=['LEFT(B19,4)="PASS"'], fill=_fill(LIGHT_GREEN)))
    ws.conditional_formatting.add("B19:D19", FormulaRule(formula=['LEFT(B19,4)="FAIL"'], fill=_fill(LIGHT_RED)))
    set_widths(ws, {"A": 28, "B": 16, "C": 20, "D": 18, "E": 44, "F": 42, "G": 12})
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = "A4:F16"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:F19"


def build_sources(ws) -> None:
    title(ws, "Source Log and Limitations", 8)
    subtitle(ws, "URLs and as-of dates are visible. Synthetic values are never represented as observed public data.", 2, 8)
    table_header(ws, 4, 1, ["ID", "Source / Dataset", "URL", "Publisher", "As-of / Retrieval", "Model Use", "Data Type", "Limitation"])
    sources = [
        ("S01", "ACS 2024 5-year housing tables", "https://www.census.gov/data/developers/data-sets/acs-5year.html", "U.S. Census Bureau", "Retrieved 2026-08-10", "Reference only", "PUBLIC", "Area estimates are not property rent comps."),
        ("S02", "Rental Vacancy Rate: 7.3% for 2026 Q2", "https://fred.stlouisfed.org/series/RRVRUSQ156N", "FRED / U.S. Census Bureau", "Retrieved 2026-08-10", "Reference only", "PUBLIC", "National quarterly series; not property-specific."),
        ("S03", "CPI-U Rent: 447.397 for 2026-06", "https://api.bls.gov/publicAPI/v2/timeseries/data/", "U.S. Bureau of Labor Statistics", "Retrieved 2026-08-10", "Reference only", "PUBLIC", "Index level is not a rent forecast."),
        ("S04", "PMMS 30-year fixed: 6.69% for 2026-08-06", "https://www.freddiemac.com/pmms", "Freddie Mac", "Retrieved 2026-08-10", "Reference only", "PUBLIC", "Not an investment-property loan quote."),
        ("S05", "Fourplex sample assumptions", "Internal sample", "Project", "2026-08-10", "Workbook runnable example", "SYNTHETIC", "Illustrative only; not a market observation."),
    ]
    for r, row in enumerate(sources, 5):
        for c, value in enumerate(row, 1):
            ws.cell(r, c, value)
            ws.cell(r, c).border = border
            ws.cell(r, c).alignment = Alignment(wrap_text=True, vertical="top")
        if str(row[2]).startswith("http"):
            ws.cell(r, 3).hyperlink = row[2]
            ws.cell(r, 3).style = "Hyperlink"
        ws.row_dimensions[r].height = 58
    section(ws, 12, "Limitations", 8)
    limitations = [
        "Pre-tax model: excludes depreciation, income/capital-gains taxes, tax basis, and cost segregation.",
        "Uses annual step-ups applied at each analysis-year boundary; real leases and expenses change on different dates.",
        "Economic vacancy is a single percentage and does not separately model bad debt, concessions, or downtime by unit.",
        "Exit value is highly sensitive to forward NOI and exit cap rate; neither is guaranteed.",
        "Does not replace title, lease, environmental, physical, zoning, insurance, legal, tax, lender, or appraisal diligence.",
        "IRR can obscure scale and may be non-unique with multiple sign changes; review equity multiple and cash-flow timing too.",
    ]
    for r, item in enumerate(limitations, 13):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
        ws.cell(r, 1, f"• {item}").alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 28
    set_widths(ws, {"A": 10, "B": 30, "C": 46, "D": 28, "E": 24, "F": 25, "G": 16, "H": 44})
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = "A4:H9"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:H18"


def build_dashboard(ws) -> None:
    title(ws, "Investment Dashboard", 12)
    subtitle(ws, "Decision-oriented summary | Change the scenario below, then review checks and sensitivities.", 2, 12)
    ws["A4"] = "Property"
    ws["B4"] = "='02 Assumptions'!B8"
    ws.merge_cells("B4:D4")
    style_formula(ws["B4"])
    ws["A5"] = "Market"
    ws["B5"] = "='02 Assumptions'!B9"
    ws.merge_cells("B5:D5")
    style_formula(ws["B5"])
    ws["A6"] = "Scenario"
    ws["B6"] = "Base"
    style_input(ws["B6"])
    scenario_dv = DataValidation(type="list", formula1="'05 Scenarios'!$A$5:$A$7")
    scenario_dv.error = "Select Upside, Base, or Downside."
    scenario_dv.showErrorMessage = True
    ws.add_data_validation(scenario_dv)
    scenario_dv.add(ws["B6"])
    ws["B6"].comment = Comment("Master scenario selector. It flows to 02 Assumptions and then throughout the workbook.", "OpenAI")

    section(ws, 8, "Key investment metrics", 8)
    kpis = [
        (9, 1, "Purchase Price", "='02 Assumptions'!B10", "$#,##0"),
        (9, 4, "Initial Equity", "='13 Returns'!B10", "$#,##0"),
        (9, 7, "Going-in Cap Rate", "='13 Returns'!B14", "0.00%"),
        (12, 1, "Year-1 DSCR", "='13 Returns'!B15", "0.00x"),
        (12, 4, "Year-1 Cash-on-Cash", "='13 Returns'!B16", "0.00%"),
        (12, 7, "Levered IRR", "='13 Returns'!B20", "0.00%"),
        (15, 1, "Equity Multiple", "='13 Returns'!B19", "0.00x"),
        (15, 4, "Gross Sale Value", "='13 Returns'!B17", "$#,##0"),
        (15, 7, "Downside Min. DSCR", "='13 Returns'!B22", "0.00x"),
    ]
    for r, c, label, formula, fmt in kpis:
        ws.cell(r, c, label).font = Font(color=GRAY, bold=True, size=10)
        ws.merge_cells(start_row=r + 1, start_column=c, end_row=r + 1, end_column=c + 1)
        value_cell = ws.cell(r + 1, c, formula)
        value_cell.font = Font(color=NAVY, bold=True, size=18)
        value_cell.fill = _fill(PALE_BLUE)
        value_cell.number_format = fmt
        value_cell.alignment = Alignment(horizontal="center")
        for cc in range(c, c + 2):
            ws.cell(r + 1, cc).border = border

    section(ws, 18, "Investment conclusion", 8)
    ws.merge_cells("A19:H20")
    ws["A19"] = "='13 Returns'!B25"
    ws["A19"].font = Font(bold=True, size=18, color=NAVY)
    ws["A19"].alignment = Alignment(horizontal="center", vertical="center")
    ws["A19"].fill = _fill(LIGHT_GOLD)
    ws.conditional_formatting.add("A19:H20", FormulaRule(formula=['A19="PROCEED TO DILIGENCE"'], fill=_fill(LIGHT_GREEN)))
    ws.conditional_formatting.add("A19:H20", FormulaRule(formula=['OR(A19="MODEL ERROR",A19="DOES NOT MEET HURDLES")'], fill=_fill(LIGHT_RED)))
    ws["A22"] = "Model status"
    ws["B22"] = "='15 Checks'!B19"
    ws.merge_cells("B22:D22")
    style_formula(ws["B22"])
    ws["E22"] = "Next step"
    ws["F22"] = "Inspect 14 Sensitivity and replace synthetic data before diligence."
    ws.merge_cells("F22:L23")
    ws["F22"].alignment = Alignment(wrap_text=True, vertical="top")

    # Annual NOI vs debt service directly supports coverage analysis.
    chart = LineChart()
    chart.title = "NOI vs Scheduled Debt Service"
    chart.y_axis.title = "Annual $"
    chart.x_axis.title = "Hold Year"
    chart.height = 7.2
    chart.width = 15.5
    data = Reference(ws.parent["12 Annual Summary"], min_col=7, max_col=9, min_row=4, max_row=14)
    cats = Reference(ws.parent["12 Annual Summary"], min_col=1, min_row=5, max_row=14)
    # Data includes NOI, reserves, and debt due to noncontiguous source limits;
    # remove the middle reserve series after creation.
    chart.add_data(data, titles_from_data=True)
    if len(chart.series) >= 2:
        del chart.series[1]
    chart.set_categories(cats)
    chart.legend.position = "b"
    ws.add_chart(chart, "A26")

    # Small chart of total annual equity cash flow highlights terminal-value reliance.
    bar = BarChart()
    bar.title = "Annual Equity Cash Flow"
    bar.y_axis.title = "$"
    bar.x_axis.title = "Hold Year"
    bar.height = 7.2
    bar.width = 15.5
    eq_data = Reference(ws.parent["12 Annual Summary"], min_col=13, min_row=4, max_row=14)
    bar.add_data(eq_data, titles_from_data=True)
    bar.set_categories(cats)
    bar.legend = None
    ws.add_chart(bar, "G26")

    set_widths(ws, {get_column_letter(c): 15 for c in range(1, 13)})
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["F"].width = 18
    ws.freeze_panes = "A4"
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:L42"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1


def add_navigation(wb: Workbook) -> None:
    for ws in wb.worksheets:
        if ws.title == "00 Guide":
            continue
        ws["A1"].hyperlink = "#'00 Guide'!A1"
        ws["A1"].comment = Comment("Click title to return to the Guide.", "OpenAI")


def protect_formulas_visually(wb: Workbook) -> None:
    """Mark formula cells locked and inputs unlocked without enabling protection.

    This makes the intended editing pattern available if a user later enables
    worksheet protection, while formulas remain fully inspectable today.
    """
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if cell.fill.fill_type == "solid" and cell.fill.fgColor.rgb in {"00" + LIGHT_GOLD, LIGHT_GOLD}:
                    cell.protection = Protection(locked=False)
                elif isinstance(cell.value, str) and cell.value.startswith("="):
                    cell.protection = Protection(locked=True)


def build_workbook(output_path: Path = OUTPUT_PATH) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)
    # Build detail sheets before Dashboard so chart references already exist.
    builders = [
        ("00 Guide", build_guide),
        ("02 Assumptions", build_assumptions),
        ("03 Rent Roll", build_rent_roll),
        ("04 Expenses", build_expenses),
        ("05 Scenarios", build_scenarios),
        ("06 Market Data", build_market_data),
        ("10 Debt Schedule", build_debt_schedule),
        ("11 Monthly Cash Flow", build_monthly_cash_flow),
        ("12 Annual Summary", build_annual_summary),
        ("13 Returns", build_returns),
        ("14 Sensitivity", build_sensitivity),
        ("15 Checks", build_checks),
        ("99 Sources", build_sources),
    ]
    for name, builder in builders:
        builder(wb.create_sheet(name))
    dashboard = wb.create_sheet("01 Dashboard", 1)
    build_dashboard(dashboard)
    add_navigation(wb)
    protect_formulas_visually(wb)
    wb.active = 1
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = "auto"
    wb.save(output_path)
    return output_path


def verify_workbook(path: Path) -> dict[str, int]:
    """Structural validation that does not depend on a local Excel engine."""
    wb = load_workbook(path, data_only=False)
    expected = [
        "00 Guide", "01 Dashboard", "02 Assumptions", "03 Rent Roll", "04 Expenses", "05 Scenarios",
        "06 Market Data", "10 Debt Schedule", "11 Monthly Cash Flow", "12 Annual Summary", "13 Returns",
        "14 Sensitivity", "15 Checks", "99 Sources",
    ]
    if wb.sheetnames != expected:
        raise RuntimeError(f"Unexpected sheet order: {wb.sheetnames}")
    formula_count = sum(
        1
        for ws in wb.worksheets
        for row in ws.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value.startswith("=")
    )
    debt_rows = sum(1 for row in wb["10 Debt Schedule"].iter_rows(min_row=5, max_row=124) if row[0].value)
    cash_flow_rows = sum(1 for row in wb["11 Monthly Cash Flow"].iter_rows(min_row=5, max_row=136) if row[0].value)
    if debt_rows != 120 or cash_flow_rows != 132:
        raise RuntimeError(f"Schedule row mismatch: debt={debt_rows}, cash_flow={cash_flow_rows}")
    if formula_count < 2_000:
        raise RuntimeError(f"Too few formulas for a formula-driven workbook: {formula_count}")
    if len(wb["01 Dashboard"]._charts) != 2:
        raise RuntimeError("Dashboard should contain exactly two decision-useful charts")
    return {"sheets": len(wb.sheetnames), "formulas": formula_count, "debt_rows": debt_rows, "cash_flow_rows": cash_flow_rows}


if __name__ == "__main__":
    built = build_workbook()
    stats = verify_workbook(built)
    print(f"Built {built}")
    print("Verified " + ", ".join(f"{key}={value}" for key, value in stats.items()))
