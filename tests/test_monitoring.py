"""Tests for clothing data monitoring."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

from src.clothing_pipeline.config import PROJECT_ROOT, load_config
from src.clothing_pipeline.monitoring import (
    completeness,
    data_quality,
    failed_checks,
    freshness,
    run,
)

CONFIG = load_config()["pipeline"]
DATA_DIR = PROJECT_ROOT / CONFIG["data_dir"]
TOTAL_BATCHES = CONFIG["simulation_batches"]
NOW = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def dataset():
    """Load the existing processed dataset."""
    return pd.read_parquet(DATA_DIR / "processed" / CONFIG["output_name"])


def create_state(
    tmp_path: Path,
    last_batch: int,
    age_hours: int,
) -> Path:
    """Create a temporary refresh state."""
    state_path = tmp_path / "refresh_state.json"

    state = {
        "last_batch": last_batch,
        "last_refresh": (NOW - timedelta(hours=age_hours)).isoformat(),
    }

    state_path.write_text(
        json.dumps(state),
        encoding="utf-8",
    )

    return state_path


# FRESHNESS


def test_freshness_recent(tmp_path):
    state = create_state(tmp_path, 3, 24)

    result = freshness(state, TOTAL_BATCHES, NOW)

    assert result["ok"] is True
    assert result["age_hours"] == 24
    assert result["completed"] is False


def test_freshness_stale(tmp_path):
    state = create_state(tmp_path, 3, 72)

    result = freshness(state, TOTAL_BATCHES, NOW)

    assert result["ok"] is False


def test_freshness_completed(tmp_path):
    state = create_state(tmp_path, TOTAL_BATCHES, 168)

    result = freshness(state, TOTAL_BATCHES, NOW)

    assert result["ok"] is True
    assert result["completed"] is True


def test_freshness_missing_state(tmp_path):
    result = freshness(
        tmp_path / "missing.json",
        TOTAL_BATCHES,
        NOW,
    )

    assert result["ok"] is False


def test_freshness_invalid_batch(tmp_path):
    state = create_state(tmp_path, 99, 24)

    result = freshness(state, TOTAL_BATCHES, NOW)

    assert result["ok"] is False


def test_freshness_future_timestamp(tmp_path):
    state = create_state(tmp_path, 3, -24)

    result = freshness(state, TOTAL_BATCHES, NOW)

    assert result["ok"] is False


def test_freshness_threshold(tmp_path):
    state = create_state(tmp_path, 3, 48)

    result = freshness(state, TOTAL_BATCHES, NOW)

    assert result["ok"] is True


def test_freshness_invalid_json(tmp_path):
    state = tmp_path / "refresh_state.json"
    state.write_text("invalid json", encoding="utf-8")

    result = freshness(state, TOTAL_BATCHES, NOW)

    assert result["ok"] is False


# COMPLETENESS


def test_completeness_valid(dataset):
    result = completeness(
        dataset,
        DATA_DIR,
        TOTAL_BATCHES,
    )

    assert result["ok"] is True
    assert result["expected_rows"] == len(dataset)
    assert result["observed_rows"] == len(dataset)


def test_completeness_missing_retailer(dataset):
    incomplete = dataset.loc[dataset["enseigne"] != "Promod"].copy()

    result = completeness(
        incomplete,
        DATA_DIR,
        TOTAL_BATCHES,
    )

    assert result["ok"] is False
    assert result["by_retailer"]["Promod"]["observed"] == 0
    assert result["by_retailer"]["Promod"]["missing"] > 0


def test_completeness_missing_observation(dataset):
    incomplete = dataset.iloc[1:].copy()

    result = completeness(
        incomplete,
        DATA_DIR,
        TOTAL_BATCHES,
    )

    assert result["ok"] is False


def test_completeness_empty_dataset(dataset):
    result = completeness(
        dataset.iloc[0:0].copy(),
        DATA_DIR,
        TOTAL_BATCHES,
    )

    assert result["ok"] is False


def test_completeness_invalid_batch(dataset):
    result = completeness(dataset, DATA_DIR, 0)

    assert result["ok"] is False


def test_completeness_unexpected_observation(dataset):
    modified = dataset.copy()
    modified.loc[modified.index[0], "url_produit"] = "https://example.com/unexpected-product"

    result = completeness(
        modified,
        DATA_DIR,
        TOTAL_BATCHES,
    )

    assert result["ok"] is False
    assert len(modified) == len(dataset)


# DATA QUALITY


def test_data_quality_valid(dataset):
    result = data_quality(dataset)

    assert result["ok"] is True
    assert result["duplicate_count"] == 0


def test_data_quality_duplicate(dataset):
    duplicated = pd.concat(
        [dataset, dataset.iloc[[0]]],
        ignore_index=True,
    )

    result = data_quality(duplicated)

    assert result["ok"] is False
    assert result["duplicate_count"] == 1


def test_data_quality_negative_price(dataset):
    modified = dataset.copy()
    modified.loc[modified.index[0], "prix_actuel"] = -10.0

    result = data_quality(modified)

    assert result["ok"] is False


def test_data_quality_invalid_discount(dataset):
    modified = dataset.copy()
    modified.loc[modified.index[0], "taux_reduction"] = 150.0

    result = data_quality(modified)

    assert result["ok"] is False


def test_data_quality_missing_price(dataset):
    modified = dataset.copy()
    modified.loc[modified.index[0], "prix_actuel"] = float("nan")

    result = data_quality(modified)

    assert result["ok"] is False
    assert result["missing_values"]["prix_actuel"]["count"] > 0


def test_data_quality_allowed_missing_discount(dataset):
    modified = dataset.copy()

    index = modified.index[modified["promotion"].eq(False)][0]

    modified.loc[index, "taux_reduction"] = float("nan")

    result = data_quality(modified)

    assert result["ok"] is True


def test_data_quality_empty_dataset(dataset):
    result = data_quality(dataset.iloc[0:0].copy())

    assert result["ok"] is False


def test_data_quality_does_not_modify_dataset(dataset):
    original = dataset.copy(deep=True)

    data_quality(dataset)

    pd.testing.assert_frame_equal(dataset, original)


# BLOCKING CHECKS


def test_failed_checks_none():
    report = {
        "freshness": {"ok": True},
        "completeness": {"ok": True},
        "data_quality": {"ok": True},
    }

    assert failed_checks(report) == []


def test_failed_checks_multiple():
    report = {
        "freshness": {"ok": False},
        "completeness": {"ok": True},
        "data_quality": {"ok": False},
    }

    assert failed_checks(report) == [
        "freshness",
        "data_quality",
    ]


def test_drift_is_not_blocking():
    report = {
        "freshness": {"ok": True},
        "completeness": {"ok": True},
        "data_quality": {"ok": True},
        "drift": {
            "prix_actuel": {"drifted": True},
        },
    }

    assert failed_checks(report) == []


# REPORT GENERATION


def test_monitoring_reports(tmp_path):
    report = run(
        data_dir=DATA_DIR,
        reports_dir=tmp_path,
    )

    json_path = tmp_path / "monitoring.json"
    html_path = tmp_path / "monitoring.html"

    assert json_path.exists()
    assert html_path.exists()

    saved_report = json.loads(json_path.read_text(encoding="utf-8"))

    assert saved_report == report
    assert report["rows"] > 0
    assert report["failed_checks"] == []

    html = html_path.read_text(encoding="utf-8")

    assert "Freshness" in html
    assert "Completeness" in html
    assert "Data Quality" in html
    assert "Drift" in html
