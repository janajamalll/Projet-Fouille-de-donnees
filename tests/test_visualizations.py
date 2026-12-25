import pandas as pd
import pytest
from matplotlib.figure import Figure
from pandas.testing import assert_frame_equal

from src.clothing_pipeline.visualizations import (
    plot_average_price_by_category_and_retailer,
    plot_average_price_by_retailer,
    plot_price_distribution_by_retailer,
    plot_promotion_rate_by_retailer,
)


PLOT_FUNCTIONS = [
    plot_average_price_by_retailer,
    plot_price_distribution_by_retailer,
    plot_promotion_rate_by_retailer,
    plot_average_price_by_category_and_retailer,
]


@pytest.fixture
def sample_data():
    return pd.DataFrame(
        {
            "enseigne": [
                "C&A",
                "C&A",
                "Pimkie",
                "Pimkie",
                "Promod",
                "Promod",
            ],
            "categorie": [
                "Jeans",
                "Robes",
                "Jeans",
                "Robes",
                "Jeans",
                "Robes",
            ],
            "prix_actuel": [20, 40, 30, 50, 60, 80],
            "promotion": [True, False, True, True, False, None],
        }
    )


@pytest.mark.parametrize("plot_function", PLOT_FUNCTIONS)
def test_visualization_returns_figure(plot_function, sample_data):
    fig = plot_function(sample_data)

    assert isinstance(fig, Figure)
    assert len(fig.axes) == 1
    assert fig.axes[0].get_title()
    assert fig.axes[0].get_xlabel()
    assert fig.axes[0].get_ylabel()


@pytest.mark.parametrize("plot_function", PLOT_FUNCTIONS)
def test_visualization_with_filtered_data(plot_function, sample_data):
    filtered = sample_data.loc[
        (sample_data["enseigne"] == "C&A") & (sample_data["categorie"] == "Jeans")
    ]

    fig = plot_function(filtered)

    assert isinstance(fig, Figure)

    labels = [label.get_text() for label in fig.axes[0].get_xticklabels()]
    assert labels == ["Jeans"] or labels == ["C&A"]


@pytest.mark.parametrize("plot_function", PLOT_FUNCTIONS)
def test_visualization_does_not_modify_data(plot_function, sample_data):
    original = sample_data.copy(deep=True)

    plot_function(sample_data)

    assert_frame_equal(sample_data, original)


@pytest.mark.parametrize("plot_function", PLOT_FUNCTIONS)
def test_visualization_with_empty_data(plot_function, sample_data):
    empty = sample_data.iloc[0:0]

    fig = plot_function(empty)

    assert isinstance(fig, Figure)
    assert any("Aucune donnée" in text.get_text() for text in fig.axes[0].texts)


@pytest.mark.parametrize("plot_function", PLOT_FUNCTIONS)
def test_visualization_with_missing_values(plot_function, sample_data):
    data = sample_data.copy()
    data["prix_actuel"] = float("nan")
    data["promotion"] = None

    fig = plot_function(data)

    assert isinstance(fig, Figure)
    assert any("Aucune donnée" in text.get_text() for text in fig.axes[0].texts)


def test_average_price_values(sample_data):
    fig = plot_average_price_by_retailer(sample_data)

    heights = sorted(patch.get_height() for patch in fig.axes[0].patches)

    assert heights == pytest.approx([30, 40, 70])


def test_promotion_rate_values(sample_data):
    fig = plot_promotion_rate_by_retailer(sample_data)

    heights = sorted(patch.get_height() for patch in fig.axes[0].patches)

    assert heights == pytest.approx([0, 50, 100])
