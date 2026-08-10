# Rental Property Underwriting Calculator

An Excel-first, Python-validated underwriting model for a small rental property. It turns a unit-level rent roll, operating assumptions, financing terms, and an exit case into a transparent 120-month property and equity cash-flow forecast.

> **Educational project:** every property-level input and output in the included example is **SYNTHETIC**. Public data appears only as clearly labeled market context. This is not investment, lending, tax, legal, or appraisal advice.

## What the model answers

The dashboard is designed around a practical acquisition question: **does this property clear the investor's return and debt-service hurdles, including in a downside case?** It reports:

- going-in capitalization rate;
- Year 1 net operating income (NOI) and debt-service coverage ratio (DSCR);
- Year 1 cash-on-cash return;
- levered internal rate of return (IRR) and equity multiple;
- monthly debt balance, principal, interest, and investor cash flow; and
- a decision label tied to explicit hurdles, not an unexplained score.

The base example is a fictional four-unit property in Columbus, Ohio. It is deliberately complete enough to run immediately, but none of its property facts are claimed to describe a real address.

## Repository map

```text
data/
  raw/              unmodified public benchmark observations
  sample/           clearly labeled synthetic property inputs
  processed/        normalized model inputs, when generated
workbook/            Excel underwriting deliverable
src/                 calculations, validation, and workbook builder
tests/               automated calculation and edge-case tests
outputs/             reproducible summary exports
docs/                methodology, sources, limitations, and presentation aids
```

This separation matters. Raw observations are not silently edited; assumptions are not hidden inside calculation formulas; and the dashboard is a presentation layer rather than a second model.

## Quick start

### Requirements

- Python 3.9 or later
- Microsoft Excel or another spreadsheet application that supports standard Excel formulas

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Build the workbook:

```bash
python -m src.build_workbook
```

Generate the independently calculated Base-case CSV outputs:

```bash
python -m src.underwriting --scenario Base --output outputs
```

Run the independent checks:

```bash
python -m pytest -q
```

Then open `workbook/rental_underwriting.xlsx`. If your spreadsheet application does not recalculate automatically, set calculation to automatic and recalculate once after opening.

The committed sample data is the default, so the project works without private data or API credentials. Pass `Downside` or `Upside` to the underwriting command to export a different scenario.

## Workbook guide

| Sheet | Role | What to do |
|---|---|---|
| `00 Guide` | Instructions | Read definitions and color conventions first. |
| `01 Dashboard` | Presentation | Review the decision, headline returns, and scenario. |
| `02 Assumptions` | Inputs | Replace purchase, growth, financing, exit, and hurdle assumptions. |
| `03 Rent Roll` | Raw property input | Enter one row per unit; do not substitute a market median for a rent roll. |
| `04 Expenses` | Raw property input | Enter annual or percentage expenses using the labeled unit. |
| `05 Scenarios` | Controls | Compare downside, base, and upside assumptions. |
| `06 Market Data` | Context | Use public benchmarks as reasonableness checks only. |
| `10 Debt Schedule` | Calculation | Trace monthly payment, interest, principal, and ending balance. |
| `11 Monthly Cash Flow` | Calculation | Trace all 120 forecast months and the sale month. |
| `12 Annual Summary` | Transformation | Reconcile monthly results to annual operating statements. |
| `13 Returns` | Calculation | Review cap rate, DSCR, cash-on-cash, equity multiple, and IRR. |
| `14 Sensitivity` | Decision support | Identify which rent/vacancy and exit assumptions threaten the thesis. |
| `15 Checks` | Controls | Do not rely on outputs unless every material check passes. |
| `99 Sources` | Audit trail | Review URLs, observation dates, and applicability notes. |

Input cells use a consistent style; calculated cells remain formula-visible. Percentages, dollars, monthly values, and annual values are labeled so a change in units cannot hide inside a formula.

## Approved sample assumptions

