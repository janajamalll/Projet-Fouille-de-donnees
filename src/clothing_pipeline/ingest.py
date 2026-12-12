"""Retrieve clothing data from frozen files or live scraping."""

from datetime import date
from pathlib import Path

import pandas as pd

from src.clothing_pipeline.config import load_config
from src.clothing_pipeline.scraping import (
    scrape_bonprix,
    scrape_ca,
    scrape_pimkie,
    scrape_promod,
)


def load_frozen(data_dir: Path) -> dict[str, pd.DataFrame]:
    """Load the four saved datasets without internet."""
    config = load_config()
    frozen_dir = Path(data_dir) / "frozen" / config["pipeline"]["frozen_date"]

    return {
        "C&A": pd.read_csv(frozen_dir / config["paths"]["ca"]),
        "Bonprix": pd.read_csv(frozen_dir / config["paths"]["bonprix"]),
        "Promod": pd.read_csv(frozen_dir / config["paths"]["promod"]),
        "Pimkie": pd.read_csv(frozen_dir / config["paths"]["pimkie"]),
    }


def load_live(data_dir: Path) -> dict[str, pd.DataFrame]:
    """Collect fresh data and save the raw datasets."""
    config = load_config()

    if not config["pipeline"]["live_enabled"]:
        raise RuntimeError("Live scraping is disabled due to website restrictions.")

    categories = config["scraping"]["selected_categories"]
    urls = config["category_urls"]

    datasets = {
        "C&A": scrape_ca(categories, urls, config["ca_ipim_ids"]),
        "Bonprix": scrape_bonprix(categories, urls, config["bonprix_category_ids"]),
        "Promod": scrape_promod(categories, urls),
        "Pimkie": scrape_pimkie(categories, urls),
    }

    raw_dir = Path(data_dir) / "raw" / date.today().isoformat()
    raw_dir.mkdir(parents=True, exist_ok=True)

    for name, df in datasets.items():
        if df.empty:
            raise ValueError(f"No data collected for {name}")

        filename = config["paths"][
            {"C&A": "ca", "Bonprix": "bonprix", "Promod": "promod", "Pimkie": "pimkie"}[name]
        ]
        df.to_csv(raw_dir / filename, index=False)

    return datasets


def load_simulation(data_dir: Path, batch: int) -> dict[str, pd.DataFrame]:
    """Simulate a collection using a portion of the frozen data."""
    config = load_config()
    n_batches = config["pipeline"]["simulation_batches"]

    if not 1 <= batch <= n_batches:
        raise ValueError(f"Batch must be between 1 and {n_batches}")

    datasets = load_frozen(data_dir)
    result = {}

    for name, df in datasets.items():
        start = (batch - 1) * len(df) // n_batches
        end = batch * len(df) // n_batches

        result[name] = df.iloc[start:end].copy()

    return result
