"""Tests for the blank template: right rows, right count, nothing duplicated."""

import pandas as pd
import pytest

from scorecard import config
from scorecard.load import load_banks, load_dictionary, load_observations
from scorecard.template import blank_template, expected_rows, metric_applies


def test_metric_applies():
    assert metric_applies("all", is_sharia=True)
    assert metric_applies("all", is_sharia=False)
    assert metric_applies("sharia", is_sharia=True)
    assert not metric_applies("sharia", is_sharia=False)
    assert metric_applies("conventional", is_sharia=False)
    assert not metric_applies("conventional", is_sharia=True)
    with pytest.raises(ValueError):
        metric_applies("everyone", is_sharia=False)


def test_tiny_example_row_count():
    # 1 conventional + 1 sharia bank; 3 entered metrics: one for all, one per bank type.
    banks = pd.DataFrame({"bank": ["TEST_A", "TEST_B"], "sharia": ["no", "yes"]})
    dictionary = pd.DataFrame(
        {
            "metric": ["gross_loans", "nim_pct", "nom_pct", "casa_ratio"],
            "kind": ["entered", "entered", "entered", "computed"],
            "applies_to": ["all", "conventional", "sharia", "all"],
            "unit": ["idr_mn", "pct", "pct", "pct"],
        }
    )
    rows = expected_rows(banks, dictionary)
    # Per bank: 2 metrics x 5 quarters + 1 baseline row (gross_loans) = 11. Two banks = 22.
    assert len(rows) == 22
    assert "casa_ratio" not in set(rows["metric"])  # computed metrics are never typed
    assert set(rows[rows["bank"] == "TEST_A"]["metric"]) == {"gross_loans", "nim_pct"}
    assert set(rows[rows["bank"] == "TEST_B"]["metric"]) == {"gross_loans", "nom_pct"}
    baseline = rows[rows["quarter"] == config.BASELINE_QUARTER]
    assert set(baseline["metric"]) == {"gross_loans"}


def test_real_template_has_880_rows():
    # 8 banks x 5 quarters x 21 metrics = 840, plus 8 banks x 5 baseline metrics = 40.
    rows = expected_rows(load_banks(), load_dictionary())
    assert len(rows) == 880
    assert not rows.duplicated(["bank", "quarter", "metric"]).any()


def test_committed_file_has_exactly_the_expected_rows():
    observations = load_observations()
    assert list(observations.columns) == config.OBSERVATION_COLUMNS
    expected = blank_template(load_banks(), load_dictionary())
    key = ["bank", "quarter", "metric", "unit"]
    # Order-insensitive: sorting rows in Google Sheets must not break this test.
    def as_sorted(df):
        return df[key].sort_values(key).reset_index(drop=True)

    assert as_sorted(observations).equals(as_sorted(expected))
