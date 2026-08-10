# Learning verification and worked reproduction

This guide demonstrates the central business logic using the committed **synthetic** Base case. Reproduce these steps before presenting the project.

## 1. Property operations and NOI

Annual gross potential rent is four units multiplied by $1,500 per month and 12 months:

```text
Gross potential rent = 4 × $1,500 × 12 = $72,000
Vacancy loss         = $72,000 × 5% = $3,600
Collected rent       = $72,000 − $3,600 = $68,400
Other income         = $100 × 12 = $1,200
Effective gross income                  = $69,600
```

Year-1 expenses included in NOI are:

```text
Fixed expenses       = $8,400 + $2,400 + $4,800 + $1,200 = $16,800
Management           = $68,400 × 8% = $5,472
Repairs              = $69,600 × 5% = $3,480
Operating expenses   = $16,800 + $5,472 + $3,480 = $25,752
NOI                  = $69,600 − $25,752 = $43,848
Going-in cap rate    = $43,848 ÷ $500,000 = 8.7696%
```

NOI excludes debt service and the replacement reserve. This makes NOI and the going-in cap rate property-level metrics that do not change merely because the buyer chooses different financing.

## 2. Financing and DSCR

The loan is 75% of the $500,000 purchase price, or $375,000. At 6.75% with 30-year amortization, the monthly payment is $2,432.2429:

```text
Annual debt service = $2,432.2429 × 12 = $29,186.9143
Year-1 DSCR         = $43,848 ÷ $29,186.9143 = 1.5023x
```

A 1.50x DSCR means the property's NOI is approximately 1.50 times its scheduled principal and interest. It clears the approved 1.25x hurdle.

## 3. Initial equity and cash-on-cash return

```text
Down payment         = $500,000 × 25% = $125,000
Closing costs        = $500,000 × 2% = $10,000
Initial capital work                         = $20,000
Loan fees            = $375,000 × 1% = $3,750
Initial equity       = $158,750

Replacement reserve = $69,600 × 5% = $3,480
Year-1 equity CF     = $43,848 − $3,480 − $29,186.9143
                     = $11,181.0857
Cash-on-cash return  = $11,181.0857 ÷ $158,750 = 7.0432%
```

Debt does not change NOI, but it changes the investor's cash contribution, periodic distributions, and sale proceeds. It therefore changes cash-on-cash return and levered IRR.

## 4. Exit and levered return

The model grows operations through the hold and capitalizes the **next** 12 months of NOI:

```text
Forward 12-month NOI       = $58,928.0454
Gross sale value           = $58,928.0454 ÷ 6.50% = $906,585.3139
Selling costs              = $906,585.3139 × 2% = $18,131.7063
Loan payoff after month 120                         = $319,878.7464
Net sale proceeds to equity                         = $568,574.8612
```

Combining the initial $158,750 outflow, monthly investor cash flows, and net sale proceeds produces:

```text
Levered XIRR       = 20.2250%
Unlevered XIRR     = 12.6938%
Equity multiple    = 4.6581x
```

The exit is a major part of the return. A higher exit cap rate lowers estimated value because the same NOI is divided by a larger required yield.

## 5. Decision reproduction

The conclusion is `PROCEED TO DILIGENCE` because:

| Test | Result | Hurdle | Status |
|---|---:|---:|---|
| Year-1 DSCR | 1.5023x | 1.25x | Pass |
| Year-1 cash-on-cash | 7.0432% | 7.00% | Pass |
| Levered XIRR | 20.2250% | 12.00% | Pass |
| Downside minimum DSCR | 1.4379x | 1.00x | Pass |
| Workbook controls | 12 checks | All pass | Pass |

“Proceed to diligence” is not “buy.” It means the synthetic case clears the stated screening hurdles and is worth deeper lease, physical, legal, tax, insurance, financing, and market diligence.

## Reproduce it from the repository

```bash
python3 -m pytest -q
python3 -m src.underwriting --scenario Base --output outputs
python3 -m src.build_workbook
```

Expected headline values are $43,848 NOI, 1.50x DSCR, 7.04% cash-on-cash, 20.22% levered XIRR, and `PROCEED TO DILIGENCE`.

## Five-question self-check and answer key

1. **Why does leverage not affect NOI?** NOI measures property operations before financing; principal and interest are below NOI.
2. **Why does leverage affect levered IRR?** It changes the initial equity contribution, monthly debt service, loan balance, and sale proceeds available to equity.
3. **Why is the forward NOI used at exit?** A buyer pays for the income expected after acquisition, so terminal value uses the following 12 months rather than trailing income.
4. **What happens when the exit cap rate rises?** Value falls when forward NOI is unchanged because value equals NOI divided by cap rate.
5. **Why is a passing model not a final investment recommendation?** Results depend on assumptions and omit property-level diligence, taxes, legal issues, detailed leases, and uncertain future outcomes.

You are presentation-ready when you can recreate Sections 1–3 without reading the answer and explain Questions 1–5 in your own words.
