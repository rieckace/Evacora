# Evacora | Digital Twin Lab
**Proposed B.E. Computer Science and Engineering capstone — Rikesh Yadav**  
Sri Eshwar College of Engineering · Research prototype · v1.0

Evacora is an offline-first, reproducible research simulator for exploring how routing policies affect a synthetic population on a building graph. It is not a fire engineering model, real-time emergency system, validated physical simulator, or navigation tool.

## Start in under a minute (Windows, macOS or Linux)
1. Extract the entire ZIP into a folder.
2. Open `index.html` in Chrome or Edge. No API keys, npm install, database or network connection is needed.
3. Select a preset, population, mobility proportion, seed, policy and maximum model ticks; click **Initialize**.
4. Click **Run simulation**. Pause, step, toggle the flow overlay, restart, or export JSON.
5. Open **Experiment lab**. Choose number of seeds and one or all preset layouts. Run paired comparisons and export CSV + JSON.

Alternative: from the extracted folder, run `python -m http.server 8000`, then open http://localhost:8000. For persistent storage, use a stable localhost origin; file:// storage behavior is browser-dependent. The app saves custom layout, theme and the most recent 20 completed runs in localStorage. Experimental results should be exported explicitly; the lab does not persist them. Data never leaves the browser.

## Building editor
Edit the current grid on a cell-by-cell basis. Wall removes connectivity; floor adds connectivity; standard and accessible exits are separate categories; stairs are prohibited for restricted mobility. Select a hazard or closure event tool and activation tick, then click a walkable cell. Remove events from the list, undo edits, or import/export a layout JSON. Save & initialize validates the data and starts a new custom scenario. Import a grid with custom dimensions (5–60 columns, 5–40 rows) using the format in results/benchmark.json (layouts array).

## Reproduce the experiments
Requires Node.js 18+; no package dependencies.
```sh
npm test
npm run benchmark
```
The benchmark reruns all 3 policies, 3 synthetic layouts, and 10 paired seeds (42–51), 100 occupants, 20% probability of restricted mobility, maximum 240 ticks. Output files: results/benchmark.csv, benchmark.json and summary.json. Runtime timings vary by machine; logical results are deterministic. No actual building measurements or evacuation observations were used.

## Code map
- index.html — offline UI, semantic controls
- src/styles.css — responsive layout, light/dark design
- src/app.js — canvas views, editor, benchmark lab, persistence, exports
- src/engine.js — seeded agent simulation, graph, priority queue, reverse Dijkstra and metrics
- benchmark.js — reproducible CLI benchmark
- tests/engine.test.js — automated algorithm/invariant tests
- tests/ui-logic.test.js — DOM contract tests, not a real browser
- tests/browser-smoke.js — optional end-to-end smoke test
- docs/PROJECT_REPORT.md — technical report draft and interpretation
- docs/PANEL_GUIDE.md — demo sequence, viva questions, approval checklist
- results/ — measured output and test evidence

Optional browser smoke test: install Playwright in a separate development environment (`npm install --no-save playwright`, `npx playwright install chromium`), then `node tests/browser-smoke.js`. The execution environment here lacked a usable Chromium binary, so the optional real-browser test was not run. Check the UI in your own Chrome/Edge before your presentation.

## Academic integrity
Your earlier GCN–Double DQN Evacora research is background, not the implementation in this package. This code was generated with AI assistance as a draft for you to verify, study, modify and disclose according to your college's rules. Your existing ProcureAI Phase I report names a four-person team; this alternative topic is not approved until your supervisor confirms it. Do not submit fabricated signatures, citations or experimental claims. The included measured synthetic results are not evidence of real-world safety performance.
