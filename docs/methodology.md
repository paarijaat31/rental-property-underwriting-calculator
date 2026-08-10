# Methodology and formula guide

This document explains the business logic before the spreadsheet mechanics. All property figures below are from the **SYNTHETIC** sample deal.

## 1. From the rent roll to NOI

The operating model asks three sequential questions: what could the building bill, what should it realistically collect, and what does it cost to operate?

For month `t`:

```text
Gross potential rent_t = sum(unit scheduled rent_t)
Vacancy and credit loss_t = gross potential rent_t × vacancy rate_t
Collected rent_t = gross potential rent_t − vacancy and credit loss_t
Effective gross income_t = collected rent_t + other income_t
```

Fixed expenses such as property tax and insurance are entered annually and converted consistently to monthly amounts. Variable expenses retain their stated base:

```text
Management fee_t = collected rent_t × management fee rate_t
Repairs_t = effective gross income_t × repairs rate_t
Operating expenses_t = fixed operating expenses_t + variable operating expenses_t
NOI_t = effective gross income_t − operating expenses_t
```

NOI deliberately excludes financing, owner income taxes, depreciation, replacement reserves, and capital expenditures. That convention lets analysts compare the property before differences in leverage or tax position. Replacement reserves still reduce investor cash flow; they simply appear below NOI.

### Sample Year 1 reasonableness calculation

Using four units at $1,500 per month, $100 monthly other income, and 5% vacancy:

```text
Gross potential rent       4 × $1,500 × 12              = $72,000
Collected rent             $72,000 × (1 − 5%)           = $68,400
Other income               $100 × 12                    =  $1,200
Effective gross income                                      $69,600
Management                 $68,400 × 8%                  =  $5,472
Repairs                    $69,600 × 5%                  =  $3,480
Tax + insurance + utilities + admin                      = $16,800
NOI                        $69,600 − $25,752             = $43,848
Going-in cap rate          $43,848 ÷ $500,000           =   8.77%
```

This is a hand-worked control, not a claim about a real Columbus property.

## 2. Debt amortization

The sample loan is 75% of a $500,000 price, or $375,000. For a fully amortizing fixed-rate loan:

```text
monthly rate r = annual nominal rate ÷ 12
number of payments n = amortization years × 12
monthly payment = loan amount × r ÷ (1 − (1 + r)^−n)
interest_t = beginning balance_t × r
principal_t = payment_t − interest_t
ending balance_t = beginning balance_t − principal_t
```

At 6.75% and 30-year amortization, the payment is approximately $2,432.24. Month 1 interest is $2,109.38, principal is $322.87, and ending balance is $374,677.13. The Python test and workbook check should reproduce those amounts within the stated rounding tolerance.

The 10-year maturity does not change the 30-year payment calculation. Instead, the unpaid balance becomes due when the property is sold in month 120. That distinction—amortization versus maturity—is a common interview question.

## 3. Property and equity cash flow

Property-level unlevered cash flow is independent of financing. In this basic implementation, the recurring below-NOI item is the replacement reserve; initial capital work is included in the acquisition cash flow at time zero:

```text
Unlevered cash flow_t = NOI_t − replacement reserves_t
```

Levered cash flow incorporates scheduled principal and interest:

```text
Levered cash flow before sale_t =
    NOI_t
    − replacement reserves_t
    − debt service_t
```

Initial equity is a negative month-zero cash flow:

```text
Initial equity = purchase price
               + closing costs
               + initial capital work
               + loan costs
               − loan proceeds
```

With the approved sample assumptions, initial equity is $158,750: $125,000 down payment, $10,000 closing costs, $20,000 initial work, and $3,750 in loan costs.

## 4. Key decision metrics

### Capitalization rate

```text
Going-in cap rate = Year 1 NOI ÷ purchase price
```

Cap rate is an unlevered yield on price. It does not include principal, interest, or appreciation. The sample hand calculation produces 8.77% before any workbook rounding.

### Debt-service coverage ratio

