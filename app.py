"""ScooterRebalancing dispatch console. Start with streamlit run app.py."""
import json
from html import escape
from pathlib import Path
from time import monotonic

import pandas as pd
import streamlit as st

from scooter_rebalancing.benchmark import fleet_comparison
from scooter_rebalancing.city import PERIODS, SCENARIOS, generate, validate
from scooter_rebalancing.engine import ALGORITHMS, HILL, Engine
from scooter_rebalancing.visuals import BALANCED, DEFICIT, SURPLUS, city_map, fleet_chart, van_color

st.set_page_config(page_title="ScooterRebalancing · Dispatch", layout="wide", initial_sidebar_state="expanded")
st.markdown("""<style>
:root {--muted:#aeb0b6;--rule:#333438;--accent:#fa2a55}
header[data-testid="stHeader"] {background:transparent;height:2.7rem;pointer-events:none}
header[data-testid="stHeader"] button {pointer-events:auto}
[data-testid="stMainBlockContainer"] {max-width:1630px;padding:2.6rem 2.45rem 3rem}
[data-testid="stSidebar"] {background:#171719;border-right:1px solid #303034}
[data-testid="stSidebar"] > div:first-child {padding-top:0}
[data-testid="stSidebarUserContent"] {padding:2.4rem 1.2rem 1.2rem}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.62rem}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {margin-bottom:0}
[data-testid="stVerticalBlock"] {gap:.72rem}
div[data-testid="stExpander"] {border-color:#36363b}
div[data-testid="stTabs"] [role="tablist"] {gap:1.75rem}
h1,h2,h3 {letter-spacing:-.04em}
.brand {display:flex;align-items:center;font-size:1.47rem;font-weight:780;letter-spacing:-.07em;margin:0 0 1.15rem;gap:.6rem}
.brandmark {width:30px;height:30px;color:white;background:var(--accent);border-radius:8px;display:grid;place-items:center;flex:none}
.eyebrow,.metric-label,.side-title,.stat-line,.map-meta {font:600 .68rem/1.5 ui-monospace,SFMono-Regular,Consolas,monospace;text-transform:uppercase;letter-spacing:.09em;color:var(--muted)}
.side-title {margin:1rem 0 .25rem;padding-top:.8rem;border-top:1px solid var(--rule)}
.top {display:flex;align-items:center;justify-content:space-between;gap:1rem}
.top h1 {font-size:clamp(2rem,4vw,3rem);line-height:1.06;font-weight:680;letter-spacing:-.063em;margin:.2rem 0 .12rem;padding:0}
.scenario {font-size:.875rem;line-height:1.5;color:var(--muted);margin:0}
.metrics {display:grid;grid-template-columns:repeat(4,1fr);margin:5px 0 3px;padding:15px 0;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule)}
.metric {padding-left:17px;border-left:1px solid var(--rule)}.metric:first-child {padding:0;border:0}
.metric-value {font:640 clamp(1.45rem,2.4vw,2.22rem)/1.2 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums;letter-spacing:-.055em}
.unit {font:500 .78rem/1.2 -apple-system,BlinkMacSystemFont,sans-serif;letter-spacing:0;color:#b9bac0;margin-left:4px}
.metric-hint {font-size:.75rem;color:#b8bac0;margin-top:3px;line-height:1.3}
.panel-heading {display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:0}
.panel-heading h2 {font-size:1.3rem;letter-spacing:-.045em;padding:0;margin:0}
.map-meta {font-size:.66rem;text-align:right}
.legend {display:flex;align-items:center;flex-wrap:wrap;gap:8px 16px;color:#cdd0d5;font-size:.77rem;line-height:1.45}
.legend span {display:inline-flex;align-items:center;gap:5px;white-space:nowrap}.swatch {width:8px;height:8px;border-radius:100%;display:inline-block}
.road-key {width:16px;border-top:3px dashed #ff758d}.heavy-key {width:16px;border-top:3px solid #bd8a58}.change-key {width:16px;border-top:3px dotted #ecebec}
.play-state {display:inline-block;font:600 .7rem/1.5 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.07em;padding:3px 8px;border:1px solid #414248;border-radius:4px;color:#e5e6e9;text-transform:uppercase}
.road-alert {color:#ffb0be}
.dispatch-summary {color:#bfc1c8;font-size:.87rem;font-variant-numeric:tabular-nums;line-height:1.6}
.dispatch-summary b {color:#f3f4f5}
.kicker-rule {height:3px;width:29px;background:#fa2a55;margin-bottom:13px;border-radius:1px}
[data-testid="stButton"] button {min-height:2.6rem} [data-testid="stForm"] {padding:.7rem;border-color:#35353a}
@media(min-width:1000px){[data-testid="stSidebar"][aria-expanded="true"] {min-width:276px;max-width:276px}}
@media(max-width:850px){[data-testid="stMainBlockContainer"]{padding:3rem 1rem 2rem}.metrics{grid-template-columns:repeat(2,1fr);row-gap:12px}.metric:nth-child(3){padding:0;border:0}.top h1{font-size:2rem}}
</style>""", unsafe_allow_html=True)

