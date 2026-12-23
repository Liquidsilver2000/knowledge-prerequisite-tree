"""Topological plans, required edge cases, and independent feasibility tests."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from src.evaluation import feasibility_table, scenario_metrics, scenario_table
from src.model import (
    build_full_curriculum_plan,
    build_study_plan,
    remaining_hours,
    skill_weeks,
    verify_plan_and_schedule,
    weekly_schedule,
)


def test_diamond_graph_schedules_shared_prerequisite_once(graph_factory):
    graph = graph_factory(
        [("A", 0, 4, 0.0), ("B", 1, 3, 0.0), ("C", 1, 2, 0.0), ("D", 2, 5, 0.0)],
        [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")],
    )
    study = build_study_plan(graph, "D", set())
    ids = study.plan["skill_id"].tolist()
    assert ids == ["A", "B", "C", "D"]
    assert len(ids) == len(set(ids))
    assert study.total_hours == 14
    assert verify_plan_and_schedule(graph, study.plan, weekly_schedule(study.plan, 4), set(), 4) == []


def test_isolated_node_is_a_valid_single_skill_plan(graph_factory):
    graph = graph_factory([("ONLY", 0, 7, 0.0)], [])
    study = build_study_plan(graph, "ONLY", set())
    schedule = weekly_schedule(study.plan, 4)
    assert study.plan["skill_id"].tolist() == ["ONLY"]
    assert study.total_hours == 7
    assert schedule["hours"].tolist() == [4, 3]
    assert verify_plan_and_schedule(graph, study.plan, schedule, set(), 4) == []


def test_completed_goal_has_empty_plan_and_schedule(graph_factory):
    graph = graph_factory([("DONE", 0, 7, 0.95)], [])
    study = build_study_plan(graph, "DONE", {"DONE"})
    schedule = weekly_schedule(study.plan, 4)
    assert study.plan.empty
    assert study.total_hours == 0
    assert schedule.empty
    assert verify_plan_and_schedule(graph, study.plan, schedule, {"DONE"}, 4) == []


def test_zero_weekly_capacity_is_rejected(study):
    with pytest.raises(ValueError, match="must be greater than zero"):
        weekly_schedule(study.plan, 0)


def test_excess_weekly_capacity_is_rejected(study):
    with pytest.raises(ValueError, match="cannot exceed 168"):
        weekly_schedule(study.plan, 169)


def test_known_intermediate_skill_is_excluded_without_losing_dependencies(graph_factory):
    graph = graph_factory(
        [("A", 0, 4, 0.0), ("B", 1, 3, 0.9), ("C", 2, 5, 0.0)],
        [("A", "B"), ("B", "C")],
    )
    study = build_study_plan(graph, "C", {"B"})
    assert study.plan["skill_id"].tolist() == ["A", "C"]
    assert study.known_required_ids == ("B",)
    assert verify_plan_and_schedule(graph, study.plan, weekly_schedule(study.plan, 4), {"B"}, 4) == []


def test_remaining_hours_round_up_fractional_work():
    assert remaining_hours({"required_hours": 10, "mastery": 0.25}) == 8
    assert remaining_hours({"required_hours": 10, "mastery": 0.95}) == 1
    assert remaining_hours({"required_hours": 10, "mastery": 1.0}) == 0


def test_full_curriculum_baseline_contains_every_nonknown_skill(graph, known):
    baseline = build_full_curriculum_plan(graph, known)
    assert len(baseline.plan) == len(graph) - len(known)
    assert set(baseline.plan["skill_id"]) == set(graph.nodes).difference(known)
    assert baseline.total_hours == 205


def test_default_plan_matches_independent_ancestor_closure(graph, known, study):
    import networkx as nx

    required = set(nx.ancestors(graph, "S039")) | {"S039"}
    assert set(study.required_ids) == required
    assert set(study.plan["skill_id"]) == required.difference(known)
    assert len(study.plan) == 14
    assert study.total_hours == 61
    assert study.shared_prerequisites == ("S026", "S032")


def test_serial_schedule_matches_hours_and_capacity(study, schedule4):
    assert schedule4["hours"].max() <= 4
    assert schedule4["hours"].sum() == study.total_hours
    assert schedule4["week"].max() == math.ceil(study.total_hours / 4) == 16
    for row in study.plan.itertuples(index=False):
        allocated = sum(
            item["hours"]
            for week in schedule4.itertuples(index=False)
            for item in week.allocations
            if item["skill_id"] == row.skill_id
        )
        assert allocated == row.remaining_hours


def test_skill_weeks_cover_split_allocations(study, schedule4):
    mapping = skill_weeks(schedule4)
    assert set(mapping) == set(study.plan["skill_id"])
    assert mapping["S039"] == (13, 16)
    assert mapping["S001"] == (1, 1)


def test_verifier_detects_duplicate_plan_rows(graph, known, study, schedule4):
    duplicate = pd.concat([study.plan, study.plan.iloc[[0]]], ignore_index=True)
    duplicate["plan_order"] = range(1, len(duplicate) + 1)
    errors = verify_plan_and_schedule(graph, duplicate, schedule4, known, 4)
    assert any("more than once" in error for error in errors)


def test_verifier_detects_dependency_order(graph, known, study, schedule4):
    changed = study.plan.copy()
    first = changed.iloc[0].copy()
    changed.iloc[0] = changed.iloc[4]
    changed.iloc[4] = first
    errors = verify_plan_and_schedule(graph, changed, schedule4, known, 4)
    assert any("starts before prerequisites" in error for error in errors)


def test_verifier_detects_capacity_violation(graph, known, study, schedule4):
    changed = schedule4.copy()
    changed.loc[0, "hours"] = 99
    errors = verify_plan_and_schedule(graph, study.plan, changed, known, 4)
    assert any("exceeds capacity" in error for error in errors)


def test_default_scenarios_match_independent_totals(graph, known):
    metrics4 = scenario_metrics(graph, "S039", known, 4)
    metrics8 = scenario_metrics(graph, "S039", known, 8)
    assert metrics4["plan_hours"] == metrics8["plan_hours"] == 61
    assert metrics4["finish_week"] == 16
    assert metrics8["finish_week"] == 8
    assert metrics4["saved_hours"] == metrics8["saved_hours"] == 144
    assert metrics4["baseline_hours"] == 205
    assert metrics4["baseline_finish"] == 52
    assert metrics8["baseline_finish"] == 26
    assert metrics4["feasible"] and metrics8["feasible"]


def test_scenario_table_includes_focused_and_identical_condition_baseline(graph, known):
    scenarios = scenario_table(graph, "S039", known, 4)
    assert len(scenarios) == 4
    assert scenarios["method"].str.startswith("Prerequisite-focused").sum() == 2
    assert scenarios["method"].str.startswith("Full curriculum baseline").sum() == 2
    assert scenarios["feasible"].all()


def test_default_feasibility_checks_all_pass(graph, known, study, schedule4):
    checks = feasibility_table(graph, study.plan, schedule4, known, 4)
    assert checks["passed"].all()
    assert len(checks) == 6
