"""Graph and schedule visualization regression checks."""

from __future__ import annotations

from src.visualization import graph_figure, hours_distribution_figure, weekly_figure


def test_graph_uses_every_skill_once_across_categories(graph, known, study):
    figure = graph_figure(
        graph,
        set(study.required_ids),
        set(study.plan["skill_id"]),
        known,
        "S039",
        "S039",
    )
    category_traces = figure.data[2:6]
    assert sum(len(trace.x) for trace in category_traces) == len(graph)
    assert len(figure.data) == 7
    assert figure.data[2].name == "Other"
    assert figure.data[3].name == "Known · excluded"
    assert figure.data[4].name == "Study plan"
    assert figure.data[5].name == "Goal"
    assert figure.data[6].name == "Selected"


def test_weekly_chart_marks_selected_skill_and_capacity(schedule4):
    figure = weekly_figure(schedule4, "S039", 4)
    assert len(figure.data[0].x) == 16
    assert sum(figure.data[0].y) == 61
    assert figure.data[0].marker.pattern.shape[-4:] == ("/", "/", "/", "/")
    assert figure.layout.shapes[0].y0 == 4


def test_empty_schedule_has_helpful_annotation():
    import pandas as pd

    from src.model import SCHEDULE_COLUMNS

    figure = weekly_figure(pd.DataFrame(columns=SCHEDULE_COLUMNS), "S039", 4)
    assert "Goal already completed" in figure.layout.annotations[0].text


def test_hours_distribution_covers_six_levels(graph):
    figure = hours_distribution_figure(graph)
    assert len(figure.data) == 1
    assert tuple(figure.data[0].x) == (0, 1, 2, 3, 4, 5)
    assert len(figure.data[0].y) == 6
