# Evacora Phase II — Digital Twin Research Lab
**Rikesh Yadav · B.E. CSE · Proposed capstone extension · v2.0**

A local full-stack research application for synthetic population routing. Phase I's browser-side graph baseline is preserved conceptually; this independent Python implementation adds server-side simulation, relational persistence, interactive Three.js visualization, actual trained GCN and Double DQN models, and held-out paired experiments.

**Not an emergency response product.** Grid lengths, ticks, hazard intensity and movement rules are abstract. Do not use for navigation, fire-engineering predictions, compliance or actual building operations.

## Start on Windows / macOS / Linux

### Option A — Recommended: PostgreSQL + Docker Compose
Install Docker Desktop (or Docker Engine with Compose) and run from the extracted Evacora-Phase-II directory:

    docker compose up --build

Open **http://127.0.0.1:8000**. API docs: http://127.0.0.1:8000/docs. The backend uses PostgreSQL 16, persists runs in a named Docker volume, and serves the React build and WebSocket on the same origin. First build downloads Node/Python packages and CPU PyTorch. No AI API key needed. Stop with Ctrl+C or docker compose down; do not add -v unless you intend to delete saved data.

Docker configuration is supplied but Docker was unavailable in the creation workspace. Native PostgreSQL 16.2 + Uvicorn + browser workflow was actually tested. The local demo default PostgreSQL password is not appropriate for public deployment. Bind only to localhost; do not expose this unauthenticated single-user lab publicly.

### Option B — Native Python with prebuilt React UI (simplest)
Install Python 3.12 (64-bit). On Windows double-click Start-Evacora.bat (the first launch installs Python dependencies). Or:

    python -m venv .venv
    # Windows PowerShell: .\.venv\Scripts\Activate.ps1
    # macOS/Linux: source .venv/bin/activate
    python -m pip install -r backend/requirements.txt
    cd backend
    python -m uvicorn evacora.api:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000. This profile defaults to persistent SQLite at backend/data/evacora.db.
For native PostgreSQL, create a database and set DATABASE_URL to your PostgreSQL URI before launching (PowerShell: $env:DATABASE_URL = "postgresql://USER:PASSWORD@127.0.0.1:5432/evacora"; bash: export DATABASE_URL=...). Tables are initialized automatically. Never commit actual credentials. The app has no automatically installed cloud or hosted services.

### Option C — Development mode
Run backend as above, then in another terminal:

    cd frontend
    npm ci
    npm run dev

Vite proxies /api and /ws to localhost:8000. Frontend production build: npm run build. The included dist is already built; Node.js is needed only to modify/rebuild the UI.

## What you'll see
- Simulation: configurable preset/custom layout, population, mobility, seed, time limit, five policies; real-time server frames through WebSockets; 3D orbital scene and 2D plan; GCN forecast overlay; real metrics.
- Editor: draw walls, floors, stairs and exits; add/remove scheduled abstract events; import/export validated layout JSON; save to database.
- Experiment lab: included held-out comparison plus new paired trials; CSV/JSON downloads and database persistence.
- Model intelligence: GCN validation loss/error, held-out MAE against persistence, DDQN learning curve and training data.
- Archive: stored runs and experiments with JSON exports.

WebGL is required for the 3D view; use 2D if unavailable. The geometry is 3D visualization of an abstract single floor, not BIM/multi-floor digital twin.

## Actual model training and reproducibility
Trained weight files are included: research/gcn.pt and research/ddqn.pt. The backend loads CPU checkpoints; no external API. Training does not run at app startup.

    cd backend
    python -m evacora.train               # trains and benchmarks, overwrites research artifacts
    python -m evacora.train --benchmark-only
    python -m evacora.analyze
    python -m pytest -q

Seeds 100–111 (GCN train), 500–503 (validation), 1000–1003 (test), 2000–2079 (DDQN episodes), 3000–3007 (policy benchmark). All use the same three synthetic layout families. Graph forecast labels come from adaptive simulator states 3 ticks ahead. Test evaluation is held-out by seed, not independent topology. Models are tiny CPU networks; training yields actual checkpoints and logs. Logical metrics are deterministic under the pinned environment; exact floating-point reproducibility across platforms and time measurements are not guaranteed.

## Tests
- cd backend; python -m pytest -q: engine, weights, constraints, API, persistence, WebSocket, benchmark.
- For PostgreSQL tests, set TEST_DATABASE_URL to a dedicated **test** database; test inserts rows. Do not use live user data.
- Browser: run backend, cd frontend; npm ci; npx playwright install chromium; npm run test:e2e. Uses actual backend and writes preview screenshots into research/. See included test logs.
- Production TypeScript build, SQLite/PostgreSQL suites, Chromium E2E were executed in the development workspace. Docker image build not executed. Package download and OS compatibility may vary.

## Project structure
    backend/evacora/engine.py        NetworkX graph and crowd simulator
    backend/evacora/models.py        PyTorch/PyG GCN and DDQN inference
    backend/evacora/train.py         Gymnasium training and paired experiment
    backend/evacora/analyze.py       Paired descriptive bootstrap analysis
    backend/evacora/db.py            PostgreSQL/SQLite relational persistence
    backend/evacora/api.py           FastAPI REST + WebSockets
    backend/tests/                  Pytest integration and engine tests
    frontend/src/                   React/TypeScript/Tailwind, Three.js
    frontend/dist/                  Prebuilt UI (serves from FastAPI)
    frontend/tests/                 Playwright end-to-end test
    research/                       Actual weights, logs, CSV/JSON and test evidence
    docs/                           Architecture, report, viva and API notes
    Dockerfile, compose.yaml        PostgreSQL container + app

## Academic integrity
This is a generated codebase intended for you to study, run, improve and disclose under academic guidelines. Your earlier research studied adaptive navigation via GCN–Double DQN; here the distinct objective is population routing, predicting node occupancy and selecting graph-cost strategies. Your ProcureAI Phase I already names a team of four; get your supervisor's approval before changing topic. No prior paper, model weights or datasets have been reused or claimed as new. A formal literature review, actual data validation, independent topologies, and sensitivity/ablation studies remain work before publication.
