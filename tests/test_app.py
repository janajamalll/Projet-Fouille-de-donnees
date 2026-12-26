from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"


def load_app():
    return AppTest.from_file(str(APP_PATH), default_timeout=60).run()


def test_app_starts():
    app = load_app()

    assert not app.exception
    assert len(app.title) == 1
    assert app.title[0].value == "Analyse du marché du prêt-à-porter"


def test_app_displays_kpis():
    app = load_app()

    assert not app.exception
    assert len(app.metric) == 4

    labels = {metric.label for metric in app.metric}

    assert labels == {
        "Prix moyen",
        "Prix médian",
        "Taux de promotion",
        "Réduction moyenne",
    }


def test_app_displays_filters():
    app = load_app()

    assert not app.exception
    assert len(app.sidebar.multiselect) == 3

    labels = {widget.label for widget in app.sidebar.multiselect}

    assert labels == {
        "Enseignes",
        "Catégories",
        "Dates de collecte",
    }


def test_app_displays_visualizations():
    app = load_app()

    assert not app.exception
    assert any(header.value == "Visualisations" for header in app.header)

    images = [element for element in app if type(element).__name__ == "Image"]
    assert len(images) == 4


def test_app_filtered_data():
    app = load_app()

    initial_values = [metric.value for metric in app.metric]

    app.sidebar.multiselect[0].set_value(["C&A"]).run()

    assert not app.exception
    assert len(app.metric) == 4
    assert app.sidebar.multiselect[0].value == ["C&A"]

    images = [element for element in app if type(element).__name__ == "Image"]
    assert len(images) == 4

    filtered_values = [metric.value for metric in app.metric]
    assert filtered_values != initial_values


def test_app_empty_selection():
    app = load_app()

    app.sidebar.multiselect[0].set_value([]).run()

    assert not app.exception
    assert len(app.metric) == 0
    assert any("Aucune observation ne correspond" in warning.value for warning in app.warning)
