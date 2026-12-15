"""Checks for the hand-entered data.

Errors must be fixed before data is committed. Warnings are "please look": the number
may be right (digital banks do grow fast) but deserves a second glance at the PDF.

Every function returns a list of Issue objects; check_data.py prints them.
"""

import re
from dataclasses import dataclass

import pandas as pd

from scorecard import config
from scorecard.template import expected_rows

ERROR = "error"
WARNING = "warning"

PLAIN_NUMBER = re.compile(r"^-?\d+(\.\d+)?$")
QUARTER_FORMAT = re.compile(r"^(\d{4})Q([1-4])$")

YES_NO = {"yes", "no"}
ECOSYSTEM_BACKED_VALUES = {"yes", "no", "to_verify"}
ECOSYSTEM_TYPES = {"platform", "conglomerate", "bank_group", "fintech_lender"}
KINDS = {"entered", "computed"}
APPLIES_TO = {"all", "conventional", "sharia"}
DIRECTIONS = {"higher", "lower", "band", "context", "input"}
PILLARS = {"", "growth", "funding", "profitability", "efficiency", "asset_quality", "capital"}

# Warn if a balance-sheet number moves more than this between consecutive quarters.
QOQ_JUMP_LIMIT = 0.30
# Warn if our loans / deposits differs from the printed LDR by more than this many points.
LDR_TOLERANCE_POINTS = 10.0


@dataclass(frozen=True)
class Issue:
    level: str  # ERROR or WARNING
    check: str  # short name used to group messages
    message: str


def line_label(index: int, row) -> str:
    """How a row is described to the owner. Line 1 is the header, so data starts at 2
    (the same row number Google Sheets shows)."""
    return f"Line {index + 2} ({row.bank} {row.quarter} {row.metric})"


def quarter_number(quarter: str) -> int:
    """Turn "2025Q3" into a running count of quarters, so neighbours differ by 1."""
    match = QUARTER_FORMAT.match(quarter)
    if not match:
        raise ValueError(f"Not a quarter: {quarter!r}")
    return int(match.group(1)) * 4 + int(match.group(2)) - 1


def is_not_disclosed(notes: str) -> bool:
    return notes.strip().upper().startswith(config.NOT_DISCLOSED)


def explain_bad_number(value: str) -> str:
    """A plain-language hint for the most common ways a number gets mistyped."""
    if "%" in value:
        return "remove the % sign (write 4.25, not 4.25%)"
    if value.startswith("(") and value.endswith(")"):
        return "use a minus sign for negatives (write -1500, not (1500))"
    if "," in value:
        return "use a dot for decimals and no thousand separators (write 4.25 or 1234567)"
    if value.count(".") > 1:
        return "remove thousand separators (write 1234567, not 1.234.567)"
    if " " in value:
        return "remove the spaces inside the number"
    return "it must be a plain number such as 4.25 or -1500"


# ---------------------------------------------------------------- banks.csv

def check_banks(banks: pd.DataFrame) -> list[Issue]:
    issues = []
    for i, row in enumerate(banks.itertuples(index=False)):
        where = f"banks.csv line {i + 2} ({row.bank})"
        for column in ("listed", "sharia", "is_benchmark"):
            if getattr(row, column) not in YES_NO:
                issues.append(Issue(ERROR, "banks", f"{where}: {column} must be yes or no."))
        if row.ecosystem_backed not in ECOSYSTEM_BACKED_VALUES:
            issues.append(Issue(ERROR, "banks", f"{where}: ecosystem_backed must be yes, no or to_verify."))
        if row.ecosystem_type and row.ecosystem_type not in ECOSYSTEM_TYPES:
            allowed = ", ".join(sorted(ECOSYSTEM_TYPES))
            issues.append(Issue(ERROR, "banks", f"{where}: ecosystem_type must be blank or one of: {allowed}."))
        if row.ecosystem_backed == "yes" and not row.ecosystem_type:
            issues.append(Issue(ERROR, "banks", f"{where}: ecosystem-backed banks need an ecosystem_type."))
        if row.ecosystem_backed == "no" and row.ecosystem_type:
            issues.append(Issue(ERROR, "banks", f"{where}: a bank with no backer should have a blank ecosystem_type."))
        if row.ecosystem_backed == "to_verify":
            issues.append(Issue(WARNING, "banks", f"{where}: ecosystem tag still to verify. Decide yes or no."))
        if not row.ownership_source_url:
            issues.append(Issue(WARNING, "banks", f"{where}: add ownership_source_url (link to the shareholder list)."))
    duplicated = banks[banks["bank"].duplicated()]["bank"]
    for bank in duplicated:
        issues.append(Issue(ERROR, "banks", f"banks.csv: {bank} appears more than once."))
    return issues


