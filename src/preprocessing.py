"""Curriculum schema validation and NetworkX graph construction."""

from __future__ import annotations

import networkx as nx
import pandas as pd

SKILL_COLUMNS = ["skill_id", "skill", "level", "required_hours", "mastery", "known_default"]
EDGE_COLUMNS = ["prerequisite_id", "dependent_id"]


def assert_dag(graph: nx.DiGraph) -> None:
    if not nx.is_directed_acyclic_graph(graph):
        try:
            cycle = nx.find_cycle(graph, orientation="original")
            nodes = []
            for source, target, _ in cycle:
                if source not in nodes:
                    nodes.append(source)
                if target not in nodes:
                    nodes.append(target)
            detail = " → ".join(nodes)
        except nx.NetworkXNoCycle:
            detail = "unknown cycle"
        raise ValueError(f"Curriculum contains a cycle and cannot be scheduled: {detail}")


def build_curriculum_graph(skills: pd.DataFrame, edges: pd.DataFrame) -> nx.DiGraph:
    missing_skills = set(SKILL_COLUMNS).difference(skills.columns)
    missing_edges = set(EDGE_COLUMNS).difference(edges.columns)
    if missing_skills or missing_edges:
        raise ValueError(
            f"Missing curriculum columns: skills={sorted(missing_skills)}, edges={sorted(missing_edges)}"
        )
    if skills["skill_id"].duplicated().any() or skills["skill"].duplicated().any():
        raise ValueError("Skill IDs and names must be unique")
    if skills[SKILL_COLUMNS].isna().any().any():
        raise ValueError("Curriculum fields cannot contain missing values")
    if not skills["level"].between(0, 5).all():
        raise ValueError("Skill levels must be between 0 and 5")
    if (skills["required_hours"] <= 0).any():
        raise ValueError("Required hours must be positive")
    if not skills["mastery"].between(0, 1).all():
        raise ValueError("Mastery must be between 0 and 1")
    graph = nx.DiGraph()
    for row in skills.itertuples(index=False):
        graph.add_node(
            row.skill_id,
            skill=row.skill,
            level=int(row.level),
            required_hours=int(row.required_hours),
            mastery=float(row.mastery),
            known_default=bool(row.known_default),
        )
    known_ids = set(graph.nodes)
    for row in edges.itertuples(index=False):
        source = row.prerequisite_id
        target = row.dependent_id
        if source not in known_ids or target not in known_ids:
            raise ValueError(f"Edge references an unknown skill: {source} → {target}")
        if source == target:
            raise ValueError(f"Self-prerequisite is not allowed: {source}")
        graph.add_edge(source, target)
    assert_dag(graph)
    for source, target in graph.edges:
        if graph.nodes[source]["level"] >= graph.nodes[target]["level"]:
            raise ValueError(f"Edges must point from lower to higher levels: {source} → {target}")
    return graph


def skills_frame(graph: nx.DiGraph) -> pd.DataFrame:
    rows = []
    for skill_id, attributes in graph.nodes(data=True):
        rows.append(
            {
                "skill_id": skill_id,
                **attributes,
                "prerequisites": tuple(sorted(graph.predecessors(skill_id))),
                "dependents": tuple(sorted(graph.successors(skill_id))),
            }
        )
    return pd.DataFrame(rows).sort_values("skill_id").reset_index(drop=True)


def quality_checks(graph: nx.DiGraph) -> dict[str, int]:
    return {
        "skills": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "levels": len({attributes["level"] for _, attributes in graph.nodes(data=True)}),
        "root_skills": sum(graph.in_degree(node) == 0 for node in graph),
        "leaf_skills": sum(graph.out_degree(node) == 0 for node in graph),
        "isolated_skills": sum(graph.degree(node) == 0 for node in graph),
        "shared_prerequisites": sum(graph.out_degree(node) > 1 for node in graph),
        "missing_values": 0,
        "cycles": int(not nx.is_directed_acyclic_graph(graph)),
    }
