import pandas as pd
import pytest

from src.clothing_pipeline.analysis import (
    chi_square,
    kruskal_wallis,
    pearson_by_enseigne,
    pearson_correlation,
    regression_matiere,
)


def test_pearson_correlation():
    df = pd.DataFrame(
        {
            "enseigne": ["C&A", "C&A", "C&A"],
            "promotion": [True, True, True],
            "prix_actuel": [10, 20, 30],
            "taux_reduction": [5, 10, 15],
        }
    )

    df_pearson, r, _p_value = pearson_correlation(df, "prix_actuel")

    assert len(df_pearson) == 3
    assert r == pytest.approx(1.0)


def test_pearson_by_enseigne():
    df = pd.DataFrame(
        {
            "enseigne": ["C&A"] * 3 + ["Pimkie"] * 3,
            "prix_actuel": [10, 20, 30, 10, 20, 30],
            "taux_reduction": [5, 10, 15, 15, 10, 5],
        }
    )

    result = pearson_by_enseigne(df, "prix_actuel")

    assert len(result) == 2
    assert result.iloc[0]["Pearson (r)"] == 1.0
    assert result.iloc[1]["Pearson (r)"] == -1.0


def test_kruskal_wallis():
    df = pd.DataFrame(
        {
            "enseigne": ["C&A"] * 5 + ["Promod"] * 5,
            "prix_actuel": [10, 11, 12, 13, 14, 50, 51, 52, 53, 54],
        }
    )

    h_stat, p_value = kruskal_wallis(df, "prix_actuel", "enseigne")

    assert h_stat > 0
    assert p_value < 0.05


def test_kruskal_wallis_min_effectif():
    df = pd.DataFrame(
        {
            "matiere_dominante": ["coton"] * 3 + ["viscose"] * 3 + ["soie"],
            "prix_actuel": [10, 20, 30, 40, 50, 60, 100],
        }
    )

    h_stat, p_value = kruskal_wallis(df, "prix_actuel", "matiere_dominante", min_effectif=3)

    df_filtre = df[df["matiere_dominante"] != "soie"]

    h_attendu, p_attendue = kruskal_wallis(df_filtre, "prix_actuel", "matiere_dominante")

    assert h_stat == pytest.approx(h_attendu)
    assert p_value == pytest.approx(p_attendue)


def test_chi_square():
    df = pd.DataFrame(
        {"enseigne": ["C&A"] * 10 + ["Promod"] * 10, "promotion": [True] * 10 + [False] * 10}
    )

    tableau, _pourcentages, _chi2, p_value, ddl, _attendus = chi_square(df, "enseigne", "promotion")

    assert tableau.shape == (2, 2)
    assert p_value < 0.05
    assert ddl == 1


def test_regression_matiere():
    df = pd.DataFrame(
        {
            "prix_actuel": [10, 12, 14, 30, 32, 34],
            "matiere_dominante": ["coton"] * 3 + ["laine"] * 3,
            "categorie": ["Jupes"] * 6,
            "enseigne": ["C&A"] * 6,
        }
    )

    df_reg, modele = regression_matiere(df, min_effectif=3)

    assert len(df_reg) == 6
    assert "log_prix" in df_reg.columns
    assert modele.params["C(matiere_dominante)[T.laine]"] > 0
