# Implementation plan and source notes

| Work package | Deliverable | Acceptance check |
|---|---|---|
| City and demand | Four weekday profiles, seeded stock, timed roads, JSON import | Whole counts, equal totals and an alternative path in the closure demo |
| Dispatch | Greedy reservations, minimum-time paths, local improvement | Compare UCS against NetworkX and replay the chosen stops |
| Operations | Parallel clock, signed transfers, road edits, committed crossings | Compare positions and loads before and after a closure |
| Experiments | Easy, Medium, Hard, stress cases and four fleet sizes | Publish inputs, initial and revised plans, actual routes and metrics |
| Defense | Offline app, slide deck, registration form, speaker notes and technical questions | Rehearse a road closure and verify submission details |

## Course evidence

The supplied *Week 14 Lecture Slides*, pages 15–25, define the deliverables. Pages 15–18 set the registration, submission, team and defense rules. Page 19 gives the grading weights and calls for a shared benchmark. Page 20 allows LLMs and libraries and expects students to understand their implementation. Pages 21–25 specify the weekday flows, fleet limits, graph, real-time road blocking, per-benchmark route sheets and simplifications.

*Week 5 Lecture*, page 15 and pages 31–39, describes greedy approaches and hill climbing. *IntroAI – Lecture 11 (PDDL)*, page 15, lists Uniform-Cost Search. ScooterRebalancing adapts these methods to dispatch. Greedy allocation chooses a transport assignment. UCS chooses a path using an accumulated cost. Hill climbing examines nearby plans. NetworkX stores roads and provides an independent test reference.

The shared `benchmarks_v2.zip`, evaluation rules and visualizer arrived during implementation. The project preserves the supplied manifest data and scorer under [shared](../shared/). The 1,000 manifest cases are the primary evaluation input. Each full solution includes `edge_ids` for every stop. Benchmark replay checks admissibility. A manual road closure in a running engine demonstrates reaction to new information. Internal cases separately exercise stalls, tight deadlines and reopening.