```text
DSCR = NOI ÷ scheduled principal and interest
```

A 1.25x DSCR means each $1.00 of scheduled debt service is supported by $1.25 of NOI. It is a lender-style coverage measure, not the investor's total return. With approximately $29,186.91 of Year 1 debt service, the sample hand calculation is roughly 1.50x.

### Cash-on-cash return

```text
Year 1 cash-on-cash = Year 1 pre-tax equity cash flow ÷ initial equity
```

The numerator includes debt service and below-NOI reserves, so it answers a different question from cap rate. On the hand-worked sample, Year 1 equity cash flow before sale is approximately:

```text
$43,848 NOI − $29,186.91 debt service − $3,480 reserve = $11,181.09
$11,181.09 ÷ $158,750 = 7.04%
```

### IRR and equity multiple

Levered IRR is the discount rate that makes the net present value of all investor contributions and distributions equal to zero:

```text
0 = sum(cash flow_t ÷ (1 + monthly IRR)^t)
annual IRR = (1 + monthly IRR)^12 − 1
```

If actual dates rather than equally spaced months are used, the equivalent calculation uses `XIRR`/`XNPV`. The workbook and Python calculation must use compatible timing before their answers are compared.

```text
Equity multiple = total positive investor distributions ÷ total equity contributions
```

IRR incorporates timing; equity multiple does not. A fast return of capital can raise IRR without producing the largest absolute profit.

## 5. Exit value

The exit is based on the next buyer's forward income, not the holding period's stale first-year NOI:

```text
Gross sale price = forward 12-month NOI at exit ÷ exit cap rate
Selling costs = gross sale price × selling-cost rate
Net sale proceeds before debt = gross sale price − selling costs
Net sale proceeds to equity = net sale proceeds before debt − loan payoff
```

The net equity proceeds are added to month 120 operating cash flow. The loan balance must not be deducted twice. A higher exit cap rate produces a lower value for the same NOI, which is why the downside scenario stresses this input.

## 6. Growth and scenarios

The model uses explicit Base, Downside, and Upside assumptions. Rent growth, vacancy, expense growth, and exit cap rate are scenario controls. Annual growth is applied according to the period labels in the monthly schedule; a monthly column should make the active factor traceable.

Scenarios are deterministic cases, not probabilities. They answer “what happens if these assumptions occur?” They do not answer “how likely is each outcome?”

## 7. Decision logic

The approved hurdles are:

| Measure | Requirement |
|---|---:|
| Year 1 DSCR | at least 1.25x |
| Year 1 cash-on-cash | at least 7.0% |
| Levered IRR | at least 12.0% |
| Downside DSCR | at least 1.00x |
| Model checks | all material checks PASS |

`Proceed to diligence` means the modeled case clears the stated screen. `Renegotiate / review` means the margin is thin or downside coverage is weak. `Does not meet hurdles` means the case fails one or more approved constraints. None of these labels replaces due diligence.

## 8. Independent validation

Important calculations are checked in three ways:

1. **Formula identities:** beginning debt minus principal equals ending debt; monthly values sum to annual results; sale proceeds bridge from gross value to equity proceeds.
2. **Hand-worked examples:** the Year 1 NOI and first debt payment above establish expected values independent of the finished workbook.
3. **Python tests:** calculation functions are exercised for standard and edge cases, and a reported IRR is checked by substituting it into the NPV equation.

Small differences caused only by displayed cents are acceptable; unexplained differences in underlying values are not.

## 9. Input and missing-data policy

Required property fields cannot be silently filled with zero. A missing unit rent, duplicate unit identifier, or invalid loan/exit assumption produces a named validation error. The committed sample explicitly enters zero where a supported optional field has no amount; a blank required value is not treated as an underwriting assumption.

Rates expected to be proportions must lie in their valid range. Purchase price and exit cap rate must be positive. Negative rent or cost inputs are rejected unless a field explicitly permits credits. IRR is undefined without at least one negative and one positive equity cash flow; the model reports that condition instead of inventing a return.
