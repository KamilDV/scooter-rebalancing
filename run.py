"""ScooterRebalancing command-line simulator and experiment runner."""
import argparse
import json
from pathlib import Path

from scooter_rebalancing.benchmark import fleet_comparison, load_scenario, run_suite, write_json
from scooter_rebalancing.city import SCENARIOS, generate
from scooter_rebalancing.engine import Engine, GREEDY, HILL


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    bench = commands.add_parser("benchmark", help="Run the full internal comparison suite")
    bench.add_argument("--out", default="results")
    bench.add_argument("--fixtures", default="benchmarks")
    bench.add_argument("--seed", type=int, default=42)
    shared = commands.add_parser("shared-benchmark", help="Score both algorithms on the supplied v2 manifest")
    shared.add_argument("--out", default="results/shared_v2")
    shared.add_argument("--jobs", type=int, default=1)
    for name in ("simulate", "fleet"):
        sub = commands.add_parser(name, help="Run one city" if name == "simulate" else "Compare 2–5 vans")
        source = sub.add_mutually_exclusive_group()
        source.add_argument("--scenario", choices=SCENARIOS, default="Medium")
        source.add_argument("--input", type=Path, help="Import a ScooterRebalancing scenario JSON")
        sub.add_argument("--algorithm", choices=("greedy", "hill"), default="hill")
        sub.add_argument("--seed", type=int, default=42)
        sub.add_argument("--out", type=Path, help="Where to save the complete JSON report")
        if name == "simulate":
            sub.add_argument("--solution", type=Path, help="Save explicit routes for the shared v2 evaluator")
    args = parser.parse_args()
    if args.command == "benchmark":
        rows, fleet = run_suite(args.out, args.fixtures, args.seed)
        print(f"Saved {len(rows)} benchmark runs and {len(fleet)} fleet trials to {args.out}")
        return
    if args.command == "shared-benchmark":
        from scooter_rebalancing.shared_suite import run_shared
        rows = run_shared(args.out, args.jobs)
        complete = sum(row["complete"] for row in rows)
        print(f"Verified {complete}/{len(rows)} complete solutions. Saved results to {args.out}")
        return
    scenario = load_scenario(args.input) if args.input else generate(args.scenario, seed=args.seed)
    algorithm = HILL if args.algorithm == "hill" else GREEDY
    if args.command == "simulate":
        sim = Engine(scenario, algorithm).run()
        payload, summary = sim.report(), sim.metrics()
        if args.solution:
            if scenario.get("source") != "benchmarks_v2" or args.input is None:
                parser.error("--solution requires a raw benchmarks_v2 case supplied with --input")
            from scooter_rebalancing.shared import solution_from_report
            raw_case = json.loads(args.input.read_text(encoding="utf-8"))
            write_json(args.solution, solution_from_report(raw_case, payload))
    else:
        rows, recommendation = fleet_comparison(scenario, algorithm)
        payload = summary = {"trials": rows, "recommended_vans": recommendation}
    if args.out:
        write_json(args.out, payload)
    print(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
