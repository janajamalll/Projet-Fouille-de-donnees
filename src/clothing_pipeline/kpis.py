import pandas as pd


def average_price(df: pd.DataFrame) -> float:
    """Prix moyen actuel en euros sur la période représentée.

    Exclut les prix manquants.
    Retourne NaN si aucun prix valide n'est disponible.
    """
    prices = df["prix_actuel"].dropna()
    return float(prices.mean()) if not prices.empty else float("nan")


def promotion_rate(df: pd.DataFrame) -> float:
    """Pourcentage de variantes en promotion sur la période représentée.

    Exclut les statuts de promotion manquants du dénominateur.
    Retourne NaN si aucun statut n'est disponible.
    """
    promotions = df["promotion"].dropna()
    return float(promotions.mean() * 100) if not promotions.empty else float("nan")


def average_discount(df: pd.DataFrame) -> float:
    """Réduction moyenne en pourcentage sur la période représentée.

    Exclut les variantes hors promotion, les statuts inconnus
    et les taux de réduction manquants.
    Retourne NaN si aucune réduction valide n'est disponible.
    """
    discounts = df.loc[df["promotion"].eq(True).fillna(False), "taux_reduction"].dropna()
    return float(discounts.mean()) if not discounts.empty else float("nan")


def median_price(df: pd.DataFrame) -> float:
    """Prix médian actuel en euros sur la période représentée.

    Exclut les prix manquants.
    Retourne NaN si aucun prix valide n'est disponible.
    """
    prices = df["prix_actuel"].dropna()
    return float(prices.median()) if not prices.empty else float("nan")
