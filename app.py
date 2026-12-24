"""Streamlit dashboard for a fictional prerequisite curriculum DAG."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from data.generate_data import generate_curriculum
from src.evaluation import feasibility_table, finish_week, scenario_metrics, scenario_table
from src.model import (
    build_full_curriculum_plan,
    build_study_plan,
    remaining_hours,
    skill_weeks,
    weekly_schedule,
)
from src.preprocessing import build_curriculum_graph, quality_checks, skills_frame
from src.visualization import graph_figure, hours_distribution_figure, weekly_figure
from src.workflow import (
    DEFAULT_SETTINGS,
    RESULT_FILTERS,
    filter_results,
    reset_settings,
    results_to_csv,
    settings_changes,
    settings_to_json,
)

WORKFLOW_STEPS = ["1 · Inputs", "2 · Preparation", "3 · Analysis", "4 · Evaluation", "5 · Compare"]
st.set_page_config(
    page_title="Knowledge Prerequisite Tree", page_icon="◆", layout="wide", initial_sidebar_state="auto"
)
st.markdown("""<style>
[data-testid="stMainBlockContainer"]{padding-top:3.75rem!important}
.simulation-label {
    display:inline-flex;
    align-items:center;
    width:fit-content;
    max-width:100%;
    color:#42DCE8;
    background:rgba(66,220,232,.08);
    border:1px solid rgba(66,220,232,.35);
    border-radius:999px;
    padding:7px 16px;
    font-size:11px;
    line-height:1.4;
    font-weight:700;
    letter-spacing:1.25px;
    text-transform:uppercase;
    white-space:normal;
    overflow-wrap:anywhere;
    margin:0 0 20px;
}
h1 {
    color:#F8FAFC!important;
    font-size:clamp(24px,4vw,44px)!important;
    font-weight:800!important;
    line-height:1.18!important;
    margin:0 0 8px!important;
}
</style>""",unsafe_allow_html=True)
st.markdown(
    """
