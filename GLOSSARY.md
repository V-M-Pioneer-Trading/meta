# Domain glossary

The names this system uses for things, so code, docs and conversation agree.
Design decisions themselves live in `docs/design/*-design.md` as numbered
decisions; this file only fixes vocabulary.

## Identity and credentials

- **Operator** — a human signed in with Clerk from the dashboard. Carries a
  **session** whose `scope` claim lists their permissions.
- **Machine** — a non-human caller with its own Clerk identity
  (automation-service, ai-service: `../auth-service/src/config.ts:33-34`). Its token's `sub` starts `mch_`; an operator's starts
  `user_`. The center reports that distinction as **`kind`**, and st-gateway
  picks a queue from it.
- **Visitor** — anyone with no session. May read what a backend serves
  anonymously; may not cause a live upstream call except where a backend
  explicitly allows it.
- **Scope** — a permission literal in a caller's token: an operator's comes with their Clerk session, a machine's is the fixed set auth-service mints for it (`../auth-service/src/config.ts:33-34`). Five exist:
  - `fleet:control` — driving the fleet. Reversible, but moves credits and
    ships.
  - `agent:reset` — **Reset Agent** / **Restore Token**. Irreversible and
    credential-bearing.
  - `universe:refresh` — force navigation-service to re-fetch universe data
    live. Spends the shared rate budget; moves nothing. Not implied by
    `fleet:control`.
  - `events:write` — write AI audit entries into automation-service's event
    log. Not implied by `fleet:control`.
  - `planner:advise` — advise the autopilot's planner: trigger a **replan** or
    write a **knob**. Not implied by `fleet:control`.

  Which routes each one actually gates is in auth-design.md, not this list: the
  table in [decision 2](docs/design/auth-design.md#2-spacetraders-is-publicly-readable-and-privately-writable)
  for `fleet:control` and `agent:reset`,
  [decision 20](docs/design/auth-design.md#20-universerefresh-a-third-scope-for-spending-the-rate-budget-without-moving-the-fleet)
  for `universe:refresh`, and
  [decision 22](docs/design/auth-design.md#22-auth-service-mints-every-machine-token)
  for `events:write` and `planner:advise`. Restating it here is how the two drifted apart once already.
- **Reset Agent** / **Restore Token** — the two `agent:reset` operations.
  Reset Agent registers a new agent with the **account token**; Restore Token
  stores a **game token** the operator supplies.
- **M2M token** (machine token) — the bearer token a **Machine** presents.
  Minted for it by auth-service with fixed scopes; valid 24 hours.
- **Token renewal** / **renewal point** — replacing a cached M2M token with a
  newly minted one before it expires. The renewal point is halfway through the
  token's lifetime, `iat + (exp - iat) / 2`; until a renewal lands, the cached
  token is still served.
  _Avoid_: refresh, refresh point (that is **Refresh**). Exempt code
  identifiers: `refreshAt` (`../auth-service/src/m2m/cache.ts`, `../auth-service/src/m2m/token.ts`),
  `refreshAtMs` (`../ts-introspection-client/src/m2mToken.ts`).
- **No credential** — what a request carries when its `Authorization` is not
  exactly one bearer token: no header, several header lines, or a value that is
  not `Bearer <token>`. Answered as a **Visitor**; the center is not asked.
- **Declaration** (route declaration) — what a route states it needs: no
  credential, a session, or a named scope. A route on a mutating method that
  declares it needs no credential is refused (**default-deny**); safe methods
  (`GET`, `HEAD`, `OPTIONS`) are exempt from default-deny only.
- **Game token** (agent token) — the SpaceTraders credential for the fleet's
  agent. Held by auth-service, injected by st-gateway. Never in the browser,
  never in any other service.
- **Account token** — the SpaceTraders credential that can register an agent
  after a universe reset. Held by auth-service only.
- **Universe reset** — SpaceTraders replacing its whole universe, which ends
  the agent and its game token. Observed as a change of the server's reset
  date, never forecast; auth-service then re-registers the agent.
  _Avoid_: wipe. Exempt code identifiers: `wipe_detected`, `WIPE_IMMINENT`,
  `WIPE_WINDOW_MS`, and the auth status states `HEALTHY` / `WIPE_IMMINENT` /
  `APP_TOKEN_EXPIRED` / `UNCONFIGURED`.

*The next three names are fixed by
[decision 21](docs/design/auth-design.md#21-one-verifier-every-service-asks-auth-service-what-a-token-carries),
decided 2026-09-20 and shipped in every service by 2026-09-29: no service
but auth-service verifies a token.*

- **The center** — auth-service in its second role: the one component that
  verifies a Clerk token, and the only one holding the Clerk public key.
  Distinct from the **vault**, its first role, which holds the game and
  account tokens. Same process, same port, different job.
- **Introspection** — a service asking the center whether a token is valid and
  what scopes it carries, instead of checking the signature itself. The
  contract and the exact answers are in
  [token-introspection.md](docs/design/token-introspection.md).
- **`kind`** — what the center says a verified caller is: `operator` or
  `machine`. It replaces reading the `sub` prefix, which only the center does.

## Traffic

- **Live fetch** — a call that reaches SpaceTraders (through st-gateway) rather
  than being answered from a cache or a local table.
- **Refresh** — an explicit request to discard a cached copy and live-fetch.
- **Stored copy** — our own copy of the agent, the ships and the contracts,
  kept by agent-service. Every reader of ours reads it; a miss is a miss, never
  a live fetch. Kept current by the answers of the actions we send, and
  corrected by reconciles. _Avoid_: cache (a cache live-fetches on a miss).
- **Reconcile** — reading the game's whole lists once (every page), comparing
  them with the stored copy, taking the game's values and raising one
  `copy_difference` anomaly per ship, contract or agent that differed. Values
  that move with time (an arrival, a cooldown running out) and wear are no
  difference. _Avoid_: refresh, sync.
- **Priority** / **lane** — which of st-gateway's two queues a call waits in:
  `interactive` (the center answered: an active `operator`) or `background`
  (anything else: a machine, a visitor, an inactive token, or no answer from
  the center at all). Derived by the gateway from the center's answer; never
  declared by a caller, and never a reason to reject one.
- **Rate budget** — the one global allowance of SpaceTraders calls per second
  that every service's live fetches share, held by st-gateway. Both lanes draw
  on it; `interactive` is served first.
- **Credential mode** — what st-gateway puts on an upstream call: `none` for
  SpaceTraders' root (`GET /`), `forward` (the caller's own `Authorization`) for
  registering an agent (`POST /register`), `inject` (the **game token**) for
  everything else.
- **Calling service** — a backend that answers its own callers on answers it
  does not compute itself: it asks the center what a token carries, and reaches
  SpaceTraders through st-gateway. Distinct from the center and the gateway.

## Systems

- **Known system** — a system the backend holds a record of: one it has walked
  (a **charted system**), or one only named by a jump gate it has read. The
  galaxy level of the Overview draws exactly these, and nothing is fetched
  ahead to add more.
  _Avoid_: visited system, discovered system, seen system.
- **Charted system** — a known system whose full waypoint walk is stored, so its
  waypoints open with no call to the game. Not the game's `UNCHARTED` trait,
  which marks one waypoint nobody has charted in the game; a charted system can
  hold uncharted waypoints, and its jump gate is often one of them.
  _Avoid_: visited, cached system.
- **First walk** — the first full walk of a system's waypoints, started by the
  first session read of that system. It is what makes a system known, and it is
  one of the three events that spend game calls on the list of known systems (the
  others are an explicit **Refresh** of that system and a **Gate re-read**). A read of the list, a poll,
  a second ship or a retry never repeats it.
  _Avoid_: arrival (a first walk cannot tell a ship's arrival from a system
  someone opened by hand).
- **Gate re-read** — the operator's click that reads one known system's jump gate again, for at most two game calls (the gate waypoint, then the gate only when it is charted and finished; one call when it is still uncharted or under construction, none when no gate is stored). It is the third event that spends game calls on the list of known systems, apart from the **First walk** and an explicit **Refresh**, and never reads the system, its other waypoints or the systems at the far ends. Only a click starts it.
  _Avoid_: refresh the system (that re-walks every waypoint), reload.
- **Not read yet** — what a known system's position, star type or connections
  say when the backend has not read them: position and star type `null`,
  `connections` empty. An empty `connections` does not say the system has no
  jump gate; only a gate that was read says what it lists. The same holds for
  a system's gate waypoint symbol (`gate`): `null` means neither a gate read
  nor a stored jump-gate waypoint gave it, and a jump to that system is not
  offered.

## Autopilot

- **Autopilot status** — `disarmed`, `armed`, `paused` or `aborted`. Armed is
  intent to run; pause finishes the current step, then idles; abort stops at
  once.
- **Autopilot mode** — `live` or `shadow`, chosen when arming. Switching between
  them always takes an explicit re-arm; a restart restores the status, always in
  shadow.
- **Autopilot snapshot** — the autopilot status and mode read together, as one
  answer. _Avoid_: calling the pair "autopilot status".
- **Pause state** — what Pause means for one ship, read per ship while the
  autopilot is paused: `finishing` (an action is under way, a flight or a
  cooldown, and it still lands) or `waiting` (nothing is under way; Resume
  continues the same task where it stopped). A step is one action: a flight, an
  extraction, a sale or a delivery. Absent (null) when the autopilot is not
  paused, for a ship in manual control and for a ship the autopilot does not
  drive. Derived from the stored task, never stored. _Avoid_: paused ship (the
  autopilot is paused, not the ship), ship status.
- **Manual control** — a per-ship flag the operator sets or, after a sustained
  `denied` on the ship's own actions in live mode, the autopilot sets; only the
  operator clears it. The autopilot never assigns, dispatches or pages for a
  ship in manual control, and the flag survives restarts, pauses and aborts.
  Taking a ship drops its task after the action under way; "back to autopilot"
  makes it an ordinary ship with no task. _Avoid_: parked, excluded, paused ship.
- **Hand action** — an operator's call that acts on one ship (fly, jump,
  warp, dock, orbit, refuel, buy, sell, deliver, transfer, jettison, negotiate a contract, extract, survey). Allowed when
  the ship is in manual control or the autopilot sends no orders (disarmed,
  aborted, or shadow with no **confirmed cycle** of that ship running); refused by the server otherwise. The autopilot's own
  calls are never hand actions.
- **Shadow mode** — the planner scores and logs every would-be decision on the
  live schedule, but never writes task state and never dispatches, except for a ship in a
  **confirmed cycle**.
- **Knob** — a bounded tunable (value, default, min, max) the planner or the
  anomaly checks read. Every knob has a class:
  - `model` — a claim about how the universe behaves; measured.
  - `policy` — a preference with no true value.
  - `alert` — a threshold that decides when something is wrong, and any
    other number only the operator may set (the reconcile timer).

  The AI supervisor may write `policy` knobs only.
- **Reserve floor** — the credit balance the planner never spends past: work
  whose estimated cost would breach it is dropped, not scored against.
  _Avoid_: cash floor. No code identifier uses it; exempt text: the knob description and a scoring comment still say "cash floor" (`../automation-service/src/knobs.ts:179`, `../automation-service/src/scoring.ts:116`), and command-interface's Shipyard Buy label "Below the cash floor", quoted from the redesign spec (`../command-interface/src/components/shipyard/buyGate.ts:23,77`); its code, tests and docs say reserve floor.
- **Field** — an asteroid field: a mining target.
- **Cycle** — one round of a task, travel and work included; the planner
  prices every task as credits per cycle over cycle hours.
- **Cycle identity** — the id automation-service keeps on a ship's task and
  sends with its actions (`X-Work-Cycle`), so agent-service's ledger can count
  their money together: one mining cycle, one contract trip with its delivery
  (the last one includes the fulfil) or one scout assignment. A restart or an
  abort keeps it. Accepting a contract has its own, `accept-<contractId>`. It is
  not the planner's **Cycle**: a contract there is one task of several trips.
- **Confirmed cycle** — one cycle of one ship that the operator confirms in
  armed shadow; the dashboard says Assign. The autopilot sends that ship's
  actions until the cycle ends, and buys at most once in it; every other ship
  stays in shadow. Running is held in memory only: a restart or an abort
  interrupts it, and only a new press continues it. Pause holds it.
  _Avoid_: live for one ship.
- **Routine** — the list of named steps that says how one kind of work goes.
  A scout's routine is: go to the market, then read it. A **routine step** is
  one entry of that list. Its name is the phase stored for the ship, and it can
  take several ticks and actions: docking, refuelling and reading the prices are
  one step. The step that Pause finishes is smaller, a single action (see
  **Pause state**). _Avoid_: workflow, script, state machine; cycle (one round of
  a task, not its description).
- **Observation** — a measurement taken from completed work (earnings per
  cycle, flight speed, overhead, fuel) that calibrates the planner's model.
  Observations decay with a half-life; a target never measured falls back to
  the fleet average or a prior.
- **Measured** / **assumed** — whether one belief of the planner's model
  (credits per cycle, speed, overhead, fuel price) already comes from
  observations or still from its prior knob. _Avoid_: "prior" in text an
  operator reads.
- **Replan** — re-scoring every idle ship at once, on a knob write, a new
  anomaly, a manual request or a periodic fallback, all debounced together.
  Running work is never preempted.
- **Anomaly** — a finding of one of the periodic deterministic health checks
  (a ship idle, earnings stalled, repeated failures, a high error rate, stale
  prices, the game refusing the same call); recorded once and paged by
  webhook. Its thresholds are `alert` knobs.
- **Open problem** — one anomaly that fired at least once inside the digest's
  window, counted once however often it fired. Anomalies have no open or
  closed state; "open" means "recent". _Avoid_: open anomaly, alert (a knob
  class).
- **Replay** — re-scoring decisions already logged under other knob values,
  offline, to count how many would have gone differently.
- **Scout** / **scouting** — a task that sends a ship to a market to update its
  prices, valued by how stale they are.
- **Market intel** — the fleet's cached knowledge of market prices, kept
  current by scouting.
- **Kind of work** — what a ship's task does: mining, contract or scout. A ship
  the autopilot holds no task for has **no task** and is in the idle pool. A ship
  in manual control shows as **Manual**, whatever its task row still says.
- **Idle pool** — every ship of the stored copy that is not in manual control and
  has no task (no asteroid, no contract), including a ship with no task row yet:
  a ship just bought, or one whose task ended with no worthwhile work next. The
  autopilot looks at every pool ship on each tick and gives it a kind of work the
  ship can do, or leaves it in the pool. A pinned ship with no task is in the pool;
  its pin only limits what it can be given. Derived, never stored, and nothing to
  set: no counts, ceilings or shares per kind. The Fleet screen shows it as
  "Idle pool". _Avoid_: reserve, standby, parked ships, "no task" as a block name.
- **Pin** — the operator's hard tie of one ship to one kind of work (mining, contract or scout): the autopilot gives it tasks of that kind or none, until the operator releases it. It survives restart, pause and abort, and a task of another kind already running finishes first. A ship in manual control keeps its pin, which takes effect when it is back on autopilot. _Avoid_: preference, weight, lock.
- **Evaluation** — what each kind of work is worth to named ships now: per ship its current work and up to three options (one per kind that has work, best first) in credits per hour, with the difference to the best in percent. A read that changes nothing and costs no game request. _Avoid_: simulation, dry run.
- **Running** / **offered** / **expired** contract — where a contract stands
  by the clock. Running: accepted, not fulfilled, its deadline not past.
  Offered: not accepted, its deadline to accept not past. Expired: accepted
  and past its deadline without being fulfilled; it can no longer be
  fulfilled. An offer that lapsed unaccepted is none of these. _Avoid_:
  active contract (the old word for accepted and unfulfilled, past deadline
  included).
- **Passed-over offer** — an offer the autopilot evaluated and declined: the
  expected profit did not clear `contract.minProfitThreshold`, or no market in
  its system sells the good or no route reaches the destination (**unworkable**).
  It stays on offer until its deadline to accept. The operator sees it with
  payment, expected cost (payment minus expected profit) and expected profit;
  only a workable one can be hand-accepted. _Avoid_: rejected contract,
  skipped contract.
- **Hand-accepted contract** — a passed-over offer the operator accepted
  anyway (meta#193). It bypasses the profit threshold only: the reserve
  floor still holds, and `contract.taskWeight` 0 still refuses it. Once
  accepted it is carried out like any accepted contract, except that the
  planner assigns it ahead of mining, scouting and the autopilot's own
  contracts, whatever it scores (a pin to another kind still wins). The press
  makes at most one game call; after a call whose answer is not confirmed, the
  contract is blocked until a copy reconcile has settled well after that call.
  Logged as an operator action naming the actor. _Avoid_: forced contract,
  manual contract.
- **Ship worth a look** — a ship the Overview puts in front of the operator
  for one of three reasons, the first that applies: failures on its task, no
  task, or under way longer than the others. A ship whose task is not known
  (no answer) is not "no task" and is not worth a look for that. _Avoid_:
  problem ship (open problems are anomalies), idle ship (the planner's word
  for no task).
- **Window average** — the mean credits per hour over the newest rollups the
  operator sees, labelled with how many rollups it spans; a count of rollups,
  not a stretch of hours. _Avoid_: hourly average, "6 h average".
