from copy import deepcopy
from math import inf

import networkx as nx
import pytest

from scooter_rebalancing.city import PERIODS, SCENARIOS, apply_period, generate, graph_from, resize_fleet, validate
from scooter_rebalancing.planner import evaluate_plan, exact_tiny, plan_routes, ucs


def inputs(s):
    current = {z["id"]: z["current"] for z in s["zones"]}
    target = {z["id"]: z["target"] for z in s["zones"]}
    vans = [dict(id=i, node=node, ready=0, load=0) for i, node in enumerate(s["starts"])]
    return graph_from(s), current, target, vans


@pytest.mark.parametrize("name", SCENARIOS)
def test_scenario_reproducibility_and_plan_constraints(name):
    s = generate(name)
    assert s == generate(name)
    graph, stock, target, vans = inputs(s)
    greedy = plan_routes(graph, stock, target, vans, s["deadline"], improve=False)
    improved = plan_routes(graph, stock, target, vans, s["deadline"])
    old = evaluate_plan(graph, stock, target, vans, greedy, s["deadline"])
    new = evaluate_plan(graph, stock, target, vans, improved, s["deadline"])
    assert old is not None and new is not None and new <= old
    if name == "Unreachable":
        assert new[0] > 0
    else:
        assert new[0] == 0
    if name == "Already balanced":
        assert new == (0, 0, 0, 0)
    if name == "Short deadline":
        assert new[1] > 0
    ledger = stock.copy()
    for v in vans:
        load = 0
        for stop in improved[v["id"]]:
            load += stop["delta"]
            assert 0 <= load <= 10
            ledger[stop["node"]] -= stop["delta"]
            assert ledger[stop["node"]] >= 0
        assert load == 0
    assert sum(ledger.values()) == sum(stock.values()) == sum(target.values())


@pytest.mark.parametrize("period", PERIODS)
def test_demand_traffic_and_custom_fleet(period):
    s = generate("Hard", 19, 188, 4)
    changed = apply_period(s, period)
    assert changed["deadline"] == PERIODS[period]
    assert sum(z["target"] for z in changed["zones"]) == 188
    assert len(changed["starts"]) == 4
    if period != "Morning":
        assert any(a["target"] != b["target"] for a, b in zip(s["zones"], changed["zones"]))
        assert any(a["multiplier"] != b["multiplier"] for a, b in zip(s["roads"], changed["roads"]))
    assert all(a["current"] == b["current"] for a, b in zip(s["zones"], changed["zones"]))
    assert len({z["kind"] for z in changed["zones"]}) == 8
    for n in range(2, 6):
        resized = resize_fleet(s, n)
        assert len(resized["starts"]) == n
        assert resized["starts"][:min(4, n)] == s["starts"][:n]
        assert resized["roads"] == s["roads"] and resized["zones"] == s["zones"]


@pytest.mark.parametrize("seed", [1, 42, 99])
def test_ucs_matches_networkx_on_seeded_and_disconnected_graphs(seed):
    g = graph_from(generate("Hard", seed))
    for index, (_, _, d) in enumerate(g.edges(data=True)):
        if index % 4 == 0:
            d["blocked"] = True
    # Deliberately isolate a zone.
    for d in g["Z01"].values():
        d["blocked"] = True
    open_graph = nx.subgraph_view(g, filter_edge=lambda a, b: not g[a][b]["blocked"])
    for src in g:
        truth = nx.single_source_dijkstra_path_length(open_graph, src, weight="time")
        for dst in g:
            path, minutes, km = ucs(g, src, dst)
            if dst not in truth:
                assert (path, minutes, km) == ([], inf, inf)
            else:
                assert (path[0], path[-1]) == (src, dst)
                assert minutes == pytest.approx(truth[dst])
                assert km == pytest.approx(sum(g[a][b]["km"] for a, b in zip(path, path[1:])))
                assert all(not g[a][b]["blocked"] for a, b in zip(path, path[1:]))