<style>
:root {
    --navy: #080C16; --panel: rgba(16, 24, 39, 0.84); --cyan: #42DCE8;
    --orange: #FFAD66; --heading: #F4F8FB; --muted: #A9BACA;
    --border: rgba(66, 220, 232, 0.22);
}
.stApp { background: var(--navy); color: var(--heading); }
[data-testid="stMainBlockContainer"] { max-width: 1500px; padding-top: 2rem; padding-bottom: 4rem; }
[data-testid="stSidebar"] { background: #0C1320; border-right: 1px solid var(--border); }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 1rem; }
html, body, [class*="css"] {
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 16px; line-height: 1.6;
}
h1, h2, h3 { color: var(--heading); letter-spacing: -0.025em; line-height: 1.15; }
h1 { font-size: clamp(2.2rem, 4vw, 4.2rem); max-width: 980px; margin-bottom: 0.7rem; }
h2 { font-size: clamp(1.55rem, 2.3vw, 2.15rem); margin-top: 1.4rem; }
h3 { font-size: 1.15rem; }
p, li { color: #C5D1DD; }
.simulation-label {
    display: inline-block; color: var(--cyan); border: 1px solid var(--border); border-radius: 999px;
    padding: 0.25rem 0.72rem; font-size: 0.77rem; font-weight: 700;
    letter-spacing: 0.09em; text-transform: uppercase; margin-bottom: 1.25rem;
}
.lede { font-size: 1.16rem; max-width: 790px; color: #C5D1DD; }
.action-note { color: var(--cyan); font-weight: 650; margin: 0.5rem 0 1.4rem; }
.run-stamp {
    color: var(--muted); font-size: 0.84rem; font-variant-numeric: tabular-nums;
    border-top: 1px solid var(--border); padding-top: 0.9rem; margin-top: 1.5rem;
}
[data-testid="stMetric"] {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    padding: 1rem 1.1rem; min-height: 142px;
}
[data-testid="stMetricLabel"] { color: #B7C6D4; font-size: 0.88rem; }
[data-testid="stMetricValue"] { color: var(--heading); font-size: 2rem; font-variant-numeric: tabular-nums; }
[data-testid="stMetricDelta"] { font-size: 0.78rem; }
[data-testid="stDataFrame"], [data-testid="stPlotlyChart"], [data-testid="stExpander"] {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
}
[data-testid="stPlotlyChart"] { padding: 0.3rem; overflow: hidden; }
[data-testid="stExpander"] { padding: 0 0.7rem; }
[data-testid="stRadio"] > div { gap: 0.45rem; }
[data-testid="stRadio"] label {
    background: rgba(16, 24, 39, 0.72); border: 1px solid transparent;
    padding: 0.55rem 0.8rem; border-radius: 8px;
}
[data-testid="stRadio"] label:has(input:checked) {
    border-color: var(--cyan); background: rgba(66, 220, 232, 0.09);
}
.stButton button, .stDownloadButton button {
    min-height: 44px; border-radius: 8px; border: 1px solid var(--border);
    background: #132333; color: var(--heading); font-weight: 650;
    transition: background-color 160ms ease-out, border-color 160ms ease-out;
}
.stButton button:hover, .stDownloadButton button:hover {
    background: #193142; border-color: var(--cyan); color: var(--heading);
}
.stButton button[kind="primary"] { background: var(--cyan); color: #071217; }
.stButton button[kind="primary"] p,
.stButton button[kind="primary"] span { color: #071217; }
.stButton button[kind="primary"]:hover,
.stButton button[kind="primary"]:hover p,
.stButton button[kind="primary"]:hover span { background: #7BE8F0; color: #071217; }
button:focus-visible, a:focus-visible, input:focus-visible, [tabindex]:focus-visible {
    outline: 3px solid var(--cyan) !important; outline-offset: 3px !important;
}
[role="dialog"] { max-height: 86vh; overflow-y: auto; }
.decision-callout {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    padding: 1rem 1.2rem; margin: 0.5rem 0 1rem;
}
.decision-callout strong { color: var(--heading); }
hr { border-color: var(--border) !important; }
@media (max-width: 700px) {
    [data-testid="stMainBlockContainer"] { padding: 4.5rem 0.85rem 3rem; }
    [data-testid="stHorizontalBlock"] { flex-direction: column; }
    [data-testid="stColumn"] { width: 100% !important; flex: 1 1 100% !important; min-width: 0 !important; }
    [data-testid="stRadio"] > div { flex-direction: row; flex-wrap: wrap; gap: 0.35rem; }
    [data-testid="stRadio"] label { padding: 0.45rem 0.6rem; }
    h1 { font-size: 2rem; }
}
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important; transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }
}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Generating the curriculum DAG and validating every edge…")
def load_curriculum(seed: int, n_skills: int):
    skills, edges = generate_curriculum(seed=seed, n_skills=n_skills)
    graph = build_curriculum_graph(skills, edges)
    return skills, edges, graph


def open_compare() -> None:
    st.session_state.workflow = "5 · Compare"


def open_analysis() -> None:
    st.session_state.workflow = "3 · Analysis"


def open_case() -> None:
    st.session_state.show_case = True


def close_case() -> None:
    st.session_state.show_case = False


def choose_goal() -> None:
    st.session_state.selected_skill = st.session_state.goal_input


def generate_sample() -> None:
    seed = int(st.session_state.seed_input)
    count = int(st.session_state.skills_input)
    st.session_state.active_seed = seed
    st.session_state.active_skills = count
    skills, _, _ = load_curriculum(seed, count)
    st.session_state.known_input = skills.loc[skills["known_default"], "skill_id"].tolist()
    st.session_state.goal_input = DEFAULT_SETTINGS["goal"]
    st.session_state.selected_skill = DEFAULT_SETTINGS["selected_skill"]


def restore_default_scenario() -> None:
    defaults = reset_settings()
    st.session_state.active_seed = defaults["seed"]
    st.session_state.active_skills = defaults["n_skills"]
    st.session_state.seed_input = defaults["seed"]
    st.session_state.skills_input = defaults["n_skills"]
    st.session_state.weekly_hours = defaults["weekly_hours"]
    st.session_state.goal_input = defaults["goal"]
    st.session_state.workflow = "5 · Compare"
    st.session_state.result_filter = defaults["result_filter"]
    st.session_state.selected_skill = defaults["selected_skill"]
    skills, _, _ = load_curriculum(defaults["seed"], defaults["n_skills"])
    st.session_state.known_input = skills.loc[skills["known_default"], "skill_id"].tolist()


def reset_all() -> None:
    restore_default_scenario()
    st.session_state.workflow = DEFAULT_SETTINGS["workflow"]
    st.session_state.show_case = False


for key, value in (
    ("active_seed", DEFAULT_SETTINGS["seed"]),
    ("active_skills", DEFAULT_SETTINGS["n_skills"]),
    ("workflow", DEFAULT_SETTINGS["workflow"]),
    ("result_filter", DEFAULT_SETTINGS["result_filter"]),
    ("show_case", False),
    ("selected_skill", DEFAULT_SETTINGS["selected_skill"]),
    ("goal_input", DEFAULT_SETTINGS["goal"]),
):
    st.session_state.setdefault(key, value)

skills, edges, graph = load_curriculum(int(st.session_state.active_seed), int(st.session_state.active_skills))
default_known = skills.loc[skills["known_default"], "skill_id"].tolist()
st.session_state.setdefault("known_input", default_known)
name_by_id = dict(zip(skills["skill_id"], skills["skill"], strict=True))
id_by_name = {name: skill_id for skill_id, name in name_by_id.items()}
if st.session_state.selected_skill not in graph:
    st.session_state.selected_skill = DEFAULT_SETTINGS["selected_skill"]

with st.sidebar:
    st.markdown("### Experiment controls")
    st.caption("Curriculum data changes only when you explicitly generate a sample.")
    st.number_input("Random seed", min_value=1, max_value=999_999, value=42, key="seed_input")
    st.selectbox(
        "Dataset scale",
        options=[40, 48, 56],
        index=0,
        format_func=lambda value: f"{value} skills",
        key="skills_input",
    )
    st.button("Generate fixed sample", on_click=generate_sample, width="stretch")
    st.divider()
    st.selectbox(
        "Target skill",
        options=skills["skill_id"].tolist(),
        format_func=lambda value: f"{value} · {name_by_id[value]}",
        key="goal_input",
        on_change=choose_goal,
    )
    st.multiselect(
        "Known skills · excluded",
        options=skills["skill_id"].tolist(),
        format_func=lambda value: f"{value} · {name_by_id[value]}",
        key="known_input",
        help=(
            "Known skills are asserted complete. Their prerequisites are required only "
            "when another planned skill needs them."
        ),
    )
    st.slider(
        "Study hours per week",
        min_value=1,
        max_value=20,
        value=4,
        step=1,
        key="weekly_hours",
    )
    st.button(
        "One-click default scenario",
        on_click=restore_default_scenario,
        width="stretch",
        help="Restore seed 42, 40 skills, Analytics Capstone, and 4 h/week.",
    )
    st.button("Reset everything", on_click=reset_all, width="stretch")
    st.divider()
    st.caption(
        "Fictional curriculum only. Plans are deterministic feasibility examples, "
        "not personalized learning advice or measured time-to-mastery."
    )

goal = str(st.session_state.goal_input)
known = set(st.session_state.known_input)
weekly_hours = int(st.session_state.weekly_hours)
study = build_study_plan(graph, goal, known)
baseline = build_full_curriculum_plan(graph, known)
schedule = weekly_schedule(study.plan, weekly_hours)
week_mapping = skill_weeks(schedule)
current_metrics = scenario_metrics(graph, goal, known, weekly_hours)
alternative_weekly = 8 if weekly_hours == 4 else 4
alternative_metrics = scenario_metrics(graph, goal, known, alternative_weekly)
feasibility = feasibility_table(graph, study.plan, schedule, known, weekly_hours)
selected_id = str(st.session_state.selected_skill)
selected_attributes = graph.nodes[selected_id]
week_mapping = skill_weeks(schedule)

export_frame = skills_frame(graph)
export_frame["known"] = export_frame["skill_id"].isin(known)
export_frame["required_for_goal"] = export_frame["skill_id"].isin(study.required_ids)
export_frame["remaining_hours"] = export_frame.apply(
    lambda row: 0 if row["known"] else remaining_hours(row), axis=1
)
plan_order = study.plan.set_index("skill_id")["plan_order"].to_dict()
export_frame["plan_order"] = export_frame["skill_id"].map(plan_order).fillna(0).astype(int)
export_frame["start_week"] = export_frame["skill_id"].map(lambda value: week_mapping.get(value, (0, 0))[0])
export_frame["end_week"] = export_frame["skill_id"].map(lambda value: week_mapping.get(value, (0, 0))[1])


@st.dialog("Knowledge Prerequisite Tree · Case study", width="large", on_dismiss=close_case)
def show_case_study() -> None:
    st.markdown("## Executive summary")
    st.write(
        f"This educational simulation asks how to reach {goal} · {name_by_id[goal]} without "
        f"studying unrelated material. The current plan contains {len(study.plan)} unique skills "
        f"and {study.total_hours} hours. At {weekly_hours} hours per week it finishes in week "
        f"{finish_week(schedule)}, saving {current_metrics['saved_hours']} hours versus the "
        "full remaining curriculum."
    )
    st.markdown("## Problem")
    st.write(
        "A valid study sequence must place every prerequisite before its dependent while never "
        "duplicating shared ancestors. More weekly capacity shortens elapsed time, but it cannot "
        "change the dependencies or the estimated work. The experiment compares 4 and 8 hours per week."
    )
    st.markdown("## Data")
    st.write(
        f"Seed {st.session_state.active_seed} generated {len(skills)} fictional skills across six "
        f"levels and {len(edges)} directed edges. The graph has "
        f"{quality_checks(graph)['shared_prerequisites']} prerequisites shared by multiple dependents. "
        f"prerequisites shared by multiple dependents. The default capstone has two direct shared "
        f"prerequisites: S026 Feature Engineering and S032 Experiment Analysis."
    )
    st.markdown("## Method")
    st.write(
        "The planner finds the goal's ancestor closure, removes explicitly known skills, and "
        "applies a deterministic Kahn topological sort. Remaining hours are required hours times "
        "one minus mastery, rounded up. A serial allocator fills each week without idle weeks. "
        "The baseline schedules every remaining curriculum skill under identical conditions."
    )
    st.markdown("## Measured results")
    comparison = scenario_table(graph, goal, known, weekly_hours)
    display = comparison[
        ["method", "plan_hours", "finish_week", "saved_hours", "saved_weeks", "feasible"]
    ].copy()
    display.columns = ["Method", "Hours", "Finish week", "Saved hours", "Saved weeks", "Feasible"]
    st.dataframe(display, hide_index=True, width="stretch")
    st.markdown("## Limitations")
    st.write(
        "Mastery and hours are synthetic assertions, not learner measurements. The model assumes "
        "independent hour estimates, a single serial learner, and no forgetting, parallel tracks, "
        "deadlines, or availability constraints. A valid order is not necessarily a good pedagogy."
    )
    st.markdown("## Guided experiment")
    st.write(
        f"Compare 4 and 8 hours per week on the same curriculum. Selected skill {selected_id} is "
        f"{selected_attributes['skill']}. Its role, graph highlight, detail, and weekly highlight "
        "are coordinated. Add the goal to Known skills to test the completed-goal empty state."
    )
    if st.button("Close case study", type="primary"):
        close_case()
        st.rerun()


if st.session_state.show_case:
    show_case_study()

st.markdown(
    '<div class="simulation-label">SYNTHETIC DEMONSTRATION · EDUCATIONAL SIMULATION</div>',
    unsafe_allow_html=True,
)
st.title("Knowledge Prerequisite Tree")
header_left, header_right = st.columns([3.2, 1.1], vertical_alignment="center")
with header_left:
    st.markdown(
        '<p class="lede">Explore a curriculum decision: which skills are truly required for a goal, '
        "in what valid order should they be studied, and how soon can they fit into a weekly schedule?</p>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="action-note">First action → compare 4 and 8 study hours per week.</p>',
        unsafe_allow_html=True,
    )
with header_right:
    st.button("View Case Study", on_click=open_case, width="stretch")
    st.button("Open guided experiment", on_click=open_compare, type="primary", width="stretch")

st.radio("Workflow", WORKFLOW_STEPS, horizontal=True, key="workflow", label_visibility="collapsed")
st.markdown(
    f'<div class="run-stamp">Fixed curriculum · seed {st.session_state.active_seed} · '
    f"{len(skills)} skills · goal {goal} · {weekly_hours} h/week · selected {selected_id}</div>",
    unsafe_allow_html=True,
)
workflow = st.session_state.workflow

if workflow == "1 · Inputs":
    st.subheader("Plan at a glance")
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric(
        "Focused study hours",
        f"{study.total_hours} h",
        delta=f"{study.total_hours - alternative_metrics['plan_hours']:+d} h vs {alternative_weekly} h/week",
        delta_color="off",
    )
    kpi2.metric(
        "Earliest feasible finish",
        f"Week {finish_week(schedule)}" if not schedule.empty else "Complete",
        delta=(
            f"{finish_week(schedule) - alternative_metrics['finish_week']:+d} "
            f"weeks vs {alternative_weekly} h/week"
        ),
        delta_color="off",
    )
    kpi3.metric(
        "Hours saved vs full curriculum",
        f"{current_metrics['saved_hours']} h",
        delta=(
            f"{current_metrics['saved_hours'] - alternative_metrics['saved_hours']:+d} "
            f"h vs {alternative_weekly} h/week"
        ),
        delta_color="off",
    )
    kpi4.metric(
        "Direct shared prerequisites",
        f"{len(study.shared_prerequisites)}",
        delta=(
            f"{len(study.shared_prerequisites) - alternative_metrics['shared_prerequisites']:+d} "
            f"vs {alternative_weekly} h/week"
        ),
        delta_color="off",
    )
    st.subheader("Prerequisite graph and weekly allocation")
    st.plotly_chart(
        graph_figure(
            graph,
            set(study.required_ids),
            set(study.plan["skill_id"]),
            known,
            goal,
            selected_id,
        )
    )
    st.plotly_chart(weekly_figure(schedule, selected_id, weekly_hours))
    st.markdown(
        f"**How to read this:** {len(study.required_ids)} skills are in the goal's ancestor closure; "
        f"{len(study.known_required_ids)} are excluded as known, leaving {len(study.plan)}. "
        f"The full remaining baseline needs {baseline.total_hours} hours and finishes in week "
        f"{current_metrics['baseline_finish']} at {weekly_hours} hours per week. Shared prerequisites "
        "appear only once in the plan."
    )
    with st.expander("Table alternative · weekly schedule"):
        if schedule.empty:
            st.info("Goal already completed: there are no weekly allocations.")
        else:
            st.dataframe(
                schedule.drop(columns=["skill_ids", "allocations"]), hide_index=True, width="stretch"
            )
    left, right = st.columns([1.35, 1])
    with left:
        st.subheader("Topological study plan")
        if study.plan.empty:
            st.success("The goal is already known. No additional prerequisites need to be scheduled.")
        else:
            display = study.plan[["plan_order", "skill_id", "skill", "level", "remaining_hours"]].copy()
            st.dataframe(display, hide_index=True, width="stretch")
    with right:
        st.subheader("Selected skill")
        st.write(
            f"**{selected_id} · {selected_attributes['skill']}** · level {selected_attributes['level']} · "
            f"required {selected_attributes['required_hours']} h · "
            f"mastery {selected_attributes['mastery']:.1%}."
        )
        st.write(
            f"Prerequisites: {', '.join(sorted(graph.predecessors(selected_id))) or 'None'}. "
            f"Dependents: {', '.join(sorted(graph.successors(selected_id))) or 'None'}."
        )
        st.button("Inspect dependencies and weekly schedule", on_click=open_analysis)

elif workflow == "2 · Preparation":
    st.subheader("Inputs → validated graph and hour estimates")
    st.write(
        "Each row is a fictional skill. Edges point from prerequisite to dependent. "
        "Validation rejects unknown endpoints, self-links, cycles, invalid levels, and nonpositive hours."
    )
    st.dataframe(skills.head(18), hide_index=True, width="stretch")
    quality_left, quality_right = st.columns([1, 1.35])
    with quality_left:
        st.markdown("### Graph and data checks")
        checks = pd.DataFrame(
            [
                {"Check": key.replace("_", " ").title(), "Value": value}
                for key, value in quality_checks(graph).items()
            ]
        )
        checks["Value"] = checks["Value"].astype(str)
        st.dataframe(checks, hide_index=True, width="stretch")
        st.caption(
            "No values are missing. Mastery and required hours are simulator inputs, "
            "not learner measurements."
        )
    with quality_right:
        st.plotly_chart(hours_distribution_figure(graph))
    st.markdown("### Directed prerequisite edges")
    edge_preview = edges.copy()
    edge_preview["prerequisite"] = edge_preview["prerequisite_id"].map(name_by_id)
    edge_preview["dependent"] = edge_preview["dependent_id"].map(name_by_id)
    st.dataframe(
        edge_preview[["prerequisite_id", "prerequisite", "dependent_id", "dependent"]],
        hide_index=True,
        width="stretch",
    )
    st.info(
        "Modeling assumption: known-skill assertions are trusted, every estimated hour is "
        "independent, and one learner studies serially. A skill may span weeks, but it appears "
        "only once in the topological plan. No forgetting, parallel tracks, or deadlines are modeled."
    )

elif workflow == "3 · Analysis":
    st.subheader("Analysis → selected skill, graph, and week")
    st.write(
        "Select any skill. Its orange graph outline, detail panel, and orange/hatched weekly "
        "allocations share the same selection. Required ancestors are highlighted without duplication."
    )
    st.selectbox(
        "Inspected skill",
        options=skills["skill_id"].tolist(),
        format_func=lambda value: f"{value} · {name_by_id[value]}",
        key="selected_skill",
    )
    selected_id = str(st.session_state.selected_skill)
    selected_attributes = graph.nodes[selected_id]
    st.markdown(
        f"<div class='decision-callout'><strong>{selected_id} · {selected_attributes['skill']}</strong><br>"
        f"Level · <strong>{selected_attributes['level']}</strong> · Required · "
        f"<strong>{selected_attributes['required_hours']} h</strong> · Mastery · "
        f"<strong>{selected_attributes['mastery']:.1%}</strong><br>Prerequisites · "
        f"<strong>{', '.join(sorted(graph.predecessors(selected_id))) or 'None'}</strong><br>"
        f"Dependents · <strong>{', '.join(sorted(graph.successors(selected_id))) or 'None'}</strong><br>"
        f"Required for goal · <strong>{selected_id in study.required_ids}</strong> · Known · "
        f"<strong>{selected_id in known}</strong></div>",
        unsafe_allow_html=True,
    )
    st.plotly_chart(
        graph_figure(
            graph,
            set(study.required_ids),
            set(study.plan["skill_id"]),
            known,
            goal,
            selected_id,
        )
    )
    st.plotly_chart(weekly_figure(schedule, selected_id, weekly_hours))
    if selected_id not in week_mapping and selected_id not in known:
        st.info("This skill is not required for the current goal, so it has no focused-plan allocation.")
    elif selected_id in known:
        st.info("This skill is asserted known and excluded from the focused schedule.")
    st.markdown("### Selected scheduling detail")
    start, end = week_mapping.get(selected_id, (0, 0))
    detail = pd.DataFrame(
        [
            {"Property": "Goal", "Value": f"{goal} · {name_by_id[goal]}"},
            {"Property": "Selected skill", "Value": f"{selected_id} · {name_by_id[selected_id]}"},
            {
                "Property": "Remaining hours",
                "Value": 0 if selected_id in known else remaining_hours(selected_attributes),
            },
            {"Property": "Start week", "Value": start or "Not scheduled"},
            {"Property": "End week", "Value": end or "Not scheduled"},
            {"Property": "Direct shared goal prerequisites", "Value": ", ".join(study.shared_prerequisites)},
        ]
    ).astype(str)
    st.dataframe(detail, hide_index=True, width="stretch")
    with st.expander("Table alternative · complete weekly schedule"):
        if schedule.empty:
            st.info("No schedule is needed for a completed goal.")
        else:
            st.dataframe(
                schedule.drop(columns=["skill_ids", "allocations"]), hide_index=True, width="stretch"
            )

elif workflow == "4 · Evaluation":
    st.subheader("Evaluation → feasibility and full-curriculum baseline")
    st.write(
        "The focused and baseline schedules use identical skills, mastery, known assertions, "
        "and weekly capacity. NetworkX supplies independent DAG/topological checks; allocation "
        "checks verify hours and capacity. Passing checks does not validate the learning assumptions."
    )
    scenarios = scenario_table(graph, goal, known, weekly_hours)
    display = scenarios[
        ["method", "weekly_hours", "plan_hours", "finish_week", "saved_hours", "saved_weeks", "feasible"]
    ].copy()
    display.columns = [
        "Method",
        "Hours/week",
        "Plan hours",
        "Finish week",
        "Saved hours",
        "Saved weeks",
        "Feasible",
    ]
    st.dataframe(display, hide_index=True, width="stretch")
    st.markdown("### Independent feasibility checks")
    st.dataframe(feasibility, hide_index=True, width="stretch")
    st.subheader("A case where the method performs poorly")
    st.write(
        "The planner treats every skill as an hour estimate plus a binary known assertion. "
        "It cannot recognize that two learners with the same mastery may need different time, "
        "that a hard prerequisite deserves review, or that parallel study could be beneficial. "
        "A level/ID topological order is feasible but not personalized pedagogy. An isolated skill "
        "is valid but may never enter a goal plan; a completed goal needs no schedule; zero weekly "
        "capacity is rejected rather than producing an infinite timeline."
    )
    st.caption("Try marking the goal as known to inspect the completed-goal empty state.")

elif workflow == "5 · Compare":
    st.subheader("Guided experiment → 4 versus 8 study hours per week")
    st.write(
        "Both scenarios reuse the same graph, mastery, known skills, and target. Weekly capacity "
        "changes elapsed weeks, not the ancestor set or estimated hours."
    )
    st.button(
        "Run the one-click default scenario",
        on_click=restore_default_scenario,
        type="primary",
        help="Seed 42 · 40 skills · Analytics Capstone · 4 h/week",
    )
    scenarios = scenario_table(graph, goal, known, weekly_hours)
    display = scenarios[
        ["method", "plan_hours", "finish_week", "saved_hours", "saved_weeks", "feasible"]
    ].copy()
    display.columns = ["Method", "Plan hours", "Finish week", "Saved hours", "Saved weeks", "Feasible"]
    st.dataframe(display, hide_index=True, width="stretch")
    focused = scenarios.loc[scenarios["method"].str.startswith("Prerequisite-focused")]
    at_04 = focused.loc[focused["weekly_hours"] == 4].iloc[0]
    at_08 = focused.loc[focused["weekly_hours"] == 8].iloc[0]
    st.markdown(
        f"**Plain-language reading:** moving from 4 to 8 hours per week keeps the plan at "
        f"**{at_04['plan_hours']} hours**, but changes the earliest finish from **week "
        f"{at_04['finish_week']}** to **week {at_08['finish_week']}**. At 4 hours per week, "
        f"the focused plan saves **{at_04['saved_hours']} hours** and **{at_04['saved_weeks']} weeks** "
        "versus studying the full remaining curriculum. Doubling capacity does not double mastery "
        "or remove any prerequisite."
    )
    current_settings = {
        "seed": int(st.session_state.active_seed),
        "n_skills": int(st.session_state.active_skills),
        "weekly_hours": weekly_hours,
        "goal": goal,
        "known_count": len(known),
    }
    reference_skills, _, _ = load_curriculum(DEFAULT_SETTINGS["seed"], DEFAULT_SETTINGS["n_skills"])
    reference = {
        **reset_settings(),
        "known_count": int(reference_skills["known_default"].sum()),
    }
    changes = settings_changes(current_settings, reference)
    if changes:
        st.info(
            "Settings changed from the default scenario:\n" + "\n".join(f"- {change}" for change in changes)
        )
    else:
        st.success(
            "No settings changed: seed 42, 40 skills, Analytics Capstone, four known skills, and 4 h/week."
        )
    st.markdown("### Selected skill across weekly capacities")
    rows = []
    for capacity in sorted({4, 8, weekly_hours}):
        scenario_schedule = weekly_schedule(study.plan, capacity)
        mapping = skill_weeks(scenario_schedule)
        start, end = mapping.get(selected_id, (0, 0))
        rows.append(
            {
                "Weekly capacity": f"{capacity} h",
                "Selected skill": selected_id,
                "Start week": start or "Not scheduled",
                "End week": end or "Not scheduled",
                "Plan hours": study.total_hours,
                "Finish week": finish_week(scenario_schedule),
            }
        )
    st.dataframe(pd.DataFrame(rows).astype(str), hide_index=True, width="stretch")
    st.subheader("Export the current plan")
    st.selectbox("Filter curriculum records", RESULT_FILTERS, key="result_filter")
    filtered = filter_results(export_frame, st.session_state.result_filter)
    if filtered.empty:
        st.info("No records match this filter. The goal may be complete; an empty CSV keeps its header.")
    st.write(
        f"**{len(filtered):,} skills** ready to export. Plan order and weeks reflect goal {goal} "
        f"and {weekly_hours} hours per week."
    )
    export_settings = {
        **current_settings,
        "goal_name": name_by_id[goal],
        "known_skills": sorted(known),
        "default_known_skills": default_known,
        "selected_skill": selected_id,
        "result_filter": st.session_state.result_filter,
        "required_skills": list(study.required_ids),
        "shared_prerequisites": list(study.shared_prerequisites),
        "plan_hours": study.total_hours,
        "finish_week": finish_week(schedule),
        "feasibility_passed": bool(feasibility["passed"].all()),
    }
    csv_col, json_col = st.columns(2)
    csv_col.download_button(
        "Download filtered curriculum · CSV",
        data=results_to_csv(filtered),
        file_name="knowledge_prerequisite_plan.csv",
        mime="text/csv",
        width="stretch",
    )
    json_col.download_button(
        "Download reproducible settings · JSON",
        data=settings_to_json(export_settings),
        file_name="knowledge_prerequisite_settings.json",
        mime="application/json",
        width="stretch",
    )
    with st.expander("Preview exported rows"):
        st.dataframe(filtered.head(25), hide_index=True, width="stretch")

st.markdown("---")
st.caption(
    "Sital Nayee · Constellations of Intelligence · Knowledge Prerequisite Tree. "
    "Fictional curriculum and educational simulation only; no personalized-learning, "
    "outcome, or deployment claims."
)
