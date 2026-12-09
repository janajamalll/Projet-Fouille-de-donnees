import pandas as pd

from src.clothing_pipeline.kpis import (
    average_discount,
    average_price,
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
