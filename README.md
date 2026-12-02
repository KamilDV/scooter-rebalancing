# ScooterRebalancing

ScooterRebalancing dispatches vans to move shared scooters between city zones before the next demand period. The offline Streamlit dashboard runs the same simulation as the command-line benchmarks. It presents both the proposed transfers and the roads the vans actually used.

## Installation and launch

Use Python 3.11 or newer. Install dependencies once while connected. The demo uses a local map and local computation.

**macOS or Linux**

```bash
cd scooter-rebalancing
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

**Windows PowerShell**

```powershell
cd scooter-rebalancing
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Use the local URL printed by Streamlit. If the project directory is already open in your terminal, omit the first command. The simulator preserves the current run while its controls rerender in the same browser session.

## Features

- Select a weekday period, fleet size, total stock and random seed. Each zone has a target and a current stock. The map shows where vans can collect and deliver scooters.
- Inspect traffic, fleet positions, loads and planned stops. Run the clock or step through the same scenario manually.
- Close or reopen a road during a trip. A van already driving along that road completes its crossing. The planner rebuilds future work from real loads and positions.
- Compare Greedy with Greedy + Hill Climbing, and compare two through five vans on the same input. Inspect missed deadlines and stranded demand.
- Load a supplied v2 case or import an external scenario in either supported JSON format. Full examples live in [benchmarks](benchmarks/). See [the interchange format](docs/BENCHMARK_FORMAT.md).

## Running benchmarks

From the project directory with the environment active:

```bash
python run.py shared-benchmark --jobs 4
python run.py benchmark --out results
python run.py simulate --scenario Medium --seed 42 --algorithm hill
```

The [shared v2 results](results/shared_v2/summary.csv) cover 1,000 supplied cases with two ScooterRebalancing algorithms. Both completed all 1,000 within the given time windows using explicit road IDs. The mean distance went from **67.14 km** for ScooterRebalancing's Greedy to **59.42 km** with Hill Climbing. Mean makespan went from **50.53 min** to **50.46 min**. This compares the two ScooterRebalancing variants. At case level, distance fell on 888 cases, tied on 88 and increased on 24 after scheduled closures.

The [internal results](results/summary.csv) and [fleet comparisons](results/fleet.csv) exercise difficult and infeasible situations. The demo uses a manual closure as a separate live check. [Demo guide](docs/DEMO_GUIDE.md)

The [benchmark format guide](docs/BENCHMARK_FORMAT.md) includes CLI export, independent evaluator and visualizer steps. Measured planning time varies with hardware and background load.

## Running tests

```bash
python -m pytest -q
```

The tests cover stock conservation, valid pickups, capacity, path costs, live route edits, deadline handling, the fleet comparison and dashboard state. The saved [test result](results/tests.txt) records the verified run.

## Algorithms

1. **Greedy allocation** reserves available supply and demand together, considering the next position and availability of each van. A van may receive several trips. Each completed delivery frees capacity for its next pickup.
2. **Uniform-Cost Search** finds the minimum travel time between two stops on open roads. Edge cost in minutes equals base time multiplied by the active traffic factor. Distance accumulates separately in kilometres.
3. **Hill climbing** starts from the greedy plan and tests changes to future trips. It keeps feasible improvements under a lexicographic score. Its search is local and can end at a local optimum.
4. **Automatic Fleet Optimization** replays one input with 2, 3, 4 and 5 vans, then recommends the smallest tested fleet that balances the city by the deadline.

The [Russian algorithm guide](docs/ALGORITHMS_EXPLAINED_RU.md) gives worked examples, pseudocode, complexity and code references.

## Project architecture

| Path | Responsibility |
|---|---|
| `app.py`, `scooter_rebalancing/visuals.py` | Streamlit controls, city map, fleet view and event log |
| `scooter_rebalancing/city.py` | Inputs, weekday profiles, JSON validation and graph construction |
| `scooter_rebalancing/planner.py` | Path search, allocation, route validation and local optimization |
| `scooter_rebalancing/engine.py` | Event clock, immutable in-flight crossings, inventory and route sheets |
| `scooter_rebalancing/benchmark.py`, `scooter_rebalancing/shared_suite.py`, `run.py` | Batch runs, fleet comparison and CLI |
| `scooter_rebalancing/shared.py`, `shared/` | v2 adapter, supplied manifest, evaluator and visualizer |
| `benchmarks/`, `results/` | Reproducible inputs, measured outputs and test evidence |
| `tests/` | Core, simulation and interface tests |
| `docs/`, `presentation/` | Defense, team registration and editable submission materials |

## Assumptions and limitations

The internal city uses undirected roads. Shared v2 cases use directed roads with separate costs and distinguish parking stations from junctions. Morning runs from 07:00 to 10:00, daytime to 17:00, evening to 22:00 and night to 07:00. Target stocks describe where scooters should be available for pickups. Incoming rider flows explain the starting imbalance. Night stages scooters for the next morning. A period change applies a new forecast and time window. A run can finish late so its actual completion time is observable.

The brief gives typical rentals of 10–12 minutes and battery range of 20–50 km or 40–75 minutes. Charging is automatic. We model aggregate stock, positive road weights and instantaneous van loading. The map has no individual riders, weather, vehicle damage or refuelling. Stocks and traffic are synthetic. A disconnected road network can leave demand unresolved. The heuristic does not establish a globally minimum fleet distance.

## Team responsibilities and submission

| Speaker slot | Suggested defense topic | Student and actual contribution |
|---|---|---|
| 1 | Problem, coordination and conclusion | [name / confirmed work] |
| 2 | City, demand and graph | [name / confirmed work] |
| 3 | Allocation, UCS and hill climbing | [name / confirmed work] |
| 4 | Simulator, dashboard and live demo | [name / confirmed work] |
| 5 | Benchmarks, tests and fleet comparison | [name / confirmed work] |

These slots are a rehearsal plan. Each student must confirm their own work before submission. Record any inactive member on slide 3. Confirm any use of other teams’ work on slide 9. Insert the actual GitLab URL on slide 12 and re-export the PDF after editing the PPTX.

- **2 December 2026, 19:00** — the coordinated class submission is a single PDF of all teams, with names and IU emails, sent to the course Telegram chat. [The fillable form](docs/TEAM_REGISTRATION.pdf) supplies one team’s entry.
- **3 December 2026, 08:50** — one member submits the final `TeamName.PDF` to Moodle. Use the registered team name. Keep the GitLab repository private until that deadline and make it public after it.
- **3 December 2026, 11:00** — defenses begin. Check queue and room assignments by 10:30. Every member attends in person unless officially excused with DoE proof. The maximum is ten minutes including the demo, followed by five minutes of questions.

[Defense script](docs/DEFENSE_SCRIPT.md) · [Q&A](docs/QA_CHEATSHEET.md) · [Grading checklist](docs/GRADING_CHECKLIST.md) · [Source requirements](docs/REQUIREMENTS.md)
