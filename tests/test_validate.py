
"""Tests unitaires des schemas de validation."""

import pandas as pd
import pytest
from pandera.errors import SchemaErrors

from src.clothing_pipeline.validate import validate_final, validate_raw


@pytest.fixture
def raw_df():
    """Construit un exemple de donnees brutes valides."""
    return pd.DataFrame(
        {
            "enseigne": ["Pimkie"],
            "categorie": ["Jeans"],
            "nom_produit": ["Jean droit"],
            "prix_actuel": [20.0],
            "prix_initial": [40.0],
            "promotion": [True],
            "taux_reduction": [50.0],
            "matiere": ["100% coton"],
            "couleur": ["Bleu"],
            "tailles_disponibles": ["36, 38, 40"],
            "url_produit": ["https://example.com/jean"],
            "date_collecte": ["2026-10-27"],
        }
    )


@pytest.fixture
def final_df(raw_df):
    """Construit un exemple de donnees finales valides."""
    df = raw_df.copy()

    df["date_collecte"] = pd.to_datetime(
        df["date_collecte"]
    ).astype("datetime64[us]")

    df["tailles_disponibles"] = [["36", "38", "40"]]
    df["matiere_dominante"] = ["coton"]
    df["pourcentage_matiere_dominante"] = [100.0]

    return df


def test_validate_raw_valid(raw_df):
    """Les donnees brutes valides sont acceptees."""
    pd.testing.assert_frame_equal(
        validate_raw(raw_df), raw_df
    )


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("prix_actuel", -10.0),
        ("prix_initial", -20.0),
        ("taux_reduction", 150.0),
        ("enseigne", "Inconnue"),
        ("categorie", "Inconnue"),
        ("date_collecte", "date-invalide"),
        ("url_produit", "url-invalide"),
        ("nom_produit", ""),
    ],
)
def test_validate_raw_invalid(raw_df, column, value):
    """Les valeurs brutes invalides sont rejetees."""
    raw_df.loc[0, column] = value

    with pytest.raises(SchemaErrors):
        validate_raw(raw_df)


def test_validate_raw_missing_column(raw_df):
    """Une colonne obligatoire manquante est rejetee."""
    df = raw_df.drop(columns=["prix_actuel"])

    with pytest.raises(SchemaErrors):
        validate_raw(df)


def test_validate_raw_nullable(raw_df):
    """Les valeurs manquantes autorisees sont acceptees."""
    raw_df.loc[0, "prix_initial"] = float("nan")
    raw_df.loc[0, "taux_reduction"] = float("nan")
    raw_df.loc[0, "matiere"] = None
    raw_df.loc[0, "promotion"] = False

    validate_raw(raw_df)


def test_validate_final_valid(final_df):
    """Les donnees finales valides sont acceptees."""
    pd.testing.assert_frame_equal(
        validate_final(final_df), final_df
    )


def test_validate_final_duplicate(final_df):
    """Les doublons sont rejetes."""
    df = pd.concat(
        [final_df, final_df],
        ignore_index=True,
    )

    with pytest.raises(SchemaErrors):
        validate_final(df)


def test_validate_final_invalid_percentage(final_df):
    """Un pourcentage superieur a 100 est rejete."""
    final_df.loc[0, "pourcentage_matiere_dominante"] = 120.0

    with pytest.raises(SchemaErrors):
        validate_final(final_df)


def test_validate_final_extra_column(final_df):
    """Une colonne supplementaire est rejetee."""
    final_df["colonne_inattendue"] = "test"

    with pytest.raises(SchemaErrors):
        validate_final(final_df)


def test_validate_final_missing_key(final_df):
    """Une valeur manquante dans la cle est rejetee."""
    final_df.loc[0, "url_produit"] = None

    with pytest.raises(SchemaErrors):
        validate_final(final_df)


def test_validate_final_invalid_sizes(final_df):
    """Les tailles non representees par une liste sont rejetees."""
    final_df["tailles_disponibles"] = ["36, 38, 40"]

    with pytest.raises(SchemaErrors):
        validate_final(final_df)
