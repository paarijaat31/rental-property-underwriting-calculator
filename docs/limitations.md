# Limitations

This calculator is an educational screening model. It helps structure a rental acquisition analysis; it is not an appraisal, investment recommendation, lender commitment, or substitute for professional due diligence.

## Data limitations

- All included property-level facts, rents, expenses, financing, and outputs are **SYNTHETIC**. They do not describe an actual address or available loan.
- ACS rent is a survey estimate for a geography, not a comparable-rent study. Margin of error, unit mix, vintage, condition, concessions, and utility inclusion can make it unsuitable for a particular building.
- The FRED/Census vacancy series is national and quarterly. A four-unit property's economic vacancy also includes collection loss and can differ sharply from the national physical-vacancy rate.
- BLS rent CPI measures price change for a sample and is not an asking-rent forecast for one submarket or lease.
- Freddie Mac PMMS is a conventional, conforming, owner-occupied one-unit benchmark. Small investment-property loans can have different rates, points, reserves, recourse, underwriting, and prepayment terms.
- Public observations become stale. Use the as-of dates in `source_log.csv`; never describe a value as current after its source has moved on.

## Modeling limitations

- Scenarios are deterministic and have no assigned probability. The output does not quantify the probability of loss.
- Growth is simplified. The model does not fully represent lease-by-lease expiration dates, renewal probability, concessions, downtime, bad-debt recovery, or unit renovation sequencing.
- Beyond initial capital work and a percentage replacement reserve, the basic implementation does not include a dated recurring capital-expenditure plan. Add known roof, mechanical, unit-turn, and renovation spending before analyzing a real property.
- NOI follows a conventional before-debt, before-tax presentation. Practices vary on treatment of reserves and certain owner expenses, so compare definitions before comparing cap rates.
- Percentage expenses move automatically with their stated base; fixed expenses follow the modeled growth assumption. Actual taxes, insurance, utilities, and repairs can move discontinuously.
- Exit value is highly sensitive to forward NOI and exit cap rate. It is not a broker opinion of value and does not model bid-ask spread or a delayed sale.
- The financing model is a basic fixed-rate amortizing loan with a payoff at disposition. It does not model variable rates, interest-only periods, lender reserves, defeasance, yield maintenance, extension tests, covenants, or refinance proceeds unless explicitly added.
- The analysis is pre-tax. It excludes depreciation, basis allocation, passive-activity rules, tax credits, depreciation recapture, income and capital-gains taxes, transfer tax variation, and cost segregation.
- It does not model partnership waterfalls, promotes, multiple investor classes, or distribution timing outside the modeled equity cash flow.
- Excel formula results can vary if a spreadsheet engine does not support or recalculate all functions. Recalculate and review the checks sheet.

## Decision risks outside the model

A real acquisition also requires review of leases and tenant ledgers, trailing operating statements, bank deposits, rent comparables, physical condition and environmental reports, title, survey, zoning, permits, code compliance, insurance, property tax reassessment, utility responsibility, vendor contracts, litigation, crime/flood/fire risk, lender documents, and legal and tax advice.

## Appropriate use

Use the calculator to organize assumptions, reveal sensitivities, and create questions for diligence. Replace every synthetic property input, attach support to material assumptions, obtain a real financing quote, and require all model checks to pass. A hurdle-clearing result means “continue investigating,” not “buy.”
