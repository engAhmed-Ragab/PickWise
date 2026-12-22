"""Optional UI interaction tests; run with python dashboard_smoke_test.py."""
from streamlit.testing.v1 import AppTest


def assert_ok(app):
    assert not app.exception, app.exception


def main():
    app = AppTest.from_file("dashboard.py", default_timeout=30).run()
    assert_ok(app)
    assert app.slider(key="round_cursor").value == 101
    assert app.metric[1].value == "+1"
    app.slider(key="round_cursor").set_value(100).run()
    assert_ok(app)
    next_button = next(b for b in app.button if b.label == "Next")
    next_button.click().run()
    assert_ok(app)
    assert app.slider(key="round_cursor").value == 101
    app.selectbox(key="view").set_value("Single policy").run()
    assert_ok(app)
    app.selectbox(key="demo_policy").set_value("split").run()
    assert_ok(app)
    app.radio(key="page").set_value("Warehouse simulator").run(timeout=30)
    assert_ok(app)
    assert [m.value for m in app.metric if m.label == "Game jobs"] == ["1/2", "2/2"]
    assert [m.value for m in app.metric if m.label == "Unsafe ticks"] == ["0", "0"]
    assert app.slider(key="nav_tick").value == 0
    app.slider(key="nav_tick").set_value(5).run()
    assert_ok(app)
    next(b for b in app.button if b.label == "Next tick").click().run()
    assert_ok(app)
    assert app.slider(key="nav_tick").value == 6
    next(b for b in app.button if b.label == "Finish").click().run()
    assert_ok(app)
    assert app.slider(key="nav_tick").value == 35
    next(b for b in app.button if b.label == "Round 100 · Normal").click().run()
    assert_ok(app)
    assert app.slider(key="nav_tick").value == 0
    assert [m.value for m in app.metric if m.label == "Game jobs"] == ["2/2", "2/2"]
    app.selectbox(key="nav_mode").set_value("Single policy").run()
    assert_ok(app)
    app.selectbox(key="nav_policy").set_value("split").run()
    assert_ok(app)
    assert len([m for m in app.metric if m.label == "Game jobs"]) == 1
    app.radio(key="page").set_value("Experiment results").run(timeout=50)
    assert_ok(app)
    assert app.metric[0].value == "54,000"
    assert app.metric[3].value == "30/30"
    app.select_slider(key="n_seeds").set_value(1).run()
    assert_ok(app)
    app.radio(key="page").set_value("Game theory lab").run()
    assert_ok(app)
    app.radio(key="game_scenario").set_value("Rush — transfer").run()
    assert_ok(app)
    assert [m.value for m in app.metric[:3]] == ["8 pts", "22 pts", "2 pts"]
    print("Dashboard UI smoke checks passed.")


if __name__ == "__main__":
    main()
