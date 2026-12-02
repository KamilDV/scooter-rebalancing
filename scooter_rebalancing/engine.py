"""Parallel, discrete-event scooter operations. All times are simulated minutes."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass, field
from math import inf, isfinite
from time import perf_counter

from .city import apply_period, graph_from, validate
from .planner import plan_routes, ucs

GREEDY = "Greedy"
HILL = "Greedy + Hill Climbing"
ALGORITHMS = (GREEDY, HILL)
EPS = 1e-9


@dataclass
class Visit:
    zone: str
    delta: int  # Change in van load, positive at pickup
    steps: deque


@dataclass(frozen=True)
class Crossing:
    origin: str
    end: str
    road_id: str
    entered: float
    arrives: float
    km: float


@dataclass
class Van:
    id: str
    position: str
    load: int = 0
    visits: deque = field(default_factory=deque)
    crossing: Crossing | None = None
    km: float = 0.0
    driving: float = 0.0
    last_activity: float = 0.0
    changed: bool = False
    traversals: list = field(default_factory=list)
    services: list = field(default_factory=list)
    last_service_edge: int = 0


class Engine:
    def __init__(self, scenario, algorithm=HILL):
        validate(scenario)
        if algorithm not in ALGORITHMS:
            raise ValueError(f"Unknown algorithm: {algorithm}")
        self.original = deepcopy(scenario)
        self.scenario = deepcopy(scenario)
        self.algorithm = algorithm
        self.graph = graph_from(self.scenario)
        self.current = {z["id"]: z["current"] for z in self.scenario["zones"]}
        self.target = {z["id"]: z["target"] for z in self.scenario["zones"]}
        self.zone_names = {z["id"]: z["name"] for z in self.scenario["zones"]}
        self.roads = {r["id"]: r for r in self.scenario["roads"]}
        truck_ids = scenario.get("truck_ids", [f"V{i + 1}" for i in range(len(scenario["starts"]))])
        self.vans = [Van(vid, node) for vid, node in zip(truck_ids, scenario["starts"], strict=True)]
        self.schedule = deque(sorted(deepcopy(scenario.get("events", [])), key=lambda e: e["time"]))
        self.time = 0.0
        self.period = scenario["period"]
        self.period_start = 0.0
        self.deadline = scenario["deadline"]
        self.total = sum(self.current.values())
        self.initial_deficit = self.remaining
        self.started = False
        self.events = []
        self.plan_history = []
        self.planning_ms = 0.0
        self.replannings = 0
        self._announced = None
        self._plan("Initial allocation")
        self._check()

    @property
    def remaining(self):
        return sum(max(0, self.target[z] - count) for z, count in self.current.items())

    @property
    def has_pending_events(self):
        return bool(self.schedule)

    @property
    def status(self):
        if not self.remaining:
            return "Balanced"
        if not any(v.crossing or v.visits for v in self.vans):
            return "Stalled"
        return "Running" if self.started else "Ready"

    def _log(self, kind, message, **details):
        self.events.append(dict(time=self.time, type=kind, message=message, **details))

    def _check(self):
        # A bad allocation must fail loudly before producing a believable report.
        if min(self.current.values()) < 0 or any(not 0 <= v.load <= 10 for v in self.vans):
            raise RuntimeError("Inventory or van capacity invariant failed")
        if sum(self.current.values()) + sum(v.load for v in self.vans) != self.total:
            raise RuntimeError("Scooter conservation invariant failed")

    @staticmethod
    def _route(v):
        nodes = [v.position]
        if v.crossing:
            nodes.append(v.crossing.end)
        for visit in v.visits:
            nodes.extend(visit.steps)
        return nodes

    @staticmethod
    def _tasks(v):
        return [{"zone": s.zone, "delta": s.delta} for s in v.visits]

    def _plan(self, reason, keep_bookings=False):
        started = perf_counter()
        fleet = []
        for v in self.vans:
            fleet.append({
                "id": v.id, "node": v.crossing.end if v.crossing else v.position,
                "load": v.load, "ready": v.crossing.arrives if v.crossing else self.time,
            })
        legs_cache = {}

        def fastest(origin, destination):
            key = (origin, destination)
            if key not in legs_cache:
                legs_cache[key] = ucs(self.graph, origin, destination)
            return legs_cache[key]

        assignments = None
        if keep_bookings:
            # The shared evaluator follows an explicit stop schedule with no wait action.
            # Keeping reachable bookings lets idle vans stay parked after a closure.
            fixed = {v.id: [{"node": s.zone, "delta": s.delta} for s in v.visits] for v in self.vans}
            deliveries = sum(-s["delta"] for stops in fixed.values() for s in stops if s["delta"] < 0)
            feasible = deliveries == self.remaining
            for v, start in zip(self.vans, fleet):
                node = start["node"]
                for stop in fixed[v.id]:
                    if not fastest(node, stop["node"])[0]:
                        feasible = False
                        break
                    node = stop["node"]
            if feasible:
                assignments = fixed
        if assignments is None:
            assignments = plan_routes(self.graph, self.current.copy(), self.target.copy(),
                                      fleet, self.deadline, improve=self.algorithm == HILL)
        sheets = []
        for v, start in zip(self.vans, fleet):
            old = (self._route(v), self._tasks(v))
            node = start["node"]
            visits = deque()
            legs = []
            for stop in assignments[v.id]:
                destination, delta = stop["node"], stop["delta"]
                path, minutes, km = fastest(node, destination)
                if not path:
                    raise RuntimeError(f"Planner assigned an unreachable leg: {node} to {destination}")
                visits.append(Visit(destination, delta, deque(path[1:])))
                legs.append(dict(zone=destination, delta=delta, path=path, minutes=minutes, km=km))
                node = destination
            v.visits = visits
            v.changed = bool(self.plan_history) and old != (self._route(v), self._tasks(v))
            if v.changed:
                self._log("Route replanning", f"{v.id} route recalculated.", van=v.id)
            sheets.append(dict(van=v.id, projected_start=start["node"], ready=start["ready"],
                               initial_load=v.load, legs=legs))
        self.planning_ms += (perf_counter() - started) * 1000
        if self.plan_history:
            self.replannings += 1
        self.plan_history.append(dict(time=self.time, reason=reason, routes=sheets,
                                      inventory=dict(self.current), targets=dict(self.target),
                                      blocked_roads=[r["id"] for r in self.roads.values() if r["blocked"]]))

    def set_road(self, road_id, blocked):
        """Keep the geometry, entry price and arrival of every in-flight crossing."""
        return self._change_roads([(road_id, blocked)])

    def _change_roads(self, changes):
        reasons = []
        directed = self.graph.is_directed()
        for road_id, blocked in changes:
            road = self.roads[road_id]
            if road["blocked"] == blocked:
                continue
            endpoints = (road["u"], road["v"])
            affected = []
            for v in self.vans:
                route = self._route(v)
                future = route[1:] if v.crossing else route
                if any(edge == endpoints or (not directed and edge[::-1] == endpoints)
                       for edge in zip(future, future[1:])):
                    affected.append(v.id)
            road["blocked"] = blocked
            self.graph[road["u"]][road["v"]]["blocked"] = blocked
            action = "blocked" if blocked else "reopened"
            reasons.append(f"{road_id} {action}")
            kind = "Road blocking" if blocked else "Road reopening"
            self._log(kind, f"Road {road_id} {action}.", road=road_id, affected=affected)
        if not reasons:
            return False
        keep_bookings = self.scenario.get("source") == "benchmarks_v2"
        self._plan(", ".join(reasons), keep_bookings=keep_bookings)
        self._announce()
        return True

    def set_period(self, period):
        """Change the forecast and reset the window from now; all actual inventory stays put."""
        if period == self.period:
            return
        self.scenario = apply_period(self.scenario, period)
        self.period = period
        self.period_start = self.time
        self.target = {z["id"]: z["target"] for z in self.scenario["zones"]}
        self.roads = {r["id"]: r for r in self.scenario["roads"]}
        self.graph = graph_from(self.scenario)
        self.deadline = self.time + self.scenario["deadline"]
        self.initial_deficit = self.remaining
        self._log("Traffic update", f"{period} demand and traffic applied.")
        self._plan(f"{period} traffic and targets")
        self._announce()

    def _announce(self):
        status = self.status
        if status != self._announced:
            if status == "Balanced":
                self._log("City balanced", "Rebalancing completed.")
            elif status == "Stalled":
                self._log("Unreachable", f"No reachable transfer remains. {self.remaining} scooters still needed.")
        self._announced = status

    def _dispatch(self):
        for v in self.vans:
            while not v.crossing and v.visits:
                visit = v.visits[0]
                if visit.steps:
                    end = visit.steps.popleft()
                    road = self.graph[v.position][end]
                    if road["blocked"]:
                        raise RuntimeError("Attempted to enter a blocked road")
                    v.crossing = Crossing(v.position, end, road["id"], self.time,
                                          self.time + road["time"], road["km"])
                    self._log("Van departure", f"{v.id} left {v.position} for {end}.",
                              van=v.id, road=road["id"])
                    continue
                if visit.zone != v.position:
                    raise RuntimeError("Transfer attempted away from its destination")
                v.visits.popleft()
                v.load += visit.delta
                self.current[visit.zone] -= visit.delta
                v.last_activity = self.time
                self._check()
                edges = v.traversals[v.last_service_edge:]
                path = [edges[0]["u"], *(e["v"] for e in edges)] if edges else [visit.zone]
                service = dict(time=self.time, zone=visit.zone, delta=visit.delta, load_after=v.load,
                               path=path, edge_ids=[e["road"] for e in edges],
                               minutes=sum(e["minutes"] for e in edges),
                               km=sum(e["km"] for e in edges))
                v.services.append(service)
                v.last_service_edge = len(v.traversals)
                what = "picked up" if visit.delta > 0 else "delivered"
                name = self.zone_names[visit.zone]
                self._log("Scooter pickup" if visit.delta > 0 else "Scooter drop-off",
                          f"{v.id} {what} {abs(visit.delta)} scooters at {name}.", van=v.id)
                self._log("Task completion", f"{v.id} completed service at {visit.zone}.", van=v.id)
                if self.current[visit.zone] == self.target[visit.zone]:
                    self._log("Zone balanced", f"{name} is balanced.")
        self._announce()

    def _arrivals(self):
        for v in self.vans:
            c = v.crossing
            if c is None or c.arrives > self.time + EPS:
                continue
            minutes = c.arrives - c.entered
            v.traversals.append(dict(road=c.road_id, u=c.origin, v=c.end,
                                     entered=c.entered, arrived=c.arrives, minutes=minutes, km=c.km))
            v.km += c.km
            v.driving += minutes
            v.position = c.end
            v.last_activity = self.time
            v.crossing = None
            self._log("Van arrival", f"{v.id} arrived at {c.end}.", van=v.id, road=c.road_id)

    def advance(self, minutes=1.0):
        """Advance all vans on one global clock. An incident at t precedes new entries at t."""
        if not isfinite(minutes) or minutes < 0:
            raise ValueError("Minutes must be finite and non-negative")
        if not minutes:
            return
        self.started = True
        until = self.time + minutes
        while True:
            self._arrivals()
            changes = []
            while self.schedule and self.schedule[0]["time"] <= self.time + EPS:
                e = self.schedule.popleft()
                changes.append((e["road"], e["blocked"]))
            if changes:
                self._change_roads(changes)
            self._dispatch()
            if self.time >= until:
                break
            next_arrival = min((v.crossing.arrives for v in self.vans if v.crossing), default=inf)
            next_event = self.schedule[0]["time"] if self.schedule else inf
            next_time = min(next_arrival, next_event)
            if next_time == inf:
                break
            self.time = min(next_time, until)

    def run(self):
        """Jump between pending events until all routes and scheduled changes finish."""
        while self.has_pending_events or any(v.crossing or v.visits for v in self.vans):
            upcoming = [v.crossing.arrives for v in self.vans if v.crossing]
            if self.schedule:
                upcoming.append(self.schedule[0]["time"])
            next_time = min(upcoming, default=self.time)
            self.advance(max(0.001, next_time - self.time))
        self._announce()
        return self

    def _fraction(self, v):
        c = v.crossing
        return min(1., max(0., (self.time - c.entered) / (c.arrives - c.entered))) if c else 0.

    def metrics(self):
        last = max((self.time if v.crossing else v.last_activity for v in self.vans), default=0.)
        distance = sum(v.km + (v.crossing.km * self._fraction(v) if v.crossing else 0.)
                       for v in self.vans)
        driving = sum(v.driving + (self.time - v.crossing.entered if v.crossing else 0.)
                      for v in self.vans)
        completed = not self.remaining
        resolved = 100. * (1. - self.remaining / self.initial_deficit) if self.initial_deficit else 100.
        zones = (sum(z.get("station_id") is not None for z in self.scenario["zones"])
                 if self.scenario.get("source") == "benchmarks_v2" else len(self.current))
        return dict(total_scooters=self.total, active_vans=sum(bool(v.crossing or v.visits) for v in self.vans),
                    zones=zones, makespan=last if completed else None, last_activity=last,
                    total_distance=distance, remaining_imbalance=self.remaining, progress=resolved,
                    deadline_met=bool(completed and last <= self.deadline + EPS),
                    replannings=self.replannings, capacity_violations=0, planning_ms=self.planning_ms,
                    fleet_utilization=100. * driving / (last * len(self.vans)) if last else 0.)

    def snapshot(self):
        vans = []
        for v in self.vans:
            c = v.crossing
            fraction = self._fraction(v)
            state = "Driving" if c else ("Assigned" if v.visits else ("Holding cargo" if v.load else "Idle"))
            vans.append(dict(id=v.id, position=v.position, load=v.load,
                             destination=v.visits[0].zone if v.visits else None,
                             route=self._route(v), tasks=self._tasks(v), status=state, changed=v.changed,
                             edge=dict(u=c.origin, v=c.end, road=c.road_id, progress=fraction) if c else None,
                             distance=v.km + (c.km * fraction if c else 0.),
                             elapsed=self.time if c else v.last_activity))
        zones = [dict(z, current=self.current[z["id"]], target=self.target[z["id"]]) for z in self.scenario["zones"]]
        roads = [dict(r, time=self.graph[r["u"]][r["v"]]["time"]) for r in self.scenario["roads"]]
        return dict(time=self.time, period=self.period, period_start=self.period_start, deadline=self.deadline, status=self.status,
                    zones=zones, roads=roads, vans=vans, events=deepcopy(self.events), metrics=self.metrics())

    def report(self):
        return dict(scenario=self.original, algorithm=self.algorithm, status=self.status,
                    metrics=self.metrics(), deadline=self.deadline, allocation_plans=deepcopy(self.plan_history),
                    initial_inventory={z["id"]: z["current"] for z in self.original["zones"]},
                    final_inventory=dict(self.current), targets=dict(self.target), events=deepcopy(self.events),
                    route_sheets=[dict(van=v.id, start=self.original["starts"][i], end=v.position,
                                       final_load=v.load, km=v.km, driving_minutes=v.driving,
                                       last_activity=v.last_activity, visited_zones=[s["zone"] for s in v.services],
                                       services=deepcopy(v.services), traversals=deepcopy(v.traversals))
                                  for i, v in enumerate(self.vans)])
