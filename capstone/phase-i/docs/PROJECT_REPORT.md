# EVACORA
## A Digital Twin Framework for Dynamic Multi-Agent Evacuation Simulation and Risk-Aware Route Optimization

Proposed project report draft • Rikesh Yadav • B.E. CSE • 2023–2027  
Sri Eshwar College of Engineering (affiliated with Anna University)

**Status:** Technical prototype and experimental report, not an approved institutional submission. Supervisor, team membership, report format and attribution must be confirmed. The system is intended solely for synthetic simulation and research; not actual emergency use.

## Abstract
Static shortest-path routing cannot represent the varying travel constraints experienced by multiple occupants in an evolving graph. This project implements an editable, single-floor building model and a seeded discrete-time simulator with separate accessibility classes, node/edge capacities, abstract hazards and scheduled closures. Three routing policies are evaluated using a reverse multi-source Dijkstra implementation: distance-only, hazard-weighted, and hazard-plus-congestion-weighted. An offline interface provides visualization, scenario editing, reproducible experiments and data export. A 90-run synthetic evaluation across three layouts and ten paired seeds measures success, exposure, waiting and computation. Results are model-specific and do not validate real-world evacuation safety.

## 1. Problem statement and scope
The research question is whether occupancy-aware edge weighting reduces crowd contention and accumulated hazard intensity relative to distance-only and hazard-only routing under identical synthetic scenarios. The project does not attempt to predict physical fire behavior, injury, evacuation law compliance, or actual building performance. The domain is abstract building graphs, not operational guidance.

### Distinction from prior work
- Rikesh's CV describes earlier Evacora (June–September 2026) as a Gymnasium environment with GCN–Double DQN, wall-aware topology experiments and 500 episodes across five environments. That reported experiment is separate; none of its data or trained weights are used here.
- ProcureAI Phase I (October 2026) is a cloud-native procurement management team project; this prototype does not inherit its title, team authorship, data or institutional approval.
- The new implementation focuses on population-level contention, accessibility masks, shared capacities, auditable non-learned routing, editable scenarios and paired-seed reproducibility.
- Novelty relative to the broader literature is not established. A literature review and supervisor review are needed before asserting research novelty or publishing.

## 2. Requirements
| ID | Requirement | Implementation |
|---|---|---|
| F1 | Define a layout | Grid presets, paint editor, validated JSON import/export |
| F2 | Define scenarios | Abstract hazard sources, timed cell closures |
| F3 | Model population | Seeded placement and mobility assignment; active/exited states |
| F4 | Compare routing policies | Reverse multi-source Dijkstra with three cost functions |
| F5 | Constrain flow | Shared undirected edge entry per tick; target occupancy limit; exit capacity |
| F6 | Inspect results | Live population, exposure, progress, flow overlay and event timeline |
| F7 | Reproduce evaluation | Cross-policy paired seeds, CSV and complete JSON |
| F8 | Persist locally | Browser storage for custom layout, completed history and theme |
| N1 | Offline | No dependencies, server, API keys or cloud calls |
| N2 | Auditability | Source, seed, config, raw observations and tests |
| N3 | Safety boundary | Simulation-only labels and no physical interpretation |

## 3. Architecture
```
 User → Browser UI ───────→ Layout + scenario editor
         │                      │ validated JSON
         │                      ▼
         ├───────────────→ Simulation engine
         │                  ├─ Grid graph
         │                  ├─ Hazard and closure state
         │                  ├─ Dijkstra fields (2 mobility classes)
         │                  ├─ Capacity-constrained agent update
         │                  └─ Observations and metrics
         ├───────────────→ Canvas + progress chart
         ├───────────────→ Browser localStorage (history, custom, theme)
         └───────────────→ Experiment lab and export (CSV, JSON)
 Node CLI ───────────────→ Same engine → benchmark outputs
```
No network backend: the same JavaScript module is loaded by the browser and Node. This reduces dependencies, installation difficulty and differences between demonstration and evaluation. The local prototype does not include authentication or cloud collaboration.

### Data model
Layout: name, grid width and height, cell types, hazard sources (cell/start), closures (cell/time).  
Config: population, restricted mobility probability, seed, maximum ticks, policy.  
Agent: id, cell, mobility class, active/evacuated, exposure, moves, wait, exit time.  
Run: version, layout, config, metrics, time series, events and final agent states.  
Experiment: version, layouts, seeds, config and rows.  
Storage is document-shaped JSON, not SQL; the relationship is Layout 1:N Run, Run 1:N Agent and Run 1:N Observation.

## 4. Model and methodology
Create a graph G=(V,E) in which non-wall cells are vertices and orthogonal walkable neighbors are connected. Remove blocked vertices and, for restricted mobility, stairs and standard exits. Accessible exits accept both classes. Hazard intensity is an abstract bounded function of elapsed ticks and source distance in the original graph: max(0,min(1,(elapsed + 9 - 5d)/45)). Multiple sources combine via maximum. A cell becomes blocked when intensity reaches 0.95; scheduled closures also block cells. Propagation ignores subsequent closures, has no physical meaning and uses no calibrated parameters.

For an edge u→v, cost is:
- Distance-only: 1.
- Risk-aware: 1 + 7 h(v).
- Risk + congestion: 1 + 7 h(v) + 2.8 occ(v) + 1.5 occ(v) if v is an exit (otherwise no extra exit term).

