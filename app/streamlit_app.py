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
REPORT = ROOT / "reports" / "monitoring.json"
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


def is_valid_monitoring_report(report: dict) -> bool:
    """Check that the report contains the fields needed by the application."""

    required_fields = {
        "generated_at",
        "rows",
        "freshness",
        "completeness",
        "data_quality",
        "drift",
        "failed_checks",
    }

    if not isinstance(report, dict) or not required_fields.issubset(report):
        return False

    if not isinstance(report["rows"], int):
        return False

    if not isinstance(report["failed_checks"], list):
        return False

    sections = {
        "freshness": {
            "ok",
            "last_batch",
            "total_batches",
            "age_hours",
            "threshold_hours",
            "completed",
            "problems",
        },
        "completeness": {
            "ok",
            "expected_rows",
            "observed_rows",
            "by_retailer",
            "problems",
        },
        "data_quality": {
            "ok",
            "duplicate_count",
            "missing_values",
            "problems",
        },
    }

    for name, fields in sections.items():
        section = report[name]

        if not isinstance(section, dict) or not fields.issubset(section):
            return False

        if not isinstance(section["ok"], bool):
            return False

        if not isinstance(section["problems"], list):
            return False

    age = report["freshness"]["age_hours"]

    if age is not None and not isinstance(age, (int, float)):
        return False

    tables = [
        (
            report["completeness"]["by_retailer"],
            {"expected", "observed", "missing", "unexpected", "ok"},
        ),
        (
            report["data_quality"]["missing_values"],
            {"count", "percentage"},
        ),
    ]

    for table, fields in tables:
        if not isinstance(table, dict):
            return False

        for values in table.values():
            if not isinstance(values, dict) or not fields.issubset(values):
                return False

    drift = report["drift"]

    if not isinstance(drift, dict):
        return False

    if "error" not in drift:
        for values in drift.values():
            if not isinstance(values, dict):
                return False

            if not {"method", "score", "threshold", "drifted"}.issubset(values):
                return False

            if not isinstance(values["method"], str):
                return False

    return True


