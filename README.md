# FoodBridge

**A local decision-support tool for food-rescue coordinators.** Allocate surplus meal-equivalent units to receiving organizations subject to supplied capacity, travel times, opening hours and refrigeration requirements. No network calls, credentials or dependencies required.

> Status: tested prototype, not a deployed food-rescue service. The example is synthetic; no real meals have been rescued by this software. Never use its output as a food-safety certification.

## Quick start (Python 3.11+)

```sh
python app.py
```

Open http://127.0.0.1:8765 in your browser. Edit the bundled scenario and select **Run analysis**. The dashboard shows the allocations, unmatched donations, unfilled capacity, excluded routes and full JSON output.

CLI and tests:

```sh
python foodbridge.py example.json
python -m unittest discover -s tests -v
```

The sample allocates 120 of 125 offered meals; 5 remain unmatched. One potential route is rejected for missing refrigerated transport/receiving capability.

## Input contract

All times use an integer minute offset from one shared scenario origin (not a time zone or calendar). Supply and capacity use integer meal-equivalent units. The example is not a safety-policy template.

| Field | Meaning |
| --- | --- |
| donations | Unique ID, meals, ready minute, expires minute, optional cold boolean |
| recipients | Unique ID, capacity, opens minute, closes minute, optional cold boolean |
| routes | Donation ID, recipient ID, estimated travel minutes, optional refrigerated boolean |
| buffer_minutes | Required time remaining before supplied expiry on arrival (default 15; configurable modeling parameter, not safety guidance) |

Missing routes are unavailable. The earliest departure is max(donation ready, recipient opening minus travel time). Routes are rejected if the arrival misses closing, exceeds the supplied expiry buffer, or lacks declared cold-chain capability. Equal boundary times are accepted. Unknown IDs, duplicate IDs/routes, malformed fields, negative quantities and invalid time windows are rejected. Max scenario: 40 donations, 40 recipients, 1,600 candidate routes.

## Architecture

```mermaid
flowchart LR
  U[Coordinator / JSON input] --> V[Input validation]
  V --> F[Feasibility checks]
  F --> G[Residual network]
  G --> M[Min-cost max-flow]
  M --> R[Allocations and explanations]
  R --> H[Human review before dispatch]
```

The bipartite graph contains source → donations → recipients → sink. Source edges have donation supply as capacity; recipient-to-sink edges have receiving capacity; feasible intermediate edges have travel minutes as cost per meal. The solver uses successive shortest augmenting paths with Bellman–Ford over residual edges (including reverse edges). This allows earlier decisions to be revised rather than locking in a greedy nearest-recipient assignment. Objective: maximize allocated units first, then minimize total meal-weighted travel minutes. Deterministic ordering makes identical input reproducible.

For V vertices and E residual edges, each shortest-path pass is O(VE); total work scales with the number of augmentations. This is a bounded planning prototype, not a large-scale vehicle-routing optimizer. Costs are meal-weighted travel minutes, not vehicle mileage, actual transport cost, or time on the road.

## Verification

Unit tests cover conservation, cold-chain declarations, expiry buffers, receiving hours, invalid data, no-route cases, optimal rerouting and determinism. A seeded randomized test compares 120 small scenarios to exhaustive enumeration of every feasible allocation. HTTP integration tests run the real server and exercise GET, POST, validation and escaping. CI is configured for Python 3.11–3.13; the local recorded run used Python 3.13.5. Hosted CI has not yet executed.

## Deployment and safety boundaries

- Local-only server binds to 127.0.0.1; no database, authentication, transport provider, maps, or live food-bank integrations.
- Each route is treated independently. The solver does not schedule shared vehicles/drivers, loading time, temperature monitoring, spoilage, recalls, allergens, handling requirements or vehicle capacity. It can split meal units across recipients.
- Receiving capacity and routes are manually provided. Verify availability and applicable food-safety procedures with trained staff. Do not treat expiry buffers as food-safety advice.
- The cost objective alone does not implement equity or geographic priority. A partner organization should define and validate fairness objectives before a real pilot.
- Real-world evaluation: track verified meals accepted, rejected pickups, delivery reliability and distribution by recipient; compare against current manual planning. No outcome claims until a partner pilot is measured.

Potential next milestone: pilot with a food-rescue organization using anonymized historical schedules, add multi-vehicle capacity and fairness constraints, and validate operational safety with their coordinators.

## Deploy locally

Extract the tested-source workflow artifact and run `python app.py` inside its `app` directory using Python 3.11 or later. Connect using the loopback URL printed at startup. The server is designed for local use.
