# Defense script

Speaking slots are provisional. Put each verified contribution on slide 3. Replace bracketed details and rehearse the demo with [DEMO_GUIDE.md](DEMO_GUIDE.md). The script uses 9:30, leaving 30 seconds for transitions. Questions follow separately.

## 0:00–0:30 · Introduction · Speaker 1 · slide 1

“Good morning. We are [confirmed team name]. Our project is ScooterRebalancing. During a working day, riders leave scooters in different parts of a city. We use a small fleet of vans to move scooters to the places where people will need them next. Our demo shows what happens when a road closes while a van carries scooters.”

## 0:30–1:30 · Problem and system · Speaker 2 · slides 2–5

“Every station has a current stock and a target. If a station has more scooters than its target, a van can pick up the extra scooters. If it has fewer, a van can deliver some. The road map is a weighted graph. A node can be a station or a junction. Travel time depends on traffic. We also store the physical length of each road.

“All vans start empty and can carry ten scooters. They can make many trips and drive at the same time. The system keeps one clock and one inventory ledger. Here are our confirmed team contributions [briefly read slide 3].”

## 1:30–3:30 · Algorithms · Speaker 3 · slide 6

“Our first method is greedy allocation. We consider a pickup zone, a delivery zone and a van. We choose an available batch that fits the load limit. We prefer trips that avoid finishing late, then use a score that looks at kilometres, time and the number of scooters moved. We reserve the batch on both sides. For example, after reserving six scooters from a zone with a surplus of eight, the next van can reserve at most two.

“Uniform-Cost Search finds the path between stops. It stores partial paths in a priority queue. It expands the node with the lowest total travel time seen so far and skips closed roads. If two paths have the same travel time, it prefers the one with fewer kilometres.

“Hill climbing tries moving one full pickup and delivery pair to another position in the plan. It can also move that pair to another van. We replay the candidate to check stock, capacity and connectivity. We first compare the remaining deficit and deadline violations, then distance and completion time. A faster road can be longer in kilometres. The path search finds the fastest leg, while the dispatch optimizer tries to reduce total fleet distance across the selected legs. We can get stuck at a local optimum.”

## 3:30–6:30 · Live demo · Speaker 4 · slide 7 and browser

[Start on the internal Road closure case, seed 42. Point out the surplus at North Campus and deficit at East Metro. Step seven times.]

“V1 already loaded eight scooters. It is driving from North Campus to Union Station. Its next planned road is R03. I select R03 and block it before the accident in the input would happen.”

[Show the red road, revised route and event log. Point at V1's load. Run to end.]

“The van keeps its load and completes its current road. The planner starts the new route at the next junction. On the dashboard we can see the new path and the recorded event. When we run to the end, we can check the final deficit, total distance and last completion time.”

## 6:30–8:00 · Shared results and fleet optimization · Speaker 5 · slides 8–9

“We evaluated all cases in the supplied benchmark v2 manifest. For every stop, our output gives the actual road IDs. The supplied evaluator checks these roads, closures, capacity and the deadline. The minutes in this table are the completion time of the last van. The kilometres are the sum across the fleet. [Read the cases and figures on slide 8.] The benchmark replay checks the executed path. The live action you saw shows the separate behavior of reacting to new information.”

[Open the Fleet Optimization tab on the internal Heavy traffic case and click Compare fleets.]

“We rerun one city with two, three, four and five vans. We recommend the smallest tested fleet that moves every required scooter by the same deadline. For this heavy traffic input, four vans meet the goal.”

## 8:00–9:00 · Pros, cons and future work · Speaker 5 · slides 10–11

“The planner is easy to inspect. Every transfer has a visible route, and every important change has a timestamp. Our limits are the simplified inputs and local search. In a real city, we would measure how long loading takes, adapt demand using trip data and try improved search on small cases with known answers. We would also extend the city and test live traffic updates.”

## 9:00–9:30 · Conclusion · Speaker 1 · slide 12

“ScooterRebalancing turns station shortages into van routes. It preserves stock when a road closes and recomputes routes from the position the driver can actually reach. The repository link and shared benchmark outputs are on this slide. Thank you. We are ready for questions.”
