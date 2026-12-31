# agent-service holds the stored copy of the game; our readers read it, only actions and reconciles reach the game

The agent, the ships and the contracts are kept in a **stored copy** in agent-service's MySQL (`copy_ship`, `copy_contract`, `copy_agent`, `copy_state`, `copy_difference`). Every reader of ours reads it on agent-service's `/api/agent/v1/copy/...` routes: the dashboard, automation-service's tick, planner and contract discovery, and fleet-service's cooldown and cargo reads. No read of ours reaches SpaceTraders. The copy is kept current by the answers of the actions we send: agent-service applies its own (accept, fulfil, ship purchase, cargo trades) in process, and fleet-service forwards each of its answers to `POST /copy/apply` once, with a 2 s deadline and no retry. A **reconcile** walks every page of the game's lists, takes the game's values and records a difference per ship, contract or agent that differed. automation-service raises each difference as a `copy_difference` anomaly.

agent-service never calls the game by itself. automation-service's 60 s check is the one thing that starts a reconcile: once after each agent-service start, then every `reconcile.intervalMinutes` (an operator-only `alert` knob, default 5, 0 = off), with backoff after a failure. The operator's button calls `POST /copy/reconcile` directly. This supersedes the row "agent-service reads (agent, ships, contracts) | live" of auth-design decision 3. ADR 0002 still holds for actions and reconciles.

*Amended 2026-12-31 (meta#415):* agent-service now starts one kind of reconcile by itself. It reads the game's reset date from auth-service's status at start and every 60 s once the copy has been loaded. A later date than the one the copy was stored under empties the copy and starts a reconcile at once, which is a first load and records no difference. Every other reconcile is started as described above.

## Considered Options

1. A store behind st-gateway, in memory. It sees every answer straight from the game, so no answer can get lost on the way to the copy. Lost because the copy would vanish with every gateway restart, a persisted variant needs infra, about 25 SpaceTraders merge rules would sit inside the rate-budget proxy that every `/proxy` caller shares, and the button, the status read and the anomaly pull would need new routes or a new service link.
2. automation-service. Lost because hand actions in agent- and fleet-service would have to push to it, which needs M2M identities for both, and the dashboard's reads would depend on the autopilot service.
3. fleet-service. Lost because it has no database and agent-service would forward its reads anyway.
4. **agent-service, the context that owns agent, ships and contracts (chosen).** No infra, no new identity, no new service link.

## Consequences

- The six old live read routes (`current-agent`, `agent`, `ships`, `ships/{s}`, `contracts`, `contracts/{id}`) stay as they were, because agent-service's `contract/` parity suite pins them and agents never edit it. None of our readers call them. Retiring or converting them needs the user's word: meta#306. *Amended 2026-12-19 (meta#306): the user gave it; the six routes are retired (404 like any unrouted path) and their `contract/` cases were deleted or moved onto surviving routes, so the copy reads and `POST /copy/reconcile` are agent-service's only read paths.*
- An action answer that fleet-service fails to forward (agent-service down or slower than 2 s) leaves the copy stale until the next reconcile, which corrects it and raises a truthful `copy_difference`. A reconcile on agent-service's start follows within about 60 s, but not while automation-service is down.
- Any `fleet:control` caller can write the copy through `/copy/apply`. The next reconcile corrects what the game does not confirm.
- Rolling back agent-service means rolling back its readers first. Before rolling forward again, all five copy tables are truncated, so the first reconcile is a first load.

Source: meta#297 plan comment (Decisions), spec gate, and product's scope answers on the ticket.
