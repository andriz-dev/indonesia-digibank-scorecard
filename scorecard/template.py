"""Build the list of rows observations.csv should contain, and the blank template.

Run `python3 -m scorecard.template` once to create data/raw/observations.csv.
It refuses to overwrite an existing file, so typed data can never be wiped.
"""

import sys

import pandas as pd

from scorecard import config
from scorecard.load import load_banks, load_dictionary


def metric_applies(applies_to: str, is_sharia: bool) -> bool:
    """Does a metric's `applies_to` value ("all", "conventional", "sharia") fit this bank?"""
    if applies_to == "all":
        return True
    if applies_to == "sharia":
        return is_sharia
    if applies_to == "conventional":
        return not is_sharia
    raise ValueError(f"Unknown applies_to value: {applies_to!r}")


def expected_rows(banks: pd.DataFrame, dictionary: pd.DataFrame) -> pd.DataFrame:
    """Every (bank, quarter, metric, unit) row the hand-entered file should have.

    Order: by bank (as listed in banks.csv), then baseline quarter, then each quarter,
    then metrics in dictionary order. Each bank-quarter block follows the order of the
    report itself (balance sheet, income statement, ratios, investor deck).
    """
    entered = dictionary[dictionary["kind"] == "entered"]
    rows = []
    for bank in banks.itertuples(index=False):
        is_sharia = bank.sharia == "yes"
        bank_metrics = [
            m for m in entered.itertuples(index=False) if metric_applies(m.applies_to, is_sharia)
        ]
        for m in bank_metrics:
            if m.metric in config.BASELINE_METRICS:
                rows.append((bank.bank, config.BASELINE_QUARTER, m.metric, m.unit))
        for quarter in config.QUARTERS:
            for m in bank_metrics:
                rows.append((bank.bank, quarter, m.metric, m.unit))
    return pd.DataFrame(rows, columns=["bank", "quarter", "metric", "unit"])


def blank_template(banks: pd.DataFrame, dictionary: pd.DataFrame) -> pd.DataFrame:
    """The expected rows with every column of observations.csv, all other cells empty."""
    template = expected_rows(banks, dictionary)
    for column in config.OBSERVATION_COLUMNS:
        if column not in template.columns:
            template[column] = ""
    return template[config.OBSERVATION_COLUMNS]


def main() -> int:
    path = config.OBSERVATIONS_PATH
    if path.exists():
        print(f"Not created: {path} already exists. Delete it first only if it holds no data.")
        return 1
    template = blank_template(load_banks(), load_dictionary())
    template.to_csv(path, index=False)
    print(f"Created {path} with {len(template)} rows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