state = st.session_state
SHARED_DIR = Path(__file__).parent / "shared" / "benchmarks_v2"
DEFAULT_CASE = "easy_daytime_s11"


@st.cache_data(show_spinner=False)
def shared_index():
    manifest = json.loads((SHARED_DIR / "manifest.json").read_text(encoding="utf-8"))
    return {entry["id"]: entry["file"] for entry in manifest["cases"]}


def load_shared(case_id):
    from scooter_rebalancing.shared import convert_case
    path = SHARED_DIR / shared_index()[case_id]
    return convert_case(json.loads(path.read_text(encoding="utf-8")))



def activate(scenario, source):
    state.engine = Engine(scenario, state.algorithm)
    state.source = source
    state.playing = False
    state.period_input = scenario["period"]
    state.fleet_result = None
    state.config_scooters = sum(z["current"] for z in scenario["zones"])
    state.config_vans = len(scenario["starts"])
    state.config_seed = scenario["seed"]
    state.pop("road_selection", None)
    state.pop("error", None)


def select_benchmark():
    if state.dataset == "Shared v2":
        activate(load_shared(state.get("shared_case", DEFAULT_CASE)), "Shared benchmark v2")
    elif state.dataset == "Imported JSON":
        activate(state.imported, "Imported JSON")
    else:
        activate(generate(state.get("benchmark_choice", "Medium")), "Internal benchmark")


def configure():
    if state.dataset == "Internal":
        scenario = generate(state.benchmark_choice, seed=state.config_seed, total=state.config_scooters,
                            vans=state.config_vans, period=state.period_input)
        activate(scenario, "Internal benchmark")


def import_uploaded():
    file = state.get("uploaded_json")
    if file is None:
        return
    try:
        raw = json.loads(file.getvalue())
        if isinstance(raw, dict) and raw.get("version") == 2:
            from scooter_rebalancing.shared import convert_case
            scenario = convert_case(raw)
        else:
            scenario = validate(raw)
    except (ValueError, UnicodeError, KeyError, TypeError) as exc:
        state.error = f"Could not load benchmark. {exc}"
        return
    state.imported = scenario
    state.dataset = "Imported JSON"
    activate(scenario, "Imported JSON")


def change_period():
    state.engine.set_period(state.period_input)


def reset_run():
    activate(state.engine.original, state.source)


def toggle_run():
    state.playing = not state.playing
    state.last_tick = monotonic()


def step_run():
    state.playing = False
    state.engine.advance(1.0)


def finish_run():
    state.playing = False
    state.engine.run()


def set_road(blocked):
    if state.get("road_selection"):
        state.engine.set_road(state.road_selection, blocked)
        state.refresh_controls = True


