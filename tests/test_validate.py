"""Tests for the data checker: it must catch the common data-entry mistakes."""

import pandas as pd
import pytest

from scorecard import config
from scorecard.load import load_banks, load_dictionary, load_observations
from scorecard.template import blank_template
from scorecard.validate import (
    ERROR,
    WARNING,
    check_banks,
    check_dictionary,
    check_observations,
    explain_bad_number,
    progress_by_bank,
    quarter_number,
    run_all_checks,
)

URL = "https://example.com/report.pdf"


@pytest.fixture
def banks():
    return load_banks()


@pytest.fixture
def dictionary():
    return load_dictionary()


@pytest.fixture
def blank(banks, dictionary):
    return blank_template(banks, dictionary)


def fill(obs, bank, quarter, metric, value, **extra):
    """Fill one row like the owner would: value plus source details."""
    obs = obs.copy()
    mask = (obs["bank"] == bank) & (obs["quarter"] == quarter) & (obs["metric"] == metric)
    assert mask.sum() == 1, f"row not found: {bank} {quarter} {metric}"
    cells = {"value": value, "source_url": URL, "source_page": "3", "reported_label": "label"}
    cells.update(extra)
    for column, cell in cells.items():
        obs.loc[mask, column] = cell
    return obs


def checks_found(issues, level=None):
    return {i.check for i in issues if level is None or i.level == level}


# ---------------------------------------------------------------- the real files

def test_committed_files_have_no_errors():
    issues = run_all_checks(load_observations(), load_banks(), load_dictionary())
    errors = [i.message for i in issues if i.level == ERROR]
    assert errors == []


def test_blank_template_has_no_issues(blank, banks, dictionary):
    assert check_observations(blank, banks, dictionary) == []


# ---------------------------------------------------------------- number format

@pytest.mark.parametrize("typed", ["4,25", "4.25%", "1.234.567", "(1500)", "12 500", "abc", "1e6"])
def test_badly_typed_numbers_are_errors(blank, banks, dictionary, typed):
    obs = fill(blank, "ARTO", "2026Q3", "roa_pct", typed)
    issues = check_observations(obs, banks, dictionary)
    assert "number format" in checks_found(issues, ERROR)


@pytest.mark.parametrize("typed", ["4.25", "-1500", "0", "1234567"])
def test_plain_numbers_are_accepted(blank, banks, dictionary, typed):
    obs = fill(blank, "ARTO", "2026Q3", "net_profit_ytd", typed)
    issues = check_observations(obs, banks, dictionary)
    assert "number format" not in checks_found(issues)


def test_hints_are_specific():
    assert "% sign" in explain_bad_number("4.25%")
    assert "minus sign" in explain_bad_number("(1500)")
    assert "dot for decimals" in explain_bad_number("4,25")
    assert "thousand separators" in explain_bad_number("1.234.567")


def test_spaces_around_a_value_are_ignored(blank, banks, dictionary):
    obs = fill(blank, "ARTO", "2026Q3", "roa_pct", " 4.25 ")
    assert check_observations(obs, banks, dictionary) == []


# ---------------------------------------------------------------- sources and notes

def test_value_without_source_url_is_an_error(blank, banks, dictionary):
    obs = fill(blank, "ARTO", "2026Q3", "roa_pct", "1.2", source_url="")
    assert "missing source" in checks_found(check_observations(obs, banks, dictionary), ERROR)


def test_source_url_must_be_a_link(blank, banks, dictionary):
    obs = fill(blank, "ARTO", "2026Q3", "roa_pct", "1.2", source_url="www.bank.co.id/report.pdf")
    assert "bad source" in checks_found(check_observations(obs, banks, dictionary), ERROR)


def test_missing_page_and_label_are_warnings(blank, banks, dictionary):
    obs = fill(blank, "ARTO", "2026Q3", "roa_pct", "1.2", source_page="", reported_label="")
    found = checks_found(check_observations(obs, banks, dictionary), WARNING)
    assert {"missing page", "missing label"} <= found


def test_not_disclosed_without_value_is_fine(blank, banks, dictionary):
    obs = fill(blank, "ARTO", "2026Q3", "cir_pct", "", notes="NOT_DISCLOSED in ratios table")
    assert check_observations(obs, banks, dictionary) == []


def test_not_disclosed_with_value_is_an_error(blank, banks, dictionary):
    obs = fill(blank, "ARTO", "2026Q3", "cir_pct", "45", notes="NOT_DISCLOSED")
    assert "not disclosed with value" in checks_found(check_observations(obs, banks, dictionary), ERROR)


# ---------------------------------------------------------------- names, units, rows

def test_wrong_unit_is_an_error(blank, banks, dictionary):
    obs = blank.copy()
    obs.loc[obs["metric"] == "roa_pct", "unit"] = "idr_mn"
    assert "unit" in checks_found(check_observations(obs, banks, dictionary), ERROR)


def test_unknown_bank_quarter_and_metric_are_errors(blank, banks, dictionary):
    extra = pd.DataFrame(
        [
            ["BBCA", "2026Q3", "roa_pct", "", "pct", "", "", "", ""],
            ["ARTO", "Q3 2026", "roa_pct", "", "pct", "", "", "", ""],
            ["ARTO", "2026Q3", "return_on_assets", "", "pct", "", "", "", ""],
        ],
        columns=config.OBSERVATION_COLUMNS,
    )
    obs = pd.concat([blank, extra], ignore_index=True)
    found = checks_found(check_observations(obs, banks, dictionary), ERROR)
    assert {"unknown bank", "quarter format", "unknown metric", "row out of scope"} <= found