All weights are nonnegative. Reverse multi-source Dijkstra starts at all eligible exits with distance zero. For each popped destination v, relax neighboring predecessor u using the cost of entering v. The resulting next-hop field is shared by all occupants of that class. Time complexity per tick O((V+E) log V + population + hazardSources × V); two heap-based searches per tick. This is preferable to one Dijkstra per occupant when class-specific costs are shared. Memory O(V+E+population), excluding time series and source distance arrays.

Tick order: advance time; update intensity and blockages; compute both routing fields using the pre-move occupancy; rotate agent priority; each eligible agent moves at most one cell; record history. Edge movement capacity is one (undirected) per tick, target occupancy at most four for new moves, exit service capacity two per tick. Restricted agents move on alternating ticks. Initial seeded placement can share cells; initial occupancy can exceed four in small dense layouts, so the cap is a movement-admission rule rather than a global placement invariant. Agents in newly blocked cells may leave if a valid neighbor leads to an exit. Agents without a valid route wait; they are not classified as dead. This is a coarse cell-based population simulation, not continuous dynamics.

## 5. Experiment design
- Three synthetic preset layouts: academic block, clinical wing, office floor.
- 100 occupants per run, 20% restricted probability, max 240 model ticks.
- Seeds 42 through 51, each run once per policy per layout: 90 runs total, 30 per policy.
- Same initial position and mobility draws for each matched policy/seed/layout pair; identical scenario schedules.
- Metrics: success rate = exited / population × 100; completion time defined only for full evacuation; mean exit time conditional on evacuated agents; exposure = cumulative hazard intensity during every active tick / initial population; waiting = non-movement/non-exit ticks / initial population; mean route time = measured wall-clock elapsed per field computation. Restricted mobility totals and successes are also exported.
- Fixed coefficients are heuristic, not learned. A sensitivity sweep and dataset calibration are future work; no claim of general superiority is made.

## 6. Measured results
See the raw CSV and JSON in results. Values below are derived from executing the engine, not estimates.

| Policy | Trials | Completed | Mean success (%) | Mean exposure | Mean wait (ticks) | Mean completion ticks (completed only) |
|---|---:|---:|---:|---:|---:|---:|
| Shortest | 30 | 12 | 94.83 | 9.743 | 19.854 | 72.08 |
| Risk | 30 | 12 | 95.07 | 9.254 | 19.493 | 88.75 |
| Risk + congestion | 30 | 12 | 98.43 | 3.121 | 9.750 | 76.25 |

Adaptive policy improves mean success by 3.60 percentage points over shortest path, reduces mean exposure by approximately 68.0%, and mean wait by approximately 50.9% in these specific trials. It does not increase the number of fully completed trials, nor reduce conditional mean completion time relative to shortest path. Risk-only slightly raises mean success but increases conditional full completion time. The office layout completed every trial, the clinical wing completed none, and the academic layout completed two per policy. These differences motivate investigating connectivity, placement and scenario design; pooled averages must not hide failure cases. Completion and exposure are different objectives with possible trade-offs.

| Layout | Shortest mean success | Risk mean success | Adaptive mean success |
|---|---:|---:|---:|
| Academic block | 97.0% | 96.8% | 98.2% |
| Clinical wing | 87.5% | 88.4% | 97.1% |
| Office floor | 100% | 100% | 100% |

No statistical significance or real-world causal generalization established. Data are synthetic, and event timing, cost coefficients, layout sizes and movement constraints are modeling choices.

## 7. Verification
The Node test suite verifies graph adjacency, path length, wall and closure constraints, restricted route masks, risk and occupancy weighting, matched initial state, deterministic logical outcomes, population conservation, no entry to blocked cells, unreachable-agent handling, closure timing, zero-hazard exposure, benchmark pairing, export consistency and CSV quoting. Seventeen engine tests and two UI logic tests using a lightweight mock DOM/canvas contract passed. The UI logic tests verify startup, stepping, completion, persistence, editor saving, theme switch and paired experiment completion; they do not verify rendering. Test output is supplied. Real-browser testing could not be completed in the execution environment because the Chromium binary was absent. An optional Playwright script is included; locally validate layout editing, runs, export, theme and mobile viewport before presenting.

## 8. Limitations and future work
Separate mobility class represents simplified needs, not actual disabilities or medical constraints. Heat overlay is a cell visit count, not population density in physical units. Graph distance does not represent meters. Tick time does not represent physical seconds. Hazards are deterministic abstract intensity fields, not smoke/fire models. No stairs across actual floors, live IoT, continuous human behavior, validated real building geometry, GNN, or actual emergency use. Potential next steps: more independent map families, parameter sensitivity, congestion hysteresis, independent physical validation with a qualified researcher, and comparing against prior GCN–Double DQN only with permission and a shared evaluation protocol.

## 9. References and provenance checklist
Prior work descriptions come from Rikesh's user-provided CV (Evacora project entry) and ProcureAI Phase I report (October 2026 cover/certificate); no prior code or weights were reused. The algorithms are standard Dijkstra and seeded simulation; the mathematical model and coefficients are implementation choices. Before submission, add a verified scholarly literature review on shortest-path routing, pedestrian/crowd simulation, accessibility, and experimental methodology, using your college's citation style. Do not invent citations. Document your own changes and AI assistance. Obtain supervisor authorization and any necessary permission for reuse of earlier research or college building plans.

## Conclusion
Evacora demonstrates an end-to-end software engineering prototype and controlled synthetic evaluation. In these experiments, incorporating congestion improved mean success, exposure and waiting compared with the baseline, but full-completion frequency did not improve. The results motivate further investigation rather than establishing a certified safety solution.