def run_fleet():
    state.fleet_result = fleet_comparison(state.engine.original, state.algorithm)


def side_title(label):
    st.markdown(f'<div class="side-title">{label}</div>', unsafe_allow_html=True)


def clock_label(snap):
    start_hour = {"Morning": 7, "Daytime": 10, "Evening": 17, "Night": 22}[snap["period"]]
    minute = int(start_hour * 60 + snap["time"] - snap["period_start"]) % 1440
    return f"{minute // 60:02d}:{minute % 60:02d}"


def metric_cell(label, value, unit, hint):
    return (f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}'
            f'<span class="unit">{unit}</span></div><div class="metric-hint">{hint}</div></div>')


def kpis(snap):
    m = snap["metrics"]
    make = f'{m["makespan"]:.1f}' if m["makespan"] is not None else "—"
    deadline_text = f'Deadline at +{snap["deadline"]:g} min'
    values = [
        ("Remaining deficit", m["remaining_imbalance"], "scooters", f'{m["progress"]:.0f}% resolved'),
        ("Fleet distance", f'{m["total_distance"]:.2f}', "km", "All vans combined"),
        ("Makespan", make, "min", deadline_text),
        ("City clock", clock_label(snap), "", f'{snap["period"]} · +{snap["time"]:.1f} min'),
    ]
    st.markdown('<div class="metrics">' + "".join(metric_cell(*v) for v in values) + '</div>',
                unsafe_allow_html=True)


def map_panel(snap):
    closed = sum(r["blocked"] for r in snap["roads"])
    m = snap["metrics"]
    with st.container(border=True):
        st.markdown(f'<div class="panel-heading"><h2>City network</h2><span class="map-meta">'
                    f'{m["zones"]} zones &nbsp; / &nbsp; {len(snap["roads"])} roads &nbsp; / &nbsp; '
                    f'<span class="{"road-alert" if closed else ""}">{closed} closed</span></span></div>',
                    unsafe_allow_html=True)
        st.plotly_chart(city_map(snap), key="city_network", theme=None,
                        config={"displaylogo": False, "displayModeBar": "hover", "scrollZoom": False,
                                "modeBarButtonsToRemove": ["select2d", "lasso2d"]})
        items = [f'<span><i class="swatch" style="background:{color}"></i>{label}</span>'
                 for label, color in (("Surplus +", SURPLUS), ("Deficit −", DEFICIT), ("Balanced", BALANCED))]
        items.extend(['<span><i class="heavy-key"></i>Heavy traffic</span>',
                      '<span><i class="road-key"></i>Closed</span>',
                      '<span><i class="change-key"></i>Replanned</span>'])
        for index, van in enumerate(snap["vans"]):
            color = van_color(index)
            items.append(f'<span style="color:{color}"><b>━</b>{escape(van["id"])}</span>')
        st.markdown('<div class="legend">' + ''.join(items) + '</div>', unsafe_allow_html=True)


def road_panel(snap):
    roads = {road["id"]: road for road in snap["roads"]}
    if not roads:
        st.caption("No roads in this benchmark.")
        return
    road_col, block_col, open_col = st.columns([3, 1, 1], vertical_alignment="bottom")
    labels = {z["id"]: z["name"] for z in snap["zones"]}
    selected = road_col.selectbox("Road control", list(roads), key="road_selection")
    road = roads[selected]
    direction = "→" if snap["directed"] else "↔"
    road_col.caption(f'{labels[road["u"]]} {direction} {labels[road["v"]]}')
    block_col.button("Block road", key="block_road", on_click=set_road, args=(True,),
                     disabled=roads[selected]["blocked"], width="stretch")
    open_col.button("Reopen road", key="reopen_road", on_click=set_road, args=(False,),
                    disabled=not roads[selected]["blocked"], width="stretch")


