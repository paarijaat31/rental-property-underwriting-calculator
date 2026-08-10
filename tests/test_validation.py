import shutil

import pytest

from src.data_loader import load_case
from src.validators import ValidationError


def _sample_copy(tmp_path):
    target = tmp_path / "sample"
    shutil.copytree("data/sample", target)
    return target


def test_missing_required_file_has_meaningful_message(tmp_path):
    with pytest.raises(ValidationError, match="Required input file was not found"):
        load_case(tmp_path)


def test_unknown_scenario_lists_available_options():
    with pytest.raises(ValidationError, match="Available scenarios"):
        load_case("data/sample", "Severe")


def test_scenario_matching_is_case_insensitive():
    assert load_case("data/sample", "base")["scenario"]["scenario"] == "Base"


def test_duplicate_unit_ids_are_rejected(tmp_path):
    directory = _sample_copy(tmp_path)
    path = directory / "rent_roll.csv"
    text = path.read_text()
    path.write_text(text.replace("Unit 2,2,1500", "Unit 1,2,1500"))
    with pytest.raises(ValidationError, match="duplicate"):
        load_case(directory)


def test_blank_rent_is_rejected_with_row_number(tmp_path):
    directory = _sample_copy(tmp_path)
    path = directory / "rent_roll.csv"
    text = path.read_text().replace("Unit 1,2,1500", "Unit 1,2,")
    path.write_text(text)
    with pytest.raises(ValidationError, match="Rent roll row 2.*monthly_rent"):
        load_case(directory)


def test_zero_exit_cap_is_rejected(tmp_path):
    directory = _sample_copy(tmp_path)
    path = directory / "scenarios.csv"
    path.write_text(path.read_text().replace("Base,0.05,0.03,0.03,0.065", "Base,0.05,0.03,0.03,0"))
    with pytest.raises(ValidationError, match="Exit cap rate must be greater than zero"):
        load_case(directory)


def test_vacancy_above_100_percent_is_rejected(tmp_path):
    directory = _sample_copy(tmp_path)
    path = directory / "scenarios.csv"
    path.write_text(path.read_text().replace("Base,0.05,0.03,0.03,0.065", "Base,1.2,0.03,0.03,0.065"))
    with pytest.raises(ValidationError, match="Vacancy rate"):
        load_case(directory)


def test_loan_maturing_before_sale_requires_refinance_assumption(tmp_path):
    directory = _sample_copy(tmp_path)
    path = directory / "financing.csv"
    path.write_text(path.read_text().replace(",30,10,", ",30,5,"))
    with pytest.raises(ValidationError, match="Loan term ends before sale"):
        load_case(directory)
