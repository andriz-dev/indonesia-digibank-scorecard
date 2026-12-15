"""Project scope and file locations, kept in one place so every module agrees."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

OBSERVATIONS_PATH = REPO_ROOT / "data" / "raw" / "observations.csv"
BANKS_PATH = REPO_ROOT / "data" / "raw" / "banks.csv"
DICTIONARY_PATH = REPO_ROOT / "data" / "reference" / "metric_dictionary.csv"

# The five quarters the scorecard covers, oldest first.
QUARTERS = ["2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]

# December 2024 balances, needed only to compute average balances for 2025 quarters.
BASELINE_QUARTER = "2024Q4"
BASELINE_METRICS = [
    "total_assets",
    "gross_loans",
    "deposits_current",
    "deposits_savings",
    "deposits_time",
]

# Column order of observations.csv.
OBSERVATION_COLUMNS = [
    "bank",
    "quarter",
    "metric",
    "value",
    "unit",
    "source_url",
    "source_page",
    "reported_label",
    "notes",
]

ALLOWED_UNITS = {"idr_mn", "pct", "count_mn"}

# Writing this at the start of `notes` means "the bank does not report this number".
NOT_DISCLOSED = "NOT_DISCLOSED"
