# External scenario JSON

## Shared benchmark v2

The app starts with the shared dataset. Select a case from the manifest or import a raw v2 file. ScooterRebalancing preserves the v2 station IDs, distinct directed road IDs, travel times, starts, deadline and events. Control cases without coordinates use a schematic layout for display.

```bash
python run.py simulate --input shared/benchmarks_v2/cases/edge_closure_detour.json --solution detour.solution.json --out detour.report.json
python shared/benchmarks_v2/benchmark.py evaluate shared/benchmarks_v2/cases/edge_closure_detour.json detour.solution.json
python run.py shared-benchmark --jobs 4
```

Each stop contains its v2 station ID, a quantity and the actual `edge_ids` to that stop. Empty paths use `[]`. The output is playable in [the supplied visualizer](../shared/vizualizator.html) with the original case file. The scorer uses no waiting instruction. To preserve replay timing, connected scheduled closures keep bookings and update future routes. An evaluator can check entry times on the submitted roads, but its own reroute counter applies only to evaluator-routed legs.

[summary.csv](../results/shared_v2/summary.csv) contains evaluator metrics. [routes.jsonl.gz](../results/shared_v2/routes.jsonl.gz) has one JSON object per case/algorithm with the original and revised assignments, the explicit solution and the evaluated route/event times. It opens with Python's `gzip.open(path, "rt", encoding="utf-8")`. [Examples](../results/shared_v2/examples/) have standalone solution and evaluation files. Verify paired files against the unchanged manifest.

## Internal case format

Use a UTF-8 JSON object. The included cases in [benchmarks](../benchmarks/) are executable input. The internal format also supports an explicit initial road state and scheduled openings.

| Key | Meaning |
|---|---|
| `name`, `seed` | Scenario name and integer seed. An explicit JSON file carries its own data. |
| `period` | `Morning`, `Daytime`, `Evening` or `Night`. |
| `deadline` | Positive minutes available from simulation time zero. |
| `zones` | Objects with unique string `id`, display `name`, `kind`, finite numeric coordinates `x,y`, integer `current,target`. Optional positive `size` weights future demand. |
| `roads` | Objects with unique `id`, endpoints `u,v`, positive distance `km`, positive free-flow minutes `base`, positive `multiplier`, and Boolean `blocked`. Each endpoint pair defines one undirected road. |
| `starts` | An ordered list of two to five zone IDs. Entry 1 is the start of van V1. Every van starts empty. |
| `events` | A list of road updates with nonnegative `time` in minutes, `road` ID, and Boolean `blocked`. Use an empty list for a static input. |

Totals for current and target must match and lie between 150 and 200. Counts must be nonnegative. A disconnected graph is valid and can produce an unfinished result. Coordinates are schematic. `km` determines physical distance. Scheduling uses `base × multiplier` minutes.

For example, the event `{"time":9,"road":"R03","blocked":true}` closes R03 at minute 9. Use `false` to reopen the road. To try the import, load the saved road-closure fixture unchanged before modifying any values.

The summary CSV gives one result per input and algorithm. Detailed JSON records the initial allocation and revised plans, signed pickups and deliveries, actual edges traversed and their time. In a failed run, remaining demand stays positive and makespan has no completion value. The actual distance and last activity still describe work that took place.
