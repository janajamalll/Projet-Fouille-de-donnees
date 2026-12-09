import pandas as pd


def average_price(df: pd.DataFrame) -> float:
    return float(df["prix_actuel"].mean())


def promotion_rate(df: pd.DataFrame) -> float:
    return float(df["promotion"].mean() * 100)


def average_discount(df: pd.DataFrame) -> float:
    df_promo = df[(df["promotion"] == True) & (df["taux_reduction"].notna())]

    return float(df_promo["taux_reduction"].mean())
