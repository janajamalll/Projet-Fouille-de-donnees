"""Tests for numerical and categorical data drift."""

import json
from pathlib import Path

import pandas as pd
import pytest

from src.clothing_pipeline.drift import (
    categorical_drift,
    drift_report,
    drift_result,
    numerical_drift,
    split_reference_current,
)
from src.clothing_pipeline.validate import PRODUCT_KEY

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


# Numerical drift


@pytest.mark.parametrize(
    "reference,current,expected",
    [
        ([10, 20, 30], [10, 20, 30], 0.0),
        ([10, 20, 30], [20, 30, 40], 1.2247448714),
        ([10, 10, 10], [12, 12, 12], 2.0),
        ([10, 20, 30], [10, 20, 30, None], 0.0),
        ([], [10, 20, 30], None),
        ([10, 20, 30], [], None),
    ],
)
def test_numerical_drift(reference, current, expected):
    result = numerical_drift(
        pd.Series(reference, dtype=float),
        pd.Series(current, dtype=float),
    )

    if expected is None:
        assert result is None
    else:
        assert result == pytest.approx(expected)


# Categorical drift


@pytest.mark.parametrize(
    "reference,current,expected",
    [
        (["Jeans", "T-shirts"], ["Jeans", "T-shirts"], 0.0),
        (["Jeans", "T-shirts"], ["Jeans", "Jeans"], 0.5),
        (["Jeans"], ["Vestes"], 1.0),
        (["Jeans", "T-shirts"], ["Jeans", "T-shirts", None], 0.0),
        ([], ["Jeans"], None),
        (["Jeans"], [], None),
    ],
)
def test_categorical_drift(reference, current, expected):
    result = categorical_drift(
        pd.Series(reference, dtype=str),
        pd.Series(current, dtype=str),
    )

    if expected is None:
        assert result is None
    else:
        assert result == pytest.approx(expected)


# Drift threshold


@pytest.mark.parametrize(
    "score,expected",
    [
        (0.1, False),
        (0.2, True),
        (None, None),
    ],
)
def test_drift_threshold(score, expected):
    result = drift_result(score, "total_variation")

    assert result["threshold"] == 0.1
    assert result["drifted"] is expected


# Drift report


@pytest.fixture
def sample_data():
    return pd.DataFrame(
        {
            "enseigne": ["C&A", "Bonprix"],
            "categorie": ["Jeans", "T-shirts"],
            "prix_actuel": [20.0, 30.0],
            "promotion": [True, False],
            "taux_reduction": [20.0, None],
        }
    )


def test_drift_report_identical_data(sample_data):
    results = drift_report(sample_data, sample_data)

    assert set(results) == {
        "prix_actuel",
        "taux_reduction",
        "promotion",
        "categorie",
        "enseigne",
    }

    for result in results.values():
        assert result["score"] == 0.0
        assert result["drifted"] is False


def test_drift_report_empty_reference(sample_data):
    reference = sample_data.iloc[0:0]

    results = drift_report(reference, sample_data)

    for result in results.values():
        assert result["score"] is None
        assert result["drifted"] is None

    json.dumps(results, allow_nan=False)


def test_drift_report_discounts_only_promotions(sample_data):
    reference = sample_data.copy()
    current = sample_data.copy()

    reference.loc[1, "taux_reduction"] = 10.0
    current.loc[1, "taux_reduction"] = 90.0

    results = drift_report(reference, current)

    assert results["taux_reduction"]["score"] == 0.0
    assert results["taux_reduction"]["drifted"] is False


def test_drift_report_without_promotions(sample_data):
    df = sample_data.copy()
    df["promotion"] = False

    results = drift_report(df, df)

    assert results["taux_reduction"]["score"] is None
    assert results["taux_reduction"]["drifted"] is None


# Reference and current batches


@pytest.fixture(scope="module")
def final_data():
    return pd.read_parquet(DATA_DIR / "processed" / "clothing_products.parquet")


@pytest.mark.parametrize(
    "batch,expected_reference,expected_current",
    [
        (1, 0, 867),
        (2, 867, 869),
        (3, 1736, 866),
        (4, 2602, 868),
        (5, 3470, 868),
        (6, 4338, 869),
        (7, 5207, 870),
    ],
)
def test_split_reference_current(
    final_data,
    batch,
    expected_reference,
    expected_current,
):
    reference, current = split_reference_current(final_data, DATA_DIR, batch)

    assert len(reference) == expected_reference
    assert len(current) == expected_current

    overlap = reference.merge(current, on=PRODUCT_KEY)

    assert overlap.empty
    assert not reference.duplicated(subset=PRODUCT_KEY).any()
    assert not current.duplicated(subset=PRODUCT_KEY).any()


def test_split_does_not_modify_data(final_data):
    original = final_data.copy(deep=True)

    split_reference_current(final_data, DATA_DIR, 7)

    pd.testing.assert_frame_equal(final_data, original)


@pytest.mark.parametrize("batch", [0, 8])
def test_split_invalid_batch(final_data, batch):
    with pytest.raises(ValueError):
        split_reference_current(final_data, DATA_DIR, batch)
