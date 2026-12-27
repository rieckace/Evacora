# Panel demonstration and viva guide

## Before the panel
- Confirm that your supervisor approves Evacora as a new or revised final-year topic; ProcureAI Phase I is already documented as a team submission.
- Confirm whether AI-assisted development is permitted and how to disclose it.
- Open the project offline in Chrome/Edge, test all interactions and rerun the included Node tests.
- Study src/engine.js; modify at least one scenario and explain its resulting differences.
- Use only synthetic layouts unless you have permission and appropriate safeguarding for real plans.
- Do not describe this as a certified or real-time emergency system.

## 7-minute demo
1. Explain the research question, distinct from the earlier GCN–Double DQN study.
2. Initialize a synthetic building with fixed seed 42, 80 occupants and 15% mobility probability.
3. Select shortest path; run or step and show the computed progression and exposure.
4. Switch to risk + congestion, click Initialize; rerun identical conditions.
5. Show accessibility mask and capacity constraints. Explain why a blocked graph may leave occupants remaining.
6. In building editor, place an abstract event, save custom layout and export JSON.
7. Open experiment lab, run 3 paired seeds and export raw data. Refer to supplied 90-run experiment, including the fact that only 12/30 trials completed for each policy.

## Viva questions
**Why graph instead of pixel-based navigation?** Explicit orthogonal connectivity makes walls and eligibility constraints auditable.

**Why multi-source Dijkstra?** Start at all valid exits and compute a reusable next-hop field. Two searches per tick replace a per-agent search when agents share a mobility class. Costs are nonnegative.

**Why reverse search?** The destination cost of a directed move u→v is relaxed from v back to u so agents can follow next[v] equivalents from arbitrary cells to exits.

**Why not just A*?** A* is excellent for a single goal or query, but this implementation shares a field for all positions/goals per class. A fair A* comparison could be future work.

**What is the difference from your Taiwan research?** Prior work used neural reinforcement learning for adaptive navigation; this project implements population interactions, constraints and direct policy benchmarking without learned weights.

**How are hazards represented?** A bounded, graph-distance-based abstract field. It is a simulation input, not a validated fire model.

**What happens when no route remains?** The next-hop is absent. An active occupant waits until a path exists or maximum ticks are reached. No injury or mortality is inferred.

**Why might adaptive routing perform worse?** Repeated weight changes can cause oscillation, detours or congestion displacement. It trades distance against exposure and capacity; the results are not uniformly superior.

**How do you know outcomes are fair?** All algorithms receive identical layout, events, seed and initial occupant distribution. Results are deterministic apart from timing observations.

**Is it production-ready?** It is a locally deployable research prototype. Real emergency use is outside scope. Browser testing, calibration, broader scenarios and faculty review are outstanding.

## Ownership checklist
Explain each data structure; trace one relaxation by hand; derive the cost equation; rerun the benchmark with additional seeds; track your modifications in Git; report failures, not just successes; verify the literature review.
