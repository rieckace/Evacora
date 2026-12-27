# EVACORA PHASE II
## Graph Neural Forecasting and Reinforcement Learning for Capacity-Constrained Multi-Agent Evacuation Simulation

**Proposed B.E. CSE capstone technical report — Rikesh Yadav, Sri Eshwar College of Engineering (2023–2027).**  
Draft for supervisor review, not an approved degree submission.

### Abstract
This work develops a local full-stack research laboratory for studying population-level movement under evolving graph constraints. The system integrates a NetworkX building graph, shared reverse multi-source Dijkstra fields, capacity-constrained agents, a graph convolutional occupancy predictor and a Double Deep Q-Network strategy selector. It exposes validated REST endpoints and incremental WebSocket frames, stores results in PostgreSQL, and provides interactive Three.js visualization and reproducible experimentation. The models are trained on synthetic simulation observations, with distinct seed ranges used for validation and held-out evaluation. The purpose is computational comparison, not actual emergency response.

### 1. Problem and distinct contribution
Rikesh's previous Evacora research described a GCN–Double DQN Gymnasium adaptive navigation agent, wall-aware connectivity and five synthetic evaluation environments. This Phase II independently implements an aggregated population model, supervised occupancy forecasting and high-level learned selection of graph cost strategies. Compared with Phase I's JavaScript implementation, it adds server-side Python computation, network API, relational storage, trainable AI models, 3D presentation and a held-out study. ProcureAI Phase I is a separate submitted team project. Formal supervisor approval and permitted AI-assistance disclosure are required; broader research novelty is not established.

### 2. System model
Represent non-wall cells as nodes with orthogonal undirected connectivity. Each occupant has a cell, mobility flag and cumulative exposure/wait. At each abstract model tick, hazards and scheduled closures update, a shared reverse multi-source Dijkstra field is recomputed for each mobility class, and agents move subject to one move per undirected edge per tick, a target occupancy limit of four, two exit services per tick and alternating movement ticks for restricted mobility. Initial placement can co-locate agents (the capacity is a movement admission rule). Blocked nodes cannot be entered; an occupant on a newly blocked cell may leave to a reachable neighbor. Standard exits and stairs are excluded from the restricted mobility graph. Hazard is an abstract clipped function of original-graph distance and elapsed ticks, not a calibrated fire model. The route costs are nonnegative: 1; 1+7h; 1+7h+2.8occupancy+1.5occupancy at exits; GCN adds 4×predicted normalized occupancy to the adaptive cost.

### 3. Neural models
**GCN:** Two GCNConv layers (8→24→16) with ReLU and sigmoid scalar head. Node features: normalized occupancy, neighbor occupancy, hazard, closure flag, baseline exit distance, exit flag, restricted eligibility, normalized time. Target is occupancy clipped to four and normalized, 3 ticks in the future under the adaptive policy. Static wall-aware edges, dynamic masks represented in features; hard route masks are separate. Weighted MSE (1+5y) favors high occupancy. Adam, learning rate .004, 12 epochs, checkpoint chosen by lowest validation MAE. The persistence baseline predicts current clipped occupancy. No test set based model selection.

**Double DQN:** Gymnasium environment. Eight aggregate features: time, remaining fraction, max occupancy (clipped), congested fraction, average hazard, blocked fraction, average forecast, evacuated fraction. MLP 8→48→48→4. Action is a policy for four ticks: shortest, hazard, adaptive, or GCN. Reward per interval is 8×exited fraction minus 1.5×mean exposure increment, .12×mean wait increment, .025 time cost and 3×remaining fraction at truncation. Replay capacity 12,000, batch 64, Adam .001, Huber loss, gamma .97, epsilon decay, target sync every 80 decisions. Online network selects next action; target network evaluates it. 80 training episodes; final checkpoint fixed before policy evaluation. Hard graph masks constrain all actions.

