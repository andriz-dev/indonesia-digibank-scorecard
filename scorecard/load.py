"""Read the project's CSV files.

Everything is read as text on purpose: the data checker needs to see exactly what was
typed (for example "4,25" or "4.25%") before anything is converted to a number.
"""

from pathlib import Path

import pandas as pd

from scorecard import config


def read_text_csv(path: Path) -> pd.DataFrame:
    """Read a CSV keeping every cell as text, with empty cells as "" (never NaN)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def load_banks(path: Path = config.BANKS_PATH) -> pd.DataFrame:
    return read_text_csv(path)


def load_dictionary(path: Path = config.DICTIONARY_PATH) -> pd.DataFrame:
    return read_text_csv(path)


def load_observations(path: Path = config.OBSERVATIONS_PATH) -> pd.DataFrame:
    return read_text_csv(path)
