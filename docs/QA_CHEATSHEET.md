# Defense questions and answers

1. **Why is this an AI problem?** The system searches possible assignments and paths when the number of schedules is too large to enumerate.
2. **Why did you choose Greedy?** It builds a useful initial plan quickly. We can explain each local decision and replay it.
3. **How does UCS work?** It expands the lowest accumulated-cost state from a min-heap, relaxing open outgoing edges.
4. **How does Hill Climbing work?** It tries moving one full pickup–delivery pair and applies the best feasible improvement in each round.
5. **How many hill climbing rounds?** At most 18. It stops earlier if a round finds no improvement.
6. **What is UCS complexity?** O((V+E) log V) on our simple graph with a heap. The queue may contain stale entries.
7. **What is greedy complexity?** After computing needed UCS tables, it scans up to F × S × D candidates for each of K batches.
8. **What is hill climbing complexity?** Each round checks O(K(K+F)) relocations and replays stops and stock for each candidate.
9. **Is the fleet route globally optimal?** The fleet schedule is heuristic. UCS finds the fastest feasible leg on a fixed graph.
10. **Can you calculate an optimum?** A small exact search checks a static model with up to two vans and four missing scooters.
11. **How do you enforce van capacity?** A batch fits free space. Plan replay and live inventory checks enforce loads from zero to ten.
12. **How do you avoid duplicate allocations?** Reserve stock and need in one shared ledger as soon as a candidate is accepted.
13. **How do you prevent scooter duplication?** A signed transfer changes station stock and van load by equal and opposite amounts.
14. **What is remaining imbalance?** The sum of positive deficits over the stations, including scooters that still need to arrive from a van.
15. **Why is that metric useful while a van carries cargo?** Picking up a scooter does not resolve a deficit until the delivery occurs.
16. **How is makespan calculated?** It is the last van's completion time on a common clock. We leave completion unset when the city remains unbalanced.
17. **What is total distance?** The sum of physical kilometres traveled by all vans, independent of edge travel times.
18. **How does traffic affect routing?** Travel times grow with congestion in the generated case. Shared cases supply exact directional times for each period.
19. **Why use kilometres and minutes?** Drivers need fast legs and the operator cares about total distance. These objectives can choose different routes.
20. **How do you handle a closure?** Set the road to closed, record affected future paths and recompute from the next reachable junction.
21. **What if a van is on that road?** It completes the current crossing using its booked arrival. Subsequent entries are disallowed.
22. **What if it reaches a junction at the moment of closure?** The arrival can finish, then closures at that timestamp apply before new departures.
23. **What if a destination is unreachable?** The planner skips impossible legs. Cargo stays in the van when it cannot reach a destination. The dashboard can show a stalled run.
24. **What happens when a road reopens?** A new plan can use it again. The engine keeps actual position and cargo.
25. **Are vans simulated in parallel?** Yes. They share a simulated clock. We advance to the next arrival or scheduled road event.
26. **Do you simulate riders?** We represent their aggregate effect by starting stocks and period targets.
27. **What are the four periods?** Morning 07:00–10:00, daytime 10:00–17:00, evening 17:00–22:00 and night 22:00–07:00.
28. **What changes with a period?** New targets, traffic and a time window apply. Actual stock, van position and already entered edges are preserved.
29. **What happens after the deadline?** The internal simulator can finish late and flags the deadline miss. The shared evaluator requires completion inside its time window.
30. **How are shared graphs different?** They have directed roads, independent times in each direction and junctions with no parking station.
31. **How do you prove your paths were used?** Each stop includes executed road IDs. The evaluator checks the submitted edges in order.
32. **Does offline replay alone prove live replanning?** The replay proves that explicit paths are legal at their entry times. The live demo supplies a manual incident to a running van.
33. **Why is official reroute count zero in explicit mode?** The evaluator validates the submitted roads. It does not repair or reroute those legs. ScooterRebalancing reports its own replans.
34. **What is your comparison baseline?** Our own greedy allocator with UCS and the same live simulation. The supplied archive has a separate reference method with automatic routing.
35. **How did you test shortest paths?** We compare route costs and reachability with NetworkX on seeded cases.
36. **What are the main benchmark results?** Both variants complete all 1,000 supplied cases. Mean distance is 67.14 km for our greedy plan and 59.42 km with hill climbing.
37. **Does hill climbing always improve the realized distance?** The static score improves when we accept a move. Closures can change the realized cost. In the shared suite, distance fell in 888 cases, tied in 88 and rose in 24.
38. **Why can makespan rise while distance falls?** Distance comes before makespan among feasible plans with the same deficit and deadline violations.
39. **How does fleet optimization choose the count?** It checks 2 through 5 and recommends the smallest tested fleet that balances the city by the deadline.
40. **What if no tested fleet meets the deadline?** The app shows that no tested fleet qualifies and keeps all four outcomes visible.
41. **How do you measure utilization?** Actual driving minutes divided by the product of fleet size and the time to last activity.
42. **How do you reproduce a result?** Use the exact shared case ID and manifest hash or the internal JSON and seed, plus the same algorithm.
43. **How does the app preserve state between clicks?** The engine lives in Streamlit session state. Controls rerender the view of that engine.
44. **Why is service instantaneous?** The benchmark uses instantaneous loading. Real load times are a natural extension.
45. **What are your limitations?** Synthetic data, local search, a small fleet and no rider model. A failed transfer depends on actual connectivity.
46. **What did each team member implement?** Each speaker describes their verified contributions from slide 3. Fill it in at rehearsal.
47. **What would you improve next?** Evaluate real travel and service times, test better local neighborhoods and extend small exact comparisons.
48. **Where does the extra functionality come from?** Fleet size comparison is in this prototype. The supplied v2 evaluator and visualizer are shared dependencies. Confirm any additional team contributions on slide 9.
49. **Can you stop during a route?** Pause freezes simulated time. Step advances one simulated minute. Resume continues from the same crossing.
50. **Do drivers return to a depot?** Vans stop after their last assigned service, as in the v2 benchmark.
