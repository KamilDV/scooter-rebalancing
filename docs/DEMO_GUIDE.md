# Rehearsal and live demo

## Before defense

Start from the project directory with the environment installed.

```bash
python -m streamlit run app.py --server.address 127.0.0.1
```

Open the URL printed in the terminal. The default shared case is **easy_daytime_s11**. Show its station counts, directional roads and upcoming work. Press **Run to end** to show the completed shared case, then use the internal input for a predictable manual incident.

## Manual closure with a loaded van

1. Set **Dataset → Internal**, then **Benchmark → Road closure**. Keep **Morning**, **Greedy + Hill Climbing** and seed **42**.
2. Point out the North Campus surplus and East Metro deficit. Vans start empty. In **Fleet activity** show the pending pickups and deliveries.
3. Press **Step +1 min** seven times. This starts the simulation with the exact same event engine as **Start**. At 07:07, V1 carries 8 on R02 from North Campus to Union Station. For timed playback, use 1 min/s and pause between 07:06 and 07:08.
4. Select **R03** under **Road control**. Its caption identifies Union Station and East Metro. Click **Block road**. The map shows the closed road. V1 keeps its load and position on R02. Its route out of Union Station now uses North Campus and Civic Square.
5. The event log contains “Road R03 blocked” and “V1 route recalculated”. Use **Resume** briefly to show interpolation along R02, then **Run to end**. The case already has an automatic R03 event at minute 9. A manual closure at minute 7 changes the route earlier, and applying the scheduled event to an already closed road is idempotent.
6. Read **Remaining deficit**, **Distance** and **Makespan** from the finished run. To demo reopening, use **Reopen road**. **Reset** returns to the loaded benchmark’s initial state.

## Fleet Optimization

Choose **Internal → Heavy traffic → Fleet Optimization → Compare fleets**. At seed 42 the planner recommends **4 vans** under the 180-minute deadline. Explain why the two- and three-van rows are late and why the fifth van is optional. The table shows driving utilization as a share of the fleet's total available time up to last activity.

## Independent benchmark visualizer

Open [vizualizator.html](../shared/vizualizator.html) locally. Upload [edge_closure_detour.json](../shared/benchmarks_v2/cases/edge_closure_detour.json) as **Case JSON** and [our solution](../results/shared_v2/examples/edge_closure_detour.solution.json) as **Solution JSON**. The supplied evaluator and visualizer should show a complete run with **8.00 min**, **4.90 km** and zero remaining deficit. Press **Start** to play the supplied path. The console inside ScooterRebalancing is the place to show a closure chosen during the run.

If the live demo runs out of time, show the verified closure screenshot on slide 7 and use the case and solution pair for the independent replay.
