# Panel demonstration and viva

Before presentation: confirm topic approval, permitted AI assistance, authorship and citation requirements; verify the local installation; rerun tests; read the engine, model and training modules. Do not use a real building plan or operational safety claim.

## 8-minute demo
1. Start PostgreSQL profile and open localhost. Explain backend and database, show API health or Swagger docs.
2. Launch a synthetic scene with GCN policy and show WebSocket frames, switch between 2D and 3D, rotate camera and view forecast.
3. Run the same scenario with shortest and adaptive policies with matched seed. Show completed or remaining occupants honestly.
4. Save a modified layout and show persisted archive data; restart and confirm persistence.
5. Open the model page. Explain GCN input/target and why persistence can beat neural MAE. Open training logs, learned weights and exported runs.
6. In experiments compare all five strategies. Show bundled 120 held-out runs and actual paired effects; do not claim universal dominance.
7. Explain limitations: abstract geometry, no physical calibration, same layout families across splits, no safety certification.

## Viva
- Why reverse multi-source Dijkstra? One shared distance field per accessibility class, rather than search separately for each occupant, with nonnegative destination cost.
- Where is AI? A two-layer GCN predicts normalized occupancy 3 ticks ahead from node features; a Double DQN learns a high-level selection among four routing strategies. Both are loaded from trained state dict files.
- What is Double DQN? The online Q-network chooses argmax next action, target Q-network evaluates it. Replay buffer and periodic target synchronization stabilize training.
- How was GCN evaluated? Separate train/validation/test seed ranges, weighted MSE training and MAE validation, checkpoint chosen by validation MAE. Persistence vs GCN compared on the test set; no topology-independence claim.
- What are the action and reward? One routing strategy for the next four ticks; reward favors exited population and penalizes accumulated abstract exposure, waits, time and remaining occupants at cutoff. Hard closures and accessibility rules are independent of AI.
- Does this reuse the Taiwan model? No. Earlier work studied adaptive navigation with learned agent decisions; Phase II trains new models for aggregated congestion forecasting and policy selection.
- Why use WebSockets? The server pushes incremental tick frames without polling and persists final results. REST handles configuration, history and experiments.
- What makes this a full-stack application? TypeScript UI, Python API, two neural checkpoints, database transactions and 3D renderer all participate in the actual workflow.
- Why not claim safety? Model units and human/hazard assumptions are abstract; validation against real-world data and qualified experts is absent.
- What would you improve? Held-out topology families, alternate seed and population ranges, ablations and coefficient sensitivity, calibration, independent replication and more mature backend resource isolation.
