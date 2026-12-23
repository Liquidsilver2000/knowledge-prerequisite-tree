"""Actual DAG ancestor selection, topological planning, and weekly allocation."""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass

import networkx as nx
import pandas as pd

from src.preprocessing import assert_dag

PLAN_COLUMNS = [
    "skill_id",
    "skill",
    "level",
    "required_hours",
    "mastery",
    "remaining_hours",
    "plan_order",
    "prerequisites",
    "dependents",
]
SCHEDULE_COLUMNS = ["week", "skills", "hours", "remaining_capacity", "skill_ids", "allocations"]


@dataclass
class StudyPlan:
    goal: str | None
    required_ids: tuple[str, ...]
    known_required_ids: tuple[str, ...]
    shared_prerequisites: tuple[str, ...]
    plan: pd.DataFrame
    total_hours: int


def remaining_hours(attributes: dict) -> int:
    """Round up whole hours needed after fractional mastery; known rows are excluded separately."""
    return int(math.ceil(attributes["required_hours"] * (1 - attributes["mastery"]) - 1e-12))


def ordered_nodes(graph: nx.DiGraph, nodes: set[str]) -> list[str]:
    """Kahn topological sort with deterministic level/ID priority and no duplicate nodes."""
    assert_dag(graph)
    subgraph = graph.subgraph(nodes).copy()
    indegree = dict(subgraph.in_degree())
    available = [(graph.nodes[node]["level"], node) for node in subgraph if indegree[node] == 0]
    heapq.heapify(available)
    ordered = []
    while available:
        _, node = heapq.heappop(available)
        ordered.append(node)
        for dependent in sorted(subgraph.successors(node)):
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(available, (graph.nodes[dependent]["level"], dependent))
    if len(ordered) != len(nodes) or len(set(ordered)) != len(ordered):
        raise ValueError("Unable to produce a unique topological study sequence")
    return ordered


def plan_frame(graph: nx.DiGraph, nodes: set[str]) -> pd.DataFrame:
    ordered = ordered_nodes(graph, nodes)
    rows = []
    for order, skill_id in enumerate(ordered, start=1):
        attributes = graph.nodes[skill_id]
        rows.append(
            {
                "skill_id": skill_id,
                "skill": attributes["skill"],
                "level": attributes["level"],
                "required_hours": attributes["required_hours"],
                "mastery": attributes["mastery"],
                "remaining_hours": remaining_hours(attributes),
                "plan_order": order,
                "prerequisites": tuple(sorted(graph.predecessors(skill_id))),
                "dependents": tuple(sorted(graph.successors(skill_id))),
            }
        )
    return pd.DataFrame(rows, columns=PLAN_COLUMNS)


def build_study_plan(graph: nx.DiGraph, goal: str, known_skills: set[str]) -> StudyPlan:
    if goal not in graph:
        raise ValueError(f"Unknown goal skill: {goal}")
    unknown_known = known_skills.difference(graph.nodes)
    if unknown_known:
        raise ValueError(f"Unknown known skills: {sorted(unknown_known)}")
    required = set(nx.ancestors(graph, goal)) | {goal}
    known_required = required.intersection(known_skills)
    plan_nodes = set() if goal in known_skills else required.difference(known_skills)
    plan = plan_frame(graph, plan_nodes)
    shared = tuple(
        sorted(
            prerequisite for prerequisite in graph.predecessors(goal) if graph.out_degree(prerequisite) > 1
        )
    )
    return StudyPlan(
        goal=goal,
        required_ids=tuple(sorted(required)),
        known_required_ids=tuple(sorted(known_required)),
        shared_prerequisites=shared,
        plan=plan,
        total_hours=int(plan["remaining_hours"].sum()),
    )


def build_full_curriculum_plan(graph: nx.DiGraph, known_skills: set[str]) -> StudyPlan:
    unknown_known = known_skills.difference(graph.nodes)
    if unknown_known:
        raise ValueError(f"Unknown known skills: {sorted(unknown_known)}")
    plan = plan_frame(graph, set(graph.nodes).difference(known_skills))
    return StudyPlan(
        goal=None,
        required_ids=tuple(sorted(graph.nodes)),
        known_required_ids=tuple(sorted(known_skills)),
        shared_prerequisites=(),
        plan=plan,
        total_hours=int(plan["remaining_hours"].sum()),
    )


