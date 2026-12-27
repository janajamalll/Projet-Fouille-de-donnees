"""Tests for the monitoring integration in Streamlit."""

import json
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP_PATH = ROOT / "app" / "streamlit_app.py"
REPORT_PATH = ROOT / "reports" / "monitoring.json"


def load_app():
    return AppTest.from_file(str(APP_PATH), default_timeout=60).run()


@pytest.fixture
def report():
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def mock_report(monkeypatch, content):
    """Simulate a monitoring report without modifying the real file."""
    original_read_text = Path.read_text

    def read_text(path, *args, **kwargs):
        if path == REPORT_PATH:
            if content is None:
                raise FileNotFoundError(path)

            return content

        return original_read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)


def test_monitoring_display():
    app = load_app()

    assert not app.exception

    assert any(expander.label == "Monitoring des données" for expander in app.expander)

    subtitles = {element.value for element in app.subheader}

    assert {
        "Fraîcheur des données",
        "Complétude des données",
        "Qualité des données",
        "Détection du drift",
    }.issubset(subtitles)

    assert any(
        "Tous les contrôles bloquants du rapport sont validés" in message.value
        for message in app.success
    )

    assert any("Drift détecté sur" in message.value for message in app.warning)

    assert len(app.dataframe) == 3


def test_monitoring_independent_of_filters():
    app = load_app()

    tables_before = [element.value.copy() for element in app.dataframe]

    app.sidebar.multiselect[0].set_value(["C&A"]).run()

    assert not app.exception
    assert len(app.metric) == 4
    assert len(app.dataframe) == len(tables_before)

    for before, after in zip(tables_before, app.dataframe, strict=True):
        pd.testing.assert_frame_equal(before, after.value)


def test_monitoring_empty_selection():
    app = load_app()

    app.sidebar.multiselect[0].set_value([]).run()

    assert not app.exception
    assert len(app.metric) == 0
    assert len(app.dataframe) == 3

    assert any(expander.label == "Monitoring des données" for expander in app.expander)


def test_missing_monitoring_report(monkeypatch):
    mock_report(monkeypatch, None)

    app = load_app()

    assert not app.exception
    assert len(app.metric) == 4

    assert any("Aucun rapport de monitoring disponible" in message.value for message in app.info)


def test_corrupted_monitoring_report(monkeypatch):
    mock_report(monkeypatch, "invalid json")

    app = load_app()

    assert not app.exception
    assert len(app.metric) == 4

    assert any(
        "Le rapport de monitoring ne peut pas être lu" in message.value for message in app.warning
    )


@pytest.mark.parametrize("field", ["freshness", "age_hours"])
def test_incomplete_monitoring_report(monkeypatch, report, field):
    if field == "freshness":
        del report["freshness"]
    else:
        del report["freshness"]["age_hours"]

    mock_report(monkeypatch, json.dumps(report))

    app = load_app()

    assert not app.exception
    assert len(app.metric) == 4

    assert any(
        "Le rapport de monitoring est incomplet ou invalide" in message.value
        for message in app.warning
    )


def test_failed_monitoring_check(monkeypatch, report):
    report["failed_checks"] = ["freshness"]
    report["freshness"]["ok"] = False
    report["freshness"]["completed"] = False
    report["freshness"]["problems"] = ["Le dernier rafraîchissement est trop ancien."]

    mock_report(monkeypatch, json.dumps(report))

    app = load_app()

    assert not app.exception

    assert any(
        "Un ou plusieurs contrôles du monitoring ont échoué" in message.value
        for message in app.error
    )

    assert any("Problème de fraîcheur détecté" in message.value for message in app.error)


def test_unavailable_drift(monkeypatch, report):
    for values in report["drift"].values():
        values["score"] = None
        values["drifted"] = None

    mock_report(monkeypatch, json.dumps(report))

    app = load_app()

    assert not app.exception

    assert any("Le drift ne peut pas être calculé" in message.value for message in app.info)

    drift_table = app.dataframe[2].value

    assert drift_table["Statut"].eq("Non calculable").all()


def test_drift_calculation_error(monkeypatch, report):
    report["drift"] = {"error": "Données de référence indisponibles."}

    mock_report(monkeypatch, json.dumps(report))

    app = load_app()

    assert not app.exception

    assert any("Le drift n'a pas pu être calculé" in message.value for message in app.warning)
