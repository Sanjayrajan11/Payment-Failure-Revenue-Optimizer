"""Headless Streamlit interaction and rendering tests against full generated data."""

import pytest
from streamlit.testing.v1 import AppTest
from src.utils.common import ROOT
from src.dashboard.views import PAGES


@pytest.mark.parametrize("page", PAGES)
def test_dashboard_page(page):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception, [e.message for e in app.exception]


def test_method_filter():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.sidebar.multiselect[0].set_value(["UPI"]).run()
    assert not app.exception
    assert app.metric[0].value.startswith("₹")


def test_live_risk_form():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.sidebar.radio[0].set_value("ML Risk Scoring").run()
    app.button[0].click().run()
    assert not app.exception
    assert any(m.label == "Failure probability" for m in app.metric)


def test_scenario_button():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.sidebar.selectbox[0].set_value("Test").run()
    app.sidebar.radio[0].set_value("Scenario Simulator").run()
    app.button[0].click().run()
    assert not app.exception
    assert any(m.label == "Intervention cost" for m in app.metric)


def test_explorer_search():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.sidebar.radio[0].set_value("Transaction Explorer").run()
    app.text_input[0].set_value("does-not-exist").run()
    assert not app.exception and app.dataframe[0].value.empty
