"""Tests for the automatic simulated refresh."""

import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

from src.clothing_pipeline.refresh import refresh


@pytest.fixture
def data_dir(tmp_path):
    shutil.copytree(
        Path("data/frozen"),
        tmp_path / "frozen",
    )
    return tmp_path


def test_first_refresh(data_dir):
    refresh(data_dir)

    state_path = data_dir / "processed" / "refresh_state.json"
    output_path = data_dir / "processed" / "clothing_products.parquet"

    state = json.loads(state_path.read_text(encoding="utf-8"))

    assert state["last_batch"] == 1
    assert len(pd.read_parquet(output_path)) == 867


def test_same_day_refresh(data_dir):
    refresh(data_dir)

    state_path = data_dir / "processed" / "refresh_state.json"
    output_path = data_dir / "processed" / "clothing_products.parquet"

    state_before = state_path.read_bytes()
    data_before = output_path.read_bytes()

    refresh(data_dir)

    assert state_path.read_bytes() == state_before
    assert output_path.read_bytes() == data_before


def test_next_day_refresh(data_dir):
    refresh(data_dir)

    state_path = data_dir / "processed" / "refresh_state.json"

    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["last_refresh"] = (datetime.now(UTC) - timedelta(days=1)).isoformat()

    state_path.write_text(json.dumps(state), encoding="utf-8")

    refresh(data_dir)

    state = json.loads(state_path.read_text(encoding="utf-8"))
    df = pd.read_parquet(data_dir / "processed" / "clothing_products.parquet")

    assert state["last_batch"] == 2
    assert len(df) == 1736


def test_all_batches_completed(data_dir):
    refresh(data_dir)

    state_path = data_dir / "processed" / "refresh_state.json"
    output_path = data_dir / "processed" / "clothing_products.parquet"

    for _ in range(6):
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["last_refresh"] = (datetime.now(UTC) - timedelta(days=1)).isoformat()

        state_path.write_text(json.dumps(state), encoding="utf-8")
        refresh(data_dir)

    state_before = state_path.read_bytes()
    data_before = output_path.read_bytes()

    refresh(data_dir)

    state = json.loads(state_path.read_text(encoding="utf-8"))

    assert state["last_batch"] == 7
    assert len(pd.read_parquet(output_path)) == 6077
    assert state_path.read_bytes() == state_before
    assert output_path.read_bytes() == data_before


def test_failed_refresh(data_dir, monkeypatch):
    refresh(data_dir)

    state_path = data_dir / "processed" / "refresh_state.json"

    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["last_refresh"] = (datetime.now(UTC) - timedelta(days=1)).isoformat()

    state_path.write_text(json.dumps(state), encoding="utf-8")

    state_before = state_path.read_bytes()

    def fail_pipeline(*args, **kwargs):
        raise RuntimeError("Pipeline failed")

    monkeypatch.setattr(
        "src.clothing_pipeline.refresh.run",
        fail_pipeline,
    )

    with pytest.raises(RuntimeError, match="Pipeline failed"):
        refresh(data_dir)

    assert state_path.read_bytes() == state_before


def test_missing_state_file(data_dir):
    refresh(data_dir)

    state_path = data_dir / "processed" / "refresh_state.json"
    state_path.unlink()

    with pytest.raises(RuntimeError, match="Inconsistent refresh state"):
        refresh(data_dir)


def test_missing_parquet_file(data_dir):
    refresh(data_dir)

    output_path = data_dir / "processed" / "clothing_products.parquet"
    output_path.unlink()

    with pytest.raises(RuntimeError, match="Inconsistent refresh state"):
        refresh(data_dir)
