import json

import pytest

from scooter_rebalancing.shared_suite import DATA, score_case


@pytest.mark.parametrize("case_id", [
    "easy_daytime_s11", "hard_morning_s11", "edge_closure_detour",
    "edge_closure_at_junction", "edge_closure_during_traversal",
])
def test_directed_paths_replay_in_the_supplied_v2_evaluator(case_id):
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    entry = next(case for case in manifest["cases"] if case["id"] == case_id)
    for row, solution, replay, _ in score_case(entry):
        assert row["complete"] and row["matches_run"] and not row["error"]
        assert row["capacity_violations"] == 0
        assert replay["unmet_target"] == 0
        assert all(isinstance(stop["edge_ids"], list)
                   for route in solution["routes"] for stop in route["stops"])
        if case_id == "edge_closure_detour":
            assert row["makespan_minutes"] == pytest.approx(8.0)
            assert row["distance_km"] == pytest.approx(4.9)
            assert row["replannings"] == 1
