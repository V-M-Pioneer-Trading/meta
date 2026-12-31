# Authentication — Design Decisions

*Outcome of a design interview, 2026-08-19. Status: increment 1 shipped 2026-08-21,
increment 2 shipped 2026-08-22 (see [Increment 1 — shipped](#increment-1--shipped)
and [Increment 2 — shipped](#increment-2--shipped) below); increment 3 shipped
2026-09-05 and increment 4 is done (see [Build order](#build-order)).
[Decision 21](#21-one-verifier-every-service-asks-auth-service-what-a-token-carries),
added 2026-09-20, reverses decision 4 and shipped 2026-09-29 through
[meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80).
[Decision 22](#22-auth-service-mints-every-machine-token), added
2026-09-30, moves M2M minting into auth-service and shipped 2026-10-01; see
[meta#59](https://github.com/V-M-Pioneer-Trading/meta/issues/59).
[Decision 23](#23-agent-service-and-auth-service-move-from-go-to-typescript),
added 2026-10-03, moves agent-service and auth-service from Go to TypeScript;
shipped 2026-10-05, see
[meta#103](https://github.com/V-M-Pioneer-Trading/meta/issues/103).*

This document covers **two independent applications** that adopt the same vendor
for different reasons: this project (`spacetraders`) and `mradomsky/stagehopper`.
They share no code, no user pool and no session. They are recorded together
because several decisions only make sense as a contrast — the same policy is
enforced in different places, for reasons worth stating.

It supersedes [autopilot-design.md](autopilot-design.md) decision 4, *"Token:
paste-to-arm now, auth-service later"*, which named this work as a future step.

## Vision

Two things that are currently conflated get separated:

- **Who is operating the system** — a human identity, owned by Clerk.
- **Which credential talks to SpaceTraders** — a game token, owned by a new
  `auth-service`.

Today neither exists. The operator pastes a SpaceTraders token into the UI, it is
forwarded upstream on every hop, and automation-service's admin API has no
authentication at all. Afterwards the dashboard is publicly readable, every
mutating route requires a verified Clerk scope, and the
game token never enters the browser.

```
   public visitor            operator (Clerk session)
        │                             │
        │  GET only                   │  Authorization: Bearer <clerk jwt>
        ▼                             ▼
┌──────────────────────────────────────────────────┐
│ CloudFront  →  Caddy (TLS, X-Origin-Verify)      │
└───────┬──────────────────────────────┬───────────┘
        │                              │ /api/auth/v1/{status,agent-token,register}
        ▼                              ▼
┌───────────────────────────┐   ┌──────────────────────────┐
│ navigation / agent /      │   │ auth-service (Go+SQLite) │
│ fleet / automation        │   │  account + agent token   │
│  verify the Clerk JWT     │   │  wipe poll, re-register  │
│  locally (CLERK_JWT_KEY)  │   └────────────┬─────────────┘
└───────────┬───────────────┘                │ agent token
            │ no Authorization header        │ (authnet only)
            ▼                                ▼
        ┌──────────────────────────────────────────┐
        │ st-gateway — injects the agent token,    │
        │ owns the rate budget and all retries     │
        └────────────────────┬─────────────────────┘
                             ▼
                     SpaceTraders API
```

## Current state being replaced

- **spacetraders** — no identity of any kind. A SpaceTraders bearer token is
  pasted into the UI, kept in `sessionStorage`, and forwarded through
  agent/navigation/fleet-service to st-gateway. automation-service's entire admin
  API (`/autopilot/arm|pause|abort`, `PUT /planner/knobs/:name`,
  `POST /planner/replan`) is unauthenticated **and publicly routed by
  CloudFront**. This was verified live: `GET /api/automation/v1/planner/knobs`
  returns the full knob set with no credential. Closing it is the only urgent
  item in this document.
- **stagehopper** — Google Identity Services One Tap, ID token verified
  server-side in the Lambda with `google-auth-library`, admin gated on an
  `ADMIN_EMAILS` allowlist plus `email_verified === true`. It works and has no
  known gap. Its migration is a simplification, not a fix.

## Increment 1 — shipped

Closed the live hole (build order step 1): automation-service's mutating
routes verify a Clerk session and require `fleet:control` or `agent:reset`
([automation-service#10](https://github.com/V-M-Pioneer-Trading/automation-service/pull/10)),
command-interface has a real headless Google sign-in
([command-interface#17](https://github.com/V-M-Pioneer-Trading/command-interface/pull/17)),
and the spacetraders Clerk instance is live: Google-only, `restricted`
sign-up, one operator.

**Not done, and load-bearing for increment 2**: decision 13's shell inversion.
`App.jsx` still gates the entire dashboard on the pasted SpaceTraders token —
`token ? <Dashboard /> : <LoginScreen />` — so an anonymous visitor never
reaches the dashboard at all. Decision 2's "every `GET` is public" is
therefore not actually true yet; there is no public visitor to serve it to.
Gating nav/agent/fleet-service on Clerk (build order step 2) does not by
itself deliver decision 2's goal while this gate stands in front of it —
finishing the inversion is part of what "increment 2" has to mean, not a
separate, later task.

**New artifact this design doc predates**: [`mradomsky/clerk-config`](https://github.com/mradomsky/clerk-config),
configuration-as-code for both Clerk tenants — instance settings and JWT
templates applied from a workstation, never CI, for the same reason
`infrastructure`'s `bootstrap/` isn't automated either (see its
`docs/security-model.md`). Decisions 1, 10 and 12 describe *what* the
spacetraders tenant looks like; `clerk-config`'s `apps/spacetraders/dev.json`
is now the authoritative, reviewable record of that configuration, not this
document.

**Two implementation lessons worth recording, both from bootstrapping the
first real operator account**:

- **The allowlist does not admit anyone under `restricted` mode — only
  `public`.** Per Clerk's own docs, allowlist membership is irrelevant once
  sign-up is restricted; only an existing user or an invitation gets in. A
  first version of `clerk-config`'s apply-safety guard treated allowlist
  membership as sufficient, which nearly locked the operator out of a
  zero-user instance — the guard passed, the apply "succeeded", and Clerk
  silently declined to turn `allowlist_enabled` on in the same call. Full
  writeup: [clerk-config#3](https://github.com/mradomsky/clerk-config/issues/3).
  Bootstrapping a restricted, OAuth-only, zero-user instance requires a
  temporary `public` → real sign-in → `restricted` sequence; there is no way
  to admin-create the first user directly when the instance has no
  identifier (e.g. email) enabled other than OAuth.
- **A headless `authenticateWithRedirect` sign-in does not create an account
  for a brand-new OAuth identity.** `useSignIn()` alone can only find an
  *existing* user; for a new one, Clerk marks the attempt `transferable`
  rather than erroring, and the app must explicitly call
  `signUp.create({ transfer: true })` to complete it. Decision 12's "headless"
  choice didn't originally account for this — the first version of
  `OperatorBadge` only ever called sign-in, so a first-time sign-in silently
  bounced back to the login screen with no session and no error. Fixed in
  [command-interface#20](https://github.com/V-M-Pioneer-Trading/command-interface/pull/20).

## Increment 2 — shipped

Gated navigation-service, agent-service and fleet-service on Clerk per decision
18's two-header scheme, opened navigation's cache-only map to anonymous
visitors, and finished decision 13's shell inversion — command-interface's
`App.jsx` no longer gates the dashboard behind the pasted SpaceTraders token.
Four coordinated PRs, merged and deployed together since all four reject the
old single-header shape on the same production host:
[fleet-service#15](https://github.com/V-M-Pioneer-Trading/fleet-service/pull/15),
[agent-service#15](https://github.com/V-M-Pioneer-Trading/agent-service/pull/15),
[navigation-service#13](https://github.com/V-M-Pioneer-Trading/navigation-service/pull/13),
[command-interface#21](https://github.com/V-M-Pioneer-Trading/command-interface/pull/21).

**One implementation lesson, found post-deploy**: application code shipping a
new required env var is not the same as production having it. All three
Node/Go services fail closed without `CLERK_JWT_KEY` — correct, by design (see
decision 18 and automation-service's `config.ts`) — but the Terraform in
`V-M-Pioneer-Trading/infrastructure` that generates each service's SSM
bootstrap script was never updated to provision it. automation-service (from
increment 1) had in fact been crash-looping in production, undetected, since
its own deploy the day before; today's increment-2 merge added the identical
gap to fleet-service and agent-service, taking all three down at once.
Fixed in [infrastructure#44](https://github.com/V-M-Pioneer-Trading/infrastructure/pull/44)
(also closed a second, unrelated gap of the same shape: automation-service's
`AI_SERVICE_SECRET` was never provisioned either). **The lesson generalizes**:
a service repo's own CI going green, and even that service's own tests
passing, says nothing about whether the *separate* infrastructure repo that
provisions its production environment has kept up — a "shipped" increment
that adds a required env var needs its production deploy actually checked
(health endpoint, not just CI status), not just its build pipeline.

**A second, unrelated gap surfaced the same way — via a live health check,
not by inspection**: automation-service is itself a caller of agent-service
and fleet-service (its background scheduler drives every ship action through
them), and decision 18's dual-header scheme never accounted for that caller
having no human Clerk session to present. Every one of those calls has
401'd since this deploy. See
[decision 19](#19-automation-service-authenticates-its-own-agentfleet-service-calls-with-a-clerk-m2m-token)
for the fix (Clerk M2M tokens) — shipped 2026-08-22.

## Decisions

### 1. Two Clerk applications, not one, and not three

Separate Clerk applications with fully isolated user pools. No cross-app SSO, no
shared session, no account linking; a person signing into both is two unrelated
users. Clerk's Hobby plan includes unlimited applications, so the isolation is
free.

The third candidate, `radomskyi-com`, gets **no tenant**. It is S3 + CloudFront +
an origin access control with no Lambda, no API and no datastore — a tenant there
would authenticate access to nothing.

Rejected: one application with Clerk *organizations*. Organizations model B2B
tenancy, which does not exist here, and choosing them would be irreversible
without a user migration.

### 2. spacetraders is publicly readable and privately writable

**Every `GET` is public; every mutating route requires a verified Clerk scope.**
Anonymous visitors get the observability surface — event log, planner decisions
with their scoring inputs, metrics, knob values, autopilot status, per-ship task
state — *and* the live reads: agent profile, ships, contracts, market and
shipyard data. There is exactly one operator.

*Status: agent-service's live reads (agent profile, ships, contracts) do not
go public with increment 2 — see decision 18. Everything else here does.*

The event log is deliberately included despite carrying credit balances and
contract terms. It is the most interesting artifact the system produces, and a
reviewer should be able to watch the fleet without asking for credentials.

Anonymous live reads spend the shared ~2 req/s SpaceTraders budget, and that is
accepted. Two things keep it from being a liability.

**Priority is derived from the verified identity, not from a header.** st-gateway
today takes its priority class from a client-supplied `X-Priority` header — its
own comment reads *"Callers declare their priority class."* That is safe only
while a token is required. Once reads are public, a crawler sending
`X-Priority: interactive` (which the frontend sends on every call) would outrank
the fleet's own mining actions. So: **anonymous resolves to `background`, an
an operator session to `interactive`**, decided from the token rather than
asserted by the caller. Public traffic then queues *behind* the autopilot by
construction. The worst a bot can do is consume slack, which turns "we can deal
with bots later" from a hope into a property. Paired with a short CloudFront TTL
on the public GETs, the exposure is bounded rather than merely monitored.

**Two scopes, split on reversibility.**

*A third, `universe:refresh`, was added later — see decision 20; it is split on
trust level rather than reversibility.*


| Scope | Covers | Blast radius |
|---|---|---|
| `fleet:control` | arm, pause, abort, replan, knob writes; every ship action in fleet-service; and in agent-service, contract accept/fulfill, ship and cargo purchases, and cargo sells | reversible |
| `agent:reset` | `POST /register` (Reset Agent), `POST /agent-token` (Restore Token) | **irreversible / credential-bearing** |

`agent:reset` is fenced separately because it is the only operation that can
destroy a fleet — the same instinct that already fences `alert` knobs off from
the AI supervisor. With one human holding both it is documentation rather than
access control today; it costs one line in a JWT template, and it is the natural
seam for a guest operator who may watch and tune but not re-register the agent.

Rejected: **a `dashboard:view` scope.** Anonymous visitors carry no token at all,
so it could never be evaluated. A scope that is never enforced is worse than no
scope, because it reads as a control in the JWT template while doing nothing.

**Admin actions record their actor.** With a real identity available,
automation-service writes `detail.actor` — the Clerk user id — on every event
originating from a mutating route. The id only, never the token: `eventLog.ts`
already forbids anything token-shaped in `detail`, and that rule stands.

Rejected: **login-walling the whole dashboard**, which hides the work this
project exists to show; and **multi-tenant sign-up where each user brings their
own agent**, which sounds more impressive and would multiply every piece of
automation-service state by N while dispatch is still keyed to one configured
mining ship.

### 3. Live anonymous reads are allowed where a visitor cannot expand them

Decision 5 puts the agent token in st-gateway, so nav/agent/fleet *can* serve
anonymous callers — the question is which of them should. The line is not
"live versus cached" but **bounded versus unbounded**: whether one visitor can
turn a page load into arbitrarily many upstream calls.

| Surface | Anonymous | Why |
|---|---|---|
| automation-service reads | live | Postgres-backed; no upstream call at all |
| agent-service reads (agent, ships, contracts) | stored copy (superseded "live", ADR 0005, meta#297) | no upstream call: our readers read `/api/agent/v1/copy/...`, served from agent-service's MySQL; only actions and reconciles reach the game. The old live read routes stay, unused, until meta#306 |
| navigation-service (waypoints, market, shipyard) | **cache-only**, 401 on miss | **unbounded** — every route is parameterised by system and waypoint, so a visitor panning the map could enumerate thousands |

So navigation-service's controllers become `required = false` on `Authorization`
and serve from SQLite when the caller is anonymous. Waypoint positions are
immutable, so this is free rather than merely cheap; market data has a short TTL,
which means an anonymous viewer sees slightly stale prices — an acceptable trade
for a read surface a stranger controls the cardinality of.

*Dated 2026-12-14 — meta#199: the anonymous column now holds for the whole dashboard. agent-service's stored-copy reads are `none` (a presented token is still verified); the live reads stay `session`. automation-service's evaluation read and its contract-decisions read are public like its other reads: both read stores only. navigation-service serves a visitor the stored row whatever its age (the market TTL bounds only a signed-in caller's cache hit, and a visitor never causes a live fetch); no row, or `forceRefresh=true`, is 401. The dashboard reads a ship's cooldown and cargo from the ships copy, so fleet-service's two reads stay `session` and no visitor needs them. Every POST, PUT, PATCH and DELETE of every service answers 401 without a session: a test per service builds the list from the service's OpenAPI spec.*

The visible consequence — **the public map fills in as the fleet explores** — is
intentional, and now has a second reason beyond the aesthetic one: this is the
only read surface where a single visitor could otherwise generate unbounded
upstream traffic.

Rejected: **making live reads admin-only**, which would hide the fleet from
exactly the visitors decision 2 exists to serve. Also rejected: **falling through
to a live fetch on a navigation cache miss**, which is the same unbounded
enumeration wearing a politer name. If the public map should show live ship
positions later, the right answer is automation-service persisting a fleet
snapshot each tick, so the read stays a Postgres read.

### 4. auth-service owns game credentials only; authorization is a library

The new service holds SpaceTraders credentials, detects universe resets and
re-registers. It does **not** answer "may this user do this."

Clerk authorization is verification code inside each service, not a network call.
Making it a hop would put a synchronous dependency on the hot path of every
request, create a single point of failure where auth-service down means the whole
system returns 403, and discard the property that makes asymmetric JWTs worth
adopting: a signed token is verifiable offline. Permissions travel in the token's
**`scope`** claim (free on Hobby); Clerk session tokens are short-lived and
SDK-refreshed, so revocation is near-immediate anyway.

`scope` rather than `role` in both applications, deliberately: API Gateway's
`authorization_scopes` (decision 14) matches that claim specifically, so choosing
anything else would force stagehopper and spacetraders to disagree about where a
permission lives for no gain.

**Delivered by session-token customisation here, a JWT template in stagehopper.**
Clerk offers both. Customising the *default* session token adds the claim to
what `getToken()` already returns, with no template name at the call site;
a JWT template mints a separate token that must be requested by name but can
carry an explicit `aud`. spacetraders verifies with the PEM key itself and needs
no particular audience, so it takes the simpler route. stagehopper cannot — an
API Gateway authorizer demands an `aud` — which is the second time the two apps
diverge for a reason rather than a preference.

**The claim must map from `public_metadata`, never `unsafe_metadata`.** Both are
available as shortcodes and only one is safe: `unsafe_metadata` is writable by
the signed-in user from the browser, so sourcing a permission from it would let
any account grant itself `fleet:control` and then present a perfectly valid,
correctly-signed token carrying it.

Rejected: **a central authorization service**, for the reasons above.

*Status: **superseded 2026-09-20 by
[decision 21](#21-one-verifier-every-service-asks-auth-service-what-a-token-carries)**,
which adopts the central authorization service this decision rejects — after
six hand-ported verifiers drifted and two routes went unguarded. The reversal
is the owner's, and the two objections above (a synchronous hop on the hot
path, a single point of failure) are **accepted as costs, not refuted**: read
them as still true and still paid. **Decision 21 has not shipped** — as of
2026-09-20 every service verifies locally exactly as this decision describes,
and this paragraph is the only thing about it that has changed. Rollout:
[meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80). What survives
21 unchanged: `scope` rather than `role`, the claim sourced from
`public_metadata` and never `unsafe_metadata`, and session-token customisation
here against a JWT template in stagehopper. 21 moves **who verifies**, not what
is verified or where a permission lives. Dated 2026-09-29: decision 21 has
shipped in every service, so this decision is superseded in practice as well
as on paper, and no service but auth-service verifies a token.*

### 5. st-gateway injects the agent token; nothing else holds it

Callers stop sending an `Authorization` header for game calls. st-gateway asks
auth-service for the agent token, caches it in memory, and injects it on every
upstream call. It is already documented as *"the only door to SpaceTraders"*;
this makes that true of credentials and not only of the rate budget. Its token
handling today is one line — copying the caller's header — and becomes one line
injecting its own.

st-gateway already owns retry and backoff, so `401 from SpaceTraders → refetch
from auth-service → retry` lives in the one component that already has that
machinery. The `authHeader` parameter threaded through every controller, service
and client in four languages is deleted.

**Two behaviours to specify while implementing this.** `GET /` is the only
SpaceTraders endpoint that needs no credential (`security: [{}, {AgentToken}]`),
so **st-gateway does not inject on it**. That is not a special case for
convenience — it is what lets auth-service poll for wipes *through* st-gateway
like every other caller, instead of needing a documented bypass. Without it,
auth-service asking st-gateway to poll would have st-gateway asking auth-service
for a token to make the call, which is a cycle for no reason. And when
auth-service has no token to give (`UNCONFIGURED`), st-gateway returns **503 on
game calls and passes `GET /` through** — the one path that still works is the
one that can tell you why nothing else does.

`POST /autopilot/arm` consequently loses its `token` field and becomes
`{ mode }`. `AutopilotState.token`, the arm-token field in the Autopilot panel,
and the READMEs describing both are deleted with it.

Rejected: **each service pulling and caching its own copy**, which puts four
caches, four refresh implementations and four copies of the credential where one
suffices.

*Status: **shipped 2026-09-05** (increment 3 Stage 5) —
[agent-service#18](https://github.com/V-M-Pioneer-Trading/agent-service/pull/18),
[fleet-service#17](https://github.com/V-M-Pioneer-Trading/fleet-service/pull/17),
[automation-service#16](https://github.com/V-M-Pioneer-Trading/automation-service/pull/16),
[auth-service#1](https://github.com/V-M-Pioneer-Trading/auth-service/pull/1),
[st-gateway#7](https://github.com/V-M-Pioneer-Trading/st-gateway/pull/7),
[command-interface#23](https://github.com/V-M-Pioneer-Trading/command-interface/pull/23). The `X-SpaceTraders-Token`
header, `requireGameToken`, the `spaceTradersToken` parameter on every service and
client method in four languages, and `AutopilotState.token` are deleted;
`POST /autopilot/arm` is `{ mode }`. A stray header from a stale client is ignored,
never rejected. The same pass deleted the dead `X-Priority` path end to end: the
calling services now forward the verified Clerk session to st-gateway instead,
which is what makes decision 2's priority derivation real.*

*navigation-service is the one that is not in that list. Its Stage 5 work landed
under decision 20 ([navigation-service#15](https://github.com/V-M-Pioneer-Trading/navigation-service/pull/15)),
which dropped the game token and `X-Priority` but did not add the forwarding in
their place; that followed later, separately from this pass
([navigation-service#19](https://github.com/V-M-Pioneer-Trading/navigation-service/pull/19)). Until it did, every
one of its calls queued as `background` with no error to say so — exactly the
silent failure [algorithms.md](../algorithms.md#the-gateway-token-bucket-and-priority-queue)
warns a backend can cause by verifying a session and then not forwarding it.*

### 6. The account token is persisted, and the fleet recovers unattended

This reverses an earlier position in the same interview, and the reasoning is
recorded because the reversal is the interesting part.

The first decision was that the account token — the only credential that can mint
agents — should never be at rest: the operator would paste it into a "Reset
Agent" dialog, auth-service would hold it in memory for one `POST /register` and
discard it. That is strictly safer, and it was rejected because it cannot deliver
the project's stated end state: *"flip it, walk away, and the fleet keeps earning
on its own."* A system that stops dead every fortnight until a human pastes a
string does not meet its own goal.

The asset is a **free game credential**. Worst-case compromise is a stranger
registering spam agents or burning a call sign — no money, no personal data, no
lateral movement. Storing it is a judgment about asset value, not a security
concession.

It lives in **auth-service's SQLite file on the isolated `authnet` bridge** —
never in SSM, never in an environment variable, never in Terraform state. SSM was
rejected specifically: parameters on that host are read through the *shared EC2
instance profile*, and every container reaches IMDS, so an SSM parameter is
readable by anything running on the box. A SQLite file behind a private bridge is
not. `SecureString` is the right home for the `X-Origin-Verify` secret and the
GHCR pull token; it is the wrong home for this.

The narrower claim survives and should replace the blanket one in
[architecture.md](../architecture.md): **no service persists a token it does not
own.** Exactly one service owns these, and it is the only one that stores them.

### 7. Re-registration triggers on an observed reset, never on a forecast

`GET /` on the SpaceTraders API is **unauthenticated** and returns `resetDate`
(when the server last reset), `serverResets.next` and `serverResets.frequency`.
auth-service stores `resetDate` alongside the agent token and polls that endpoint
**through st-gateway at `background` priority**, like every other caller — see
decision 5 for why no bypass is needed.

- **A change in `resetDate` is a fact.** It confirms a wipe has already happened,
  the previous fleet is already destroyed, and re-registering costs nothing. This
  is the only trigger that registers.
- **`serverResets.next` is a prediction**, used to decide how often to poll:
  **once a day** normally, **hourly** within **24 hours** of the predicted reset.
  That 24-hour boundary is also what raises `WIPE_IMMINENT`.
- **Entering the window is a local clock comparison, not a poll result.**
  auth-service stores `serverResets.next` from the last poll and flips to
  `WIPE_IMMINENT` on its own timer at `next - 24h`. This is not optional: with a
  daily poll and a 24-hour window, waiting to *observe* the window on a poll
  could land at `next - 1h` and reduce a day of warning to an hour. The schedule
  governs how often the prediction is refreshed, never when the state changes.
- **A 401 forces an immediate, out-of-cycle poll.** The schedule is a backstop,
  not the detection path. Without this the daily cadence would leave the fleet
  halted for up to 24 hours after a wipe, waiting to confirm something the 401
  already implied.
- **A 401 with no `resetDate` change is not a wipe.** It means the token was
  revoked or corrupted. auth-service halts into `APP_TOKEN_EXPIRED`, automation
  auto-disarms, and a human decides.

Firing on the forecast is the one catastrophic path in this design. If `next`
elapses but the server has not actually reset, registration runs against a live
universe: the same call sign returns 409 and the system is stuck, a different
symbol abandons a working fleet and restarts at 175,000 credits.

`POST /register` accepts an `email`, used when a call sign is reserved between
resets. **Reserve the call sign and pass it.** Without it every automatic
re-registration produces a new agent symbol, and the event log, metrics rollups
and per-field revenue calibration silently stop correlating across resets — the
fleet survives the wipe and its measured model does not.

Rejected: **auto-registering on any dead token**, and **requiring a human for
every reset**. A manual "Reset Agent" control is retained as an override and as
the recovery path for the 401 case.

### 8. auto-disarm is not auto-register

When a wipe is detected, automation-service disarms into a distinct
`APP_TOKEN_EXPIRED` state: ticking stops, anomaly checks suspend, and one wipe event
is logged instead of thousands of 401s. It learns this by reading
`GET /auth/v1/status` on the scheduler tick it already runs, rather than
auth-service pushing to a subscriber list it would have to maintain and retry.

The rule is not "never act automatically" but **"never act irreversibly without a
human."** Disarming is protective and reverses freely; registering was gated on a
confirmed wipe precisely because it does not.

Leaving the autopilot running through a wipe was rejected: it burns the rate
budget, floods the audit trail, and triggers the anomaly detector into webhooking
ai-service, which would then tune knobs in response to a problem no knob can fix.

**What the dashboard renders.** Two states, two banners, both a full-width
scrolling marquee across the top of the screen — the one piece of chrome that
survives on every panel, because this is the only condition where what the
operator is currently looking at has stopped meaning anything.

| State | Trigger | Banner |
|---|---|---|
| `WIPE_IMMINENT` | local clock passes `serverResets.next - 24h`; polling goes hourly | *"Genesis Device detonation is imminent. Prepare for total sector reformation."* |
| `APP_TOKEN_EXPIRED` | 401 with no `resetDate` change — token revoked or corrupted | *"Genesis Device detonation unconfirmed. Sector integrity cannot be verified. Awaiting command authorization."* |

`WIPE_IMMINENT` is advisory: the fleet keeps working right up to the wipe, and
recovery afterwards is automatic, so the banner informs rather than asks. It is
also the state that pays for the `serverResets.next` poll — without a visible
countdown the prediction is only ever read by a scheduler.

`APP_TOKEN_EXPIRED` is the one that needs a human, and its copy says so: an
unconfirmed detonation is precisely the case where the token died but no reset
was observed.

**The action in that banner is Restore Token, not Reset Agent.** The distinction
is the entire safety property of the state. `APP_TOKEN_EXPIRED` means
`resetDate` did *not* change — the universe is live and the fleet still exists —
so Reset Agent (`POST /register`) would either 409 against the operator's own
living call sign or spawn a second agent and abandon a working fleet. The
recovery is to regenerate an agent token for the *existing* agent on
`my.spacetraders.io` and hand it to auth-service.

Reset Agent stays reachable from this banner but demoted and
confirmation-gated. After a confirmed wipe it is free, because the fleet is
already gone; here it is destructive, and the UI must not present the two as the
same button.

There is deliberately **no banner for a confirmed wipe**. `resetDate` changing
triggers re-registration within seconds of the forcing 401, so the state exists
for less time than it takes to read a marquee. It goes to the event log, not the
screen.

**How this reaches the UI — and no, it is not a new concept.** The dashboard
already polls a service for its own domain state machine: `GET /autopilot/status`
returns `{status, mode}` over `disarmed | armed | paused | aborted`, and
`SystemStatus` separately polls `/api/<service>/health` once per monitored
service. auth-service's `GET /auth/v1/status` is the *second* instance of an
established pattern, not a new one, and the frontend gains one more poll rather
than a new abstraction.

What is genuinely new is that there are now **two state machines on different
axes**:

| | Owner | Question it answers |
|---|---|---|
| `disarmed`/`armed`/`paused`/`aborted` | automation-service | is the autopilot running |
| `HEALTHY`/`WIPE_IMMINENT`/`APP_TOKEN_EXPIRED`/`UNCONFIGURED` | auth-service | can we talk to the game at all |

They are **not composed in the frontend, and there is no precedence rule** —
which is the point of decision 8's auto-disarm. automation-service reads auth
state on the scheduler tick it already runs and disarms itself, so the two can
never disagree in a way the UI would have to arbitrate. The banner is driven by
auth state alone; the panels by autopilot status alone. An `armed` autopilot
sitting behind a dead token is a combination the system cannot report, because it
is a combination the system does not enter.

A rejected alternative: **automation-service merging credential state into
`GET /autopilot/status`** so the UI makes one call instead of two. It saves a
poll and costs a service reporting state it does not own — and the frontend
already polls several services independently, so the saving is not real.

`GET /auth/v1/status` is public, so anonymous visitors see the banners too. That
is intentional: a system that narrates its own lifecycle — including the two
weeks it spends waiting to be destroyed — is showing more than one that hides it.
The **Restore Token** and **Reset Agent** controls inside the banner render only
for the `agent:reset` scope, on the same disabled-and-visible rule as every other
gated control.

### 9. auth-service is isolated by network, secret and firewall — not by one of them

The production host runs every container with `--network host`, one shared
namespace, so "only st-gateway can reach auth-service" is otherwise
unenforceable.

- **`authnet`**, a private Docker bridge holding auth-service, st-gateway and
  Caddy. As decided here, auth-service publishes **no host port**. st-gateway
  additionally publishes `-p 127.0.0.1:3002:3002` so the four host-network
  services keep reaching it unchanged. (Decision 21 changes this for
  auth-service; see the 2026-09-20 and 2026-09-21 notes at the end of this
  decision for what is live today.)
- **Caddy is on `authnet` deliberately.** The Reset Agent flow carries the
  account token from the browser, and routing it through any host-network service
  would expose that credential to a service that has no business seeing it.
  Caddy routes only `/api/auth/v1/{status,agent-token,register}`;
  `/auth/v1/token` has **no Caddy route at any method**.
- **A shared secret** on auth-service, same pattern and same storage as
  `X-Origin-Verify`. The bridge is a boundary, not an authenticator.
- **Two iptables chains**, both scoped to **auth-service's IP alone**
  (`172.28.0.11`) — not to the `authnet` subnet. A bridge alone does not isolate
  from `--network host` containers, which can still reach it by IP.
  - `DOCKER-USER` covers forwarded traffic. This host has `br_netfilter`
    enabled (Docker requires it for NAT and port publishing), so even
    same-bridge container-to-container traffic transits this chain.
  - `OUTPUT` covers what `DOCKER-USER` cannot see at all: a host process — or
    equivalently any `--network host` container, since all four share the
    host's netns — addressing a bridge IP directly never transits
    `FORWARD`/`DOCKER-USER` on this kernel.
  - Both chains must allow `ESTABLISHED,RELATED`, or replies to
    already-permitted flows die.

> **Scope these rules to auth-service's IP, never to the subnet.** This
> paragraph originally specified a single subnet-wide `DOCKER-USER` rule. That
> is the intuitive design and it is wrong, because the subnet also holds
> st-gateway's DNAT'd published port and Caddy's public `:443`. Implemented as
> written, it caused two production failures (2026-08-23): CloudFront could not
> reach Caddy — all public ingress — and, more quietly, st-gateway lost DNS
> entirely, so nothing could reach the SpaceTraders API while every `/health`
> check still returned 200. Neither was visible from reading the rules; both
> took packet-level tracing on the host to find. Adding one exception per
> breakage does not converge — guard the one host that must be unreachable.

Relying on the bridge alone was rejected for that last reason; relying on the
shared secret alone was rejected because a secret in an environment variable of a
container sharing the namespace raises the bar without setting a boundary. Moving
the entire host onto user-defined bridges is the structural fix and is tracked in
[meta#58](https://github.com/V-M-Pioneer-Trading/meta/issues/58).

*Note, 2026-09-20 — an accepted temporary downgrade, and it has **not** taken
effect yet. [Decision 21](#21-one-verifier-every-service-asks-auth-service-what-a-token-carries)
will publish auth-service's port to the host (`-p 127.0.0.1:<port>:<port>`) and
add one permitting rule to `authnet-out-guard`, so the four host-network
services can reach the introspection route. The side effect is that
`GET /auth/v1/token` — the route that returns the game token — becomes
network-reachable by them too: **unreachable and secret-guarded today,
secret-guarded alone afterwards**, which is exactly the posture this decision
rejects. The owner accepted that on 2026-09-20; a second listener port would
have avoided it and was declined as not worth building for an interim state.
What keeps it small is that no container other than st-gateway receives the
vault secret (auth-service excepted — it is the side that checks it); the rule
is about containers, not stacks, since `agent-service/main.tf` already fetches
it in order to deploy st-gateway. That is why decision 21's **separate**
introspection secret is load-bearing rather than tidy. **The downgrade ends when the vault moves into st-gateway**,
which deletes the token route altogether, and that move is deliberately not
part of meta#80. **If it slips, the downgrade persists**; nothing else expires
it. The firewall change itself is additive — a `RETURN` before the `DROP` —
precisely because of the 2026-08-23 outages above; the scoping warning in this
decision still governs, and `auth-service-authnet-guard` is not touched. As of
2026-09-20 auth-service still publishes no host port and both chains are
unchanged. Rollout:
[meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80), step 3.*

*Note, 2026-09-21 — the change above is written but **not yet in effect on the
host**.
[infrastructure#86](https://github.com/V-M-Pioneer-Trading/infrastructure/pull/86)
adds `-p 127.0.0.1:<port>:<port>` to auth-service's `docker run` — loopback
only, never `0.0.0.0` — and one `RETURN` to `authnet-out-guard` before its
`DROP`, for `-p tcp --dport <port>`. `auth-service-authnet-guard` is untouched,
so nothing forwarded from off-bridge gains anything. `terraform apply` on that
stack is manual and is the owner's, so the merge of that PR does not change the
host: until the apply, auth-service publishes no host port and both chains are
as described above; after it, the port is published on loopback and
`authnet-out-guard` has three rules instead of two. Whoever reads this should
check the live host rather than infer the state from this file. Dated
2026-09-29: applied 2026-09-20 23:35 UTC, and introspection has been live over
that loopback port since.*

*Note, 2026-12-21: the structural fix is applied, and the firewall leg of this
decision is gone.
[meta#58](https://github.com/V-M-Pioneer-Trading/meta/issues/58)
(infrastructure#185 to #199) moved every container onto the user-defined
`stnet` bridge, and no container runs `--network host` any more. Step E1 deleted
both guard chains (`auth-service-authnet-guard`, `authnet-out-guard`) from the
host, and auth-service publishes no host port. auth-service and st-gateway keep
`authnet` as a second network, but every container on `stnet` can now reach
auth-service. `GET /auth/v1/token` is therefore guarded by
`AUTH_SERVICE_SHARED_SECRET` alone: the 2026-09-20 downgrade above, now with no
network leg at all. That is meta#58's scope decision, accepted by product. It
ends, as before, when the vault moves into st-gateway.*

### 10. Verification is networkless, and local development uses its own keypair

Every service verifies with Clerk's **PEM public key** (`CLERK_JWT_KEY`) rather
than fetching JWKS. That removes a network dependency from the hot path and any
cache-staleness logic in three languages, and because a public key is not a
secret it is a plain environment variable.

It also solves testing and local development without a bypass. The verification
code path is byte-for-byte identical in local, CI and production; only the trust
anchor differs, which is what a trust anchor is for. `git clone && docker compose
up` still needs no vendor account.

- **Local development**: one fixed self-signed keypair lives in **`meta`**, next
  to the `docker-compose.yml` that distributes it. A small dev token minter signs
  an `admin`-scoped JWT with the private half; every service gets the public half
  as `CLERK_JWT_KEY`. A fixed pair is required here because the minter and the
  services must agree on one.
- **CI**: each repository **generates an ephemeral keypair per test run** and
  signs its own tokens. Nothing has to be shared across repositories, and no
  private key is committed anywhere but `meta`.

The dev key must be unmistakably a dev key in its key id. It signs nothing
production trusts.

Rejected outright: **an auth-optional local mode or a test bypass flag.** A code
path that disables authentication is a production vulnerability that passes CI,
and it eventually ships enabled.

Known gap: auth-service's reset-recovery path cannot be exercised locally,
because no account token exists there. Its tests stub `POST /register`, and the
real path first runs during an actual universe wipe. This is accepted knowingly.

*Note, 2026-09-20 — **not yet shipped**; today all six services still verify
this way.
[Decision 21](#21-one-verifier-every-service-asks-auth-service-what-a-token-carries)
narrows the scope of this decision without weakening any of it. **Everything
here survives, inside auth-service**: networkless RS256 against a PEM public
key, no JWKS fetch, no bypass flag, the fixed dev keypair in `meta/dev-keys`
and the minter beside it, and the rule that local, CI and production run one
code path differing only in trust anchor. What changes is the blast radius of
the word "every": after 21 only the center holds `CLERK_JWT_KEY`, so the other
five services and st-gateway verify nothing locally and CI there stops
generating an ephemeral keypair — their suites **stub the center** and drive
[`fixtures/introspection.json`](../../fixtures/introspection.json) instead of
signing tokens. Ephemeral keypairs remain in auth-service's own tests, which
become the only place a real signature is checked. The no-bypass rule is what
forbids the obvious shortcut: a migrated service must not keep local
verification as a fallback for when the center is unreachable, because that is
a second verification path that answers when the first will not — see decision
21's rejected alternatives. Rollout:
[meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80). Dated
2026-09-29: shipped as described — auth-service is the only service holding
`CLERK_JWT_KEY` and the only suite checking a real signature; every other
suite stubs the center.*

### 11. ai-service authenticates with a shared secret, not a Clerk identity

`POST /api/automation/v1/events` is a mutating route called machine-to-machine by
the AI supervisor. It has no Clerk user and no browser, so it does not fit
"mutating means admin."

A shared secret is used, consistent with auth-service and `X-Origin-Verify`.
Clerk **M2M tokens** would be a better fit in principle — scoped, short-lived,
individually revocable — and are viable on Hobby (2,500 creations and 100,000
verifications free monthly, far above realistic volume). They are deferred
because the feature only gained JWT format in February 2026, and because routing
an internal hop through an external vendor contradicts the standing rule that the
deterministic core survives third-party outages. Tracked in
[meta#59](https://github.com/V-M-Pioneer-Trading/meta/issues/59).

*Status: no longer just "in principle" — validated with a real test token on
2026-08-22, and needed sooner than this route anyway. See
[decision 19](#19-automation-service-authenticates-its-own-agentfleet-service-calls-with-a-clerk-m2m-token),
which automation-service's own broken calls to agent/fleet-service now force
first; this route can adopt the same mechanism once 19 ships.*

*Note, 2026-09-29: meta#80 step 8 deletes `AI_SERVICE_SECRET` from
automation-service, so `X-Service-Secret` is going away. ai-service moves to a
Clerk M2M token, accepted only where `kind === "machine"`
([meta#59](https://github.com/V-M-Pioneer-Trading/meta/issues/59)). The text
above is the original decision, kept as written.*

*Note, 2026-09-30: superseded in full by
[decision 22](#22-auth-service-mints-every-machine-token). ai-service
authenticates with a Clerk identity minted by auth-service, and the routes it
calls check scope only, not `kind`.*

### 12. spacetraders sign-in: restricted, Google-only, headless

Sign-up is set to **restricted** — there is one legitimate operator, so a public
sign-up form is a pointless surface. Google OAuth is the only enabled method.

Because the sign-in is one button and a redirect, the **headless** hook is used
behind the existing LCARS `PillButton`. No Clerk component renders, which means
no `appearance` API fight to make a hosted form look like LCARS, and no
*"Secured by Clerk"* badge — a paid feature that stops mattering when nothing of
Clerk's is on screen.

### 13. The app shell inverts: there is no login wall

*Status: **shipped in increment 2**. See
[Increment 2 — shipped](#increment-2--shipped) — `App.jsx` no longer gates
the dashboard on the pasted SpaceTraders token.*

`LoginScreen.jsx` is currently the front door — no token, no dashboard. It is
removed. The dashboard always renders, sign-in becomes a small operator
affordance in the chrome, and gated controls — arm, pause, abort, knob edits,
Reset Agent — render **disabled and visible** rather than hidden.

A visitor should be able to see that an arm/abort/knob surface exists and is
gated. Hiding it makes the system look less capable than it is; a disabled
control is self-documenting in a way an absent one is not.

This is a restructure of the shell rather than a component swap, and it is where
most of the frontend work sits.

### 14. stagehopper verifies at API Gateway, with scope-based admin routing

An `aws_apigatewayv2_authorizer` pointed at Clerk's issuer guards 14 of the 15
routes; unauthenticated requests never invoke the Lambda. The 9 admin routes
additionally carry `authorization_scopes = ["admin"]` against the `scope` claim
emitted by a Clerk JWT template, so **non-admins are rejected at the gateway**.

**One blunt `admin` scope here, deliberately unlike spacetraders' two.** This
app's middle tier is "any signed-in user," which the authorizer's mere presence
already proves, so a second scope would name a distinction the route table does
not make. spacetraders splits `fleet:control` from `agent:reset` because it has
an irreversible operation to fence; stagehopper has none.

**To verify before building — decision 14 rests on it.** An API Gateway JWT
authorizer requires both an `issuer` and an `audience`, and Clerk's default
session token may carry no `aud` claim. If so, a JWT template with an explicit
audience is mandatory rather than merely tidy. Confirm this first; everything
else here is downstream of the gateway accepting the token at all.

`resolveGoogleIdentity`, `isAdminIdentity`, `extractGoogleIdToken`, the
`ADMIN_EMAILS` variable and the `google-auth-library` dependency are all deleted.
The admin gate becomes declarative Terraform, reviewable in a plan diff. The
`email_verified === true` guard becomes unnecessary — its purpose was that an
unverified address is a string the user chose, and a signed role claim has no
such weakness. The handler reads
`event.requestContext.authorizer.jwt.claims.sub`, which API Gateway populates and
clients cannot forge. Lambda tests construct that claim directly, so the ~25 spec
files get simpler rather than harder. JWT authorizers are free.

This is deliberately the **opposite** of decision 4 for the same policy. There is
a platform gate available here and none in spacetraders; the split is per-route
here and per-method there; and navigation-service needs the caller's identity
even on public reads, which a binary gateway verdict cannot supply.

`GET /rooms/{roomId}/selections` stays fully public. Room IDs are capability
URLs, and that is now an explicit choice rather than an artifact.

### 15. stagehopper's token moves to the `Authorization` header

An authorizer cannot read a request body, so the token stops travelling in one.
`allow_headers` gains `Authorization`.

This looks like a loss and is the opposite. The body-transport choice deformed
the REST surface: `POST /users/me/rooms` and `POST /admin/me` are POSTs only
because a token could not ride a GET, and `GET /admin/festivals` does not exist
for the same reason — a compromise the code documents in place. All three become
the verbs they always were.

Clerk session tokens are short-lived, so the client calls `getToken()` per
request rather than caching an identity. That is not extra work: it deletes the
`inFlightRefresh` dedupe and the One Tap silent-refresh machinery in `auth.ts`,
and `google-identity.ts` entirely — roughly 200 lines of script loading, manual
JWT decoding and expiry arithmetic.

### 16. stagehopper cuts its keyspace over cleanly

The participant key changes from `google:${sub}` to `clerk:${userId}`. It is the
partition key of `users`, the sort key of the selections table, and the partition
key of `push_subscriptions`.

With **two real users**, the tables are dropped and recreated, exactly as the
last consolidation did. No backfill code is written.

Rejected, but recorded because it is the right answer at any real scale: a **lazy
per-user backfill**. Clerk exposes the linked Google account's original `sub` as
`external_accounts[].provider_user_id`, so on a user's first Clerk sign-in the
old `google:${sub}` rows can be rewritten to the new key and deleted — no
downtime, no migration window, no dual-key scheme living in the code forever.

### 17. stagehopper uses vanilla `clerk-js`, and keeps open sign-up

The app builds with `adapter-static` and prerenders at the root, so layout code
executes in Node at build time and `hooks.server.ts` never runs. The official
SvelteKit integration is therefore unusable. **`@clerk/clerk-js`, guarded by
`browser` from `$app/environment`** — unguarded initialisation breaks the build
rather than runtime, which is the better failure mode but a confusing one.

Sign-up stays **open**, the opposite of decision 12, because it is a room-sharing
app for friends and a closed instance breaks the product. The prebuilt `<SignIn/>`
component is used here — multiple methods, sign-up and password reset are flows
worth not hand-rolling — and the *"Secured by Clerk"* badge is accepted.

### 18. Increment 2's transition window: a second header, and a narrower promise

Discovered only once increment 2's implementation was surveyed, not anticipated
when decisions 2–3 were written: **navigation-service, agent-service and
fleet-service hold no SpaceTraders credential of their own.** All three are
pure forwarders — whatever token arrives in `Authorization` is what reaches
SpaceTraders. That stops being true only once auth-service and injection
(build order step 3) exist. Build order step 2 happens first, which means for
the span between the two, these services need **both** a Clerk identity (to
gate on) **and** the SpaceTraders token (to keep making live calls) on the
same request — and one `Authorization` header cannot carry both.

**`Authorization` carries the Clerk JWT everywhere, matching automation-service
already shipped. A new header, `X-SpaceTraders-Token`, carries the game token**
for any route that still needs to make a live upstream call during this
window. command-interface's API clients send both. The header disappears
entirely once decision 5's injection lands — st-gateway starts injecting the
token itself and nothing downstream needs to receive it from a caller again.

**Decision 3's promise of anonymous *live* reads on agent-service does not
ship with increment 2.** An anonymous visitor has no SpaceTraders token to put
in `X-SpaceTraders-Token` either — agent-service would need a credential of
its own to serve them, which is exactly the thing decision 6 centralises in
auth-service and exactly the pattern this document elsewhere rejects (the
`spacetraders-mcp-server` holding its own token outside auth-service, "Deferred,
and tracked" section). Manufacturing a stopgap credential for agent-service now
would duplicate what auth-service is about to do properly, one increment early.
So: agent-service's `GET`s stay gated behind an authenticated Clerk session
(any signed-in operator — no scope requirement, since these are reads and
there is exactly one operator) until increment 3. Anonymous visitors get
navigation-service's cache-only public map in increment 2, not agent/ship/
contract data; the full decision-3 picture completes when auth-service ships.

Rejected: **a stopgap `SPACETRADERS_TOKEN` env var on agent-service** for
anonymous reads only, to ship decision 3 in full this increment. It is the
same "fourth holder of the game token" this document already criticises
elsewhere, just introduced deliberately instead of by accident.

*Status: **closed 2026-09-05** — the transition window ended with Stage 5 (see
decision 5's status). `X-SpaceTraders-Token` no longer exists anywhere.*

*Note, 2026-09-20 — **not yet shipped**.
[Decision 21](#21-one-verifier-every-service-asks-auth-service-what-a-token-carries)
leaves this record's surviving half alone: the **access tiers stand exactly as
written** — agent-service's own MySQL-backed reads public, its live reads behind
a signed-in session with no particular scope, its mutations behind
`fleet:control` — and so does every other service's route table. What changes
is **who answers "is this session valid, and what scopes does it carry"**: the
center rather than the service's own verifier. A tier is a property of a route
and stays where the route is. The one visible addition is default-deny: after
21 a mutating route that declares no scope answers `500 this route declares no
required scope` instead of being served, which is what makes another
[meta#71](https://github.com/V-M-Pioneer-Trading/meta/issues/71) structurally
impossible. Rollout:
[meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80). Dated
2026-09-29: shipped with decision 21, tiers unchanged.*

### 19. automation-service authenticates its own agent/fleet-service calls with a Clerk M2M token

Found in production the day increment 2 shipped, not anticipated by decision
18: **automation-service is itself a caller of agent-service and
fleet-service**, not just command-interface. Its background scheduler
(`scheduler.ts`) drives every ship action — dock, orbit, navigate, survey,
extract, sell, purchase, deliver, plus the reads that feed them — through
`gameClients.ts`, which forwards the raw SpaceTraders game token as
`Authorization: Bearer <token>`. Decision 18's dual-header scheme was designed
around command-interface: a browser with a live human's Clerk session,
forwarding both the Clerk JWT and the pasted game token. automation-service
has no browser and no human session to draw one from, so every one of these
calls has 401'd ("invalid or expired session") since increment 2 shipped —
the entire autonomous mining/contract loop has been down since, discovered via
`mining_tick_error` / `contract_discovery_error` in the event log.

**This is not fixed by increment 3.** auth-service and injection remove the
need for any caller to *carry* the game token; they do nothing to decision
2's separate, standing invariant that every mutating route requires a
verified Clerk scope. A headless background process can never hold a human
Clerk session, injection or not — so whatever authorizes automation-service's
own calls has to be a distinct mechanism, independent of when or whether
auth-service ships.

**Chosen fix: a Clerk M2M token**, JWT format — the same mechanism decision
11 already named as "a better fit in principle" for ai-service's shared
secret, deferred at the time only because JWT format didn't exist yet.
Validated with a real (throwaway, deleted after) test machine on the
spacetraders dev instance on 2026-08-22, not just read from docs:

- A Clerk "Machine" is created for automation-service, with `claims: {scope:
  "fleet:control agent:reset"}` baked in at token-mint time.
- The minted JWT is signed with the **exact same RS256 key** already deployed
  as `CLERK_JWT_KEY` — confirmed by decoding the token's `kid` (matches the
  instance JWKS) and by verifying its signature directly against the
  production PEM. Its `iss` matches the already-configured `CLERK_ISSUER`.
  Its `scope` claim is a flat top-level string, space-delimited — exactly the
  shape `requireScope()` already parses in automation-service, agent-service
  and fleet-service alike.
- **Zero verification-side code changes are needed anywhere.** The existing
  `requireScope`/`requireSession` middleware (Go and TS) cannot tell this
  token apart from a human session token except by `sub` (`mch_...` instead
  of a Clerk user id) — which nothing currently checks, and which stays
  available for audit if it's ever needed.
- automation-service mints the token once and **caches it in memory**,
  refreshing well before its default one-hour expiry (e.g. at 50% TTL
  elapsed) rather than per tick — the scheduler ticks far more often than the
  Hobby-tier's 2,500 creations/month would tolerate, and a wide refresh
  margin means a transient Clerk API outage during a refresh attempt doesn't
  break anything until the cached token actually goes stale. This is also
  the answer to decision 11's "routing an internal hop through an external
  vendor" concern: minting is an infrequent background refresh, not a
  per-request dependency — verification stays fully networkless.
- `gameClients.ts` changes to send this M2M JWT via `Authorization` and the
  raw SpaceTraders game token via `X-SpaceTraders-Token` — completing
  decision 18's dual-header scheme for automation-service's own outbound
  calls, not only command-interface's.
- The Machine Secret Key is a new secret, provisioned the same
  SSM-parameter way as `CLERK_JWT_KEY` and `AI_SERVICE_SECRET` — called out
  explicitly because of the lesson from [Increment 2 — shipped](#increment-2--shipped):
  this needs the Terraform in `V-M-Pioneer-Trading/infrastructure` updated
  too, and the live deploy actually checked, not just the application code
  merged.

**Also resolves [meta#59](https://github.com/V-M-Pioneer-Trading/meta/issues/59)**:
the same mechanism replaces ai-service's shared secret from decision 11 — one
Clerk Machine per machine caller, not a bespoke shared-secret scheme
per caller.

*Status: **shipped 2026-08-22** —
[automation-service#12](https://github.com/V-M-Pioneer-Trading/automation-service/pull/12),
[infrastructure#45](https://github.com/V-M-Pioneer-Trading/infrastructure/pull/45).
A dedicated Clerk Machine (`automation-service`) mints the token; the
throwaway test machine used to validate the design was deleted, and the
real machine's secret key was rotated once after production provisioning
to close the exposure window from having passed through a terminal during
setup.*

*Forward pointer: half of the chosen fix is gone. The dual-header scheme this
decision completes was deleted two weeks later by
[decision 5](#5-st-gateway-injects-the-agent-token-nothing-else-holds-it), so
`gameClients.ts` sends the M2M JWT on `Authorization` and no game credential at
all — there is no `X-SpaceTraders-Token` anywhere any more. The M2M token itself
is untouched: it answers "which headless caller is this", which injection never
addressed, which is why this decision survives increment 3 intact.*

*Note, 2026-09-20 — **not yet shipped**.
[Decision 21](#21-one-verifier-every-service-asks-auth-service-what-a-token-carries)
keeps the **M2M token exactly as it is**: the same Clerk Machine, the same
baked-in `scope` claim, the same in-memory cache refreshed at half its TTL, the
same `Authorization: Bearer` on every outbound call. Minting stays a caller's
concern and stays infrequent. What changes is **who verifies it** — the center,
once, instead of agent-service and fleet-service each doing it. Two
consequences worth naming. First, this decision's "zero verification-side code
changes are needed anywhere" was true because the middleware could not tell a
machine token from a human session; after 21 it can, because the center returns
`kind: "machine"` for a `sub` that is not `user_…`, and that is the one place
Clerk's `sub` conventions are known. Second, automation-service's knob-class
fence must key on `kind === "machine"` and **not** on the presence of a header:
what it needs to know is what the caller *is*, and after 21 that is a field in
the center's answer rather than something inferred from how the request
arrived. `CLERK_M2M_SECRET_KEY` stays with
automation-service; only `CLERK_JWT_KEY` moves. Rollout:
[meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80), step 8, whose
one-hour shadow run is the only proof of the M2M path — the fleet is disarmed,
so nothing else exercises it. Dated 2026-09-29: shipped with decision 21; the
M2M path is unproven in production pending that shadow run.*

*Note, 2026-09-30: the shadow run passed. Minting no longer stays a caller's
concern: [decision 22](#22-auth-service-mints-every-machine-token) moves it
into auth-service, and `CLERK_M2M_SECRET_KEY` leaves automation-service.*

*Dated 2026-10-01: done; infrastructure#101 removed it and the key was
rotated.*

### 20. `universe:refresh`: a third scope, for spending the rate budget without moving the fleet

navigation-service's four `POST …/refresh` routes force a live re-walk of
universe data on the fleet's credential and shared rate budget. Under decision
2 they are mutating routes and need a verified scope; the question was which.

**A new scope, `universe:refresh`, not `fleet:control`.** A refresh spends the
rate budget but moves no ship and no credits — a lower-trust grant than
driving the fleet, and one an analyst account could reasonably hold without
being able to arm the autopilot. It is deliberately **not implied** by
`fleet:control`: `requireScope` everywhere in the fleet means "carries this
literal", and a superset rule would be a second place authorization lives.
The operator account simply carries all three. *Dated 2026-12-31 (meta#589, the operator's decision of that day): one route is the exception, the construction site refresh (`POST …/waypoints/{symbol}/construction/refresh`). It takes `universe:refresh` or `fleet:control`, so the autopilot can keep the site it has ships on current. The route names both; `fleet:control` still does not imply `universe:refresh`, and no other route changes.*

*Dated 2026-09-30: five, once
[decision 22](#22-auth-service-mints-every-machine-token) adds `events:write`
and `planner:advise`.*

Decision 2's "two scopes, split on reversibility" framing stays; this one is
split on trust level. It is enforced (the objection to `dashboard:view` does
not apply), lives in the operator's `public_metadata` like the other two, and
is in the dev token minter's defaults.

`GET` with `?forceRefresh=true` needs only a signed-in session, not the scope:
it is a `GET` from an authenticated operator, and the scope guards the routes
an anonymous-looking client would reach for.

Considered and deferred: **allowing anonymous refreshes with a rate limit.** A
visitor carries no token, so there would be no claim to check and no scope
needed — the limit would be the whole control. Left as-is until there is a
caller that wants it.

*Status: **shipped 2026-09-05** with navigation-service's Clerk verification
—
[navigation-service#15](https://github.com/V-M-Pioneer-Trading/navigation-service/pull/15),
[meta#73](https://github.com/V-M-Pioneer-Trading/meta/pull/73),
[infrastructure#63](https://github.com/V-M-Pioneer-Trading/infrastructure/pull/63).
The Clerk dashboard step — adding `universe:refresh` to the operator's
`public_metadata` scope — is manual and must be done before the first
production refresh, which otherwise 403s: the correct fail-closed state.*

*Amended 2026-12-20 (meta#344): navigation-service now has one write under `fleet:control`, not `universe:refresh`: `POST /api/navigation/v1/universe/observations` stores what a scan or chart answer carried. It spends no rate budget and its caller is fleet-service forwarding the operator who just made that game call, a call that already needed `fleet:control`; asking for `universe:refresh` would drop the data silently for a caller without it. The route accepts only validated scan and chart shapes, so a holder of the scope can at most plant waypoint rows that the public reads then serve.*

### 21. One verifier: every service asks auth-service what a token carries

*Status: **decided 2026-09-20; not shipped, not started.** Nothing in this
decision is current behaviour. Today every service still verifies locally
against `CLERK_JWT_KEY` exactly as [decision 4](#4-auth-service-owns-game-credentials-only-authorization-is-a-library)
describes, and st-gateway still derives its lane the same way. The rollout is
[meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80), eleven steps
across seven repositories; this document is its step 1. Every sentence below
says what will be true, never what is. Check meta#80's checkboxes before
believing otherwise — this project has shipped documentation claiming a state
the code was not in more than once, and the remedy is to date the claim and
name the tracker.*

*Note, 2026-09-29: shipped in full. Every service asks the center and verifies
nothing locally: fleet-service, automation-service and st-gateway through
ts-introspection-client 1.1.2 — st-gateway as a lane deriver only, with a
250 ms timeout in place of the contract's 1 s because it decides a lane and
never a verdict — agent-service through its Go client in `src/introspection`,
and navigation-service through its Java client, whose route annotations are
checked by an audit at startup. Only auth-service holds `CLERK_JWT_KEY`;
[infrastructure#92](https://github.com/V-M-Pioneer-Trading/infrastructure/pull/92)
stops provisioning it to every other stack, merged with its `terraform apply`
pending. automation-service no longer accepts `X-Service-Secret` (see the note
under decision 11). Every client vendors fixture version 4, and so does
auth-service. The work landed as auth-service#3 and #9,
ts-introspection-client#1 through #5, fleet-service#21, #22 and #25,
agent-service#24, #27 and #29, navigation-service#22 and #24,
automation-service#29, st-gateway#11, infrastructure#86 through #92, and
meta#82 through #92. One cost is wider in practice than *Accepted costs* below
puts it: auth-service down refuses not only mutations but every request that
carries a token, public `GET`s included (fixture case
`token-on-public-get-while-center-is-down`), which is most of what the
signed-in dashboard sends; only tokenless reads survive, and
automation-service's, whose `GET`s ignore credentials by declaration. Decision 4 is superseded in
practice, not only on paper, and so is decision 10's "every service": the rest
of 10 now lives in auth-service alone. See their notes. Everything above
and below is kept as written.*

**auth-service becomes the only component that verifies a Clerk token.** Every
other service sends the token it received to auth-service, gets back the
verified identity and the scopes that token carries, and compares those scopes
against the one its own route declares. Verification happens in one process, in
one language, once. Authorization — which scope a route needs — stays at the
route, in the service that owns it. This **supersedes
[decision 4](#4-auth-service-owns-game-credentials-only-authorization-is-a-library)**,
whose objections are accepted rather than refuted; see *Accepted costs* below.

#### Why

Decision 4 was a bet that one small piece of verification code is cheap to
carry in every service. Six of them later, the bet has visibly lost.

- **Six hand-ported verifiers** — Go ×2 (agent-service, auth-service), TS ×3
  (fleet-service, automation-service, and st-gateway's lane deriver, which is
  the sixth verifier rather than something extra: it runs the same RS256 check
  and then reads the `sub` prefix, the one convention no other copy knows),
  Java ×1 (navigation-service). They have drifted in error text, in whether an
  actor is recorded, and in which guards exist at all
  ([meta#74](https://github.com/V-M-Pioneer-Trading/meta/issues/74)).
  automation-service's 403 still names the missing scope; the other four
  refuse to. Each drift was correct in its own repository and wrong across the
  fleet.
- **Two real holes came from per-service enforcement, not from the design.**
  navigation-service's refresh routes were open to any non-blank string until
  2026-09-05 (see build order step 2), and
  [meta#71](https://github.com/V-M-Pioneer-Trading/meta/issues/71) —
  `POST /contracts/{id}/deliveries` on agent-service — is an unauthenticated
  write to this day. Both are the same failure: a route that nobody remembered
  to put a guard in front of. A per-service library cannot make that failure
  impossible, because the library is only ever as good as the call site that
  forgets it.

The fix that makes it structural is not the hop by itself, it is the hop plus
**default-deny on mutating methods**: a route on a mutating method that
declares no scope
answers `500`, before it looks at the credential, rather than serving the
request. A future #71 stops being a thing someone has to notice.

#### Accepted costs

Stated here so nobody rediscovers them as bugs, and because decision 4 named
the first two correctly:

- **A localhost hop on the hot path of every authenticated request.** Decision
  4 called this out and it is real. It is accepted: the hop is loopback on the
  same host, and the drift it removes has already cost two production holes.
- **A single point of failure, and it is fail-closed.** auth-service down means
  every mutation answers `503` and the autopilot stops. Anonymous `GET`s that
  carry no token keep working, because they never reach the center. This is
  also decision 4's objection, accepted rather than answered: a stopped fleet
  is a better failure than an unverified mutation, and the fleet already stops
  when auth-service cannot supply the game token. There is **no client-side
  cache**, deliberately — a cache is a second verification path with a
  different answer, which is what
  [decision 10](#10-verification-is-networkless-and-local-development-uses-its-own-keypair)
  forbids, and it would make revocation mean nothing for its lifetime.
- **Every auth-service deploy is a few seconds of `503` on mutations.** Deploys
  already disarm the autopilot, so this costs an operator a retry and nothing
  else.
- **A temporary weakening of the vault's isolation** — see *Infrastructure
  posture*.
- **Offline verifiability is given up.** Decision 4 named it the property that
  makes asymmetric JWTs worth adopting. It stays true of the token; it stops
  being used by anything but the center.

#### The contract

`POST /auth/v1/introspect`, shaped after RFC 7662.

- Request: form-encoded `token=<jwt>` in the **body**. Never in a URL — a token
  in a query string lands in access logs.
- The caller authenticates with **one shared secret for all services**, sent as
  `X-Introspection-Secret`. It is a **new** secret and must never be the vault's
  `AUTH_SERVICE_SHARED_SECRET`; see *Infrastructure posture* for why that is
  load-bearing rather than tidy.
- Response, always `200` when the caller's secret is good:
  - invalid, expired, foreign-signed or malformed token: `{"active": false}`
  - valid token:
    `{"active": true, "sub": "…", "scope": "a b c", "exp": 1234567890, "kind": "operator" | "machine"}`
- `scope` is always present on an active answer, `""` when the token carries
  none (auth-service#4). RFC 7662 lets a center omit it, so a client must still
  read an absent `scope` as `""`; fixture version 3 pins that (meta#87).
- `scope` is returned **verbatim and space-delimited**, whether the claim
  arrived as a string or as an array. The center keeps no route-to-scope table;
  it answers what the token says, not what a route needs.
- `kind` is `operator` when `sub` starts `user_`, otherwise `machine`. This is
  the one place that knows Clerk's `sub` conventions — st-gateway stops knowing
  them, and so does automation-service's knob-class fence, which keys on `kind`
  rather than on the presence of a header.
- Wrong or missing caller secret: `401`. That `401` is about *us*, never about
  the end user's token, and a calling service must not relay it as one.

Verification inside the center is what every service does today, moved:
`golang-jwt` stays, RS256 pinned, `exp` and `nbf` with a small leeway,
`CLERK_ISSUER` checked when configured. It accepts Clerk JWTs only — operator
sessions and automation-service's M2M token
([decision 19](#19-automation-service-authenticates-its-own-agentfleet-service-calls-with-a-clerk-m2m-token)).
The vault's shared secret and ai-service's `X-Service-Secret`
([decision 11](#11-ai-service-authenticates-with-a-shared-secret-not-a-clerk-identity))
are untouched by this work.

*Note, 2026-09-29: that last claim no longer holds. Step 8 of meta#80 deletes
`AI_SERVICE_SECRET` from automation-service, and ai-service moves to a Clerk M2M
token fenced by `kind === "machine"` (meta#59); see the note under decision 11.
The vault's shared secret is still untouched.*

*Dated 2026-09-30: the fence is gone, the routes check scope only; see
[decision 22](#22-auth-service-mints-every-machine-token).*

**`azp` is deliberately not checked** (owner's decision, 2026-09-20). See *Not
in this epic* for the reasoning and for what would reopen it.

#### What a calling service does

One **global** middleware per service — not a per-route decoration — and
**default-deny on mutating methods**: a route on a mutating method that
declares no scope is refused. Scopes are declared at the route.

Rows are evaluated in this order, and the first one is first for a reason:

| Situation | Answer |
|---|---|
| Route on a mutating method declaring no scope | `500 this route declares no required scope`. **Before the header is looked at**, so the answer is the same with a valid token, a bad one, and none at all. **No call to the center.** |
| No `Authorization` header, public `GET`, `HEAD` or `OPTIONS` | proceed as a visitor. **No call to the center.** |
| No `Authorization` header, guarded route | `401 a bearer token is required` |
| Header present, `active: false` | `401 invalid or expired session`, on every method. A bad credential is **never** downgraded to visitor. |
| Active, required scope missing | `403 this action requires a scope this session does not carry` — generic, and the scope is **not** named |
| Center unreachable, times out, answers non-2xx or malformed, or rejects our secret | `503 the authentication service could not process this request` |

Every body uses the `{"error":{"message":…}}` envelope.

**The first row was added during step 1** (owner's decision, 2026-09-20); the
epic's own table had five rows and left the status of a scopeless mutating
route unstated. It is a **`500`, not a `403`**, because it reports *our* defect
and not the caller's: a `403` says "your session lacks a permission", which is
never true here and is unfixable by whoever reads it, and automation-service
maps a `403` to a terminal `credentials` verdict — so it would abandon a target
and send the operator to check Clerk scopes for a bug in our own routing table.
Evaluating it before the header is what makes the answer honest: the credential
a caller did or did not bring says nothing about a route that declares nothing.

**"Mutating" means anything but `GET`, `HEAD` and `OPTIONS`** (owner's
delegate, 2026-09-21). The row above originally read "non-`GET`", which swept
in the other two safe methods of RFC 9110 §9.2.1. `HEAD` is the *same route* as
`GET` — Express dispatches it to the `GET` handler, so a requirement declared
for `GET /x` governs `HEAD /x` and an adapter must resolve it that way — and
`OPTIONS` with no declared requirement proceeds as `none`, because a CORS
preflight carries no `Authorization` header at all and a `500` there breaks
every cross-origin call from the dashboard. Exempting `HEAD` from default-deny
does **not** exempt it from a requirement the route did declare: `HEAD` on a
guarded route with no credential is the same `401` as `GET`, or the exemption
becomes a credential-free read of a guarded route's headers. Method comparison
is case-insensitive; scope comparison is exact-match and case-sensitive.
[`fixtures/introspection.json`](../../fixtures/introspection.json) is at
`version` **2** for this: eleven added calling-service cases and one added
gateway case — thirty-five and ten, forty-five in all — with no existing case
changed or removed. Version **3** (2026-09-25,
[meta#87](https://github.com/V-M-Pioneer-Trading/meta/issues/87)) later added
three cases in which the center's active answer omits `scope`, which a client
reads as no scopes. What the fixture cannot reach is how an adapter *binds* a
requirement to a route: it hands `route.requires` over already resolved, so
prefix-mounted routers, trailing slashes, case-variant paths, parameterised
paths and `app.all` handlers answering `OPTIONS` are the adapter's own
obligation to test. In particular **"undeclared" is not `"none"`** — `"none"`
is a route that *declared* no credential is needed, and a route an adapter
could find no declaration for must fail closed and loudly, never fall back to
`"none"`. auth-service's vendored copy
pins version 1 at meta `358231f` and is re-vendored at **step 11** of the epic;
it stays valid because versions 2 and 3 only add cases a *client* answers.

The `401` and `403` sentences are the ones four services already answer with;
they are preserved byte for byte, and automation-service's scope-naming `403`
converges on the generic one as it migrates. The `500` and `503` sentences are
new. The `503` deliberately says *could not process* rather than anything about
answering, because it covers a center that did answer — with a `500`, with an
unparseable body, or with a `401` about our own caller secret — as well as one
that did not; and it must not collide with st-gateway's `SpaceTraders
credential not configured`, the one `503` sentence automation-service's
classifier reads to mean an operator has to act.

Every string lives in
[`fixtures/introspection.json`](../../fixtures/introspection.json) — the same
vendored-fixture pattern as
[upstream-errors.md](upstream-errors.md), and for the same reason: three
languages cannot be held to a prose specification.

- **Client timeout 1 s, no retries.** A retry against a center that is down
  doubles the latency of every failing request and changes nothing.
- **No numeric error code.** `upstream-errors.md` excludes one on purpose and
  this follows it. automation-service's failure classifier
  ([automation-service#21](https://github.com/V-M-Pioneer-Trading/automation-service/issues/21))
  must map this `503` to *upstream unavailable*, so an auth outage never spends
  a target's retry budget.
- The middleware hands `{sub, kind, scopes}` to handlers. navigation-service
  needs it for [decision 3](#3-live-anonymous-reads-are-allowed-where-a-visitor-cannot-expand-them)'s
  live-fetch rule, automation-service for `detail.actor` and for the knob-class
  fence.
- **st-gateway calls the center too, to pick its lane, and never rejects.**
  Anything other than an active `operator` is `background` — including a center
  that does not answer. Its policy is a separate, clearly marked group in the
  fixture, because a gateway that fails closed would take the public read
  surface down with the center.
- **The vault's own two routes** (`agent-token`, `register`, scope
  `agent:reset`) call the same verification function **in-process**. One
  verification code path; auth-service never makes an HTTP call to itself.

#### Where the client code lives

- **One TS package** in its own repository, consumed **as a GitHub release
  tarball** by fleet-service, automation-service, st-gateway, agent-service and ai-service (still on the pre-rename introspection-client 1.2.0).
  No registry: GitHub
  Packages demands a token even for public packages, which breaks the Docker
  builds. Built output is never committed: `dist/` is ignored, and `prepack`
  builds it into the tarball.
- **Java: a copy per service, no package** (navigation-service, and
  market-service since meta#479). Its client is a copy of navigation-service's
  rather than a shared package, and the fixture binds both.
- **[`fixtures/introspection.json`](../../fixtures/introspection.json) binds
  both.** Service suites stop signing tokens and stand up a stub center
  instead. Ephemeral keypairs remain only in auth-service's own tests, which is
  the only place a real signature is still checked.

#### Infrastructure posture

**Single process, single port, no new container.** Introspection is one more
route on the listener auth-service already has.

- **An accepted, temporary security downgrade (owner's decision, 2026-09-20).**
  Publishing auth-service's only port to the host makes `GET /auth/v1/token`
  network-reachable by the four host-network services. Until now it has been
  unreachable *and* secret-guarded; it becomes secret-guarded **only** — the
  posture [decision 9](#9-auth-service-is-isolated-by-network-secret-and-firewall--not-by-one-of-them)
  explicitly rejected. A second listener port would have avoided it and was
  declined as not worth building for an interim state.
- **It ends when the vault moves into st-gateway**, which deletes the token
  route altogether (see *Not in this epic*). **If that move slips, the
  downgrade persists** — it has no other exit, and nothing expires it.
- What keeps it small: **no container other than st-gateway holds the vault
  secret** — auth-service excepted, since it is the side that checks it. The
  rule is about containers, not about Terraform: `agent-service/main.tf`
  already fetches `AUTH_SERVICE_SHARED_SECRET` today, because that stack is
  where st-gateway is deployed from. What must never happen is a *third*
  container receiving it. That is exactly what makes the **separate
  introspection secret load-bearing rather than a nicety** — one secret for
  both purposes would hand every service the key to the route that returns the
  game token, and the downgrade would stop being small.
- The firewall change is **additive only**: one `RETURN` for
  `-p tcp --dport <port>` in `authnet-out-guard`, before the `DROP`. The August
  outages recorded in decision 9 came from an over-broad `DROP`; a permitting
  rule cannot break an existing flow. `auth-service-authnet-guard` is not
  touched — st-gateway reaches the center over bridge DNS and that chain
  already returns for `authnet` sources.
- Consumers gain `AUTH_INTROSPECTION_URL` and `AUTH_INTROSPECTION_SECRET`, and
  **lose `CLERK_JWT_KEY` / `CLERK_ISSUER`** as each one migrates.
  `terraform apply` is manual and comes **first**: a migrated image deployed
  before its stack has the new variables crash-loops, which is precisely the
  2026-08-22 outage recorded in
  [Increment 2 — shipped](#increment-2--shipped).

#### Rejected, and what is deliberately not decided here

Rejected: **keeping decision 4** and paying down the drift with a shared test
fixture per language. That is what `upstream-errors.md` does for the gateway
clients, and it is the right shape for a *contract* between components that
must each decide something. Verification is not that — every service is
computing the same answer from the same key, and the only reason there are six
copies is that there are six repositories.

Rejected: **a per-request call to Clerk.** `verifySession()` is deprecated, and
a vendor on the hot path contradicts the standing rule that the deterministic
core survives third-party outages. The center verifies offline, exactly as
decision 10 requires; what moves is *where*, not *how*.

Rejected: **a fallback to local verification in a migrated service.** A second
verification path that answers when the first cannot is the thing decision 10
forbids, and it would be enabled precisely when the center's answer matters
most. Rollback is redeploying the previous image tag.

**Not in this epic** — recorded so each is a decision rather than an omission:

- **Moving the credential vault into st-gateway**, so the game token lives only
  where it is used. Agreed in principle. It ends the temporary isolation
  downgrade above, and removes the token route, the vault secret, both iptables
  chains and the poll/fetch cycle. It is a **separate feature after this one**:
  it ports everything in the vault except the Clerk verifier — about 930 lines
  of Go, measured 2026-09-20 (1,114 non-test lines, less `api/auth.go`'s 180),
  of which the reset-recovery path proper (poller, SpaceTraders client, state
  machine, credential store) is about 540 — and
  [decision 10](#10-verification-is-networkless-and-local-development-uses-its-own-keypair)
  already records that path as unexercisable locally. Mixing it with a
  brand-new hot-path dependency would make a production failure
  unattributable.
  *Dated 2026-10-03: still deferred. After
  [decision 23](#23-agent-service-and-auth-service-move-from-go-to-typescript)
  ports the vault to TypeScript in place, this move would be TS→TS; the Go
  line counts describe the code that port replaces.*
- **The [meta#58](https://github.com/V-M-Pioneer-Trading/meta/issues/58)
  follow-up.** Once the host is on bridges and the vault has moved, a proxy
  doing `forward_auth` with identity headers could delete the per-language
  clients entirely. That needs each service reachable *only* from the proxy —
  **a shared `stnet` bridge alone does not give that**, because any sibling
  container on it could forge the identity headers, which is strictly worse
  than the token it replaces. Record it on #58; do not build it.
- **`clerk-sdk-go` inside the center.** Its issuer check is satisfiable (the
  dev minter can emit a Clerk-shaped `iss`), so decision 10 is not the
  obstacle. The unknown is whether `jwt.Verify` accepts the M2M JWT that drives
  the autopilot, which only a live token can answer. Moot since
  [decision 23](#23-agent-service-and-auth-service-move-from-go-to-typescript):
  the center verifies with `jose`, and there is no Go verifier left to swap.
- **Checking `azp`.** Not required by any JWT specification; it is an OIDC
  claim that Clerk's manual-verification guide lists as a step. Its purpose is
  CSRF protection when the token travels in a **cookie**. Here it travels only
  in `Authorization`, which a browser never attaches by itself. What remains is
  phishing — a foreign site using our public Clerk key, getting the operator to
  sign in, and replaying the token — which is plausible only because production
  still runs on a Clerk **development** instance, accepting any origin; a
  production instance restricts origins itself. The check would also add a new
  way to fail closed, since a wrong origin list locks the operator out.
  **Reopen if** a token ever travels in a cookie, or a second frontend shares
  this Clerk instance. Moving to a production Clerk instance closes the rest
  without code.
- **ai-service moving to a Clerk M2M token**
  ([meta#59](https://github.com/V-M-Pioneer-Trading/meta/issues/59)). Decided
  as [decision 22](#22-auth-service-mints-every-machine-token).

### 22. auth-service mints every machine token

*Status: **decided 2026-09-30; not shipped.** Today automation-service mints
its own Clerk M2M token exactly as
[decision 19](#19-automation-service-authenticates-its-own-agentfleet-service-calls-with-a-clerk-m2m-token)
describes, and ai-service sends no credential at all. The rollout is tracked in
[meta#59](https://github.com/V-M-Pioneer-Trading/meta/issues/59). Every
sentence below says what will be true, never what is.*

*Dated 2026-10-01: shipped. auth-service mints for both callers from Clerk
Machines (auth-service#11, infrastructure#100); automation-service holds no Clerk key and fetches
its token at startup (automation-service#32), proven by a shadow run with 1185
introspections and no rejection; its own Machine key parameter is destroyed
and the key rotated (infrastructure#101); the three routes take
`events:write` and `planner:advise` (automation-service#34), the knob editor
gates on `planner:advise` (command-interface#30), and ai-service presents its
token (ai-service#3), though ai-service itself is still undeployed
([meta#53](https://github.com/V-M-Pioneer-Trading/meta/issues/53)). The
24-hour lifetime is confirmed on real Clerk tokens. One correction to the
rollout as written: re-applying auth-service with a rotated key changes only
the parameter and restarts nothing, so step 3 re-runs its bootstrap explicitly
(infrastructure README). Read the rest as a description.*

Decision 19 left minting "a caller's concern": each headless service holds a
Clerk Machine Secret Key, calls `POST /m2m_tokens` itself, and caches the
result. That was one service. ai-service is the second, and the moment there
are two the choice is between copying `m2mToken.ts`, publishing it as a
package, or moving it. **It moves.** auth-service is the one process that
already holds Clerk material (decision 21 made it the sole verifier), and it
is the one place a Clerk secret key is allowed to live: after
[meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80) step 10 the
only Clerk material outside auth-service is automation-service's Machine key,
and this decision removes it.

**The shape.**

- **One Clerk Machine per caller**, `automation-service` and `ai-service`.
  auth-service holds every Machine Secret Key. A token's `sub` therefore still
  names the caller, so audit rows differ and one Machine can be disabled
  without touching the other. A single shared Machine minting with a
  `svc` claim was declined for exactly that loss. "Disabled" means **no new
  mints**: the center verifies a JWT offline against the instance key and
  never asks Clerk whether a Machine still exists, so a token already issued
  stays valid until its `exp`. The same holds for removing a scope from the
  table below and for rotating a caller secret. The only immediate kill
  switch is rotating the Clerk instance signing key, which also signs the
  operator out. With the lifetime chosen below that is a window of up to a
  day, accepted, because a token never leaves the host after it arrives:
  st-gateway builds upstream headers fresh and forwards a caller's
  `Authorization` only on `POST /register`, which only auth-service calls.
- **A caller proves who it is with a per-caller secret**, one SSM parameter
  each, sent as `X-M2M-Caller-Secret` to `POST /auth/v1/m2m-token`. The
  header is new on purpose: `X-Service-Secret` was ai-service's retired
  shared secret to automation-service, and reusing the name would make the
  three places this document says it "is going away" false. The secret alone
  identifies the caller; there is no `caller` field in the body to forge, and
  the comparison is constant-time, as introspection's already is. Reusing
  the introspection secret was declined because every verifier would then be
  able to mint, and one secret for all callers was declined because any
  caller could then mint as any other. auth-service refuses to start if a
  caller secret equals the vault secret, the introspection secret, or
  another caller's secret, the same rule it already applies to its two
  existing secrets. A caller whose secret is unset or empty is **disabled**:
  its requests get `401`, an empty header never matches it, and the rest of
  the service (vault, introspection) is unaffected, so provisioning
  ai-service's secret before ai-service exists costs nothing and forgetting
  it takes nothing else down.
- **Scopes are a fixed table inside auth-service**, keyed by caller:
  `automation-service` gets `fleet:control`; `ai-service` gets `events:write
  planner:advise`. A caller requests nothing. Changing what a machine may do
  is an auth-service pull request, which is where that review belongs.
  `events:write` and `planner:advise` are the fourth and fifth scopes after
  [decision 20](#20-universerefresh-a-third-scope-for-spending-the-rate-budget-without-moving-the-fleet);
  they exist so that a leaked ai-service token can post `ai_` events and
  advise the planner, and cannot arm, pause, abort or move a ship.
  automation-service's `POST /events` requires `events:write`;
  `POST /planner/replan` and `PUT /planner/knobs/:name` require
  `planner:advise`; a machine caller stays fenced to `policy` knobs by `kind`
  exactly as before. **One literal per route, as decision 20 requires**:
  `fleet:control` does not imply either new scope, there is no "either
  scope" rule at the route (*one exception since 2026-12-31, meta#589, see decision 20*), and `requireScope` in every client keeps taking
  one string (*since 2026-12-31 the two Java copies take a list, for that one route*). The operator keeps using the planner routes by carrying the
  new scopes in Clerk `public_metadata`, the manual step decision 20 already
  established for `universe:refresh`, and the dev keypair's default token
  gains them so local development needs no change. automation-service's
  suites stub the center with `fleet:control` and assert it on exactly these
  routes (`auth.test.ts`, `introspectionWiring.test.ts`, `knobClasses.test.ts`),
  so step 4 updates them. **`planner:advise` on a human session is wider than
  on a machine**: the `policy`-only fence keys on `kind`, so an operator
  holding it may retune `model` and `alert` knobs. Accepted while the one
  operator also holds `fleet:control`; a narrower analyst account must not be
  given `planner:advise` without revisiting the fence. `POST /events`
  is machine-only in practice; nothing human writes `ai_` events. The routes
  check scope only; `kind` remains an audit field and the knob fence, not a
  second gate, which retires the 2026-09-29 note under decision 11.
- **Tokens live 24 hours** (`seconds_until_expiration`, to be confirmed
  against a live token before the first production mint, since decision 19
  validated only the default hour). At $0.001 per mint and a refresh at half
  the lifetime this is two mints per caller per day.
- **Both sides cache, and both use the same refresh point**: `iat + (exp -
  iat) / 2`, read from the token itself, so the center and a caller agree
  without sharing a clock. auth-service keeps one token per caller in memory
  and serves it again until that point, then mints on the next request. A
  mint is **detached and single-flight**: it runs under its own 10 s
  timeout, not the request's, so a caller giving up after 1 s does not
  cancel it, a retry joins it, and a token that arrives after the caller
  left is still cached. Failed attempts are spaced at least 10 s apart per
  caller so a Clerk outage does not turn every scheduler tick into a Clerk
  call. If a mint fails and the cached token has not expired, the cached
  token is served; only with nothing valid in hand does the center answer
  `503`. Clerk billing is thus bounded by auth-service alone whatever a
  caller does. Each caller also caches, refreshes at the same point, prefers
  a stale-but-unexpired token over a failed refresh, and **fetches its first
  token at startup**: a `401` is a configuration error and exits the process
  loudly; any other failure (`503`, timeout, connection refused) is logged
  and the caller starts anyway, fetching lazily on first use, so a host reboot
  during a Clerk outage, or a caller starting before auth-service listens,
  does not crash-loop it. Nothing is persisted.
- **One trust anchor per process, chosen globally.** In production every
  enabled caller has a Machine Secret Key, and auth-service calls
  `POST https://api.clerk.com/v1/m2m_tokens`. Locally `DEV_M2M_SIGNING_KEY_FILE`
  points at the committed dev private key (decision 10) and auth-service signs
  the same JWT itself, `sub` set to `mch_local_<caller>`, so callers have one
  code path everywhere and automation-service's local signing source is
  deleted. The selector is global: an enabled caller without a Machine key
  when no dev key is set, or a dev key set alongside any Machine key, is a
  startup error. A production process can never fall back to the dev key for
  one caller, and never quietly serve `503` for a missing key.
- **This is auth-service's first outbound call to the internet.** Until now
  its only outbound call was to st-gateway on `authnet`; decision 21 kept
  verification offline on purpose. Minting reaches `api.clerk.com`, so the
  vault container now depends on egress and on `authnet`'s DNS, the same DNS
  that broke silently on 2026-08-23 while `/health` stayed green. It is a
  background dependency, not a per-request one: with 24 h tokens and both
  caches, Clerk being unreachable costs nothing for up to half a day. Decision
  9's invariant that `GET /auth/v1/token` never gets a Caddy route at any
  method now covers `POST /auth/v1/m2m-token` too; the Caddyfile routes exact
  paths, so nothing exposes it today, and the guard is the secret plus that
  invariant.
- **The caller side is thirty lines** and lives in the shared TypeScript
  package as `createCentralM2MTokenSource({url, secret})`: call the endpoint,
  cache, refresh at the shared point, fall back to the stale token, retry
  once after a timeout, because the first mint after an auth-service
  restart is the one slow answer and the retry joins it; never retry a `503`
  (the center's 10 s spacing makes that another `503` by design) or a `401`. The
  package's name now undersells it; renaming it to `clerk-client` is
  [ts-introspection-client#8](https://github.com/V-M-Pioneer-Trading/ts-introspection-client/issues/8),
  not part of this change. Done 2026-10-01: the repository is
  [clerk-client](https://github.com/V-M-Pioneer-Trading/clerk-client) and the
  package `@v-m-pioneer-trading/clerk-client` 2.0.0, same API; references to
  `ts-introspection-client` elsewhere in this document are historical and its
  links redirect.
- **The contract** for the endpoint is written next to the introspection one
  in [token-introspection.md](token-introspection.md#minting-a-machine-token).
  It is not fixture-bound: two callers, one client, and the center's own
  tests cover it.

**What this supersedes.** Decision 19's "minting stays a caller's concern"
and its `CLERK_M2M_SECRET_KEY` in automation-service; decision 11 in full,
since ai-service now authenticates with a Clerk identity; and decision 21's
one sentence that ai-service is fenced by `kind`. The mint route is bare,
never behind Caddy, reached at `localhost:3005` by host-network services
exactly as introspection is. ai-service deploys onto the same host with
`--network host` ([meta#53](https://github.com/V-M-Pioneer-Trading/meta/issues/53));
anything else would reopen decision 9.

**Rollout**, additive, so that automation-service is never without a
working token; tracked in
[meta#59](https://github.com/V-M-Pioneer-Trading/meta/issues/59). The lesson
is meta#80's: new plumbing lands first, the old is removed only once the new
is proven live.

1. **Center.** auth-service gains the endpoint and is deployed. Its stack
   gains two Machine keys and two caller secrets. The `automation-service`
   Machine key is **copied** into the new parameter, not rotated yet: the
   running automation-service still mints with it, and rotating now would
   stop the autopilot within an hour. The automation-service stack **adds**
   `AUTH_M2M_TOKEN_URL` and `AUTH_M2M_CALLER_SECRET` and **keeps**
   `CLERK_M2M_SECRET_KEY`, because automation-service's CI redeploys by
   re-running the current bootstrap document, so the image and the document
   must each work with the other's state.
2. **First caller.** The client in the package; automation-service migrated
   to it, reading `AUTH_M2M_*` and ignoring `CLERK_M2M_SECRET_KEY`; deployed;
   proven with a short shadow run, the only production exercise of the M2M
   path.
3. **Remove the old key.** The automation-service stack drops
   `CLERK_M2M_SECRET_KEY`, its parameter and its grant, then the
   `automation-service` Machine key is rotated and the auth-service stack
   re-applied with the new value. Rotating last also retires the copy that
   passed through a terminal and the old parameter's versions in state.
4. **Scopes and ai-service.** The two new scopes on the automation routes,
   the operator's `public_metadata` and the dev token defaults updated
   first; ai-service's client wired. Deploying ai-service itself stays
   meta#53.

### 23. agent-service and auth-service move from Go to TypeScript

*Status: **decided 2026-10-03; shipped 2026-10-05.** Both services are
TypeScript today, with no Go left in either. The rollout is
[meta#103](https://github.com/V-M-Pioneer-Trading/meta/issues/103); check its
checkboxes before believing any sentence below describes what runs.*

**agent-service and auth-service are rewritten in TypeScript, in place, one
after the other, with strict 1:1 behaviour.** Every other backend that is not
navigation-service — fleet-service, automation-service, st-gateway, ai-service
— is already TypeScript. This **supersedes the language choice** in
[New repository: `auth-service`](#new-repository-auth-service), which picked
Go because a small dependency tree is a security argument for a service that
holds a credential. That argument is accepted rather than refuted; see
*Accepted costs*. SQLite stays.

#### Why

- **One language across the backend.** Two Go services among four TS ones
  means two toolchains, two test stacks, and two places where a fix has to be
  ported by hand. A TS agent-service uses clerk-client's `guard` and
  `secured()` like fleet-service does, and its hand-written Go introspection
  client in `src/introspection` goes away.
- **Easier to develop and maintain** for the one person who does both, and for
  the agents that implement most of the code.
- **A side effect, not the reason: native OpenAPI 3.** tsoa emits OpenAPI 3,
  so agent-service stops needing the Swagger 2.0 converter in meta's
  `openapi-sync` workflow, and the swag v2 trial
  ([agent-service#33](https://github.com/V-M-Pioneer-Trading/agent-service/pull/33))
  is superseded. auth-service gets a spec for the first time.

#### Accepted costs

- **The npm dependency surface, in the one service where it is a security
  argument.** It is accepted with mitigations rather than avoided:
  - auth-service: a committed allowlist of direct dependencies, and a CI check
    that **fails when `package-lock.json` gains any package that is not in a
    committed transitive snapshot**. A new transitive dependency is therefore
    a visible diff in a reviewed pull request, never a silent arrival.
  - agent-service: the direct-dependency allowlist and `npm audit`.
  - Both: `npm ci --ignore-scripts`, `npm audit --audit-level=high` in CI,
    Dependabot, and a distroless runtime image
    (`gcr.io/distroless/nodejs24-debian12`) with no shell and no package
    manager, the same posture auth-service's Go image has.
- **A rewrite of working security code.** Introspection, JWT verification, the
  vault and M2M minting are ported, not redesigned, and only after
  agent-service has proven the method. The proof is a contract suite (below),
  and an Opus implementer and an Opus reviewer on each of those pieces.
- **Small, named deviations from byte-for-byte parity**, listed under *Parity*.
  Each was the owner's call on 2026-10-03.

#### Parity

**Strict 1:1**: the same routes, status codes, relevant headers, env vars,
container names and SSM bootstrap. Any behaviour change is a separate issue
filed after cutover, never part of a port PR. Schemas do not change, so a
rollback reads the same database.

What "the same" means: the same status; the same relevant headers (CORS,
`Cache-Control`, `Content-Type`); JSON **semantically** equal after parse —
`null` is not a missing key and a number is not a string — while byte
formatting may differ.

**The proof is black-box.** Each repository gets an HTTP contract suite under
`contract/` (`node --test`, run against the built image with stubbed
neighbours) that is green against the Go image first:
[agent-service#34](https://github.com/V-M-Pioneer-Trading/agent-service/pull/34)
and [auth-service#12](https://github.com/V-M-Pioneer-Trading/auth-service/pull/12).
The TS image must pass the same suite **unchanged**. Once merged, `contract`
becomes a required check.

Accepted deviations (owner, 2026-10-03):

1. **Go's `encoding/json` decoder wording** inside `400` and `502` bodies is
   not reproduced; the status, content type, envelope and stable prefix are.
   Go `net/http`'s fixed texts, such as `404 page not found`, **are**
   reproduced.
2. **agent-service's Swagger UI** keeps its path, `/api/agent/swagger/`, but
   not http-swagger's redirect and `HEAD` quirks. gorilla/mux's artefacts —
   the bare `405` outside the service prefix, `301` path cleaning — **are**
   reproduced.
3. **auth-service**: a port may add `Cache-Control: no-store` to the
   successful `GET /auth/v1/token` answer, and rejects a JWT with an unknown
   `crit` header, which Go accepts and nothing pins. `GET /auth/v1/token`'s
   secret is compared in constant time, as introspection and minting already
   are; the timing is not observable and the status stays `403`.

#### The shape

- **Order: agent-service first; auth-service only after agent-service is cut
  over and stable.** The service with no credential in it proves the method,
  the stack and the cutover before the vault is touched.
- **In place, in the existing repositories.** During the port the TS code
  lives on `main` in a `ts/` subfolder next to the Go code; CI builds and tests
  both; the deploy keeps building Go. The cutover PR moves `ts/` to the root,
  switches the Dockerfile and deletes Go.
- **Stack**: Node 24; Express and tsoa with the spec committed and a CI drift
  check, as fleet-service does it; Jest and supertest for unit tests;
  clerk-client's strict compiler flags (`noUncheckedIndexedAccess`,
  `exactOptionalPropertyTypes` and the rest of that set).
  - agent-service: MySQL through `mysql2`, raw SQL, with the inline idempotent
    DDL ported as it is; authentication through clerk-client's `guard` and
    `secured()`; `gateway-errors.json` gains a TS consumer; Swagger UI through
    `swagger-ui-express` from the committed `openapi.json`. Its spec will pass
    through meta's sync once
    [meta#26](https://github.com/V-M-Pioneer-Trading/meta/issues/26) wires it,
    without the converter step, which stays in the workflow.
  - auth-service: SQLite through the built-in `node:sqlite`, so no native
    addon. Its stability index in Node 24 is 1.2, *release candidate*, since
    v24.15.0 (experimental before that, so the image pins at least 24.15);
    accepted; Clerk JWT verification through `jose`; the server-side
    introspection fixture test ported as it is. It joins meta's openapi sync
    (overlapping [meta#102](https://github.com/V-M-Pioneer-Trading/meta/issues/102)).
- **The vault stays in auth-service and is ported 1:1.** Moving it into
  st-gateway remains deferred exactly as recorded under decision 21 and in
  [Deferred, and tracked](#deferred-and-tracked), and remains the only exit
  from decision 21's isolation downgrade. After this decision that move is
  TS→TS.
- **Rollback is an image tag.** The SSM bootstrap documents take an
  `imageTag` parameter
  ([infrastructure#102](https://github.com/V-M-Pioneer-Trading/infrastructure/pull/102))
  that redeploys a previous image by `sha-<40hex>`. Go source is deleted in
  the cutover PR; the last Go image is what a rollback runs. **A rollback is
  not sticky**: the next merge to `main` or the next `terraform apply` of the
  stack redeploys `:latest`. A rollback to Go must therefore be followed by a
  revert PR on `main` before anything else merges there.
- **Cutover is probe-gated, for each service.** CI builds no image for a pull
  request's tip, so the cutover runs like this:
  1. push a `v*` tag (for example `v2.0.0-rc.1`) on the cutover PR's tip;
     `container.yml` runs its tests and pushes `sha-<tip>`, and its
     tip-of-main check stops it from tagging `:latest` or deploying;
  2. deploy that image with `aws ssm send-command` and `imageTag=sha-<tip>`;
  3. **merge freeze** on that repository while the probes run, because any
     merge to `main` redeploys `:latest`;
  4. run the probe script, which the cutover PR commits under the service
     repository's `scripts/`, in the manner of decision 22's production
     probes (recorded on
     [meta#59](https://github.com/V-M-Pioneer-Trading/meta/issues/59#issuecomment-5919932669));
  5. probes green, merge: `:latest` is then the same code.

  The same probe list applies to each cutover, agent-service's and
  auth-service's: command-interface's reads, automation-service's
  `fleet:control` writes, fleet-service's delivery `POST`, every
  introspection caller, st-gateway's token fetch, both M2M callers, and one
  healthy automation cycle. The repositories are public, so probe output
  records status codes and claim names only, never a token, a bearer or a
  body from `GET /auth/v1/token` or `POST /auth/v1/m2m-token`.
- **Who implements**: Sonnet for the well-specified pieces; Opus for
  auth-service's security code (introspection and JWT, the vault, M2M
  minting); a fresh Opus reviewer on every PR.

#### Rejected

- **Keeping auth-service in Go** and porting only agent-service, and **a
  separate vault process**, porting both but splitting the vault into its own
  tiny process. These were the other two answers to the dependency argument;
  the owner chose the third, accepting the npm risk with the mitigations above
  (owner's decision, 2026-10-03). Keeping Go keeps a second language for
  exactly the service that is hardest to change safely; a separate vault
  process adds a process, a port and a secret for an interim state, when the
  vault's real destination is st-gateway, which stays deferred.
- **An ORM**, for either service. The schemas are small and fixed by the Go
  code; raw SQL ports the DDL and queries as they are and keeps the rollback
  guarantee checkable.
- **`better-sqlite3`.** A native addon is a build toolchain in the image stage
  and a compiled artefact in the dependency tree; `node:sqlite` is built in.
- **Plain `node:http`** instead of Express. Fewer dependencies, but a second
  way of writing a service next to the four that use Express, and no tsoa,
  clerk-client adapter or spec.
- **Byte-identical parity.** Reproducing Go's decoder messages and
  http-swagger's redirects would mean imitating library internals nobody reads.
  Semantic parity plus the named deviations is what the contract suites pin.
- **A long-lived port branch.** It would drift from `main` for weeks and land
  as one unreviewable merge. The `ts/` folder on `main` keeps each piece small,
  reviewed and continuously tested against the contract suite.

**Not in this decision**, and tracked: Node 24 on the other backends
([meta#104](https://github.com/V-M-Pioneer-Trading/meta/issues/104)); ESLint
across the TS repositories
([meta#105](https://github.com/V-M-Pioneer-Trading/meta/issues/105)); making
`no-store` on `GET /auth/v1/token` official and any other behaviour cleanup,
each filed after its service's cutover.

## New repository: `auth-service`

**Go, SQLite.** Go because this service's job is holding a credential, and a
static binary with a small dependency tree against an npm tree is the one place
in this system where dependency surface is a security argument rather than a
taste one; agent-service already sets the precedent. SQLite because the state is
a handful of rows plus a registration history, navigation-service already
establishes the pattern, and the alternative considered — SSM — is readable by
every container on the host.

*Dated 2026-10-03: the language choice is superseded by
[decision 23](#23-agent-service-and-auth-service-move-from-go-to-typescript).
auth-service is ported to TypeScript 1:1, after agent-service. The dependency
argument above is accepted as a cost rather than refuted: a committed
transitive-dependency snapshot checked in CI, `npm ci --ignore-scripts`,
`npm audit`, Dependabot and a distroless image take its place. SQLite stays,
for the reasons given, now through the built-in `node:sqlite`. The paragraph
above is kept as written.*

| Route | Reachable from | Auth | Purpose |
|---|---|---|---|
| `GET /auth/v1/token` | `authnet` only, no Caddy route | shared secret | st-gateway fetches the agent token |
| `GET /auth/v1/status` | public | none | state machine; never returns a token |
| `POST /auth/v1/agent-token` | public | Clerk `agent:reset` scope | **Restore Token** — accept a regenerated agent token for the existing agent |
| `POST /auth/v1/register` | public | Clerk `agent:reset` scope | **Reset Agent** — mint a new agent with the account token |
| `GET /health` | public | none | liveness |

`status` returns the state (`HEALTHY`, `WIPE_IMMINENT`, `APP_TOKEN_EXPIRED`,
`UNCONFIGURED`), the agent symbol, the stored `resetDate` and the next predicted
reset. It never returns a token in any state.

**Restore Token and the internal fetch deliberately do not share a path.** The
obvious spelling would have been `GET` and `POST` on `/auth/v1/token`,
distinguished by method — but then a single mistake in Caddy's method matcher
publishes the route that hands out the agent token. Different paths make that
failure impossible rather than unlikely: `/auth/v1/token` has no Caddy route at
any method, and `/auth/v1/agent-token` is write-only.

`POST /auth/v1/agent-token` exists because SpaceTraders offers no way to renew an
agent token through the API — `POST /register` is the only `AccountToken`
operation, and it creates a *new* agent. When a token dies without a wipe, the
only non-destructive recovery is a human regenerating one on the account
dashboard. Without this route `APP_TOKEN_EXPIRED` would be a state with no exit
that does not cost the fleet.

## Build order

The ordering constraint is not cosmetic. navigation-service, agent-service and
fleet-service are currently protected *by accident*: they demand a game token,
and only the operator has one. Decision 5 removes that accidental gate. **If
injection ships before Clerk verification lands on those three, they are open to
the internet with a valid token behind them** — a worse hole than the one being
fixed.

1. **Close the live hole.** ✅ Shipped 2026-08-21 — Clerk tenant (sign-up
   **restricted**, Google-only, session token customised to emit `scope` from
   `public_metadata`), verification in automation-service, its mutating routes
   gated, and `VITE_CLERK_PUBLISHABLE_KEY` injected at build time in
   command-interface's workflow — a publishable key is public, so this is
   configuration rather than secret handling. See
   [Increment 1 — shipped](#increment-1--shipped) for what landed and what
   didn't: **the shell inversion did not ship with this step** and carries
   into step 2 below.
2. **Gate the other three, and open the map.** ✅ Shipped 2026-08-22 for
   agent-service and fleet-service; **navigation-service was mis-marked** — it
   received only the header move ([navigation-service#13](https://github.com/V-M-Pioneer-Trading/navigation-service/pull/13)),
   never the JWT verification, and once injection landed its refresh routes were
   open to any non-blank string. Closed 2026-09-05 with decision 20. As
   originally written: verification in navigation-service, agent-service and fleet-service,
   carrying the SpaceTraders token in `X-SpaceTraders-Token` per decision 18
   rather than `Authorization`; navigation's cache-only anonymous waypoints;
   **and the shell inversion carried over from step 1** — `App.jsx` no longer
   gating the dashboard on the pasted token. All three matter together:
   gating the backend services on Clerk doesn't make the dashboard actually
   public while the frontend still walls it off first. Deliberately *before*
   injection, so these services are never ungated for a single deploy.
   **Agent-service's live reads stay behind an authenticated session** —
   decision 18 — until step 3 gives it a credential to serve anonymous
   callers with. See [Increment 2 — shipped](#increment-2--shipped) for what
   landed and the production-outage lesson from it.
3. **auth-service and injection.** st-gateway injecting and skipping `GET /`,
   pass-through deleted from four services, **priority derived from the verified
   identity rather than `X-Priority`** (decision 2 — this is what makes public
   live reads safe, so it ships *with* injection, not after), and ai-service's
   shared secret. ✅ Stages 1–4 shipped 2026-08-2x; **Stage 5 (pass-through
   deletion, callers forwarding the Clerk session) shipped 2026-09-05** — see
   decision 5's status.

   "The new service" is roughly ten discrete pieces, not one: GitHub repository,
   GHCR package, Terraform stack in `V-M-Pioneer-Trading/infrastructure`, CI
   workflow, SSM bootstrap document, **a persistent volume for the SQLite file**
   (navigation-service sets the pattern), Caddy route block, CloudFront behaviour
   for `/api/auth/v1/*` plus a short TTL on the public GETs, the `authnet`
   bridge, the two iptables chains (decision 9 — read the scoping warning there
   before touching them), and the shared secret created out of band with
   `aws ssm put-parameter`.
4. **Documentation.** ✅ Done — the *"No service stores a token"* claim in
   `architecture.md` is split per decision 6; the Caddy topology `operations.md`
   was missing is in its production-deployment section; and
   [autopilot-spec.md](autopilot-spec.md)'s account/agent token confusion is
   corrected in place, with a dated note saying what was changed rather than a
   silent rewrite of a frozen record.
5. **Central introspection.** ✅ Shipped 2026-09-29 — decided 2026-09-20, tracked
   as [meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80), which
   holds the eleven ordered steps and is the only place to read what has
   actually landed. auth-service gains `POST /auth/v1/introspect`; every other
   service replaces its local verifier with a call to it and a global
   default-deny middleware; `CLERK_JWT_KEY` leaves every stack but
   auth-service's. Per
   [decision 21](#21-one-verifier-every-service-asks-auth-service-what-a-token-carries),
   one service at a time, each soaked in production before the next, with no
   fallback to local verification in a migrated service. **The ordering
   constraint here is fleet-service before agent-service**: agent-service's
   `deliveries` route only starts requiring `fleet:control`
   ([meta#71](https://github.com/V-M-Pioneer-Trading/meta/issues/71)) once
   fleet-service forwards the caller's bearer on the call that reaches it, or
   contract delivery recording breaks. Infrastructure applies before every
   deploy, never after.

**stagehopper is an independent stream** — separate tenant, separate repository,
no shared code — and can land at any point.

## Deferred, and tracked

- [meta#58](https://github.com/V-M-Pioneer-Trading/meta/issues/58) — move the
  whole host off `--network host` onto user-defined bridges, converging
  production with `docker compose`, which already uses service-name DNS.
- [meta#59](https://github.com/V-M-Pioneer-Trading/meta/issues/59) — ai-service's
  Clerk M2M token, now [decision 22](#22-auth-service-mints-every-machine-token):
  auth-service mints every machine token. Shipped 2026-10-01.
- **Moving the credential vault into st-gateway**, so the game token lives only
  where it is used. Agreed in principle, deliberately **not** part of
  [meta#80](https://github.com/V-M-Pioneer-Trading/meta/issues/80): it ports
  everything in the vault except the Clerk verifier — about 930 of its 1,114
  non-test Go lines, of which the reset-recovery path proper is about 540 and
  cannot be exercised locally (decision 10's known gap) — and doing that
  alongside a new hot-path dependency would
  make a production failure unattributable. It is also the **only exit** from
  the isolation downgrade
  [decision 21](#21-one-verifier-every-service-asks-auth-service-what-a-token-carries)
  accepts — it deletes `GET /auth/v1/token`, the vault secret, both iptables
  chains and the poll/fetch cycle. If it slips, that downgrade persists.
  *Dated 2026-10-03: still deferred, and still the only exit.
  [Decision 23](#23-agent-service-and-auth-service-move-from-go-to-typescript)
  ports auth-service to TypeScript 1:1, vault included, and does not move it;
  once that ships, the move is TS→TS rather than Go→TS, and the line counts
  above are of the Go it replaces.*
- **Checking `azp`** — declined 2026-09-20, with named reopening conditions:
  **a token that travels in a cookie**, or **a second frontend sharing this
  Clerk instance**. Either makes the CSRF and phishing arguments in decision
  21 bite. Moving off the Clerk *development* instance closes the rest without
  code, since a production instance restricts origins itself.
- **Per-container IAM.** Every container reads the shared EC2 instance profile
  through IMDS, so SSM parameters are effectively host-wide. Fixing this properly
  needs ECS task roles or EKS IRSA — a different hosting model, not a
  configuration change.
- **`spacetraders-mcp-server` is deliberately out of scope, and will break.**
  It calls `PUT /planner/knobs/:name` and `POST /planner/replan` with no
  authentication — its client comment names the unauthenticated posture
  explicitly — so it stops working the moment increment 1 lands. It also holds
  `SPACETRADERS_API_TOKEN` and calls `api.spacetraders.io` **directly**, making
  it a fourth holder of the game token that bypasses st-gateway entirely and
  whose credential goes silently stale at every automatic re-registration. It is
  unused and outdated, so this is accepted rather than solved. Reviving it means
  giving it the same shared secret ai-service uses, and pointing it at
  st-gateway.
- **`spacetraders-mcp-server`'s generated client is stale.** Resolved by
  removal (2026-12-14): the generated client carried the pre-2.3
  `register({faction, symbol, email})` signature, but nothing imported it, so it
  was deleted along with its `generate:client` script. The server's
  hand-written client in `src/spacetraders-api.ts` has no register call.
  auth-service is written against the live spec.
- **Clerk production prerequisites have external lead time.** A production
  instance needs custom-domain CNAME records — propagation up to 48 hours — which
  belong in `mradomsky/infrastructure`'s Route53 config, and it cannot use
  Clerk's shared Google OAuth credentials, so each application needs its own
  Google Cloud OAuth client. stagehopper already has one (`GOOGLE_CLIENT_ID`) and
  should reuse it. Start both before the build order, not during it.
- **Rehearsing a wipe.** A `POST /auth/v1/simulate-wipe` was considered and
  declined; the reset path will first run for real during an actual reset.
