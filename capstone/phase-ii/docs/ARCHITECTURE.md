# Architecture and API

    React/TypeScript + Tailwind 4      Three.js WebGL + 2D plan
             |                               ^
             | HTTP + WebSocket              | server frame (tick, agents, abstract field)
             v                               |
         FastAPI on Uvicorn -----------------+
             |
             +-- Pydantic request validation and scenario model
             +-- NetworkX graph / reverse multi-source Dijkstra
             |     +-- hard walkability, closure and mobility constraints
             |     +-- capacity-based agent updates
             |     +-- GCN occupancy forecast (PyTorch Geometric)
             |     +-- Double DQN policy selection (PyTorch, Gymnasium training)
             +-- measured observations, metrics, paired benchmark
             +-- psycopg PostgreSQL 16 / sqlite3 alternative

All simulation logic and neural inference execute on the Python server, not inside the browser. The frontend displays server-provided observations, does not fabricate simulation metrics. The browser does not connect directly to the database. REST request validation limits population to 200, dimensions to 40×30, event count to ten per kind and max ticks to 300; experiments limited to ten seeds per layout.

| Endpoint | Method | Behavior |
|---|---|---|
| /api/health | GET | Server, database profile, loaded model names |
| /api/presets | GET | Three synthetic layout objects |
| /api/layouts | GET/POST | List and create persistent layouts |
| /api/runs | GET/POST | List recent runs or compute and persist a full run |
| /api/runs/{id} | GET | Retrieve full recorded run |
| /ws/simulate | WebSocket | Receive {layout,config}; emit frame messages then completion with run ID |
| /api/research | GET | Actual training and bundled benchmark results |
| /api/experiments | GET/POST | List previous experiments or execute paired experiment |
| /api/experiments/{id} | GET | Retrieve full experiment |
| /docs | GET | Interactive generated OpenAPI |

Layout JSON: name, width, height, cells (wall/floor/exit/accessible-exit/stairs), hazards and closures (cell/tick). Config JSON: population, mobility (probability in percent), seed, max_ticks, policy. Allowed policy: shortest, risk, adaptive, gcn, ddqn.

SQL tables: layouts(id, name, created_at, payload), runs(id, layout_name, policy, seed, success, created_at, payload), experiments(id, created_at, payload). UUID IDs, indexed run timestamp, parameterized statements, transactional inserts, full JSON snapshot of each input and result. Runs include per-agent final state and checkpoint SHA-256 when neural policies are used. Schema intentionally stores JSON snapshots alongside searchable relational columns to preserve reproducibility even if a custom layout changes; no foreign key to a mutable layout. PostgreSQL profile has a dedicated persistent volume. SQLite fallback persists locally. No authentication, protected multi-tenant deployment, job queue or production hardening; local single-user experiment lab.

The model forecast is an occupancy regression estimate on the static wall-aware graph; closure/hazard flags are features. Hard graph route filtering always excludes blocked and ineligible cells regardless of predictions. The GCN does not physically simulate smoke or fire. Three.js builds boxes for walls, floor and exits, colored overlays and spheres for current active occupants from streamed frames; OrbitControls support orbit, zoom, pan.