| Category | Base assumption |
|---|---:|
| Property | Synthetic 4-unit property, Columbus, Ohio |
| Purchase price | $500,000 |
| Monthly rent | $1,500 per unit |
| Other income | $100 per month |
| Closing costs | 2.0% of purchase price |
| Initial capital work | $20,000 |
| Economic vacancy and credit loss | 5.0% |
| Management | 8.0% of collected rental income |
| Repairs and maintenance | 5.0% of effective income |
| Annual property tax / insurance / utilities / admin | $8,400 / $2,400 / $4,800 / $1,200 |
| Replacement reserve | 5.0% of effective income, below NOI |
| Annual rent growth / expense growth | 3.0% / 3.0% |
| Loan | 75% LTV, 6.75% fixed, 30-year amortization, 10-year maturity |
| Loan costs | 1.0% of original loan amount |
| Exit | End of month 120; 6.50% exit cap; 2.0% selling costs |
| Hurdles | 1.25x Year-1 DSCR; 7% cash-on-cash; 12% levered IRR; 1.00x downside DSCR |

The model is pre-tax: it excludes depreciation, passive-loss rules, income tax, capital-gains tax, and cost segregation.

## Synthetic sample result

With the committed Base assumptions, the Python engine produces the following screening result before workbook display rounding:

| Metric | Base result | Approved hurdle |
|---|---:|---:|
| Year 1 NOI | $43,848 | n/a |
| Going-in cap rate | 8.77% | n/a |
| Year 1 DSCR | 1.50x | 1.25x |
| Year 1 cash-on-cash return | 7.04% | 7.00% |
| Levered XIRR | 20.22% | 12.00% |
| Equity multiple | 4.66x | n/a |
| Downside minimum annual DSCR | 1.44x | 1.00x |

The model's conditional conclusion is **PROCEED TO DILIGENCE** because the Base case clears its three return/coverage hurdles and the Downside case retains at least 1.00x DSCR. This is an output of a fictional scenario—not observed investment performance and not a recommendation. The conclusion is especially sensitive to the synthetic rent growth and 6.50% exit cap assumptions.

## Methodology in plain language

Potential rent is what the property could collect if every unit paid. Vacancy and credit loss reduce that amount to collected rent. Other income is then added to reach effective gross income (EGI). Operating expenses are deducted to calculate NOI. Debt service, replacement reserves, capital spending, and taxes are excluded from NOI and shown separately because NOI measures the property's operations before its ownership and financing choices.

```text
Gross potential rent = sum of scheduled unit rents
Collected rent       = gross potential rent × (1 − vacancy and credit loss)
EGI                  = collected rent + other income
NOI                  = EGI − operating expenses
Going-in cap rate    = Year 1 NOI ÷ purchase price
DSCR                 = NOI ÷ scheduled principal and interest
Cash-on-cash return  = Year 1 pre-tax equity cash flow ÷ initial equity invested
Exit value           = forward 12-month NOI ÷ exit cap rate
Levered IRR          = IRR/XIRR of dated investor equity cash flows
Equity multiple      = total positive equity distributions ÷ initial equity invested
```

For an amortizing loan, the monthly payment is based on the monthly interest rate and full amortization term. Each month's interest equals beginning balance times monthly rate; principal is payment less interest; ending balance is beginning balance less principal. At exit, the remaining balance is repaid from sale proceeds.

See [docs/methodology.md](docs/methodology.md) for timing conventions, exact identities, decision logic, and a small hand-worked example.

## Validation and error handling

The Python layer independently calculates debt and returns instead of treating Excel as its own proof. Automated tests and visible workbook checks cover, as applicable:

- loan payment and balance roll-forward;
- sources and uses and initial equity;
- monthly-to-annual cash-flow reconciliation;
- NOI, debt service, and sale-proceeds identities;
- IRR by checking that NPV is approximately zero at the reported return;
- zero-debt acquisitions, payoff at sale, and sale proceeds below payoff;
- missing rents, duplicate unit IDs, invalid percentages, negative costs, and nonpositive exit cap rates; and
- the requirement that IRR cash flows contain both a contribution and a distribution.

Validation messages identify the field and the correction—for example, `exit_cap_rate must be greater than 0`—instead of passing a spreadsheet error downstream. Review both `pytest` and the workbook's `15 Checks` sheet before using any conclusion.

## Public data: context, not property evidence

