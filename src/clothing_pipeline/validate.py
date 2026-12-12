"""Validation des données brutes et transformées."""

import pandas as pd
import pandera.pandas as pa

ENSEIGNES = ["Bonprix", "C&A", "Pimkie", "Promod"]

CATEGORIES = [
    "Jeans",
    "Pantalons",
    "Jupes",
    "Vestes",
    "Chemises/Blouses",
    "T-shirts",
]


RAW_SCHEMA = pa.DataFrameSchema(
    {
        "enseigne": pa.Column(
            str,
            checks=pa.Check.isin(ENSEIGNES),
            nullable=False,
        ),
        "categorie": pa.Column(
            str,
            checks=pa.Check.isin(CATEGORIES),
            nullable=False,
        ),
        "nom_produit": pa.Column(
            str,
            checks=pa.Check.str_matches(r"^.*\S.*$"),
            nullable=False,
        ),
        "prix_actuel": pa.Column(
            float,
            checks=pa.Check.ge(0),
            nullable=False,
        ),
        "prix_initial": pa.Column(
            float,
            checks=pa.Check.ge(0),
            nullable=True,
        ),
        "promotion": pa.Column(
            bool,
            nullable=False,
        ),
        "taux_reduction": pa.Column(
            float,
            checks=pa.Check.in_range(0, 100),
            nullable=True,
        ),
        "matiere": pa.Column(
            str,
            nullable=True,
        ),
        "couleur": pa.Column(
            str,
            nullable=False,
        ),
        "tailles_disponibles": pa.Column(
            str,
            nullable=False,
        ),
        "url_produit": pa.Column(
            str,
            checks=pa.Check.str_matches(r"^https?://\S+$"),
            nullable=False,
        ),
        "date_collecte": pa.Column(
            str,
            checks=pa.Check(
                lambda s: pd.to_datetime(
                    s,
                    format="mixed",
                    dayfirst=True,
                    errors="coerce",
                ).notna(),
                error="Date de collecte invalide",
            ),
            nullable=False,
        ),
    },
    strict=False,
    coerce=False,
)


def validate_raw(df: pd.DataFrame) -> pd.DataFrame:
    """Valide les données brutes avant transformation."""
    return RAW_SCHEMA.validate(df, lazy=True)


PRODUCT_KEY = [
    "enseigne",
    "categorie",
    "url_produit",
    "couleur",
    "date_collecte",
]


FINAL_SCHEMA = RAW_SCHEMA.update_columns(
    {
        "date_collecte": {
            "dtype": "datetime64[us]",
            "checks": [],
        },
        "tailles_disponibles": {
            "dtype": object,
            "checks": pa.Check(
                lambda value: isinstance(value, list),
                element_wise=True,
                error="Les tailles doivent etre une liste",
            ),
        },
    }
).add_columns(
    {
        "matiere_dominante": pa.Column(
            str,
            nullable=True,
        ),
        "pourcentage_matiere_dominante": pa.Column(
            float,
            checks=pa.Check.in_range(0, 100),
            nullable=True,
        ),
    }
)

FINAL_SCHEMA.strict = True
FINAL_SCHEMA.unique = PRODUCT_KEY


def validate_final(df: pd.DataFrame) -> pd.DataFrame:
    """Valide les données finales après transformation."""
    return FINAL_SCHEMA.validate(df, lazy=True)