# ---------------------------------------------------------------- metric_dictionary.csv

def check_dictionary(dictionary: pd.DataFrame) -> list[Issue]:
    issues = []
    for row in dictionary.itertuples(index=False):
        where = f"metric_dictionary.csv ({row.metric})"
        checks = [
            (row.kind in KINDS, "kind must be entered or computed"),
            (row.unit in config.ALLOWED_UNITS, f"unit must be one of {sorted(config.ALLOWED_UNITS)}"),
            (row.applies_to in APPLIES_TO, "applies_to must be all, conventional or sharia"),
            (row.direction in DIRECTIONS, f"direction must be one of {sorted(DIRECTIONS)}"),
            (row.pillar in PILLARS, "unknown pillar"),
            (row.direction != "band" or (row.band_low and row.band_high), "band metrics need band_low and band_high"),
        ]
        for ok, message in checks:
            if not ok:
                issues.append(Issue(ERROR, "dictionary", f"{where}: {message}."))
    for metric in dictionary[dictionary["metric"].duplicated()]["metric"]:
        issues.append(Issue(ERROR, "dictionary", f"metric_dictionary.csv: {metric} appears more than once."))
    return issues


# ---------------------------------------------------------------- observations.csv

def check_observations(obs: pd.DataFrame, banks: pd.DataFrame, dictionary: pd.DataFrame) -> list[Issue]:
    missing_columns = [c for c in config.OBSERVATION_COLUMNS if c not in obs.columns]
    extra_columns = [c for c in obs.columns if c not in config.OBSERVATION_COLUMNS]
    if missing_columns or extra_columns:
        return [
            Issue(
                ERROR,
                "columns",
                f"observations.csv columns are wrong. Missing: {missing_columns or 'none'}. "
                f"Unexpected: {extra_columns or 'none'}. Expected exactly: {config.OBSERVATION_COLUMNS}.",
            )
        ]

    obs = obs.apply(lambda column: column.str.strip())
    issues = []
    issues += _check_rows(obs, banks, dictionary)
    issues += _check_duplicates_and_coverage(obs, banks, dictionary)
    numbers = _numeric_values(obs)
    issues += _check_quarter_jumps(numbers, dictionary)
    issues += _check_ldr(numbers)
    return issues


def _check_rows(obs: pd.DataFrame, banks: pd.DataFrame, dictionary: pd.DataFrame) -> list[Issue]:
    issues = []
    known_banks = set(banks["bank"])
    metrics = dictionary.set_index("metric")

    for i, row in enumerate(obs.itertuples(index=False)):
        where = line_label(i, row)

        if row.bank not in known_banks:
            issues.append(Issue(ERROR, "unknown bank", f"{where}: bank {row.bank!r} is not in banks.csv."))
        if not QUARTER_FORMAT.match(row.quarter):
            issues.append(Issue(ERROR, "quarter format", f"{where}: quarter must look like 2025Q3."))

        if row.metric not in metrics.index:
            issues.append(Issue(ERROR, "unknown metric", f"{where}: metric {row.metric!r} is not in the metric dictionary."))
            continue
        info = metrics.loc[row.metric]
        if info["kind"] == "computed":
            issues.append(Issue(ERROR, "computed metric typed", f"{where}: this metric is calculated by code. Delete the row."))
        if row.unit != info["unit"]:
            issues.append(Issue(ERROR, "unit", f"{where}: unit must be {info['unit']!r}, not {row.unit!r}."))

        if row.value == "":
            continue  # not collected yet, or NOT_DISCLOSED: both fine

        if not PLAIN_NUMBER.match(row.value):
            issues.append(Issue(ERROR, "number format", f"{where}: {row.value!r} is not a plain number: {explain_bad_number(row.value)}."))
            continue
        if is_not_disclosed(row.notes):
            issues.append(Issue(ERROR, "not disclosed with value", f"{where}: notes say NOT_DISCLOSED but a value is filled in. Keep one."))
        if not row.source_url:
            issues.append(Issue(ERROR, "missing source", f"{where}: every number needs a source_url."))
        elif not row.source_url.startswith(("http://", "https://")):
            issues.append(Issue(ERROR, "bad source", f"{where}: source_url must start with https:// (copy the full link)."))
        if not row.source_page:
            issues.append(Issue(WARNING, "missing page", f"{where}: add source_page so the number can be found again."))
        if not row.reported_label:
            issues.append(Issue(WARNING, "missing label", f"{where}: add reported_label (the line name as printed)."))

        value = float(row.value)
        low, high = info["plausible_min"], info["plausible_max"]
        if (low and value < float(low)) or (high and value > float(high)):
            issues.append(
                Issue(
                    WARNING,
                    "unusual value",
                    f"{where}: {row.value} is outside the usual range {low} to {high} {info['unit']}. "
                    "Check the unit (millions of rupiah? percent?) and the digits.",
                )
            )
    return issues


