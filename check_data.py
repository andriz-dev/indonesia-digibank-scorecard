"""Check my data.

Run from the project folder:  python3 check_data.py

It reads data/raw/observations.csv, data/raw/banks.csv and the metric dictionary,
then prints:
  - ERRORS: must be fixed before you commit (wrong number format, missing source, ...)
  - WARNINGS: please double-check against the PDF (unusual values, big jumps, ...)
  - PROGRESS: how much of each bank you have filled in
"""

import sys
from collections import defaultdict

from scorecard import config
from scorecard.load import load_banks, load_dictionary, load_observations
from scorecard.validate import ERROR, WARNING, progress_by_bank, run_all_checks

MAX_PER_GROUP = 10


def print_group(title: str, issues) -> None:
    print(f"\n{title}: {len(issues)}")
    groups = defaultdict(list)
    for issue in issues:
        groups[issue.check].append(issue.message)
    for check, messages in groups.items():
        print(f"\n  [{check}] {len(messages)}")
        for message in messages[:MAX_PER_GROUP]:
            print(f"    - {message}")
        if len(messages) > MAX_PER_GROUP:
            print(f"    ... and {len(messages) - MAX_PER_GROUP} more of the same kind")


def main() -> int:
    print(f"Checking {config.OBSERVATIONS_PATH.relative_to(config.REPO_ROOT)} ...")
    observations = load_observations()
    issues = run_all_checks(observations, load_banks(), load_dictionary())
    errors = [i for i in issues if i.level == ERROR]
    warnings = [i for i in issues if i.level == WARNING]

    if errors:
        print_group("ERRORS (must fix before committing)", errors)
    if warnings:
        print_group("WARNINGS (please double-check)", warnings)

    if all(column in observations.columns for column in config.OBSERVATION_COLUMNS):
        print("\nPROGRESS")
        for bank, row in progress_by_bank(observations).iterrows():
            print(f"  {bank:<5} {row['done']:>4} / {row['total']:<4} filled ({row['percent']}%)")

    if errors:
        print(f"\nResult: {len(errors)} error(s). Fix them, then run this check again.")
        return 1
    print(f"\nResult: no errors ({len(warnings)} warning(s) to look at). OK to commit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
