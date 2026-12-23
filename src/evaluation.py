"""Scenario comparison and independent curriculum feasibility metrics."""

from __future__ import annotations

import networkx as nx
import pandas as pd

from src.model import (
    build_full_curriculum_plan,
    build_study_plan,
    verify_plan_and_schedule,
    weekly_schedule,
)


def finish_week(schedule: pd.DataFrame) -> int:
    return int(schedule["week"].max()) if not schedule.empty else 0


def scenario_metrics(
    graph: nx.DiGraph,
    goal: str,
    known_skills: set[str],
    weekly_hours: int,
) -> dict[str, float | int | bool]:
    focused = build_study_plan(graph, goal, known_skills)
    baseline = build_full_curriculum_plan(graph, known_skills)
    schedule = weekly_schedule(focused.plan, weekly_hours)
    baseline_schedule = weekly_schedule(baseline.plan, weekly_hours)
    errors = verify_plan_and_schedule(graph, focused.plan, schedule, known_skills, weekly_hours)
    baseline_errors = verify_plan_and_schedule(
        graph, baseline.plan, baseline_schedule, known_skills, weekly_hours
    )
    focused_finish = finish_week(schedule)
    baseline_finish = finish_week(baseline_schedule)
    return {
        "weekly_hours": weekly_hours,
        "plan_hours": focused.total_hours,
        "finish_week": focused_finish,
        "saved_hours": baseline.total_hours - focused.total_hours,
        "saved_weeks": baseline_finish - focused_finish,
        "planned_skills": len(focused.plan),
        "required_skills": len(focused.required_ids),
        "shared_prerequisites": len(focused.shared_prerequisites),
        "baseline_hours": baseline.total_hours,
        "baseline_finish": baseline_finish,
        "feasible": not errors and not baseline_errors,
    }


def scenario_table(
    graph: nx.DiGraph,
    goal: str,
    known_skills: set[str],
    current_weekly_hours: int,
) -> pd.DataFrame:
    rows = []
    for weekly_hours in sorted({4, 8, current_weekly_hours}):
        metrics = scenario_metrics(graph, goal, known_skills, weekly_hours)
        rows.append({"method": f"Prerequisite-focused · {weekly_hours} h/week", **metrics})
    for weekly_hours in (4, 8):
        metrics = scenario_metrics(graph, goal, known_skills, weekly_hours)
        rows.append(
            {
                "method": f"Full curriculum baseline · {weekly_hours} h/week",
                "weekly_hours": weekly_hours,
                "plan_hours": metrics["baseline_hours"],
                "finish_week": metrics["baseline_finish"],
                "saved_hours": 0,
                "saved_weeks": 0,
                "planned_skills": len(build_full_curriculum_plan(graph, known_skills).plan),
                "required_skills": metrics["required_skills"],
                "shared_prerequisites": metrics["shared_prerequisites"],
                "baseline_hours": metrics["baseline_hours"],
                "baseline_finish": metrics["baseline_finish"],
                "feasible": metrics["feasible"],
            }
        )
    return pd.DataFrame(rows)


def feasibility_table(
    graph: nx.DiGraph,
    plan: pd.DataFrame,
    schedule: pd.DataFrame,
    known_skills: set[str],
    weekly_hours: int,
) -> pd.DataFrame:
    errors = verify_plan_and_schedule(graph, plan, schedule, known_skills, weekly_hours)
    ids = plan["skill_id"].tolist()
    completed = set(known_skills)
    dependencies_valid = True
    for row in plan.itertuples(index=False):
        if not set(graph.predecessors(row.skill_id)).issubset(completed):
            dependencies_valid = False
        completed.add(row.skill_id)
    reference_valid = True
    if not plan.empty:
        subgraph = graph.subgraph(ids)
        reference_valid = list(nx.topological_sort(subgraph)) and nx.is_directed_acyclic_graph(subgraph)
    checks = [
        ("Directed acyclic graph", nx.is_directed_acyclic_graph(graph), "NetworkX cycle check"),
        ("No duplicate planned skills", len(ids) == len(set(ids)), f"{len(ids)} unique planned rows"),
        ("Every prerequisite precedes dependent", dependencies_valid, "Known or earlier plan row"),
        (
            "Independent topological subgraph",
            bool(reference_valid),
            "Reference topological sort is available",
        ),
        (
            "Weekly capacity respected",
            not any("capacity" in error for error in errors),
            f"≤ {weekly_hours} h/week",
        ),
        (
            "Allocated hours match plan",
            not any("hours" in error for error in errors),
            "Every planned skill is fully allocated",
        ),
    ]
    return pd.DataFrame(
        [{"check": name, "passed": bool(passed), "detail": detail} for name, passed, detail in checks]
    )
