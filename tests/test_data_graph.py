"""Curriculum generation, schema, and DAG validation tests."""

from __future__ import annotations

import networkx as nx
import pandas as pd
import pytest

from data.generate_data import generate_curriculum
from src.preprocessing import build_curriculum_graph, quality_checks


def test_generation_is_reproducible(skills_edges):
    skills, edges = skills_edges
    repeated_skills, repeated_edges = generate_curriculum(seed=42, n_skills=40)
    pd.testing.assert_frame_equal(skills, repeated_skills)
    pd.testing.assert_frame_equal(edges, repeated_edges)


def test_default_schema_levels_and_quality(skills, graph):
    assert len(skills) == 40
    assert skills["skill_id"].is_unique
    assert skills["skill"].is_unique
    assert set(skills["level"]) == {0, 1, 2, 3, 4, 5}
    assert not skills.isna().any().any()
    assert (skills["required_hours"] > 0).all()
    assert skills["mastery"].between(0, 1).all()
    assert quality_checks(graph) == {
        "skills": 40,
        "edges": 53,
        "levels": 6,
        "root_skills": 5,
        "leaf_skills": 7,
        "isolated_skills": 0,
        "shared_prerequisites": 17,
        "missing_values": 0,
        "cycles": 0,
    }


def test_edges_use_prerequisite_to_dependent_direction(graph, edges):
    assert nx.is_directed_acyclic_graph(graph)
    for source, target in graph.edges:
        assert graph.nodes[source]["level"] < graph.nodes[target]["level"]
    assert ("S026", "S039") in graph.edges
    assert ("S032", "S039") in graph.edges
    assert set(graph.predecessors("S039")) == {"S026", "S032"}


def test_default_goal_has_exactly_two_shared_direct_prerequisites(graph):
    shared = [node for node in graph.predecessors("S039") if graph.out_degree(node) > 1]
    assert sorted(shared) == ["S026", "S032"]
    assert graph.out_degree("S026") >= 3
    assert graph.out_degree("S032") >= 2


def test_default_known_skills_and_unfinished_goals(skills):
    assert skills["known_default"].sum() == 4
    assert not skills.loc[skills["level"] == 5, "known_default"].any()


def test_seed_changes_estimates_but_not_core_identifiers(skills):
    changed, _ = generate_curriculum(seed=43, n_skills=40)
    assert skills["skill_id"].equals(changed["skill_id"])
    assert skills["skill"].equals(changed["skill"])
    assert not skills[["required_hours", "mastery"]].equals(changed[["required_hours", "mastery"]])


@pytest.mark.parametrize("scale", [48, 56])
def test_larger_scales_remain_valid_dags(scale):
    skills, edges = generate_curriculum(seed=42, n_skills=scale)
    graph = build_curriculum_graph(skills, edges)
    assert len(graph) == scale
    assert nx.is_directed_acyclic_graph(graph)
    assert set(graph.predecessors("S039")) == {"S026", "S032"}
    assert skills.iloc[-1]["level"] == 5


@pytest.mark.parametrize("seed", [0, 1_000_000])
def test_invalid_seed_is_rejected(seed):
    with pytest.raises(ValueError, match="seed must be between"):
        generate_curriculum(seed=seed)


@pytest.mark.parametrize("count", [39, 81])
def test_invalid_scale_is_rejected(count):
    with pytest.raises(ValueError, match="n_skills must be between"):
        generate_curriculum(n_skills=count)


def test_duplicate_skill_id_is_rejected(skills, edges):
    changed = skills.copy()
    changed.loc[1, "skill_id"] = changed.loc[0, "skill_id"]
    with pytest.raises(ValueError, match="must be unique"):
        build_curriculum_graph(changed, edges)


def test_unknown_edge_endpoint_is_rejected(skills, edges):
    changed = edges.copy()
    changed.loc[0, "prerequisite_id"] = "UNKNOWN"
    with pytest.raises(ValueError, match="unknown skill"):
        build_curriculum_graph(skills, changed)


def test_self_prerequisite_is_rejected(skills, edges):
    changed = edges.copy()
    changed.loc[0, "dependent_id"] = changed.loc[0, "prerequisite_id"]
    with pytest.raises(ValueError, match="Self-prerequisite"):
        build_curriculum_graph(skills, changed)


def test_cycle_has_useful_error(graph_factory):
    with pytest.raises(ValueError, match="contains a cycle"):
        graph_factory(
            [("A", 0, 4, 0.0), ("B", 1, 4, 0.0)],
            [("A", "B"), ("B", "A")],
        )


def test_nonpositive_hours_are_rejected(graph_factory):
    with pytest.raises(ValueError, match="Required hours must be positive"):
        graph_factory([("A", 0, 0, 0.0)], [])
