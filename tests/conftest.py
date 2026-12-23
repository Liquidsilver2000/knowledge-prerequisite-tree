"""Shared curriculum fixtures and small graph factory."""

from __future__ import annotations

import pandas as pd
import pytest

from data.generate_data import generate_curriculum
from src.model import build_study_plan, weekly_schedule
from src.preprocessing import build_curriculum_graph


@pytest.fixture(scope="session")
def skills_edges():
    return generate_curriculum(seed=42, n_skills=40)


@pytest.fixture(scope="session")
def skills(skills_edges):
    return skills_edges[0]


@pytest.fixture(scope="session")
def edges(skills_edges):
    return skills_edges[1]


@pytest.fixture(scope="session")
def graph(skills_edges):
    return build_curriculum_graph(*skills_edges)


@pytest.fixture(scope="session")
def known(skills):
    return set(skills.loc[skills["known_default"], "skill_id"])


@pytest.fixture(scope="session")
def study(graph, known):
    return build_study_plan(graph, "S039", known)


@pytest.fixture(scope="session")
def schedule4(study):
    return weekly_schedule(study.plan, 4)


@pytest.fixture
def graph_factory():
    def make(definitions, edge_pairs):
        skills = pd.DataFrame(
            [
                {
                    "skill_id": skill_id,
                    "skill": skill_id,
                    "level": level,
                    "required_hours": hours,
                    "mastery": mastery,
                    "known_default": mastery >= 0.85,
                }
                for skill_id, level, hours, mastery in definitions
            ]
        )
        edges = pd.DataFrame(edge_pairs, columns=["prerequisite_id", "dependent_id"])
        return build_curriculum_graph(skills, edges)

    return make
