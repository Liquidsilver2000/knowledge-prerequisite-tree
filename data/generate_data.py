"""Generate a deterministic fictional directed acyclic curriculum graph."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

CORE_SKILLS = [
    ("Numbers", 0),
    ("Algebra Basics", 0),
    ("Reading Data", 0),
    ("Scientific Notation", 0),
    ("Logic", 0),
    ("Linear Equations", 1),
    ("Functions", 1),
    ("Descriptive Statistics", 1),
    ("Probability Basics", 1),
    ("Data Cleaning", 1),
    ("Geometry", 1),
    ("Research Methods", 1),
    ("Algebraic Functions", 2),
    ("Regression Foundations", 2),
    ("Probability Models", 2),
    ("Statistical Inference", 2),
    ("Data Visualization", 2),
    ("Python Basics", 2),
    ("Databases", 2),
    ("Experimental Design", 2),
    ("Linear Regression", 3),
    ("Classification", 3),
    ("Probability Distributions", 3),
    ("Hypothesis Testing", 3),
    ("SQL Analytics", 3),
    ("Feature Engineering", 3),
    ("Model Evaluation", 3),
    ("Causal Reasoning", 3),
    ("Regularization", 4),
    ("Tree Models", 4),
    ("Time Series", 4),
    ("Experiment Analysis", 4),
    ("Dashboards", 4),
    ("Data Pipelines", 4),
    ("Responsible Analytics", 4),
    ("Predictive Modeling Project", 5),
    ("Forecasting Project", 5),
    ("Experimentation Project", 5),
    ("Analytics Capstone", 5),
    ("Communication Capstone", 5),
]
DEFAULT_GOAL = "Analytics Capstone"


def generate_curriculum(seed: int = 42, n_skills: int = 40) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create skills and prerequisite→dependent edges; the capstone has two shared prerequisites."""
    if not 1 <= seed <= 999_999:
        raise ValueError("seed must be between 1 and 999,999")
    if not 40 <= n_skills <= 80:
        raise ValueError("n_skills must be between 40 and 80")
    rng = np.random.default_rng(seed)
    definitions = CORE_SKILLS.copy()
    definitions.extend((f"Advanced Elective {index + 1}", 5) for index in range(40, n_skills))
    rows = []
    for index, (name, level) in enumerate(definitions, start=1):
        base_hours = 6 + level * 2
        required_hours = int(np.clip(base_hours + rng.integers(-2, 4), 4, 30))
        mastery = float(np.clip(rng.normal(0.82 - level * 0.08, 0.15), 0.02, 0.95))
        if level == 5:
            mastery = min(mastery, 0.80)
        rows.append(
            {
                "skill_id": f"S{index:03d}",
                "skill": name,
                "level": level,
                "required_hours": required_hours,
                "mastery": round(mastery, 4),
                "known_default": mastery >= 0.85,
            }
        )
    skills = pd.DataFrame(rows)
    ids = skills["skill_id"].tolist()
    name_to_id = dict(zip(skills["skill"], skills["skill_id"], strict=True))
    levels = skills["level"].to_numpy()
    edges: set[tuple[str, str]] = set()
    for index in range(1, len(skills)):
        level = int(levels[index])
        if level == 0:
            continue
        previous = [i for i in range(index) if levels[i] == level - 1]
        if not previous:
            previous = list(range(index))
        offset = seed % len(previous)
        first = previous[(index + offset) % len(previous)]
        edges.add((ids[first], ids[index]))
        if (index + level) % 3 == 0:
            second = previous[(index + 2 + offset) % len(previous)]
            edges.add((ids[second], ids[index]))
        if level == 5 and len(previous) > 1 and index % 2 == 0:
            second = previous[(index + 1 + offset) % len(previous)]
            edges.add((ids[second], ids[index]))
    goal_id = name_to_id[DEFAULT_GOAL]
    edges = {(source, target) for source, target in edges if target != goal_id}
    mandatory = [
        ("Feature Engineering", "Predictive Modeling Project"),
        ("Feature Engineering", "Forecasting Project"),
        ("Feature Engineering", DEFAULT_GOAL),
        ("Experiment Analysis", "Experimentation Project"),
        ("Experiment Analysis", DEFAULT_GOAL),
        ("Regression Foundations", "Feature Engineering"),
    ]
    edges.update((name_to_id[source], name_to_id[target]) for source, target in mandatory)
    for index in range(40, len(skills)):
        level_four = ids[28:35]
        edges.add((level_four[(index + seed) % len(level_four)], ids[index]))
        edges.add((level_four[(index + seed + 2) % len(level_four)], ids[index]))
    edge_frame = (
        pd.DataFrame(sorted(edges), columns=["prerequisite_id", "dependent_id"])
        .sort_values(["dependent_id", "prerequisite_id"])
        .reset_index(drop=True)
    )
    return skills, edge_frame


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--skills", type=int, default=40)
    parser.add_argument("--output-prefix", type=Path, default=Path("data/curriculum"))
    args = parser.parse_args()
    skills, edges = generate_curriculum(args.seed, args.skills)
    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    skills_path = args.output_prefix.with_name(args.output_prefix.name + "_skills.csv")
    edges_path = args.output_prefix.with_name(args.output_prefix.name + "_edges.csv")
    skills.to_csv(skills_path, index=False)
    edges.to_csv(edges_path, index=False)
    print(f"Wrote {len(skills)} skills to {skills_path} and {len(edges)} edges to {edges_path}")


if __name__ == "__main__":
    main()
