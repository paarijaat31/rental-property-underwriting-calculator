# Five interview questions and answer guidance

## 1. How do cap rate, cash-on-cash return, and IRR differ?

A strong answer separates the time horizon and financing treatment. Cap rate is Year 1 NOI divided by price and ignores leverage. Cash-on-cash is Year 1 pre-tax equity cash flow divided by initial cash invested, so debt service and reserves matter. IRR uses the full timing of contributions and distributions, including sale proceeds. Add that IRR should be paired with equity multiple because IRR can favor earlier cash flows.

## 2. Why is replacement reserve below NOI in this model?

NOI is designed to compare property operations before financing, capital structure, and major capital items. A replacement reserve is economically important and reduces investor cash flow, but keeping it below NOI preserves a conventional cap-rate numerator. Definitions vary, so the model must disclose this treatment before comparing results with a broker or lender model.

## 3. How does the exit cap rate affect value and IRR?

Exit value equals forward NOI divided by exit cap rate. Holding NOI constant, a higher cap rate lowers sale value, equity proceeds, and usually IRR. The exit assumption can dominate a long-term return, so the model uses forward NOI, applies selling costs, deducts debt once, and stresses the exit cap upward in the downside case.

## 4. What does DSCR tell you that IRR does not?

DSCR measures the property's ability to cover scheduled principal and interest from NOI in a period. A deal can show a high projected IRR because of optimistic appreciation yet have weak near-term debt coverage and default risk. Explain the 1.25x base hurdle, 1.00x downside floor, and why lender covenant definitions may differ from the model's definition.

## 5. How did you validate the model and what would you investigate next?

Mention three layers: hand-worked Year 1 NOI and first-month loan payment; Python tests for standard and edge cases; and visible workbook reconciliations from monthly to annual cash flow, debt roll-forward, and sale proceeds. Then be candid: the property data is synthetic. For a real deal, validate leases, collections, expenses, physical condition, taxes, insurance, rent comps, and lender terms before relying on the conclusion.
