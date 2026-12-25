"""Visualisations du projet Clothing Pipeline."""

import pandas as pd
import seaborn as sns
from matplotlib.figure import Figure

from .kpis import average_price, promotion_rate


def _create_figure():
    """Crée une figure Matplotlib et ses axes."""
    fig = Figure(figsize=(9, 5), layout="constrained")
    ax = fig.subplots()
    return fig, ax


def _show_empty(ax):
    """Affiche un message en l'absence de données."""
    ax.text(
        0.5,
        0.5,
        "Aucune donnée disponible pour cette sélection",
        ha="center",
        va="center",
        transform=ax.transAxes,
    )
    ax.set_xticks([])
    ax.set_yticks([])


def plot_average_price_by_retailer(df: pd.DataFrame) -> Figure:
    """Affiche le prix moyen actuel par enseigne."""
    fig, ax = _create_figure()

    values = pd.Series(
        {name: average_price(group) for name, group in df.groupby("enseigne", observed=True)},
        dtype=float,
    ).dropna()

    if values.empty:
        _show_empty(ax)
    else:
        sns.barplot(
            x=values.index,
            y=values.values,
            color="#4C78A8",
            ax=ax,
        )

    ax.set_title("Prix moyen par enseigne")
    ax.set_xlabel("Enseigne")
    ax.set_ylabel("Prix moyen (€)")

    return fig


def plot_price_distribution_by_retailer(df: pd.DataFrame) -> Figure:
    """Affiche la distribution des prix par enseigne."""
    fig, ax = _create_figure()

    data = df[["enseigne", "prix_actuel"]].dropna()

    if data.empty:
        _show_empty(ax)
    else:
        sns.boxplot(
            data=data,
            x="enseigne",
            y="prix_actuel",
            hue="enseigne",
            palette="Set2",
            legend=False,
            ax=ax,
        )

    ax.set_title("Distribution des prix par enseigne")
    ax.set_xlabel("Enseigne")
    ax.set_ylabel("Prix actuel (€)")

    return fig


def plot_promotion_rate_by_retailer(df: pd.DataFrame) -> Figure:
    """Affiche le taux de promotion par enseigne."""
    fig, ax = _create_figure()

    values = pd.Series(
        {name: promotion_rate(group) for name, group in df.groupby("enseigne", observed=True)},
        dtype=float,
    ).dropna()

    if values.empty:
        _show_empty(ax)
    else:
        sns.barplot(
            x=values.index,
            y=values.values,
            color="#59A14F",
            ax=ax,
        )
        ax.set_ylim(0, 100)

    ax.set_title("Taux de promotion par enseigne")
    ax.set_xlabel("Enseigne")
    ax.set_ylabel("Variantes en promotion (%)")

    return fig


def plot_average_price_by_category_and_retailer(
    df: pd.DataFrame,
) -> Figure:
    """Compare les prix moyens par catégorie et enseigne."""
    fig, ax = _create_figure()

    rows = [
        {
            "categorie": category,
            "enseigne": retailer,
            "prix_moyen": average_price(group),
        }
        for (category, retailer), group in df.groupby(
            ["categorie", "enseigne"],
            observed=True,
        )
    ]

    data = pd.DataFrame(
        rows,
        columns=["categorie", "enseigne", "prix_moyen"],
    ).dropna(subset=["prix_moyen"])

    if data.empty:
        _show_empty(ax)
    else:
        sns.barplot(
            data=data,
            x="categorie",
            y="prix_moyen",
            hue="enseigne",
            palette="Set2",
            ax=ax,
        )
        ax.tick_params(axis="x", labelrotation=30)
        ax.legend(title="Enseigne")

    ax.set_title("Prix moyen par catégorie et par enseigne")
    ax.set_xlabel("Catégorie")
    ax.set_ylabel("Prix moyen (€)")

    return fig
