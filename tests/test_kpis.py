import math

import pandas as pd

from src.clothing_pipeline.kpis import (
    average_discount,
    average_price,
    median_price,
    promotion_rate,
)


def test_average_price():
    df = pd.DataFrame({"prix_actuel": [10, 20, 30]})
    assert average_price(df) == 20.0


def test_promotion_rate():
    df = pd.DataFrame({"promotion": [True, False, True, False]})
    assert promotion_rate(df) == 50.0


def test_average_discount():
    df = pd.DataFrame(
        {
            "promotion": [True, True, False, True],
            "taux_reduction": [20, 40, None, None],
        }
    )
    assert average_discount(df) == 30.0


def test_median_price():
    df = pd.DataFrame({"prix_actuel": [10, 20, 100]})
    assert median_price(df) == 20.0


def test_average_price_missing_values():
    df = pd.DataFrame({"prix_actuel": [10, None, 30]})
    assert average_price(df) == 20.0


def test_median_price_missing_values():
    df = pd.DataFrame({"prix_actuel": [10, None, 30]})
    assert median_price(df) == 20.0


def test_promotion_rate_missing_values():
    df = pd.DataFrame({"promotion": [True, False, None]})
    assert promotion_rate(df) == 50.0


def test_average_discount_missing_values():
    df = pd.DataFrame(
        {
            "promotion": [True, False, None, True],
            "taux_reduction": [20, 50, 80, None],
        }
    )
    assert average_discount(df) == 20.0


def test_no_promotions():
    df = pd.DataFrame(
        {
            "promotion": [False, False],
            "taux_reduction": [None, None],
        }
    )
    assert promotion_rate(df) == 0.0
    assert math.isnan(average_discount(df))


def test_empty_dataset():
    df = pd.DataFrame(columns=["prix_actuel", "promotion", "taux_reduction"])
    assert math.isnan(average_price(df))
    assert math.isnan(median_price(df))
    assert math.isnan(promotion_rate(df))
    assert math.isnan(average_discount(df))


def test_all_missing_values():
    df = pd.DataFrame(
        {
            "prix_actuel": [None, None],
            "promotion": [None, None],
            "taux_reduction": [None, None],
        }
    )
    assert math.isnan(average_price(df))
    assert math.isnan(median_price(df))
    assert math.isnan(promotion_rate(df))
    assert math.isnan(average_discount(df))


def test_median_price_even_number():
    df = pd.DataFrame({"prix_actuel": [10, 20, 30, 100]})
    assert median_price(df) == 25.0


def test_average_discount_all_missing():
    df = pd.DataFrame(
        {
            "promotion": [True, True],
            "taux_reduction": [None, None],
        }
    )
    assert math.isnan(average_discount(df))