def display_monitoring() -> None:
    """Display the monitoring report generated by the pipeline."""
    with st.expander("Monitoring des données", expanded=False):
        try:
            report = json.loads(REPORT.read_text(encoding="utf-8"))

        except FileNotFoundError:
            st.info("Aucun rapport de monitoring disponible.")
            return

        except (OSError, ValueError):
            st.warning("Le rapport de monitoring ne peut pas être lu.")
            return

        if not is_valid_monitoring_report(report):
            st.warning("Le rapport de monitoring est incomplet ou invalide.")
            return

        try:
            generated_at = datetime.fromisoformat(report["generated_at"])
        except (ValueError, TypeError):
            st.warning("La date du rapport de monitoring est invalide.")
            return

        # Vue d'ensemble du monitoring

        st.caption(
            f"Dernier rapport publié le "
            f"{generated_at.astimezone(UTC).strftime('%d/%m/%Y à %H:%M')} UTC."
        )

        if report["failed_checks"]:
            st.error("Un ou plusieurs contrôles du monitoring ont échoué.")

            for check in report["failed_checks"]:
                st.write(f"- {check}")

        else:
            st.success("Tous les contrôles bloquants du rapport sont validés.")

        st.write(f"Nombre d'observations contrôlées : {report['rows']:,}".replace(",", " "))

        st.caption(
            "Le monitoring concerne l'ensemble du dataset, indépendamment des filtres sélectionnés."
        )

        st.caption(
            "Consultez GitHub Actions pour vérifier les dernières "
            "exécutions du pipeline et les éventuels échecs."
        )

        st.divider()

        # Fraîcheur des données

        st.subheader("Fraîcheur des données")

        freshness = report["freshness"]

        if freshness["ok"]:
            st.success("Contrôle de fraîcheur validé.")
        else:
            st.error("Problème de fraîcheur détecté.")

        st.write(f"Lots intégrés : {freshness['last_batch']} / {freshness['total_batches']}")

        if freshness["age_hours"] is not None:
            st.write(
                f"Temps depuis le dernier rafraîchissement : {freshness['age_hours']:.2f} heures"
            )

        st.write(f"Seuil de fraîcheur : {freshness['threshold_hours']} heures")

        if freshness["completed"]:
            st.caption("La simulation est terminée. Le seuil de fraîcheur ne s'applique plus.")

        for problem in freshness["problems"]:
            st.warning(problem)

        st.divider()

        # Complétude des données

        st.subheader("Complétude des données")

        completeness = report["completeness"]

        if completeness["ok"]:
            st.success("Contrôle de complétude validé.")
        else:
            st.error("Problème de complétude détecté.")

        st.write(f"Observations attendues : {completeness['expected_rows']}")

        st.write(f"Observations présentes : {completeness['observed_rows']}")

        rows = []

        for retailer, values in completeness["by_retailer"].items():
            rows.append(
                {
                    "Enseigne": retailer,
                    "Attendues": values["expected"],
                    "Présentes": values["observed"],
                    "Manquantes": values["missing"],
                    "Inattendues": values["unexpected"],
                    "Statut": "OK" if values["ok"] else "Échec",
                }
            )

        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True)

        for problem in completeness["problems"]:
            st.warning(problem)

        st.divider()

        # Qualité des données

        st.subheader("Qualité des données")

        quality = report["data_quality"]

        if quality["ok"]:
            st.success("Contrôle de qualité validé.")
        else:
            st.error("Problème de qualité détecté.")

        duplicates = quality["duplicate_count"]

        if duplicates is not None:
            st.write(f"Nombre de doublons : {duplicates}")
        else:
            st.write("Nombre de doublons : non disponible")

        st.markdown("**Valeurs manquantes par colonne**")

        rows = []

        for column, values in quality["missing_values"].items():
            rows.append(
                {
                    "Colonne": column,
                    "Valeurs manquantes": values["count"],
                    "Pourcentage (%)": values["percentage"],
                }
            )

        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True)
        else:
            st.info("Statistiques des valeurs manquantes non disponibles.")

        st.caption(
            "Certaines valeurs manquantes sont normales, notamment "
            "le prix initial et le taux de réduction pour les articles "
            "hors promotion."
        )

        for problem in quality["problems"]:
            st.warning(problem)

        if quality.get("validation_errors"):
            st.markdown("**Détails des erreurs de validation**")
            st.write(quality["validation_errors"])

        st.divider()

        # Détection du drift

        st.subheader("Détection du drift")

        drift = report["drift"]

        st.caption("Comparaison du dernier lot intégré avec l'ensemble des lots précédents.")

        if "error" in drift:
            st.warning(f"Le drift n'a pas pu être calculé : {drift['error']}")

        else:
            methods = {
                "normalized_wasserstein": "Distance de Wasserstein normalisée",
                "absolute_proportion_difference": "Différence absolue de proportions",
                "total_variation": "Distance de variation totale",
            }

            rows = []
            drifted_variables = []

            for variable, values in drift.items():
                if values["drifted"] is None:
                    status = "Non calculable"
                elif values["drifted"]:
                    status = "Drift détecté"
                    drifted_variables.append(variable)
                else:
                    status = "Pas de drift"

                rows.append(
                    {
                        "Variable": variable,
                        "Méthode": methods.get(values["method"], values["method"]),
                        "Score": values["score"],
                        "Seuil": values["threshold"],
                        "Statut": status,
                    }
                )

            if drifted_variables:
                st.warning("Drift détecté sur : " + ", ".join(drifted_variables))

            elif not rows or all(row["Score"] is None for row in rows):
                st.info(
                    "Le drift ne peut pas être calculé en l'absence "
                    "de données de référence ou de données valides."
                )

            else:
                st.success("Aucun drift détecté parmi les variables évaluées.")

            if rows:
                st.dataframe(
                    pd.DataFrame(rows),
                    hide_index=True,
                    column_config={
                        "Score": st.column_config.NumberColumn(format="%.4f"),
                        "Seuil": st.column_config.NumberColumn(format="%.2f"),
                    },
                )

            st.caption(
                "Un drift est détecté lorsque le score dépasse le seuil défini. "
                "Il constitue une alerte non bloquante."
            )

            st.info(
                "Les différences observées entre les lots simulés peuvent "
                "être liées à leur composition, notamment à la répartition "
                "des catégories de vêtements. Elles ne représentent pas "
                "nécessairement une évolution réelle du marché."
            )


st.title("Analyse du marché du prêt-à-porter")

st.caption("Analyse des vêtements vendus en ligne chez C&A, Bonprix, Pimkie et Promod.")
display_monitoring()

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