def test_typing_a_computed_metric_is_an_error(blank, banks, dictionary):
    extra = pd.DataFrame([["ARTO", "2026Q3", "casa_ratio", "", "pct", "", "", "", ""]], columns=config.OBSERVATION_COLUMNS)
    obs = pd.concat([blank, extra], ignore_index=True)
    assert "computed metric typed" in checks_found(check_observations(obs, banks, dictionary), ERROR)


def test_duplicate_and_missing_rows_are_errors(blank, banks, dictionary):
    duplicated = pd.concat([blank, blank.iloc[[0]]], ignore_index=True)
    assert "duplicate row" in checks_found(check_observations(duplicated, banks, dictionary), ERROR)
    missing = blank.drop(index=5)
    assert "missing row" in checks_found(check_observations(missing, banks, dictionary), ERROR)


def test_sorted_rows_are_fine(blank, banks, dictionary):
    shuffled = blank.sort_values(["metric", "quarter"]).reset_index(drop=True)
    assert check_observations(shuffled, banks, dictionary) == []


def test_wrong_columns_are_one_clear_error(blank, banks, dictionary):
    issues = check_observations(blank.drop(columns=["source_page"]), banks, dictionary)
    assert [i.check for i in issues] == ["columns"]


# ---------------------------------------------------------------- sanity warnings

def test_percent_typed_as_decimal_is_flagged(blank, banks, dictionary):
    # CAR of 25% typed as 0.25 falls below the plausible minimum of 8.
    obs = fill(blank, "ARTO", "2026Q3", "car_pct", "0.25")
    assert "unusual value" in checks_found(check_observations(obs, banks, dictionary), WARNING)


def test_billions_instead_of_millions_is_flagged(blank, banks, dictionary):
    # Rp 30 trillion of assets typed in billions (30000) instead of millions (30000000).
    obs = fill(blank, "ARTO", "2026Q3", "total_assets", "30000")
    assert "unusual value" in checks_found(check_observations(obs, banks, dictionary), WARNING)


def test_big_quarter_jump_is_flagged_only_for_neighbouring_quarters(blank, banks, dictionary):
    obs = fill(blank, "ARTO", "2026Q1", "gross_loans", "1000000")
    obs = fill(obs, "ARTO", "2026Q2", "gross_loans", "1400000")  # +40% in one quarter
    assert "big quarter-on-quarter jump" in checks_found(check_observations(obs, banks, dictionary))

    # 2024Q4 -> 2025Q3 are not neighbours, so no jump warning even at +40%.
    obs = fill(blank, "ARTO", "2024Q4", "gross_loans", "1000000")
    obs = fill(obs, "ARTO", "2025Q3", "gross_loans", "1400000")
    assert "big quarter-on-quarter jump" not in checks_found(check_observations(obs, banks, dictionary))


def test_ldr_cross_check(blank, banks, dictionary):
    # Loans 900, deposits 200 + 500 + 300 = 1000, so our LDR = 90%.
    obs = blank
    for metric, value in [("gross_loans", "900"), ("deposits_current", "200"),
                          ("deposits_savings", "500"), ("deposits_time", "300")]:
        obs = fill(obs, "AMAR", "2026Q3", metric, value)
    agrees = fill(obs, "AMAR", "2026Q3", "ldr_pct", "92.5")
    assert "LDR cross-check" not in checks_found(check_observations(agrees, banks, dictionary))
    disagrees = fill(obs, "AMAR", "2026Q3", "ldr_pct", "65")
    assert "LDR cross-check" in checks_found(check_observations(disagrees, banks, dictionary), WARNING)


# ---------------------------------------------------------------- banks and dictionary

def test_bank_tag_rules():
    banks = pd.DataFrame(
        [
            ["TEST_A", "A", "yes", "no", "yes", "", "", "no", "https://x", ""],  # yes needs a type
            ["TEST_B", "B", "yes", "no", "no", "platform", "", "no", "https://x", ""],  # no must be blank
            ["TEST_C", "C", "maybe", "no", "perhaps", "bank", "", "no", "https://x", ""],
        ],
        columns=["bank", "name", "listed", "sharia", "ecosystem_backed", "ecosystem_type",
                 "ecosystem_partner", "is_benchmark", "ownership_source_url", "notes"],
    )
    messages = " ".join(i.message for i in check_banks(banks) if i.level == ERROR)
    assert "TEST_A" in messages and "need an ecosystem_type" in messages
    assert "TEST_B" in messages and "blank ecosystem_type" in messages
    assert "listed must be yes or no" in messages
    assert "ecosystem_backed must be" in messages
    assert "ecosystem_type must be blank or one of" in messages


def test_real_dictionary_is_valid(dictionary):
    assert check_dictionary(dictionary) == []


def test_dictionary_counts(dictionary):
    entered = dictionary[dictionary["kind"] == "entered"]
    assert len(entered) == 22
    scored = dictionary[dictionary["direction"].isin(["higher", "lower", "band"])]
    assert set(scored["pillar"]) == {"growth", "funding", "profitability", "efficiency", "asset_quality", "capital"}


# ---------------------------------------------------------------- helpers

def test_quarter_number_neighbours():
    assert quarter_number("2026Q1") - quarter_number("2025Q4") == 1
    assert quarter_number("2025Q3") - quarter_number("2024Q4") == 3


def test_progress_by_bank(blank):
    obs = fill(blank, "ARTO", "2026Q3", "roa_pct", "1.2")
    obs = fill(obs, "ARTO", "2026Q3", "cir_pct", "", notes="NOT_DISCLOSED")
    progress = progress_by_bank(obs)
    assert progress.loc["ARTO", "done"] == 2
    assert progress.loc["ARTO", "total"] == 110  # 21 metrics x 5 quarters + 5 baseline rows
    assert progress.loc["AMAR", "done"] == 0
