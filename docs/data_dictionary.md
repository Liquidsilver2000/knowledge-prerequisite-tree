# Data Dictionary

All curriculum records are fictional. Hours are illustrative estimates, not measured learning time.

## Generated skill table

Returned with the edge table by `data.generate_data.generate_curriculum(seed, n_skills)`.

| Field | Type | Units / values | Description |
|---|---|---|---|
| `skill_id` | string | `S001` … `S080` | Unique skill identifier and deterministic topological tie-breaker. |
| `skill` | string | Unique name | Fictional skill name. |
| `level` | integer | 0–5 | Curriculum level. Edges point from lower to higher levels. |
| `required_hours` | integer | 4–30 | Estimated total hours before mastery adjustment. |
| `mastery` | float | 0.02–0.95 | Fictional current mastery proportion. Level-five values are capped at 0.80. |
| `known_default` | Boolean | `True` / `False` | Whether mastery is at least 0.85. Seeds the initial known-skill selector. |

Default generation creates 40 skills and six levels. Larger scales append level-five electives. No values are missing. Hours have integer jitter; mastery has level-dependent normal noise.

## Generated edge table

| Field | Type | Description |
|---|---|---|
| `prerequisite_id` | string | Source skill that must be completed first. |
| `dependent_id` | string | Target skill unlocked by the source. |

Each row reads **prerequisite → dependent**. Unknown endpoints, self-links, cycles, and equal/reversed-level edges are rejected. The default has 53 unique directed edges.

## Graph node attributes

The NetworkX graph stores every skill-table field as a node attribute. Derived views add:

| Field | Type | Description |
|---|---|---|
| `prerequisites` | tuple of IDs | Sorted direct predecessors. Empty for root or isolated nodes. |
| `dependents` | tuple of IDs | Sorted direct successors. Empty for leaf or isolated nodes. |

Graph quality metrics include node/edge counts, levels, roots, leaves, isolated nodes, shared prerequisites, missing values, and cycles.

## StudyPlan object

`build_study_plan()` and `build_full_curriculum_plan()` return a `StudyPlan`.

| Field | Type | Description |
|---|---|---|
| `goal` | string or `None` | Focused goal ID; `None` for the full-curriculum baseline. |
| `required_ids` | tuple of IDs | Goal plus all ancestors for focused planning; all nodes for baseline. |
| `known_required_ids` | tuple of IDs | Required nodes excluded through known assertions. |
| `shared_prerequisites` | tuple of IDs | Direct goal prerequisites with multiple dependents. |
| `plan` | DataFrame | Unique, topologically ordered remaining skill rows. |
| `total_hours` | integer | Sum of plan remaining hours; zero for an empty plan. |

A known goal produces an empty focused plan immediately, even when it has ancestors. The baseline is evaluated separately over all nonknown curriculum skills.

## Plan fields

| Field | Type / units | Description |
|---|---|---|
| `skill_id` | string | Unique planned skill ID. No duplicates are allowed. |
| `skill` | string | Skill name. |
| `level` | integer | Original curriculum level. |
| `required_hours` | integer | Original total-hour estimate. |
| `mastery` | float | Original mastery proportion. |
| `remaining_hours` | integer | `ceil(required_hours × (1 − mastery))`, with floating-point epsilon. |
| `plan_order` | integer, 1…N | Consecutive topological order. Zero in exports for unplanned rows. |
| `prerequisites` | tuple of IDs | Direct dependencies used for order verification. |
| `dependents` | tuple of IDs | Direct dependents. |

## Weekly schedule fields

`weekly_schedule(plan, weekly_hours)` returns one row per nonempty week.

