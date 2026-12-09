import ast

import pandas as pd


def remove_duplicates(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    return df.drop_duplicates().reset_index(drop=True)


def normalize_dates(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["date_collecte"] = pd.to_datetime(df["date_collecte"], format="mixed", dayfirst=True)
    return df


def convertir_tailles(valeur):
    if isinstance(valeur, list):
        return [str(t).strip() for t in valeur if str(t).strip()]

    if not isinstance(valeur, str):
        return []

    valeur = valeur.strip()

    if valeur.startswith("["):
        try:
            return [str(t).strip() for t in ast.literal_eval(valeur)]
        except (ValueError, SyntaxError):
            pass

    return [t.strip() for t in valeur.split(",") if t.strip()]
