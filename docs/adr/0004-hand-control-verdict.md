# automation-service decides whether a hand action may run; its consumers fail open only when it is not there

Whether a hand action may run is decided in one place. automation-service answers `GET /api/automation/v1/autopilot/ships/{ship}/hand-control` publicly with `allowed` and a reason: refused only when the ship is not in manual control, the autopilot is armed or paused, and it drives that ship: live, or with a confirmed cycle of it running in shadow (meta#484). fleet-service and agent-service ask this once per operator hand action, before any st-gateway call. A machine caller is never asked, so the autopilot's own calls pass. A denial is `409 ship_on_autopilot` carrying automation-service's reason.

The failure split is fixed. If automation-service refuses the connection, its name does not resolve (`ENOTFOUND`: on a docker network a stopped or removed container has no name) or it answers 404, the action runs: automation-service is not running, so it sends no new orders, or it answers 404 because it has no such route, as a build from before meta#191 does, which can drive ships without gating them. A timeout is neither of these cases: it says that no answer came in time, not that nothing is there, so automation-service may be running live. It gives `503 autopilot_state_unavailable`, and so do a temporary resolver failure (`EAI_AGAIN`), any other network error, a 5xx and an unreadable body. There is no cache, so there is no stale state (meta#191).

*Amended 2026-12-31 (meta#413):* "name does not resolve" joined the split after production moved to a docker bridge (meta#58), where a stopped automation-service answers "name not found" instead of refusing the connection. Docker's DNS does not answer for a container that is not running: it asks the host's resolver, and that resolver's "no such name" is what opens the gate. Two limits follow. A wrong host name, or a running automation-service that is not on the shared network, also reads as not running. A resolver that needs more than the 2 s deadline to say "no such name" leaves the gate closed.

A deploy of automation-service leaves the name gone for a while, and the gate is open then: the old process has exited and the new one starts in Shadow. An order already sent when automation-service dies can still land for up to about 30 s while the gate is open.

## Considered Options

1. Each consumer reads the autopilot snapshot and the ship task and applies the rule itself. Lost because the rule would exist in three copies (two backends and the UI), every action would cost two calls, and a ship with no task row answers 404.
2. automation-service pushes the flag and the snapshot to its consumers. Lost because it needs a new authenticated inbound route and state kept in two more services.
3. st-gateway refuses the proxied ship call. Lost because the refusal would have to cross the gateway-errors fixture contract of four repos to reach the UI.
4. **One verdict read, rule and wording in automation-service (chosen).** Price: one loopback call per operator hand action. fleet-service and agent-service each gain an outbound HTTP path, so every new route that acts on one ship must call `requireHandControl` or it is silently ungated. The UI copies the rule to disable controls, but the server decides.

Consequence: dropping the task of a ship taken in hand releases its contract minus what that task delivered, so automation-service's contract row means units owed "as far as this service knows". Deliveries and fulfilments made by hand are not seen (meta#279).

Source: meta#191 plan comment (Decisions), spec gate criterion 3 and product's ruling on unknown state.
