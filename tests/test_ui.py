"""Exercise the UI through real Streamlit widget reruns."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def open_app():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    return app


def test_reruns_preserve_inflight_cargo_and_closure():
    app = open_app()
    app.selectbox(key="dataset").set_value("Internal").run()
    app.selectbox(key="benchmark_choice").set_value("Road closure").run()
    for _ in range(7):
        app.button(key="step_sim").click().run()
    engine = app.session_state["engine"]
    assert engine.time == 7
    before = engine.snapshot()["vans"][0]
    assert before["load"] == 8 and before["edge"]["road"] == "R02"
    app.selectbox(key="road_selection").set_value("R03").run()
    app.button(key="block_road").click().run()
    engine = app.session_state["engine"]
    after = engine.snapshot()["vans"][0]
    assert engine.time == 7 and engine.roads["R03"]["blocked"] is True
    assert (after["load"], after["edge"]) == (before["load"], before["edge"])
    assert after["changed"] and after["route"] != before["route"]
    app.button(key="reopen_road").click().run()
    assert app.session_state["engine"].roads["R03"]["blocked"] is False
    app.button(key="finish_sim").click().run()
    assert app.session_state["engine"].status == "Balanced"
    app.button(key="reset_sim").click().run()
    assert app.session_state["engine"].time == 0
    assert not app.exception


def test_shared_default_and_fleet_comparison():
    app = open_app()
    assert app.selectbox(key="dataset").value == "Shared v2"
    assert app.selectbox(key="shared_case").value == "easy_daytime_s11"
    assert app.selectbox(key="period_input").disabled
    app.button(key="step_sim").click().run()
    app.button(key="compare_fleets").click().run()
    rows, _ = app.session_state["fleet_result"]
    assert [r["vans"] for r in rows] == [2, 3, 4, 5]
    assert app.session_state["engine"].time == 1
    assert not app.exception
