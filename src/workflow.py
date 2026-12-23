"""Deterministic curriculum settings, filters, and export helpers."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

DEFAULT_SETTINGS: dict[str, Any] = {
    "seed": 42,
    "n_skills": 40,
    "weekly_hours": 4,
    "goal": "S039",
    "workflow": "1 · Inputs",
    "result_filter": "Study plan",
    "selected_skill": "S039",
}
RESULT_FILTERS = [
    "Study plan",
    "Required incl. known",
    "Known skills",
    "Non-required remaining",
    "All skills",
]


def reset_settings() -> dict[str, Any]:
    return DEFAULT_SETTINGS.copy()


def settings_changes(current: dict[str, Any], reference: dict[str, Any] | None = None) -> list[str]:
    base = reset_settings() if reference is None else reference
    labels = {
        "seed": "random seed",
        "n_skills": "skill count",
        "weekly_hours": "weekly capacity",
        "goal": "target skill",
        "known_count": "known-skill count",
    }
    changes = []
    for key, label in labels.items():
        if key in base and current.get(key) != base.get(key):
            before = base.get(key)
            after = current.get(key)
            if key == "n_skills":
                before = f"{before} skills"
                after = f"{after} skills"
            elif key == "weekly_hours":
                before = f"{before} h/week"
                after = f"{after} h/week"
            changes.append(f"{label}: {before} → {after}")
    return changes


def filter_results(results: pd.DataFrame, filter_name: str) -> pd.DataFrame:
    if filter_name == "Study plan":
        return results.loc[results["plan_order"] > 0].copy()
    if filter_name == "Required incl. known":
        return results.loc[results["required_for_goal"]].copy()
    if filter_name == "Known skills":
        return results.loc[results["known"]].copy()
    if filter_name == "Non-required remaining":
        return results.loc[~results["required_for_goal"] & ~results["known"]].copy()
    if filter_name == "All skills":
        return results.copy()
    raise ValueError(f"Unknown result filter: {filter_name}")


def results_to_csv(results: pd.DataFrame) -> bytes:
    ordered = [
        "skill_id",
        "skill",
        "level",
        "required_hours",
        "mastery",
        "known",
        "required_for_goal",
        "remaining_hours",
        "plan_order",
        "start_week",
        "end_week",
        "prerequisites",
        "dependents",
    ]
    missing = set(ordered).difference(results.columns)
    if missing:
        raise ValueError(f"Cannot export; missing columns: {sorted(missing)}")
    frame = results[ordered].copy()
    for column in ("prerequisites", "dependents"):
        frame[column] = frame[column].map(
            lambda values: ";".join(values) if isinstance(values, tuple) else str(values)
        )
    return frame.to_csv(index=False, float_format="%.6f").encode("utf-8")


def settings_to_json(settings: dict[str, Any]) -> bytes:
    payload = {
        "project": "Knowledge Prerequisite Tree",
        "data_kind": "fictional directed acyclic curriculum",
        "settings": settings,
        "edge_direction": "prerequisite → dependent",
        "planning_rule": "goal ancestors plus goal, minus known skills; known goal returns empty plan",
        "remaining_hours_rule": "ceil(required_hours × (1 − mastery)); known rows excluded",
        "schedule_rule": "serial topological allocation with no idle weeks and whole-hour chunks",
        "baseline": "all remaining curriculum skills under identical mastery and weekly capacity",
        "feasibility": (
            "unique plan IDs, all dependencies, allocated hours, DAG, and weekly capacity verified"
        ),
    }
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