| Field | Type / units | Description |
|---|---|---|
| `week` | integer, 1…N | Serial week number. |
| `skills` | string | Human-readable allocations such as `Numbers (2 h); Reading Data (2 h)`. |
| `hours` | integer | Total allocated hours in that week, never above capacity. |
| `remaining_capacity` | integer | Unused hours in that week. |
| `skill_ids` | tuple of IDs | Skills with allocations in this week. IDs can repeat across weeks when a skill spans a boundary, not within the topological plan. |
| `allocations` | list of dictionaries | Per-skill `skill_id`, `skill`, and `hours` records used for independent verification. |

`skill_weeks()` maps each scheduled ID to its first and last allocated week. Empty plans return an empty schedule and display as already complete. Weekly capacity of zero is rejected; the maximum accepted capacity is 168 hours.

## Scenario metrics

| Field | Units | Definition |
|---|---|---|
| `weekly_hours` | Hours/week | Serial weekly capacity. |
| `plan_hours` | Hours | Sum of focused remaining hours. |
| `finish_week` | Week | Maximum allocated week; zero for empty plans. |
| `saved_hours` | Hours | Full-curriculum baseline hours minus focused hours. |
| `saved_weeks` | Weeks | Baseline finish week minus focused finish week at the same capacity. |
| `planned_skills` | Count | Unique focused plan rows. |
| `required_skills` | Count | Goal ancestor closure size, including the goal and known rows. |
| `shared_prerequisites` | Count | Direct goal prerequisites shared with other dependents. |
| `baseline_hours` | Hours | Remaining hours for every nonknown curriculum skill. |
| `baseline_finish` | Week | Full-curriculum serial finish at the same capacity. |
| `feasible` | Boolean | Whether focused and baseline plans pass dependency, hour, uniqueness, DAG, and capacity checks. |

The comparison contains four rows: focused 4 and 8 hours/week, plus full-curriculum baseline at those capacities.

## Feasibility table

| Check | Meaning |
|---|---|
| Directed acyclic graph | NetworkX confirms no cycles. |
| No duplicate planned skills | IDs are unique even when prerequisites are shared. |
| Every prerequisite precedes dependent | Each dependency is known or completed earlier. |
| Independent topological subgraph | A valid topological traversal exists independently. |
| Weekly capacity respected | Every weekly total is within the selected capacity. |
| Allocated hours match plan | Every planned skill receives exactly its remaining hours. |

Passing these checks establishes computational feasibility, not pedagogical validity.

## Application settings

| Setting | Allowed values / default | Meaning |
|---|---|---|
| `seed` | Integer 1–999,999; default 42 | Curriculum generator seed. Pending until explicit generation. |
| `n_skills` | App: 40, 48, 56; default 40 | Graph scale. Generator supports 40–80. |
| `goal` | Any generated skill ID; default S039 | Target for ancestor selection. |
| `known_input` | Set of skill IDs; four defaults | Explicitly completed skills excluded from focused work. |
| `weekly_hours` | App: 1–20; default 4 | Serial weekly capacity. Model accepts 1–168 and rejects zero. |
| `selected_skill` | Any generated ID; default S039 | Shared graph/detail/weekly selection. |
| `result_filter` | Five named filters | Controls export rows. |

Filters are Study plan, Required incl. known, Known skills, Non-required remaining, and All skills.

## CSV export

`knowledge_prerequisite_plan.csv` contains:

- skill ID, name, level, required hours, mastery
- known and required-for-goal flags
- remaining hours, plan order, start week, end week
- prerequisite and dependent IDs joined by semicolons

Unscheduled rows use plan order and week values of zero. An empty result preserves the header. Output is UTF-8 with six decimal places for floating-point values.

## JSON export

`knowledge_prerequisite_settings.json` contains:

- project and fictional-data disclosure
- active seed, scale, goal ID/name, capacity, known count
- known/default-known and required skill lists
- selected skill and export filter
- shared prerequisites, plan hours, finish week, feasibility status
- edge direction, planning, remaining-hour, schedule, baseline, and verification rules

It contains no credentials, personal paths, timestamps, external links, learner records, or deployment history.
