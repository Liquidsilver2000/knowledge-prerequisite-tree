"""Settings, filters, and export tests for curriculum plans."""

from __future__ import annotations

import io
import json

import pandas as pd
import pytest

from src.workflow import (
    DEFAULT_SETTINGS,
    filter_results,
    reset_settings,
    results_to_csv,
    settings_changes,
    settings_to_json,
)


def test_reset_returns_independent_default_copy():
    changed = reset_settings()
    changed["weekly_hours"] = 20
    assert reset_settings() == DEFAULT_SETTINGS
    assert DEFAULT_SETTINGS["weekly_hours"] == 4
    assert DEFAULT_SETTINGS["goal"] == "S039"


def test_settings_changes_include_capacity_goal_and_known_count():
    current = {
        "seed": 7,
        "n_skills": 48,
        "weekly_hours": 8,
        "goal": "S040",
        "known_count": 9,
    }
    reference = {**reset_settings(), "known_count": 4}
    assert settings_changes(current, reference) == [
        "random seed: 42 → 7",
        "skill count: 40 skills → 48 skills",
        "weekly capacity: 4 h/week → 8 h/week",
        "target skill: S039 → S040",
        "known-skill count: 4 → 9",
    ]


def test_unchanged_settings_have_no_change_message():
    assert settings_changes(reset_settings()) == []


def _export_frame(graph, study, known):
    from src.preprocessing import skills_frame

    frame = skills_frame(graph)
    frame["known"] = frame["skill_id"].isin(known)
    frame["required_for_goal"] = frame["skill_id"].isin(study.required_ids)
    frame["remaining_hours"] = 1
    frame["plan_order"] = (
        frame["skill_id"].map(study.plan.set_index("skill_id")["plan_order"]).fillna(0).astype(int)
    )
    frame["start_week"] = 0
    frame["end_week"] = 0
    return frame


def test_study_plan_filter_has_no_duplicate_prerequisites(graph, study, known):
    frame = _export_frame(graph, study, known)
    filtered = filter_results(frame, "Study plan")
    assert len(filtered) == 14
    assert filtered["skill_id"].is_unique
    assert (filtered["plan_order"] > 0).all()


def test_required_filter_includes_known_rows(graph, study, known):
    frame = _export_frame(graph, study, known)
    filtered = filter_results(frame, "Required incl. known")
    assert len(filtered) == len(study.required_ids) == 15
    assert filtered["required_for_goal"].all()


def test_known_and_nonrequired_filters(graph, study, known):
    frame = _export_frame(graph, study, known)
    assert len(filter_results(frame, "Known skills")) == len(known)
    remaining = filter_results(frame, "Non-required remaining")
    assert not remaining["required_for_goal"].any()
    assert not remaining["known"].any()


def test_all_and_unknown_filters(graph, study, known):
    frame = _export_frame(graph, study, known)
    assert len(filter_results(frame, "All skills")) == len(graph)
    with pytest.raises(ValueError, match="Unknown result filter"):
        filter_results(frame, "Not a filter")


def test_csv_round_trip_preserves_plan_and_edges(graph, study, known):
    frame = _export_frame(graph, study, known)
    filtered = filter_results(frame, "Study plan")
    exported = pd.read_csv(io.BytesIO(results_to_csv(filtered)))
    assert len(exported) == 14
    assert exported["skill_id"].tolist() == filtered["skill_id"].tolist()
    assert exported["prerequisites"].str.contains("S", regex=False).any()
    assert "start_week" in exported


def test_empty_csv_keeps_header(graph, study, known):
    frame = _export_frame(graph, study, known).iloc[0:0]
    exported = pd.read_csv(io.BytesIO(results_to_csv(frame)))
    assert exported.empty
    assert "skill_id" in exported


def test_csv_missing_required_column_is_rejected(graph, study, known):
    frame = _export_frame(graph, study, known)
    with pytest.raises(ValueError, match="missing columns"):
        results_to_csv(frame.drop(columns="plan_order"))


def test_json_round_trip_contains_reproducible_rules():
    settings = {"seed": 42, "n_skills": 40, "weekly_hours": 4, "goal": "S039"}
    payload = json.loads(settings_to_json(settings))
    assert payload["project"] == "Knowledge Prerequisite Tree"
    assert payload["settings"] == settings
    assert payload["edge_direction"] == "prerequisite → dependent"
    assert "minus known skills" in payload["planning_rule"]
    assert "known goal returns empty plan" in payload["planning_rule"]
    assert "serial topological" in payload["schedule_rule"]