### 4. Evaluation protocol
GCN train: 725 graph snapshots (seeds 100–111); validation: 255 (500–503); test: 285 (1000–1003). DDQN training: 80 episode seeds 2000–2079. Policy study: 3 synthetic layouts × 8 paired seeds (3000–3007) × 5 policies = 120 runs; 80 occupants, mobility probability 20%, limit 110 ticks. Placement and event schedule identical per layout/seed pair. Layout families are shared between training and evaluation: this is seed-held-out, not topology-held-out. Runtime varies by hardware.

### 5. Measured forecast results
| Metric | Measured value |
|---|---:|
| GCN held-out MAE | 0.03096 |
| Persistence MAE | 0.02668 |
| GCN congested-node MAE | 0.23191 |
| Walkable-node observations | 50,192 |

The neural forecast did **not** beat persistence on overall MAE. Weighted training prioritizes occupancy; predictive performance is not the same as routing utility. No assertion of forecasting superiority is supported.

### 6. Measured policy benchmark
| Policy | Runs | Full completion | Mean success % | Exposure | Wait ticks | Completion ticks (completed only) | Runtime ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| shortest | 24 | 8 | 93.96 | 5.117 | 12.479 | 58.88 | 41.99 |
| risk | 24 | 8 | 94.06 | 4.640 | 12.526 | 78.25 | 47.14 |
| adaptive | 24 | 8 | 96.93 | 2.577 | 8.227 | 65.25 | 46.88 |
| gcn | 24 | 9 | 97.92 | 1.891 | 7.256 | 62.56 | 161.19 |
| ddqn | 24 | 8 | 97.71 | 2.102 | 7.438 | 53.00 | 198.17 |

Success is per-run exited fraction; exposure is sum of accumulated abstract hazard intensity per initial occupant; waiting includes stalled ticks. Completion time is defined only for fully completed runs and therefore subject to selection effects. The GCN policy had the highest average success, lowest mean exposure and waiting and most full completions in this study. DDQN had lower conditional mean completion time but did not dominate GCN. Neural policies add compute cost. Results are specific to the synthetic model.

Paired differences versus adaptive (mean, 95% descriptive bootstrap interval):

| Treatment | Metric | Difference | Interval |
|---|---|---:|---:|
| gcn | success_rate | 0.990 | [0.417, 1.615] |
| gcn | mean_exposure | -0.686 | [-1.106, -0.299] |
| gcn | mean_wait | -0.971 | [-1.471, -0.491] |
| ddqn | success_rate | 0.781 | [0.208, 1.406] |
| ddqn | mean_exposure | -0.475 | [-0.858, -0.092] |
| ddqn | mean_wait | -0.789 | [-1.241, -0.327] |

Intervals resample layout-seed pairs, not independent buildings; no significance or generalizability claim. All raw results and code are included. The GCN and DDQN weights are actual learned state dictionaries.

### 7. Verification and deployment
The backend engine and API integration suite ran against SQLite and a native PostgreSQL 16.2 test instance (24 tests per profile); the live Chromium test executed the React UI, WebGL rendering, WebSocket streaming, persistence, editor, new benchmark, light/dark and mobile width. TypeScript production build passed. Docker Compose deployment files are supplied but the Docker build was not executed here. See research test logs.

### 8. Limitations, ethics and future research
No real evacuation data, sensor integration, validated fire physics, multi-floor/BIM model or safety certification. Synthetic population behaviors, fixed coefficients, short training, shared topology families, time-dependent costs and conditional completion comparisons constrain interpretation. The GCN predictor's higher MAE must be acknowledged. Future work: hold out entire building families, compare forecast baselines fairly, coefficient sensitivity, uncertainty estimates, replicate with multiple neural training seeds, independent physical validation and expert oversight. No use for actual emergency guidance.

### 9. Source and academic provenance
Prior-work scope comes from Rikesh's CV and ProcureAI Phase I report. The code, models, training and measured results were created in this Phase II; no earlier checkpoint was reused. Before institutional submission, add verified literature references (Dijkstra, GCN, Double DQN, evacuation simulation and accessibility) and follow the approved report template. Do not invent citations or signatures. Disclose AI-assisted creation as required.
