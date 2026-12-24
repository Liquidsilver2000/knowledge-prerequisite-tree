"""Streamlit smoke and guided curriculum workflow tests."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def make_app() -> AppTest:
    return AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=120).run()


def control(app: AppTest, kind: str, key: str):
    return next(item for item in getattr(app, kind) if item.key == key)


def button(app: AppTest, label: str):
    return next(item for item in app.button if item.label == label)


def all_text(app: AppTest) -> str:
    values = []
    for kind in ("markdown", "text", "caption", "info", "success", "subheader", "title"):
        values.extend(str(item.value) for item in getattr(app, kind))
    return "\n".join(values)


def test_default_dashboard_is_populated_without_exceptions():
    app = make_app()
    assert not app.exception
    assert app.title[0].value == "Knowledge Prerequisite Tree"
    assert [metric.value for metric in app.metric] == ["61 h", "Week 16", "144 h", "2"]
    rendered_text = all_text(app).casefold()
    assert "synthetic demonstration" in rendered_text
    assert "educational simulation" in rendered_text
    assert "Fixed curriculum · seed 42 · 40 skills · goal S039 · 4 h/week" in all_text(app)


def test_guided_buttons_open_compare_and_analysis():
    app = make_app()
    button(app, "Open guided experiment").click().run()
    assert app.session_state.workflow == "5 · Compare"
    assert "Guided experiment → 4 versus 8 study hours per week" in all_text(app)
    button(app, "Reset everything").click().run()
    button(app, "Inspect dependencies and weekly schedule").click().run()
    assert app.session_state.workflow == "3 · Analysis"
    assert "Analysis → selected skill, graph, and week" in all_text(app)


def test_preparation_reveals_skills_edges_and_quality_checks():
    app = make_app()
    control(app, "radio", "workflow").set_value("2 · Preparation").run()
    assert not app.exception
    assert app.dataframe[0].value.shape[0] == 18
    text = all_text(app)
    assert "Graph and data checks" in text
    assert "Directed prerequisite edges" in text
    assert "Modeling assumption: known-skill assertions" in text
    edges = app.dataframe[-1].value
    assert len(edges) == 53


def test_shared_skill_selection_updates_analysis_detail():
    app = make_app()
    control(app, "radio", "workflow").set_value("3 · Analysis").run()
    control(app, "selectbox", "selected_skill").set_value("S026").run()
    assert app.session_state.selected_skill == "S026"
    text = all_text(app)
    assert "S026 · Feature Engineering" in text
    assert "Required for goal · <strong>True</strong>" in text
    assert "Selected scheduling detail" in text


def test_weekly_capacity_changes_finish_but_not_hours():
    app = make_app()
    control(app, "slider", "weekly_hours").set_value(8).run()
    assert app.session_state.active_seed == 42
    assert [metric.value for metric in app.metric] == ["61 h", "Week 8", "144 h", "2"]
    assert "8 h/week" in all_text(app)


def test_completed_goal_produces_empty_plan_and_export_state():
    app = make_app()
    known = list(app.session_state.known_input)
    control(app, "multiselect", "known_input").set_value([*known, "S039"]).run()
    assert [metric.value for metric in app.metric] == ["0 h", "Complete", "194 h", "2"]
    assert "The goal is already known" in all_text(app)
    control(app, "radio", "workflow").set_value("5 · Compare").run()
    assert "No records match this filter" in all_text(app)


def test_evaluation_contains_baseline_and_feasibility_checks():
    app = make_app()
    control(app, "radio", "workflow").set_value("4 · Evaluation").run()
    assert not app.exception
    scenarios = app.dataframe[0].value
    assert len(scenarios) == 4
    feasibility = app.dataframe[1].value
    assert feasibility["passed"].all()
    assert "A case where the method performs poorly" in all_text(app)


def test_compare_and_export_filter_use_current_plan():
    app = make_app()
    control(app, "radio", "workflow").set_value("5 · Compare").run()
    assert "**14 skills** ready to export" in all_text(app)
    control(app, "selectbox", "result_filter").set_value("Required incl. known").run()
    assert "**15 skills** ready to export" in all_text(app)
    assert "No settings changed" in all_text(app)


def test_data_seed_changes_only_after_explicit_generation():
    app = make_app()
    control(app, "number_input", "seed_input").set_value(43).run()
    assert app.session_state.active_seed == 42
    control(app, "selectbox", "skills_input").set_value(48).run()
    assert app.session_state.active_skills == 40
    button(app, "Generate fixed sample").click().run()
    assert app.session_state.active_seed == 43
    assert app.session_state.active_skills == 48
    assert "Fixed curriculum · seed 43 · 48 skills" in all_text(app)


def test_goal_change_and_one_click_default_restore_selection_and_metrics():
    app = make_app()
    control(app, "selectbox", "goal_input").set_value("S040").run()
    assert app.session_state.selected_skill == "S040"
    control(app, "slider", "weekly_hours").set_value(8).run()
    button(app, "One-click default scenario").click().run()
    assert app.session_state.goal_input == "S039"
    assert app.session_state.selected_skill == "S039"
    assert app.session_state.weekly_hours == 4
    assert app.session_state.workflow == "5 · Compare"
    button(app, "Reset everything").click().run()
    assert app.session_state.workflow == "1 · Inputs"
    assert [metric.value for metric in app.metric] == ["61 h", "Week 16", "144 h", "2"]


def test_case_study_dialog_opens_and_explicit_close_updates_state():
    app = make_app()
    button(app, "View Case Study").click().run()
    assert app.session_state.show_case is True
    text = all_text(app)
    assert "Executive summary" in text
    assert "Measured results" in text
    assert "Guided experiment" in text
    button(app, "Close case study").click().run()
    assert app.session_state.show_case is False
    assert not app.exception
