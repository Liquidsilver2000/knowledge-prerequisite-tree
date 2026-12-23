# Knowledge Prerequisite Tree

**Which skills are actually required for a learning goal, in what valid order should they be studied, and how soon can they fit into a weekly schedule?**

This standalone Streamlit project builds a fictional 40-skill directed acyclic graph (DAG) across six levels. The guided experiment targets **Analytics Capstone**, whose two direct prerequisites are shared with other projects, and compares **4 and 8 study hours per week** against a full-curriculum baseline.

> Synthetic demonstration for Sital Nayee’s **Constellations of Intelligence** portfolio. Fictional curriculum and educational analysis only; no personalized-learning, outcome, or deployment claims.

![Knowledge Prerequisite Tree dashboard](assets/screenshots/dashboard.png)

## Start with the guided experiment

1. Launch the populated dashboard and select **Open guided experiment** or **5 · Compare**.
2. Compare focused and full-curriculum schedules at 4 and 8 hours per week.
3. Change the target or known skills. The ancestor set, topological plan, hours, and weekly schedule update without regenerating the graph.
4. Open **3 · Analysis** and select a skill to coordinate its graph outline, detail panel, and weekly highlight.
5. Inspect independent DAG, dependency, uniqueness, hour, and capacity checks in **4 · Evaluation**.
6. Export filtered curriculum records as CSV and reproducible settings as JSON.
7. Add the goal to **Known skills · excluded** to test the completed-goal empty state.

Only **Generate fixed sample** applies a new seed or scale. **One-click default scenario** restores seed 42, 40 skills, Analytics Capstone, the four default known skills, and 4 hours per week. **Reset everything** also restores selections and the initial workflow.

## Reproducible default findings

Settings: **seed 42 · 40 skills · 53 directed edges · Analytics Capstone (S039) · four known skills**. The default graph has 17 prerequisites shared by multiple dependents.

The capstone has **15 skills in its ancestor closure including itself**. One required skill is already known, leaving **14 unique planned skills and 61 hours**. The full remaining curriculum contains 36 skills and 205 hours.

| Method | Weekly capacity | Plan hours | Earliest finish | Saved hours vs full curriculum | Saved weeks | Feasible |
|---|---:|---:|---:|---:|---:|---|
| Prerequisite-focused | 4 h | 61 | Week 16 | 144 | 36 | Yes |
| Prerequisite-focused | 8 h | 61 | Week 8 | 144 | 18 | Yes |
| Full curriculum baseline | 4 h | 205 | Week 52 | 0 | 0 | Yes |
| Full curriculum baseline | 8 h | 205 | Week 26 | 0 | 0 | Yes |

**Reading:** doubling weekly capacity does not change dependencies or estimated work. It halves the focused elapsed time from 16 to eight weeks. Targeting only required ancestors saves 144 hours regardless of capacity; at 4 hours per week that is 36 elapsed weeks versus the full curriculum.

The two shared direct prerequisites are:

- `S026` — Feature Engineering
- `S032` — Experiment Analysis

They each appear once in the plan even though multiple projects depend on them.

Additional genuine captures: [guided experiment](assets/screenshots/experiment.png) and [mobile dashboard](assets/screenshots/mobile.png).

## Workflow

```mermaid
flowchart LR
    A[Inputs<br/>fixed skills + mastery] --> B[Preparation<br/>schema + DAG validation]
    B --> C[Analysis<br/>ancestor closure + topological plan]
    C --> D[Evaluation<br/>dependencies + hours + baseline]
    D --> E[Compare<br/>4 vs 8 h/week + exports]
    E -. selected skill .-> C
    E -. explicit regeneration only .-> A
```

The preparation view exposes skill records, directed edges, level/hour distributions, and graph-quality checks. The analysis view links selected skills to graph and weekly views. Tables provide alternatives to every graph or schedule display.

## Setup

Tested with **Python 3.11**, CPU only. Runtime requires no network access, external keys, remote services, or sibling portfolio projects. Versions are pinned in `requirements.txt`; test and notebook tools are pinned in `requirements-dev.txt`.

### Windows PowerShell

From the folder containing `knowledge-prerequisite-tree`:

```powershell
cd knowledge-prerequisite-tree
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit. Stop with `Ctrl+C`.

### Linux or macOS Bash

```bash
cd knowledge-prerequisite-tree
python3.11 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m streamlit run app.py
```

Optional local CSV generation:

```bash
.venv/bin/python data/generate_data.py --seed 42 --skills 40
```

On PowerShell, use `.venv\Scripts\python.exe data/generate_data.py --seed 42 --skills 40`.

## Verification

Run from the project root after installing development requirements.

### PowerShell

```powershell
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
```

### Bash

```bash
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
```

Current verified suite: **60 tests passed**. Tests cover generation, schemas, DAG direction, shared prerequisites, scales, invalid inputs, diamond and isolated graphs, completed goals, zero capacity, cycles, known intermediates, independent hour/capacity calculations, duplicate detection, dependency ordering, baseline scenarios, filters, exports, chart structure, and Streamlit interactions.

### Notebook

`notebooks/exploratory_analysis.ipynb` imports the same local functions as the app. Its setup cell locates the project root whether the fresh kernel starts in the project root or `notebooks/`. Select the virtual environment’s Python 3.11 kernel in a Jupyter-compatible IDE and **Run All**. The notebook includes generation, graph exploration, independent topological and baseline checks, scenario evaluation, required edge cases, interpretation, and limitations.

## Directory guide

```text
knowledge-prerequisite-tree/
├── app.py                         Five-step Streamlit workflow and cache
├── .streamlit/config.toml         Local server and navy theme
├── data/generate_data.py          Deterministic 40-skill DAG generator
├── src/
│   ├── preprocessing.py           Schema validation and NetworkX construction
│   ├── model.py                   Ancestors, Kahn sort, schedule, verification
│   ├── evaluation.py              Scenario metrics and feasibility checks
│   ├── visualization.py           DAG, weekly, and hours charts
│   └── workflow.py                Reset, filters, CSV and JSON exports
├── notebooks/exploratory_analysis.ipynb
├── tests/                         Unit and Streamlit AppTest checks
├── assets/screenshots/            Genuine dashboard, experiment, mobile captures
├── docs/methodology.md            Graph algorithms, metrics, findings, limitations
├── docs/data_dictionary.md        Skill, edge, plan, schedule, export fields
├── requirements.txt               Pinned runtime dependencies
├── requirements-dev.txt           Pinned development dependencies
└── pyproject.toml                 Python, pytest, and Ruff configuration
```

## Documents

- [Methodology and metric definitions](docs/methodology.md)
- [Data dictionary](docs/data_dictionary.md)

## Limitations

- Mastery, required hours, and known-skill assertions are synthetic, not learner measurements.
- A topological order is feasible, not automatically effective pedagogy. Level/ID priority is only a deterministic tie-breaker.
- Hour estimates are independent and do not model forgetting, review, difficulty interactions, or varying learning rates.
- Scheduling is serial with whole-hour allocations. Skills may span weeks; parallel tracks, calendars, deadlines, and availability constraints are not modeled.
- Known skills are trusted assertions. A known goal short-circuits to an empty focused plan; other curriculum rows remain in the independent baseline.
- An isolated skill is valid but appears in a goal plan only when required. Zero weekly capacity is rejected rather than producing an infinite timeline.
- Saved hours compare ancestor targeting with studying every remaining skill; they are not measured learning or business outcomes.
