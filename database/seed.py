"""Reload the normalized database from validated analytics output."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from src.utils.common import ROOT, config
from src.database.store import load

if __name__ == "__main__":
    load(pd.read_parquet(ROOT / "data/processed/analytics.parquet"), config())
