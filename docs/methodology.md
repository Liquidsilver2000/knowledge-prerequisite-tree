# Methodology

## Decision and scope

The demonstration asks how to construct a valid, nonduplicative study sequence for one goal and allocate it into weekly capacity. It separates:

1. Curriculum graph generation and validation.
2. Required-ancestor selection.
3. Deterministic topological planning.
4. Remaining-hour estimation and serial weekly allocation.
5. Feasibility verification and comparison with a full-curriculum baseline.

All skills, hours, and mastery values are fictional. A feasible plan is not a claim about learning outcomes.

## Default graph

`data/generate_data.py` uses `numpy.random.default_rng(seed)`. The default has 40 skills across six levels, with five, seven, eight, eight, seven, and five skills per level. Skill IDs are `S001` through `S040`; names are unique.

Edges always point **prerequisite → dependent** and from a lower to a higher level. Random structural edges vary with the seed while mandatory shared-capstone edges remain fixed. The default has 53 edges, five roots, seven leaves, no isolated nodes, and 17 prerequisites shared by multiple dependents.

`Analytics Capstone` (`S039`) has exactly two direct prerequisites:

- `S026` Feature Engineering, also required by predictive and forecasting projects.
- `S032` Experiment Analysis, also required by the experimentation project.

Scales of 48 and 56 append advanced level-five electives without changing the capstone’s direct prerequisites. The generator supports 40–80 skills.

## Hours, mastery, and known skills

Base required hours rise with level, with deterministic integer jitter clipped to 4–30. Mastery is sampled from level-dependent normal noise and clipped to [0.02, 0.95]; level-five values are capped at 0.80 so goals begin unfinished. Default known skills are rows with mastery at least 0.85, producing four known skills at seed 42.

Remaining hours are:

\[
H_i = \left\lceil R_i(1-M_i) - \epsilon \right\rceil
\]

where \(R_i\) is required hours, \(M_i\) is mastery, and \(\epsilon=10^{-12}\) prevents floating-point artifacts. Hours are whole and nonnegative. Known rows are excluded from focused work regardless of the estimate.

Users can change the known set. Known assertions are trusted exactly as supplied. A known intermediate skill is omitted, while its prerequisites remain if another planned dependent requires them.

**Completed-goal rule:** if the selected goal itself is known, the focused plan and schedule are empty. Other curriculum rows remain independently eligible for the full-curriculum baseline.

## Graph validation

`build_curriculum_graph()` validates:

- Required skill and edge columns
- Unique IDs and names
- No missing fields
- Levels from 0 through 5
- Positive required hours
- Mastery in [0, 1]
- Known edge endpoints
- No self-prerequisites
- Directed acyclic structure
- Lower-level to higher-level direction

Cycle detection occurs before level-direction validation so cyclic fixtures receive a specific cycle message. A cycle cannot be scheduled.

## Required ancestors

For goal \(g\), NetworkX computes:

\[
A_g = \operatorname{ancestors}(g)\cup\{g\}
\]

The focused node set is \(A_g\setminus K\), where \(K\) is the known set, unless \(g\in K\), in which case it is empty. This includes indirect prerequisites and excludes unrelated skills. Shared ancestors are represented as a set, so they can never be added twice.

The capstone’s direct shared prerequisites are separately reported when their out-degree is greater than one.

## Topological planning

`ordered_nodes()` implements Kahn’s algorithm on the induced subgraph:

1. Compute each included node’s indegree.
2. Put indegree-zero nodes into a priority queue ordered by `(level, skill_id)`.
3. Remove one node, append it to the plan, and decrement dependents’ indegrees.
4. Add newly unlocked nodes to the queue.
5. Verify that the output length equals the node count and contains no duplicates.

The priority is a deterministic tie-breaker, not a pedagogical ranking. Every planned node’s prerequisites must be either known or in an earlier plan row.

The independent full-curriculum baseline uses the same Kahn implementation over every nonknown skill, not only the goal’s ancestors.

## Weekly scheduling

`weekly_schedule()` performs a serial earliest-feasible allocation:

- Weekly capacity must be greater than zero and at most 168 hours.
- Nodes are visited once in topological order.
- Each whole-hour chunk fills the current week’s remaining capacity.
- A skill can continue in the next week when it spans a boundary.
- No idle week is inserted because the serial topological sequence always has its prerequisites completed earlier.

The schedule stores per-week allocation dictionaries, human-readable skill/hour text, total hours, and unused capacity. A separate plan row per skill prevents duplicate prerequisites even when its weekly allocations span multiple weeks.

For a nonempty serial plan, earliest finish is:

\[
\left\lceil\frac{\sum_i H_i}{C}\right\rceil
\]

