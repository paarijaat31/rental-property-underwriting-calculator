# Contributing

Contributions should improve the underwriting logic, auditability, tests, or decision usefulness. Cosmetic changes should not obscure formulas or add charts without a decision purpose.

## Workflow

1. Open an issue that states the business question, expected behavior, and acceptance checks.
2. Create a focused branch such as `feature/debt-amortization` or `fix/irr-timing`.
3. Keep commits small and descriptive; do not create empty activity-only commits.
4. Add or update tests for every calculation or validation change.
5. Run `python -m pytest -q` and rebuild the workbook.
6. Open a pull request linked to the issue. Include the changed formulas, test result, workbook checks, and any assumption or limitation changes.

## Review checklist

- [ ] Property, market, financing, and exit assumptions remain explicit.
- [ ] Raw data, transformations, model calculations, and presentation remain separated.
- [ ] No property-level claim is attributed to a broad public benchmark.
- [ ] Units and timing are labeled and consistent.
- [ ] New hardcoded business assumptions live in input/configuration fields, not formulas.
- [ ] Relevant automated tests and visible workbook checks pass.
- [ ] Documentation and source as-of dates are updated.

Meaningful issues, commits, pull requests, and reviews create a useful project history. An independent review must come from another contributor; do not fabricate reviews or empty commits for contribution counts.