def weekly_schedule(plan: pd.DataFrame, weekly_hours: int) -> pd.DataFrame:
    """Serial earliest-feasible allocation; a skill may span weeks but is planned only once."""
    if weekly_hours <= 0:
        raise ValueError("Weekly study capacity must be greater than zero hours")
    if weekly_hours > 168:
        raise ValueError("Weekly study capacity cannot exceed 168 hours")
    if plan.empty:
        return pd.DataFrame(columns=SCHEDULE_COLUMNS)
    weeks: dict[int, dict] = {}
    week = 1
    capacity = weekly_hours
    for row in plan.itertuples(index=False):
        left = int(row.remaining_hours)
        while left > 0:
            if capacity == 0:
                week += 1
                capacity = weekly_hours
            allocated = min(left, capacity)
            current = weeks.setdefault(
                week,
                {"allocations": [], "hours": 0, "remaining_capacity": weekly_hours},
            )
            current["allocations"].append({"skill_id": row.skill_id, "skill": row.skill, "hours": allocated})
            current["hours"] += allocated
            left -= allocated
            capacity -= allocated
            current["remaining_capacity"] = capacity
    rows = []
    for week, current in sorted(weeks.items()):
        allocations = current["allocations"]
        rows.append(
            {
                "week": week,
                "skills": "; ".join(f"{item['skill']} ({item['hours']} h)" for item in allocations),
                "hours": current["hours"],
                "remaining_capacity": current["remaining_capacity"],
                "skill_ids": tuple(item["skill_id"] for item in allocations),
                "allocations": allocations,
            }
        )
    return pd.DataFrame(rows, columns=SCHEDULE_COLUMNS)


def skill_weeks(schedule: pd.DataFrame) -> dict[str, tuple[int, int]]:
    mapping: dict[str, tuple[int, int]] = {}
    for row in schedule.itertuples(index=False):
        for allocation in row.allocations:
            skill_id = allocation["skill_id"]
            start, end = mapping.get(skill_id, (row.week, row.week))
            mapping[skill_id] = (min(start, row.week), max(end, row.week))
    return mapping


def verify_plan_and_schedule(
    graph: nx.DiGraph,
    plan: pd.DataFrame,
    schedule: pd.DataFrame,
    known_skills: set[str],
    weekly_hours: int,
) -> list[str]:
    """Independent feasibility checks for uniqueness, dependencies, hours, and capacity."""
    errors = []
    ids = plan["skill_id"].tolist()
    if len(ids) != len(set(ids)):
        errors.append("A prerequisite appears more than once in the study plan")
    if plan["plan_order"].tolist() != list(range(1, len(plan) + 1)):
        errors.append("Plan order is not consecutive")
    completed = set(known_skills)
    for row in plan.itertuples(index=False):
        missing = set(graph.predecessors(row.skill_id)).difference(completed)
        if missing:
            errors.append(f"{row.skill_id} starts before prerequisites: {sorted(missing)}")
        completed.add(row.skill_id)
    allocated: dict[str, int] = {}
    for row in schedule.itertuples(index=False):
        if row.hours > weekly_hours or row.hours < 0:
            errors.append(f"Week {row.week} exceeds capacity")
        if sum(item["hours"] for item in row.allocations) != row.hours:
            errors.append(f"Week {row.week} allocation total is inconsistent")
        for item in row.allocations:
            allocated[item["skill_id"]] = allocated.get(item["skill_id"], 0) + item["hours"]
    if set(allocated) != set(ids):
        errors.append("Scheduled skill IDs do not match the plan")
    for row in plan.itertuples(index=False):
        if allocated.get(row.skill_id) != row.remaining_hours:
            errors.append(f"Allocated hours do not match remaining hours for {row.skill_id}")
    return errors
