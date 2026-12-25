"""Streamlit application for clothing data analysis."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.clothing_pipeline.config import load_config
from src.clothing_pipeline.kpis import (
    average_discount,
    average_price,
    median_price,
    promotion_rate,
)
from src.clothing_pipeline.visualizations import (
    plot_average_price_by_category_and_retailer,
    plot_average_price_by_retailer,
    plot_price_distribution_by_retailer,
    plot_promotion_rate_by_retailer,
)

config = load_config()

DATA_DIR = ROOT / config["pipeline"]["data_dir"]
TABLE = DATA_DIR / "processed" / config["pipeline"]["output_name"]
STATE = DATA_DIR / "processed" / "refresh_state.json"
N_BATCHES = config["pipeline"]["simulation_batches"]

st.set_page_config(
    page_title="Analyse du prêt-à-porter",
    page_icon="👗",
    layout="wide",
)


@st.cache_data(ttl=3600)
def load_data() -> pd.DataFrame:
    """Load the dataset produced by the pipeline."""
    return pd.read_parquet(TABLE)


def format_kpi(value: float, unit: str) -> str:
    """Format KPI values and handle missing results."""
    if pd.isna(value):
        return "Non disponible"

    return f"{value:.2f}".replace(".", ",") + f" {unit}"


def display_freshness(df: pd.DataFrame) -> None:
    """Display the collection date and simulation status."""
    first_date = df["date_collecte"].min().strftime("%d/%m/%Y")
    last_date = df["date_collecte"].max().strftime("%d/%m/%Y")

    if first_date == last_date:
        st.caption(f"Date de collecte originale : {first_date}")
    else:
        st.caption(f"Période de collecte : du {first_date} au {last_date}")

    if not STATE.exists():
        st.warning("Le fichier de suivi du rafraîchissement est introuvable.")
        return

    state = json.loads(STATE.read_text(encoding="utf-8"))

    last_batch = state["last_batch"]
    last_refresh = datetime.fromisoformat(state["last_refresh"])

    age_hours = (datetime.now(UTC) - last_refresh).total_seconds() / 3600

    message = f"Dernier rafraîchissement simulé : {last_refresh.strftime('%d/%m/%Y à %H:%M')} UTC."

    if last_batch >= N_BATCHES:
        st.success(f"Simulation terminée : {last_batch}/{N_BATCHES} lots intégrés.")
    elif age_hours > 48:
        st.error(f"Rafraîchissement en retard : {last_batch}/{N_BATCHES} lots intégrés.")
    else:
        st.info(f"Simulation en cours : {last_batch}/{N_BATCHES} lots intégrés.")

    st.caption(message)
    st.caption("Les rafraîchissements simulés ne constituent pas de nouvelles collectes réelles.")


st.title("Analyse du marché du prêt-à-porter")

st.caption("Analyse des vêtements vendus en ligne chez C&A, Bonprix, Pimkie et Promod.")

if not TABLE.exists():
    st.error("Le fichier Parquet est introuvable.")
    st.stop()

df = load_data()

if df.empty:
    st.warning("Aucune observation disponible.")
    st.stop()

display_freshness(df)

# Filtres interactifs

st.sidebar.header("Filtres")

enseignes = sorted(df["enseigne"].unique())
categories = sorted(df["categorie"].unique())
dates = sorted(df["date_collecte"].dt.date.unique())

selected_enseignes = st.sidebar.multiselect(
    "Enseignes",
    options=enseignes,
    default=enseignes,
)

selected_categories = st.sidebar.multiselect(
    "Catégories",
    options=categories,
    default=categories,
)

selected_dates = st.sidebar.multiselect(
    "Dates de collecte",
    options=dates,
    default=dates,
    format_func=lambda d: d.strftime("%d/%m/%Y"),
)

filtered_df = df[
    df["enseigne"].isin(selected_enseignes)
    & df["categorie"].isin(selected_categories)
    & df["date_collecte"].dt.date.isin(selected_dates)
].copy()

st.write(
    f"Nombre d'observations sélectionnées : {len(filtered_df):,} / {len(df):,}".replace(",", " ")
)

if filtered_df.empty:
    st.warning("Aucune observation ne correspond aux filtres sélectionnés.")
    st.stop()


# Indicateurs clés

st.header("Indicateurs clés")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Prix moyen",
        format_kpi(average_price(filtered_df), "€"),
        border=True,
    )
    st.caption("Moyenne des prix actuels renseignés.")

with col2:
    st.metric(
        "Prix médian",
        format_kpi(median_price(filtered_df), "€"),
        border=True,
    )
    st.caption("Médiane des prix actuels renseignés.")

with col3:
    st.metric(
        "Taux de promotion",
        format_kpi(promotion_rate(filtered_df), "%"),
        border=True,
    )
    st.caption("Part des variantes en promotion parmi les statuts connus.")

with col4:
    st.metric(
        "Réduction moyenne",
        format_kpi(average_discount(filtered_df), "%"),
        border=True,
    )
    st.caption("Moyenne des réductions renseignées des variantes en promotion.")


# Visualisations

st.divider()
st.header("Visualisations")

st.caption(
    "Les graphiques sont calculés à partir des observations correspondant aux filtres sélectionnés."
)

chart1, chart2 = st.columns(2)

with chart1:
    st.pyplot(plot_average_price_by_retailer(filtered_df))
    st.caption("Comparaison des prix moyens actuels entre les enseignes.")

with chart2:
    st.pyplot(plot_price_distribution_by_retailer(filtered_df))
    st.caption("Distribution des prix, médianes et valeurs extrêmes par enseigne.")

chart3, chart4 = st.columns(2)

with chart3:
    st.pyplot(plot_promotion_rate_by_retailer(filtered_df))
    st.caption("Pourcentage de variantes en promotion pour chaque enseigne.")

with chart4:
    st.pyplot(plot_average_price_by_category_and_retailer(filtered_df))
    st.caption("Comparaison des prix moyens selon la catégorie et l'enseigne.")
