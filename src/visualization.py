"""Accessible curriculum DAG, schedule, and hours visualizations."""

from __future__ import annotations

import networkx as nx
import pandas as pd
import plotly.graph_objects as go

CYAN = "#42DCE8"
ORANGE = "#FFAD66"
PURPLE = "#B7A6FF"
GREEN = "#7EDB9A"
MUTED = "#9DB0C3"
TEXT = "#F4F8FB"
GRID = "rgba(112, 157, 171, 0.16)"


def style_figure(figure: go.Figure, height: int = 410) -> go.Figure:
    figure.update_layout(
        height=height,
        margin={"l": 56, "r": 24, "t": 52, "b": 54},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Segoe UI, Helvetica Neue, Arial, sans-serif", "color": TEXT, "size": 13},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        hoverlabel={"bgcolor": "#101827", "font": {"color": TEXT}},
    )
    figure.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    figure.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    return figure


def graph_positions(graph: nx.DiGraph) -> dict[str, tuple[float, float]]:
    positions = {}
    for level in range(6):
        nodes = sorted(node for node in graph if graph.nodes[node]["level"] == level)
        for index, node in enumerate(nodes):
            positions[node] = (level * 1.45, -index * 1.25 + (len(nodes) - 1) * 0.625)
    return positions


def graph_figure(
    graph: nx.DiGraph,
    required_ids: set[str],
    plan_ids: set[str],
    known_skills: set[str],
    goal: str,
    selected_skill: str,
) -> go.Figure:
    positions = graph_positions(graph)
    figure = go.Figure()
    for required, color, width in (
        (False, "rgba(157,176,195,0.16)", 1),
        (True, "rgba(66,220,232,0.38)", 1.5),
    ):
        x_values, y_values = [], []
        for source, target in graph.edges:
            is_required = source in required_ids and target in required_ids
            if is_required != required:
                continue
            x_values.extend([positions[source][0], positions[target][0], None])
            y_values.extend([positions[source][1], positions[target][1], None])
        figure.add_trace(
            go.Scatter(
                x=x_values,
                y=y_values,
                mode="lines",
                line={"color": color, "width": width},
                hoverinfo="skip",
                showlegend=False,
            )
        )
    categories = [
        (
            "Other",
            lambda node: node not in required_ids and node not in known_skills,
            MUTED,
            "circle-open",
            9,
        ),
        ("Known · excluded", lambda node: node in known_skills, ORANGE, "square", 10),
        ("Study plan", lambda node: node in plan_ids and node != goal, CYAN, "circle", 12),
        ("Goal", lambda node: node == goal, PURPLE, "diamond", 17),
    ]
    for label, predicate, color, symbol, size in categories:
        nodes = [node for node in graph if predicate(node)]
        customdata = []
        for node in nodes:
            attributes = graph.nodes[node]
            customdata.append(
                [
                    attributes["skill"],
                    attributes["level"],
                    attributes["required_hours"],
                    attributes["mastery"],
                    ", ".join(sorted(graph.predecessors(node))) or "None",
                ]
            )
        figure.add_trace(
            go.Scatter(
                x=[positions[node][0] for node in nodes],
                y=[positions[node][1] for node in nodes],
                mode="markers+text",
                text=nodes,
                textposition="top center",
                textfont={"size": 10, "color": TEXT},
                name=label,
                marker={"size": size, "color": color, "symbol": symbol, "opacity": 0.88},
                customdata=customdata,
                hovertemplate=(
                    "%{text} · %{customdata[0]}<br>Level %{customdata[1]}"
                    "<br>Required %{customdata[2]} h · mastery %{customdata[3]:.1%}"
                    "<br>Prerequisites %{customdata[4]}<extra></extra>"
                ),
            )
        )
    if selected_skill in graph:
        figure.add_trace(
            go.Scatter(
                x=[positions[selected_skill][0]],
                y=[positions[selected_skill][1]],
                mode="markers",
                name="Selected",
                marker={"size": 26, "symbol": "diamond-open", "color": ORANGE, "line": {"width": 3}},
                hoverinfo="skip",
            )
        )
    figure.update_xaxes(title="Curriculum level · edges point right", tickvals=list(range(6)))
    figure.update_yaxes(showticklabels=False, title="")
    return style_figure(figure, height=590)


def weekly_figure(schedule: pd.DataFrame, selected_skill: str, weekly_hours: int) -> go.Figure:
    if schedule.empty:
        figure = go.Figure()
        figure.add_annotation(text="Goal already completed · no schedule required", showarrow=False)
        figure.update_xaxes(visible=False)
        figure.update_yaxes(visible=False)
        return style_figure(figure, height=300)
    selected_weeks = [selected_skill in row.skill_ids for row in schedule.itertuples(index=False)]
    figure = go.Figure(
        go.Bar(
            x=schedule["week"],
            y=schedule["hours"],
            marker={
                "color": [ORANGE if selected else CYAN for selected in selected_weeks],
                "pattern": {"shape": ["/" if selected else "" for selected in selected_weeks]},
            },
            text=[
                str(hours) if remaining else ""
                for hours, remaining in zip(schedule["hours"], schedule["remaining_capacity"], strict=True)
            ],
            textposition="outside",
            customdata=schedule[["skills"]],
            hovertemplate="Week %{x}<br>%{y} allocated hours<br>%{customdata[0]}<extra></extra>",
        )
    )
    figure.add_hline(
        y=weekly_hours,
        line_color=TEXT,
        line_dash="dash",
        annotation_text=f"Cap {weekly_hours} h",
        annotation_position="top left",
    )
    figure.update_layout(showlegend=False)
    figure.update_xaxes(
        title="Week · orange / marks selected skill",
        dtick=2 if len(schedule) > 8 else 1,
    )
    figure.update_yaxes(title="Allocated study hours", range=[0, weekly_hours * 1.18])
    return style_figure(figure, height=360)


def hours_distribution_figure(graph: nx.DiGraph) -> go.Figure:
    rows = []
    for _, attributes in graph.nodes(data=True):
        rows.append(attributes)
    frame = pd.DataFrame(rows)
    grouped = frame.groupby("level").agg(
        mean_required_hours=("required_hours", "mean"),
        mean_mastery=("mastery", "mean"),
    )
    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=grouped.index,
            y=grouped["mean_required_hours"],
            name="Mean required h",
            marker={"color": CYAN},
            text=grouped["mean_required_hours"].map(lambda value: f"{value:.1f}"),
            textposition="outside",
        )
    )
    figure.update_xaxes(title="Curriculum level", dtick=1)
    figure.update_yaxes(title="Required hours per skill")
    return style_figure(figure, height=350)