- The [Census ACS 5-year API](https://www.census.gov/data/developers/data-sets/acs-5year.html) supplies broad housing/rent context for small geographies. ACS values are estimates and are not a substitute for signed leases or comparable-unit research.
- The [Census rental vacancy rate via FRED](https://fred.stlouisfed.org/series/RRVRUSQ156N) is a quarterly, national, not-seasonally-adjusted benchmark. It was 7.3% for 2026 Q2 as available on August 10, 2026; it is not the vacancy forecast for this four-unit property.
- The [BLS rent CPI methodology](https://www.bls.gov/cpi/factsheets/owners-equivalent-rent-and-rent.htm) explains a price-change index based on sampled housing units. CPI rent growth is not the same as achievable renewal or asking-rent growth at one address.
- [Freddie Mac PMMS](https://www.freddiemac.com/pmms) reported a 6.69% national average 30-year fixed rate for the week of August 6, 2026. PMMS covers qualifying conventional, conforming, owner-occupied one-unit purchase applications, so it is context—not an investment-property loan quote.

Every source, observation date, retrieval date, and use restriction is recorded in [docs/source_log.csv](docs/source_log.csv).

## Scenarios and decision rule

The base, downside, and upside cases change operating and exit drivers without overwriting the original inputs. The conclusion is intentionally conditional:

- **Proceed to diligence** only when the selected case clears all stated hurdles and the checks pass.
- **Renegotiate / review** when a threshold is close or the downside debt coverage is weak.
- **Does not meet hurdles** when one or more approved constraints fail.

This is a screening result, not an instruction to buy. A real investment still requires lease review, physical inspection, title/zoning work, insurance and tax quotes, lender terms, and legal/tax advice.

## Screenshots

Screenshots captured from the recalculated workbook are stored in `docs/screenshots/`:

- [Dashboard](docs/screenshots/dashboard.png) — decision summary and key metrics
- [Monthly cash flow](docs/screenshots/monthly_cash_flow.png) — transparent operating and equity schedule
- [Debt schedule](docs/screenshots/debt_schedule.png) — amortization and balloon payoff
- [Checks](docs/screenshots/checks.png) — visible PASS/FAIL controls

![Base-case investment dashboard](docs/screenshots/dashboard.png)

If images are not visible in your checkout, build the workbook first and capture these four views at a readable zoom. Do not use a screenshot as proof that a formula is correct; use the tests and checks.

## Reproducing the main result

1. Start from the committed synthetic data and Base scenario.
2. Run the workbook builder and `pytest` commands above.
3. In Excel, trace rent roll → collected rent → EGI → NOI → debt service → equity cash flow.
4. Confirm Year 1 NOI and debt service tie to the annual summary and that ending debt agrees with the amortization schedule.
5. Recalculate the exit value using forward NOI divided by exit cap rate, subtract selling costs and loan payoff, then compare the resulting equity cash flows with the reported IRR.

You understand the central business logic when you can explain why leverage does not change NOI, why a higher exit cap rate reduces value, and why an attractive IRR can coexist with weak DSCR.

For a complete numerical walkthrough and answer key, use the [learning-verification guide](docs/learning_verification.md).

## Deployment and sharing

This is a local Excel/Python project; it needs no server or secrets. Distribute the generated `.xlsx` together with this repository so recipients retain methodology, sample data, and tests. For a static portfolio page, publish the README and screenshots through GitHub Pages; provide the workbook as a release asset or repository download. Do not present public benchmarks as live unless the retrieval process and as-of label have also been refreshed.

## Limitations

This basic model uses deterministic scenarios rather than probability distributions, treats operations as monthly with simplified growth timing, and does not model tenant-by-tenant lease expirations, concessions, delinquency, taxes, depreciation, waterfall promotes, refinance proceeds, construction draws, or renovation downtime unless explicitly entered. Small-property expenses and loan pricing can differ materially from public benchmarks. Read [docs/limitations.md](docs/limitations.md) before drawing a conclusion.

## Portfolio summary

- Built a formula-transparent, 120-month rental underwriting workflow linking a unit rent roll to NOI, monthly amortization, DSCR, cash-on-cash return, sale proceeds, and levered IRR, with scenario-based investment hurdles.
- Added an independent Python validation layer and visible control framework; automated tests cover debt roll-forward, monthly/annual cash-flow reconciliation, XIRR/NPV, workbook structure, scenario ordering, and invalid-input edge cases.

## More documentation

- [Detailed methodology](docs/methodology.md)
- [Limitations](docs/limitations.md)
- [Source log](docs/source_log.csv)
- [Decision checklist](docs/decision_checklist.md)
- [Worked learning verification](docs/learning_verification.md)
- [Two-minute demonstration](docs/demo_script.md)
- [Interview questions](docs/interview_questions.md)

## License

Released under the [MIT License](LICENSE).
