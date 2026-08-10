import pytest

from src.data_loader import load_case
from src.underwriting import portfolio_conclusion, run_all_scenarios, run_underwriting


@pytest.fixture
def base_result():
    return run_underwriting(load_case("data/sample", "Base"))


def test_base_year_one_noi_matches_hand_worked_example(base_result):
    # GPR 72,000 - vacancy 3,600 + other income 1,200 = EGI 69,600.
    # NOI expenses: fixed 16,800 + management 5,472 + repairs 3,480.
    assert base_result.metrics["year_1_gross_potential_rent"] == pytest.approx(72_000)
    assert base_result.metrics["year_1_effective_gross_income"] == pytest.approx(69_600)
    assert base_result.metrics["year_1_noi"] == pytest.approx(43_848)
    assert base_result.metrics["going_in_cap_rate"] == pytest.approx(0.087696)


def test_monthly_schedule_has_120_rows_and_annual_step_up(base_result):
    assert len(base_result.monthly_cash_flow) == 120
    assert base_result.monthly_cash_flow[0]["gross_potential_rent"] == pytest.approx(6_000)
    assert base_result.monthly_cash_flow[11]["gross_potential_rent"] == pytest.approx(6_000)
    assert base_result.monthly_cash_flow[12]["gross_potential_rent"] == pytest.approx(6_180)


def test_forward_noi_uses_months_after_sale(base_result):
    case = load_case("data/sample", "Base")
    # Months 121-132 share annual step 10 under the annual step convention.
    rent_factor = 1.03 ** 10
    gpr = 6_000 * rent_factor
    other_income = 100 * rent_factor
    collected = gpr * 0.95
    egi = collected + other_income
    fixed = 16_800 / 12 * (1.03 ** 10)
    monthly_noi = egi - fixed - collected * 0.08 - egi * 0.05
    assert base_result.metrics["exit_forward_12_month_noi"] == pytest.approx(monthly_noi * 12)


def test_sale_cash_flow_and_debt_payoff_are_only_in_final_month(base_result):
    assert all(row["gross_sale_price"] == 0 for row in base_result.monthly_cash_flow[:-1])
    final = base_result.monthly_cash_flow[-1]
    assert final["loan_payoff"] == pytest.approx(final["ending_loan_balance"])
    assert final["levered_sale_proceeds"] == pytest.approx(
        final["gross_sale_price"] - final["selling_costs"] - final["loan_payoff"]
    )


def test_cash_on_cash_excludes_sale_proceeds_even_for_one_year_hold():
    case = load_case("data/sample", "Base")
    case["property"]["analysis_months"] = 12
    case["property"]["sale_month"] = 12
    result = run_underwriting(case)
    expected = sum(row["levered_cash_flow_before_sale"] for row in result.monthly_cash_flow)
    assert result.metrics["year_1_pre_tax_equity_cash_flow"] == pytest.approx(expected)
    assert result.metrics["year_1_cash_on_cash_return"] == pytest.approx(expected / result.metrics["initial_equity"])


def test_all_visible_model_checks_pass(base_result):
    assert {check["status"] for check in base_result.checks} == {"PASS"}


def test_irr_reprices_cash_flows_to_zero_npv(base_result):
    from src.returns import xnpv

    cash_flows = [-base_result.metrics["initial_equity"]] + [
        row["levered_cash_flow"] for row in base_result.monthly_cash_flow
    ]
    dates = [base_result.assumptions["property"]["acquisition_date"]] + [
        row["date"] for row in base_result.monthly_cash_flow
    ]
    assert xnpv(base_result.metrics["levered_irr"], cash_flows, dates) == pytest.approx(0, abs=1e-4)


def test_cash_purchase_has_no_dscr_and_no_debt_service():
    case = load_case("data/sample", "Base")
    case["financing"]["ltv"] = 0.0
    result = run_underwriting(case)
    assert result.metrics["year_1_dscr"] is None
    assert result.metrics["loan_payoff"] == 0
    assert all(row["scheduled_debt_service"] == 0 for row in result.monthly_cash_flow)


def test_sale_below_loan_payoff_is_reported_without_crashing_model():
    case = load_case("data/sample", "Base")
    case["scenario"]["exit_cap_rate"] = 0.50
    result = run_underwriting(case)
    assert result.metrics["net_sale_proceeds_to_equity"] < 0
    assert result.metrics["levered_irr"] is None
    assert any("Levered IRR is not available" in message for message in result.messages)
    assert result.metrics["meets_current_scenario_hurdles"] is False


def test_scenario_ordering_is_decision_relevant():
    results = run_all_scenarios("data/sample")
    assert results["Downside"].metrics["levered_irr"] < results["Base"].metrics["levered_irr"]
    assert results["Base"].metrics["levered_irr"] < results["Upside"].metrics["levered_irr"]
    assert portfolio_conclusion(results) in {"PROCEED TO DILIGENCE", "RENEGOTIATE / REVIEW ASSUMPTIONS"}