def test_time_priority_and_physical_distance_tie_break():
    g = nx.Graph()
    g.add_edge("A", "B", km=8, time=2, blocked=False)
    g.add_edge("A", "C", km=2, time=1, blocked=False)
    g.add_edge("C", "B", km=2, time=1, blocked=False)
    assert ucs(g, "A", "B") == (["A", "C", "B"], 2, 4)
    g["C"]["B"]["time"] = 4
    assert ucs(g, "A", "B") == (["A", "B"], 2, 8)


def test_onboard_split_and_unreachable_cargo():
    s = generate("Easy")
    graph, _, _, vans = inputs(s)
    current = {n: 20 for n in graph}
    target = dict(current, Z03=22, Z04=23)
    vans[0].update(load=5, ready=7, node="Z02")
    routes = plan_routes(graph, current, target, vans, 100)
    assert sorted(x["delta"] for x in routes[0]) == [-3, -2]
    assert routes[1] == []
    score = evaluate_plan(graph, current, target, vans, routes, 100)
    assert score[0] == 0
    for _, _, e in graph.edges(data=True):
        e["blocked"] = True
    stuck = plan_routes(graph, current, target, vans, 100)
    assert stuck == {0: [], 1: []}
    assert evaluate_plan(graph, current, target, vans, stuck, 100)[0] == 5


def test_excess_requires_repeated_nonduplicated_reservations():
    graph, _, _, vans = inputs(generate("Easy"))
    stock = {z: 25 for z in graph}
    target = dict(stock, Z02=0, Z04=50)
    # Force the second van to start too late to contribute.
    vans[1]["ready"] = 1000
    routes = plan_routes(graph, stock, target, vans, 100)
    assert sum(p["delta"] for p in routes[0] if p["delta"] > 0) == 25
    assert len(routes[0]) >= 6
    assert not routes[1]
    assert evaluate_plan(graph, stock, target, vans, routes, 100)[0] == 0
    illegal = {0: [{"node": "Z04", "delta": -1}], 1: []}
    assert evaluate_plan(graph, stock, target, vans, illegal, 100) is None


def test_tiny_oracle_checks_known_exact_route_and_vs_heuristic():
    g = nx.path_graph(["A", "B", "C"])
    nx.set_edge_attributes(g, 1, "km")
    nx.set_edge_attributes(g, 2, "time")
    nx.set_edge_attributes(g, False, "blocked")
    v = [dict(id=1, node="A", ready=0, load=0)]
    source, target = {"A": 1, "B": 1, "C": 0}, {"A": 0, "B": 0, "C": 2}
    exact, score = exact_tiny(g, source, target, v, 30)
    assert score == (0, 0, 2, 4)
    assert [s["node"] for s in exact[1]][:2] == ["A", "B"]
    assert sum(s["delta"] for s in exact[1] if s["node"] == "C") == -2
    heuristic = plan_routes(g, source, target, v, 30)
    assert evaluate_plan(g, source, target, v, heuristic, 30) > score
    with pytest.raises(ValueError):
        exact_tiny(g, source, dict(target, C=6), v, 30)


@pytest.mark.parametrize("change", [
    lambda s: s["roads"][0].update(blocked="false"),
    lambda s: s["roads"][0].update(multiplier=0),
    lambda s: s["roads"][0].update(km=float("nan")),
    lambda s: s["starts"].append("Unknown zone"),
    lambda s: s["zones"][0].update(current=True),
    lambda s: s["zones"][0].update(target=500),
    lambda s: s["roads"].append(dict(s["roads"][0], id="Parallel")),
    lambda s: s["events"].append(dict(time=-1, road="R01", blocked=True)),
])
def test_import_rejects_bad_inputs(change):
    s = generate()
    change(s)
    with pytest.raises(ValueError):
        validate(s)


def test_resize_preserves_external_starts_and_original():
    s = generate("Easy")
    s["starts"] = ["Z03", "Z03"]
    original = deepcopy(s)
    for n in range(2, 6):
        trial = resize_fleet(s, n)
        assert trial["starts"][:2] == s["starts"]
        assert len(trial["starts"]) == n
        assert s == original
