import pandas as pd

from src.clothing_pipeline.transform import (
    convertir_tailles,
    normalize_dates,
    remove_duplicates,
)


def test_remove_duplicates():
    raw = pd.DataFrame(
        {
            "nom_produit": ["T-shirt", "T-shirt", "Jean"],
            "prix_actuel": [15, 15, 30],
        }
    )

    result = remove_duplicates(raw)

    assert len(result) == 2


def test_normalize_dates():
    raw = pd.DataFrame({"date_collecte": ["27/10/2026", "2026-10-27"]})

    result = normalize_dates(raw)

    assert result.loc[0, "date_collecte"] == pd.Timestamp("2026-10-27")
    assert result.loc[1, "date_collecte"] == pd.Timestamp("2026-10-27")


def test_convertir_tailles():
    assert convertir_tailles("S, M, L") == ["S", "M", "L"]
    assert convertir_tailles("[36, 38, 40]") == ["36", "38", "40"]
    assert convertir_tailles(None) == []
