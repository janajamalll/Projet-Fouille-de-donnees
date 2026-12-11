from pathlib import Path

import pandas as pd
import pytest

from src.clothing_pipeline.ingest import (
    load_frozen,
    load_live,
    load_simulation,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def test_load_frozen():
    datasets = load_frozen(DATA_DIR)

    assert len(datasets) == 4
    assert sum(len(df) for df in datasets.values()) == 6079
    assert all(len(df.columns) == 12 for df in datasets.values())


def test_load_simulation():
    datasets = load_simulation(DATA_DIR, 1)

    assert len(datasets) == 4
    assert sum(len(df) for df in datasets.values()) == 867


def test_simulation_preserves_data():
    original = load_frozen(DATA_DIR)
    batches = [load_simulation(DATA_DIR, i) for i in range(1, 8)]

    for name, df in original.items():
        combined = pd.concat(
            [batch[name] for batch in batches],
            ignore_index=True,
        )
        pd.testing.assert_frame_equal(combined, df)


def test_invalid_batch():
    with pytest.raises(ValueError):
        load_simulation(DATA_DIR, 0)

    with pytest.raises(ValueError):
        load_simulation(DATA_DIR, 8)


def test_live_disabled():
    with pytest.raises(RuntimeError, match="Live scraping is disabled"):
        load_live(DATA_DIR)