where \(C\) is weekly capacity. Empty plans finish in week 0 and display as already complete.

## Independent feasibility verification

`verify_plan_and_schedule()` checks:

- Plan IDs are unique.
- Plan order is consecutive.
- Every prerequisite is known or completed earlier.
- Scheduled and planned skill IDs match.
- Every skill’s allocated hours equal remaining hours.
- Weekly allocation dictionaries sum to weekly totals.
- No week exceeds capacity.

`feasibility_table()` also uses NetworkX for DAG and independent topological-subgraph checks. These verify algorithmic feasibility, not the truth of hour or mastery assumptions.

## Scenario metrics

- **Plan hours:** sum of remaining hours in the focused plan.
- **Earliest finish:** maximum allocated week, or zero for an empty plan.
- **Full baseline hours:** sum for every nonknown curriculum skill under the same known set.
- **Saved hours:** baseline hours minus focused hours.
- **Saved weeks:** baseline finish week minus focused finish week at the same capacity.
- **Feasible:** focused and baseline schedules both pass all verification checks.

The comparison has four rows: focused 4 and 8 hours per week, plus full-curriculum baseline at those same capacities.

## Measured default results

Settings: seed 42, 40 skills, 53 edges, goal S039, four known skills.

The goal’s ancestor closure has 15 skills. One is known, leaving 14 planned skills and 61 hours. The baseline has 36 skills and 205 hours.

| Method | Hours/week | Plan hours | Finish | Saved hours | Saved weeks | Feasible |
|---|---:|---:|---:|---:|---:|---|
| Focused | 4 | 61 | 16 | 144 | 36 | Yes |
| Focused | 8 | 61 | 8 | 144 | 18 | Yes |
| Full curriculum | 4 | 205 | 52 | 0 | 0 | Yes |
| Full curriculum | 8 | 205 | 26 | 0 | 0 | Yes |

The focused plan contains, in order: Numbers, Reading Data, Scientific Notation, Logic, Linear Equations, Geometry, Research Methods, Regression Foundations, Statistical Inference, Experimental Design, Classification, Feature Engineering, Experiment Analysis, and Analytics Capstone.

At 4 hours per week, the capstone is allocated in weeks 13–16. Doubling capacity halves elapsed time but leaves all 61 hours and every dependency unchanged.

## Required edge cases

- **Diamond:** A→B and A→C, then B→D and C→D. A appears once before both branches, and D last.
- **Isolated node:** forms a valid one-node plan and serial schedule.
- **Completed goal:** returns empty plan and schedule immediately, even when the goal has ancestors.
- **Zero capacity:** raises a clear error instead of looping or producing an infinite timeline.
- **Cycle:** raises a cycle-specific validation error.
- **Known intermediate:** excluded while dependencies of remaining nodes remain valid.
- **Split allocation:** a skill spanning weeks still appears once in the plan and receives exactly its required remaining hours.

## Visible weak cases

### Estimates are not personalized learning

Two skills with the same mastery can require different review, practice, or prerequisite reinforcement. The model treats hours as independent and known skills as binary. It cannot recommend remedial work based on learner behavior.

### Feasibility is not pedagogy

Many valid topological orders may exist. Level/ID ordering is deterministic but may not be the best teaching sequence, urgency order, or difficulty progression.

### Isolated and completed nodes

An isolated skill is easy to schedule but may be omitted from every goal plan because it is unrelated. A completed goal produces no schedule, which is correct but uninformative if the known assertion is wrong. Zero capacity is rejected explicitly rather than hidden.

## Application boundaries and reproducibility

- Curriculum generation and graph construction are cached by seed and skill count.
- Pending data controls apply only after **Generate fixed sample**.
- Goal, known-skill, weekly-capacity, and selection changes reuse the fixed graph.
- Reset restores the default graph, goal, known set, capacity, selections, and filters.
- CSV exports contain filtered skill rows, remaining hours, plan order, start/end weeks, and dependencies.
- JSON exports contain active settings, known and required sets, shared prerequisites, plan metrics, and feasibility status.
- Tests independently recompute ancestor closures, baseline hours, schedule hours, finish weeks, and dependency/capacity errors.

## Limitations

- Synthetic mastery and hour estimates cannot support learner-outcome or business-impact claims.
- The model does not handle forgetting, review, parallel tracks, deadlines, calendars, availability, or resource constraints.
- The serial schedule is earliest-feasible only under its own deterministic assumptions.
- Saved hours compare focused ancestors with studying all remaining skills; they are not measured time savings.
- Known-skill assertions can be wrong. A known goal’s empty plan should prompt review of that assertion, not automatic certification.