def _check_duplicates_and_coverage(obs: pd.DataFrame, banks: pd.DataFrame, dictionary: pd.DataFrame) -> list[Issue]:
    issues = []
    key = ["bank", "quarter", "metric"]
    duplicated = obs[obs.duplicated(key, keep=False)]
    for (bank, quarter, metric), _ in duplicated.groupby(key):
        issues.append(Issue(ERROR, "duplicate row", f"{bank} {quarter} {metric} appears more than once. Keep one row."))

    expected = set(map(tuple, expected_rows(banks, dictionary)[key].to_numpy()))
    actual = set(map(tuple, obs[key].to_numpy()))
    for bank, quarter, metric in sorted(expected - actual):
        issues.append(Issue(ERROR, "missing row", f"Row missing: {bank} {quarter} {metric}. Was it deleted by accident?"))
    for bank, quarter, metric in sorted(actual - expected):
        issues.append(Issue(ERROR, "row out of scope", f"Unexpected row: {bank} {quarter} {metric} is outside the project scope."))
    return issues


def _numeric_values(obs: pd.DataFrame) -> pd.DataFrame:
    """Only the rows whose value is a valid plain number, with value as a float."""
    valid = obs[obs["value"].str.match(PLAIN_NUMBER) & obs["quarter"].str.match(QUARTER_FORMAT)].copy()
    valid["value"] = valid["value"].astype(float)
    return valid.drop_duplicates(["bank", "quarter", "metric"])


def _check_quarter_jumps(numbers: pd.DataFrame, dictionary: pd.DataFrame) -> list[Issue]:
    """A big jump between consecutive quarters often means a wrong line or a unit slip
    (and from 2026Q3 the report format changed, which makes this more likely)."""
    issues = []
    balance_sheet = set(dictionary[dictionary["statement"] == "balance_sheet"]["metric"])
    subset = numbers[numbers["metric"].isin(balance_sheet)].copy()
    subset["q"] = subset["quarter"].map(quarter_number)
    for (bank, metric), group in subset.groupby(["bank", "metric"]):
        group = group.sort_values("q")
        previous = None
        for row in group.itertuples(index=False):
            if previous is not None and row.q - previous.q == 1 and previous.value != 0:
                change = row.value / previous.value - 1
                if abs(change) > QOQ_JUMP_LIMIT:
                    issues.append(
                        Issue(
                            WARNING,
                            "big quarter-on-quarter jump",
                            f"{bank} {metric}: {previous.quarter} → {row.quarter} changed {change:+.0%}. "
                            "Double-check both numbers.",
                        )
                    )
            previous = row
    return issues


def _check_ldr(numbers: pd.DataFrame) -> list[Issue]:
    """Loans / deposits should be close to the LDR the bank prints. A big gap usually
    means a number was copied from the wrong line."""
    issues = []
    wide = numbers.pivot(index=["bank", "quarter"], columns="metric", values="value")
    needed = ["gross_loans", "deposits_current", "deposits_savings", "deposits_time", "ldr_pct"]
    if not all(column in wide.columns for column in needed):
        return issues
    wide = wide.dropna(subset=needed)
    for (bank, quarter), row in wide.iterrows():
        deposits = row["deposits_current"] + row["deposits_savings"] + row["deposits_time"]
        if deposits == 0:
            continue
        ours = row["gross_loans"] / deposits * 100
        if abs(ours - row["ldr_pct"]) > LDR_TOLERANCE_POINTS:
            issues.append(
                Issue(
                    WARNING,
                    "LDR cross-check",
                    f"{bank} {quarter}: loans ÷ deposits = {ours:.1f}% but the printed LDR is {row['ldr_pct']:.1f}%. "
                    "Check gross_loans and the three deposit lines.",
                )
            )
    return issues


# ---------------------------------------------------------------- progress

def progress_by_bank(obs: pd.DataFrame) -> pd.DataFrame:
    """How many rows per bank are done (a value, or marked NOT_DISCLOSED)."""
    obs = obs.apply(lambda column: column.str.strip())
    done = (obs["value"] != "") | obs["notes"].map(is_not_disclosed)
    summary = obs.assign(done=done).groupby("bank", sort=False)["done"].agg(["sum", "count"])
    summary.columns = ["done", "total"]
    summary["percent"] = (summary["done"] / summary["total"] * 100).round().astype(int)
    return summary


def run_all_checks(obs: pd.DataFrame, banks: pd.DataFrame, dictionary: pd.DataFrame) -> list[Issue]:
    return check_dictionary(dictionary) + check_banks(banks) + check_observations(obs, banks, dictionary)
