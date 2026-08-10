# Two-minute demonstration script

**0:00–0:20 — Frame the decision**

“This project is an Excel-first rental property underwriting model with an independent Python check. The included four-unit Columbus example is entirely synthetic, so the goal is to demonstrate the process, not recommend a real investment. The dashboard asks whether the deal clears explicit return and debt-coverage hurdles.”

**0:20–0:45 — Show inputs and layers**

“The workbook separates inputs, calculations, and presentation. On Assumptions I can trace purchase, loan, growth, exit, and hurdle inputs. The Rent Roll has one row per unit, while Expenses distinguishes fixed dollars from percentage expenses. Public ACS, vacancy, CPI, and mortgage data are labeled as market context only.”

**0:45–1:15 — Explain the operating model**

“Scheduled unit rents create gross potential rent. I subtract vacancy and credit loss, then add other income to get effective gross income. Operating expenses produce NOI. In the sample hand check, Year 1 NOI is $43,848 and the going-in cap rate is about 8.77%. Reserves sit below NOI but still reduce equity cash flow, which keeps the cap-rate definition clean.”

**1:15–1:35 — Explain debt and returns**

“The debt sheet amortizes the $375,000 loan monthly. At 6.75% over 30 years, payment is about $2,432.24; interest falls and principal rises over time. Year 1 DSCR is roughly 1.50x and cash-on-cash is 7.04%. IRR uses the complete dated contribution and distribution stream, including net sale proceeds; the synthetic Base result is 20.22%.”

**1:35–1:52 — Stress the exit**

“At month 120, forward NOI divided by the exit cap rate produces gross value. Selling costs and the remaining loan are deducted once. I switch to Downside to test slower rent, more vacancy, faster expense growth, and a higher exit cap rate. Minimum downside DSCR is 1.44x, so the conditional result is Proceed to Diligence.”

**1:52–2:00 — Prove and conclude**

“Finally, the Checks sheet and Python tests reconcile amortization, annual rollups, sale proceeds, and returns. A pass means the deal can proceed to diligence—not that it should automatically be purchased.”