def fleet_table(snap):
    zones = {z["id"]: z["name"] for z in snap["zones"]}
    rows = []
    for van in snap["vans"]:
        edge = van["edge"]
        location = f'{zones[edge["u"]]} → {zones[edge["v"]]}' if edge else zones[van["position"]]
        rows.append({"Van": van["id"], "Status": van["status"], "Location": location,
                     "Load": f'{van["load"]}/10', "Destination": zones.get(van["destination"], "—"),
                     "Distance (km)": round(van["distance"], 2), "Elapsed (min)": round(van["elapsed"], 2)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    with st.expander("Assigned stops and paths"):
        for van in snap["vans"]:
            st.markdown(f'**{van["id"]}**')
            tasks = ' → '.join(f'{"Pick up" if op["delta"] > 0 else "Drop off"} {abs(op["delta"])} at '
                               f'{zones[op["zone"]]}' for op in van["tasks"])
            st.text(tasks or "No pending stops.")
            st.caption("Path · " + (" → ".join(van["route"]) or "At rest"))


def event_table(snap):
    events = snap["events"]
    with st.expander(f'Event log · {len(events)} events', expanded=True):
        if events:
            st.dataframe(pd.DataFrame([{"Time (+min)": round(event["time"], 2),
                                        "Event": event["type"], "Details": event["message"]}
                                       for event in events]), hide_index=True, width="stretch", height=225)
        else:
            st.caption("New events appear when the simulation starts.")


if "engine" not in state:
    state.algorithm = HILL
    state.dataset = "Shared v2" if (SHARED_DIR / "manifest.json").is_file() else "Internal"
    state.benchmark_choice = "Medium"
    state.shared_case = DEFAULT_CASE
    select_benchmark()

with st.sidebar:
    st.markdown('<div class="brand"><span class="brandmark" aria-hidden="true">'
                '<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" '
                'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
                '<path d="M3 16h6l6-9h6M3 11h4m10 3h4"/></svg></span>ScooterRebalancing</div>', unsafe_allow_html=True)
    datasets = (["Shared v2"] if (SHARED_DIR / "manifest.json").is_file() else []) + ["Internal"]
    if "imported" in state:
        datasets.append("Imported JSON")
    st.selectbox("Dataset", datasets, key="dataset", on_change=select_benchmark)
    if state.dataset == "Internal":
        st.selectbox("Benchmark", SCENARIOS,
                     key="benchmark_choice", on_change=select_benchmark)
    elif state.dataset == "Shared v2":
        cases = list(shared_index())
        st.selectbox("Benchmark case", cases,
                     key="shared_case", on_change=select_benchmark)
    st.selectbox("Time period", list(PERIODS), key="period_input", on_change=change_period,
                 disabled=state.dataset != "Internal")
    st.selectbox("Algorithm", list(ALGORITHMS), key="algorithm", on_change=reset_run,
                 help="Changing the algorithm restarts the loaded benchmark.")
    with st.expander("Scenario settings"):
        with st.form("scenario_settings"):
            imported = state.dataset != "Internal"
            st.number_input("Scooters", min_value=min(150, state.config_scooters), max_value=max(200, state.config_scooters), step=1,
                            key="config_scooters", disabled=imported)
            st.number_input("Vans", min_value=2, max_value=5, step=1, key="config_vans", disabled=imported)
            st.number_input("Random seed", step=1, key="config_seed", disabled=imported)
            st.form_submit_button("Apply and restart", on_click=configure, disabled=imported)
        st.file_uploader("Import benchmark JSON", type="json", key="uploaded_json", on_change=import_uploaded)
    if "error" in state:
        st.error(state.error)
    side_title("Playback")
    st.select_slider("Simulation speed", options=[1, 3, 10, 30], value=3, key="speed",
                     format_func=lambda value: f"{value} min/s")
    current = state.engine.snapshot()
    terminal = current["status"] in ("Balanced", "Stalled") and not state.engine.has_pending_events
    label = "Pause" if state.playing else ("Start" if current["time"] == 0 else "Resume")
    st.button(label, key="toggle_sim", type="primary", on_click=toggle_run, disabled=terminal, width="stretch")
    a, b = st.columns(2)
    a.button("Step +1 min", key="step_sim", on_click=step_run, disabled=state.playing or terminal, width="stretch")
    b.button("Reset", key="reset_sim", on_click=reset_run, width="stretch")
    st.button("Run to end", key="finish_sim", on_click=finish_run, disabled=terminal, width="stretch")

st.markdown('<div class="kicker-rule"></div><div class="top"><div><div class="eyebrow">Dispatch console</div>'
            '<h1>Fleet operations</h1></div></div>', unsafe_allow_html=True)
current = state.engine.snapshot()
st.markdown(f'<div class="scenario">{escape(state.engine.original["name"])} &nbsp; / &nbsp; '
            f'{escape(state.source)} &nbsp; / &nbsp; Seed {state.engine.original["seed"]}</div>', unsafe_allow_html=True)
dispatch, optimization = st.tabs(["Live dispatch", "Fleet Optimization"])


@st.fragment(run_every=.70 if state.playing else None)
def show_dispatch():
    if state.pop("refresh_controls", False):
        st.rerun()
    if state.playing:
        now = monotonic()
        elapsed = now - state.last_tick
        # Wall time chooses only the simulation step size. Process all intermediate events in the engine.
        if elapsed > .025:
            state.engine.advance(elapsed * state.speed)
            state.last_tick = now
    snap = state.engine.snapshot()
    if state.playing and snap["status"] in ("Balanced", "Stalled") and not state.engine.has_pending_events:
        state.playing = False
        st.rerun()
    m = snap["metrics"]
    mode = snap["status"]
    if mode == "Running" and not state.playing:
        mode = "Paused"
    st.markdown(f'<div class="dispatch-summary"><span class="play-state">{escape(mode)}</span> &nbsp; '
                f'<b>{m["total_scooters"]}</b> scooters &nbsp;·&nbsp; '
                f'<b>{m["active_vans"]}/{len(snap["vans"])}</b> active vans &nbsp;·&nbsp; '
                f'<b>{m["replannings"]}</b> replans</div>', unsafe_allow_html=True)
    if snap["status"] == "Stalled":
        st.warning("No feasible transfer is available. Reopen a road or change the time period to replan.")
    kpis(snap)
    snap["directed"] = state.engine.original.get("directed", False)
    map_panel(snap)
    road_panel(snap)
    st.subheader("Fleet activity")
    fleet_table(snap)
    event_table(snap)


with dispatch:
    show_dispatch()

with optimization:
    benchmark = state.engine.original
    st.subheader("Fleet size comparison")
    st.write(f'Replay {benchmark["name"]} with two to five vans. Each run uses the same initial stock, '
             f'{benchmark["period"].lower()} traffic, scheduled road events and {benchmark["deadline"]:g}-minute deadline.')
    st.button("Compare fleets", key="compare_fleets", type="primary", on_click=run_fleet)
    if state.fleet_result is not None:
        comparisons, recommended = state.fleet_result
        if recommended:
            st.success(f"{recommended} vans is the smallest fleet that resolves every deficit before the deadline.")
        else:
            st.warning("None of the tested fleets resolves every deficit by the deadline.")
        st.plotly_chart(fleet_chart(comparisons, recommended), key="fleet_chart", theme=None,
                        config={"displayModeBar": False})
        st.dataframe(pd.DataFrame([{"Vans": r["vans"], "Makespan (min)": r["makespan"],
                                    "Distance (km)": round(r["total_distance"], 2),
                                    "Remaining deficit": r["remaining_imbalance"],
                                    "Deadline met": r["deadline_met"],
                                    "Utilization (%)": round(r["fleet_utilization"], 1)}
                                   for r in comparisons]), hide_index=True, width="stretch")
