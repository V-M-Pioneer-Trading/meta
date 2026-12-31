# Operations

How to run the system locally and how it deploys to production. For what the
services do, see [architecture.md](architecture.md).

## Running locally

All repos are checked out as siblings:

```
spacetraders/
├── navigation-service/
├── market-service/
├── agent-service/
├── fleet-service/
├── st-gateway/
├── auth-service/
├── automation-service/
├── ai-service/
├── command-interface/
├── spacetraders-mcp-server/
├── V-M-Pioneer-Trading_infrastructure/   ← backend Terraform, not run locally
├── spacetraders-api-docs/                ← the game's spec repo, stale since 2025-04; live: api.spacetraders.io/v2/documentation/json
└── meta/            ← this repo
```

Copy `.env.example` to `.env` (same directory as `docker-compose.yml`) and
fill in `MINING_SHIP_SYMBOL` and `OPENAI_API_KEY` — both are required by
automation-service/ai-service respectively, with no sensible compose-level
default. Compose loads `.env` automatically.

From `meta/`:

```bash
docker compose up --build
```

Starts:

| Service | Port | Storage |
|---|---|---|
| st-gateway | 3002 | none |
| agent-service | 8080 | MySQL (container) |
| navigation-service | 8081 | SQLite |
| market-service | 3006 | MongoDB (`market-mongo` container) |
| auth-service | 8082 | SQLite |
| fleet-service | 3001 | none |
| automation-service | 3003 | Postgres (container) |
| ai-service | 3004 | none (in-memory dedupe state) |

The frontend runs separately: `npm run dev` in `command-interface/` serves
http://localhost:3000, pinned to match the backends' default CORS origin.

Two failure modes here look identical from the browser — a bare
`Failed to fetch` on login, with health checks still green, because health
checks are unauthenticated and skip both problems:

- **A backend not allowing `Authorization` through CORS.** The dashboard sends
  the operator's Clerk session as `Authorization` on every call; the browser
  preflights it, and a service that doesn't list it in
  `Access-Control-Allow-Headers` gets every authenticated request blocked.
  Confirm with:
  ```
  curl -X OPTIONS http://localhost:8080/api/agent/v1/transactions \
    -H 'Origin: http://localhost:3000' \
    -H 'Access-Control-Request-Method: GET' \
    -H 'Access-Control-Request-Headers: authorization' -D -
  ```
  The response must echo `Authorization` in `Access-Control-Allow-Headers`.
  (`X-Priority` and `X-SpaceTraders-Token` are gone — a backend still
  allow-listing them is harmless, one requiring them is a bug.)
- **A stale `command-interface/.env.local`.** It's gitignored, so it doesn't
  follow changes to the service base paths. Every `VITE_*_SERVICE_URL` must
  include the versioned prefix (`http://localhost:8080/api/agent/v1`, not
  `http://localhost:8080`). Compare against `.env.example`, or just delete the
  file — the defaults already match this compose setup.

One production-only trap that looks like neither: **CloudFront serves
`index.html` with a 200 for any path its origins 404.** That is ordinary
single-page-app fallback, but it means a backend route that does not exist
reaches the browser as the dashboard, not as a 404 — so a missing or
conditionally-registered route reads as a working page. It is how anomaly
detection stayed switched off in production unnoticed: `GET
/api/automation/v1/anomalies/digest` returned the dashboard HTML rather than
anything that looked wrong.

When checking whether a production route exists, check the content type, and
compare against a path you know is absent:

```
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' \
  https://spacetraders.radomskyi.com/api/automation/v1/anomalies/digest
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' \
  https://spacetraders.radomskyi.com/api/automation/v1/definitely-not-a-route
```

A real route answers `application/json`; a missing one answers `text/html` with
the same 200.

Curling an authenticated route needs a token. Locally, exactly one backend
checks it: auth-service, against the committed development keypair in
`dev-keys/`, which compose mounts into it. Every other backend, st-gateway
included, holds no key and asks auth-service; compose hands each of them
`AUTH_INTROSPECTION_URL` and `AUTH_INTROSPECTION_SECRET`, the secret written as
the same expression auth-service gets so one `.env` line overrides both ends.
`node scripts/mint-dev-token.mjs` signs a token against the private half.
automation-service and ai-service hold no key either: auth-service signs their
machine tokens locally with that private half (decision 22), and compose hands
each of them `AUTH_M2M_TOKEN_URL` and `AUTH_M2M_CALLER_SECRET`. The one
alternative is setting
`CLERK_JWT_KEY` in `.env` to a real Clerk instance's public key, which
overrides auth-service's mounted file and means signing in for real. See
[dev-keys/README.md](../dev-keys/README.md) for why that key is committed, why
it is safe, and how to narrow the scopes it carries.

Each backend exposes its own Swagger UI:

- navigation-service: http://localhost:8081/swagger-ui.html
- market-service: http://localhost:3006/swagger-ui.html
- agent-service: http://localhost:8080/api/agent/swagger/ (the trailing slash matters; without it the path 404s)
- fleet-service: http://localhost:3001/api/fleet/swagger

## Production deployment

Live at [spacetraders.radomskyi.com](https://spacetraders.radomskyi.com)
behind a single CloudFront distribution. Every backend service self-mounts
under a consistent `/api/<service>/v1` prefix:

```mermaid
graph TD
    CF["spacetraders.radomskyi.com<br/>(CloudFront, one distribution)"]
    S3["S3<br/>(command-interface Vite build)"]
    NAV["navigation-service<br/>:8080"]
    MKT["market-service<br/>:3006"]
    ATLAS[("MongoDB Atlas<br/>(off the host)")]
    AGENT["agent-service<br/>:80"]
    FLEET["fleet-service<br/>:3001"]
    AUTOMATION["automation-service<br/>:3003"]
    GATEWAY["st-gateway<br/>:3002 (no CloudFront origin)"]
    AUTH["auth-service<br/>:3005 (no CloudFront origin)"]
    CADDY["Caddy<br/>:443 — sole public ingress, the only host publish"]
    MYSQL["agent-service-mysql<br/>(own EBS volume)"]
    PG["automation-service-postgres<br/>(own EBS volume)"]

    CF -- "default (*)" --> S3
    CF -- "/api/*" --> CADDY
    CADDY -- "navigation-service:8080" --> NAV
    CADDY -- "market-service:3006" --> MKT
    MKT --> ATLAS
    MKT -.->|"st-gateway:3002"| GATEWAY
    CADDY -- "agent-service:80" --> AGENT
    CADDY -- "fleet-service:3001" --> FLEET
    CADDY -- "automation-service:3003" --> AUTOMATION
    CADDY -- "st-gateway:3002 (health only)" --> GATEWAY
    CADDY -- "auth-service:3005<br/>status/agent-token/register/health only" --> AUTH
    AGENT --> MYSQL
    AUTOMATION --> PG
    NAV -.->|"ST_GATEWAY_URL=st-gateway:3002"| GATEWAY
    AGENT -.->|"ST_GATEWAY_URL=st-gateway:3002"| GATEWAY
    FLEET -.->|"ST_GATEWAY_URL=st-gateway:3002"| GATEWAY
    GATEWAY -.->|"agent token fetch"| AUTH
    AUTH -.->|"reset polling, register"| GATEWAY

    subgraph EC2["shared EC2 host (SG: 443 from CloudFront IPs only)"]
        subgraph STNET["stnet bridge 172.29.0.0/24 — every container"]
            CADDY
            NAV
            MKT
            AGENT
            FLEET
            AUTOMATION
            MYSQL
            PG
            GATEWAY
            AUTH
        end
    end
```

**One bridge, names instead of ports** (meta#58, applied 2026-12-21). Every
container runs on the user-defined `stnet` bridge (`172.29.0.0/24`, gateway
`172.29.0.1`, no fixed IPs) and reaches every other container by its name
through Docker's embedded DNS: `http://st-gateway:3002`,
`http://auth-service:3005/auth/v1/introspect`, `agent-service-mysql:3306`,
`automation-service-postgres:5432`. No container uses `--network host`.

- **Caddy's `-p 443:443` is the only port published on the host.** No service
  publishes on `127.0.0.1` or on docker0, and the databases publish nothing.
  `localhost` inside a container means the container itself, so every service
  URL is set explicitly in the bootstrap document. Several code defaults still
  say `localhost` (`agent-service/src/config.ts`, `fleet-service/src/config.ts`),
  and a URL left at its default fails on the bridge.
- A host shell reaches a service through its stnet IP, which is also how every
  bootstrap's health gate checks the container it just started:
  `docker inspect -f '{{(index .NetworkSettings.Networks "stnet").IPAddress}}' <container>`.
- **`authnet`** (`172.28.0.0/24`) is kept as a second network of auth-service
  and st-gateway only (both are dual-homed: `docker create` on authnet,
  `docker network connect stnet`, `docker start`). The auth-design decision-9
  iptables guards that isolated auth-service on it are deleted. auth-service
  is now reachable from every container on stnet, and `GET /auth/v1/token`
  is guarded by `AUTH_SERVICE_SHARED_SECRET` alone (meta#58 scope decision)
  until the vault moves into st-gateway.
- The migration ran callees-first in one apply per stack (infrastructure#185
  to #199). During the mixed period, moved services published temporarily on
  `127.0.0.1` and `172.17.0.1` for callers still on the host network, and those
  callers used `host.docker.internal`. The cleanup steps removed all of it.
  The per-step evidence is on each infrastructure PR.

ai-service is **not deployed anywhere** — see the "Deployment gaps" note
below.

- **Backend hosting**: `V-M-Pioneer-Trading/infrastructure` — one Terraform
  stack per service, each SSM-bootstrapped onto the shared EC2 host.
  st-gateway has its own stack and document (`st-gateway/`,
  `st-gateway-bootstrap-<instance>`) since meta#58; until then it was a second
  `docker run` inside agent-service's document.
- **Frontend hosting + routing**: `mradomsky/infrastructure` —
  `projects/spacetraders/` stack (S3 + CloudFront + ACM + Route53).
- **Images**: GHCR, public for all backends — no registry auth needed to pull.
- **MongoDB Atlas** ([ADR 0009](adr/0009-mongodb-atlas-one-service-at-a-time.md)):
  market-service keeps its data in the database `market`. There is no password:
  the host's AWS role is the database user. The stack takes the Atlas host name
  at apply time (`mongodb_srv_host`, see the infrastructure README, "Atlas
  host"); it is never committed. The service starts and stays up when Atlas is
  unreachable, no other service depends on it, and it empties its store after a
  game reset. Its container is limited to 384 MiB.
- **A bootstrap document restarts every container it owns.** Redeploying a
  service means re-running its SSM bootstrap document, and the whole
  `docker run` script for every container that document owns executes again
  — not just the container that changed. agent-service's document owns its
  MySQL and automation-service's its Postgres, so every deploy of either
  restarts its database (MySQL gets `docker stop -t 60` first). A caller hits
  `ENOTFOUND <service>` for the second between `docker rm` and `docker run`;
  one such log line per deploy is expected. st-gateway no longer rides
  agent-service's document, so neither restarts the other.
- **The security group admits port 443 only**, from CloudFront's IP prefix
  list, to Caddy — a single rule, and the only ingress rule in the
  infrastructure repo (`navigation-service/main.tf`). No backend port is
  reachable from off-host at all, so a new service needs no security-group
  change whatever port it picks. It used to be a single 80–8080 range rather
  than one rule per service, because a prefix-list rule counts against the
  rules-per-security-group quota by the list's entry count (~45) rather than
  as a flat 1, and per-service rules would have exceeded it. That span is
  gone; the quota is why the replacement is still one rule rather than
  several.
- **st-gateway has no CloudFront origin** — internal-only by design, it's
  only ever called server-to-server (navigation-, market-, agent-, fleet- and
  auth-service at `http://st-gateway:3002`; automation-service never calls it)
  as "the only door to SpaceTraders." Caddy routes only its `/health`. It was
  browser-reachable in production until the `authnet` move: its port
  fell inside the old 80–8080 range, so nothing at the network layer blocked
  it. Since meta#58 it publishes no host port at all.

### Deployment gaps

- **ai-service is not deployed.** No Terraform project exists for it (unlike
  every other backend) and its repo has no `.github/workflows` at all — it
  only runs via `docker compose` locally. Deploying it needs: a new Terraform
  stack (mirroring `agent-service/`'s shape — SSM bootstrap doc, EC2 host
  data source, outputs), a new CI workflow (test + build/push + SSM trigger),
  and a real `OPENAI_API_KEY` (see `configFromEnv()` in
  `ai-service/src/config.ts` — the process refuses to start without it).
- **`ANOMALY_WEBHOOK_URL` is unset in production.** automation-service reads
  it via `config.anomalyWebhookUrl` (`automation-service/src/config.ts`,
  defaults to `null`) and only delivers anomaly webhooks
  (`WebhookDelivery`, `automation-service/src/server.ts`) when it's set.
  `automation-service/main.tf`'s bootstrap script reads the optional SSM
  SecureString `automation-service-anomaly-webhook-url` and passes
  `-e ANOMALY_WEBHOOK_URL` only when it is set, so even once ai-service is
  deployed, the anomaly → AI-supervisor pipeline described in ai-service's
  README stays dark until that parameter holds its URL.

### Health-check routing

Every backend exposes a bare, unauthenticated `GET /health` for local
dev/compose, *and* the same handler again at `/api/<service>/health` — still
unversioned (no `/v1`), but scoped like the rest of the service's API surface.
The second path exists because CloudFront routes multiple backend origins off
one shared production domain by path pattern; a bare `/health` request from
the browser would either collide across services (every service resolving to
the same origin-relative URL) or hit no configured pattern at all and fall
through to the SPA's `index.html` — a false-positive 200 that looks like a
passing health check regardless of whether the backend is actually up.

command-interface's `SystemStatus` panel (`src/api/healthService.ts`) polls
`/api/<service>/health` directly from the browser, once per monitored
service, unauthenticated, before and after login — see `SERVICE_DEFINITIONS`
for the exact path per service. CloudFront
(`mradomsky/infrastructure`, `projects/spacetraders/main.tf`) has a matching
`ordered_cache_behavior` for `/api/<service>/health` alongside the existing
`/api/<service>/v1/*` pattern, for each of navigation-service, market-service,
agent-service, fleet-service, automation-service, and st-gateway (`/api/st-gateway/health`
— note st-gateway itself has no `/v1` pattern, since it isn't versioned the
way the others are).

market-service's health answer also names its store:
`{"status":"ok","store":"up"}` or `"down"`, always 200. The dashboard's
"Market" entry reads only the status code, so it shows up while the store is
down; read the `store` field to check Atlas. In production its public paths are
`/api/market/v1/*` and `/api/market/health` (CloudFront, then Caddy's
`/api/market/*`).

ai-service is in `SERVICE_DEFINITIONS` but has no production URL to point at —
it isn't deployed (see "Deployment gaps" above). `probeableServices` drops any
service an HTTPS page cannot address, and ai-service's `http://localhost`
default is one, so in production it is not listed at all rather than shown as
down. `MONITORED_SERVICES` is the list after that filter. auth-service is in
`SERVICE_DEFINITIONS`, polled at `/api/auth/health`.

### When auth-service is down

Since [decision 21](design/auth-design.md#21-one-verifier-every-service-asks-auth-service-what-a-token-carries)
that is two outages in one process, and they arrive at different speeds.

- **Verification stops at once.** Every request that carries a token answers
  `503 the authentication service could not process this request` — every
  guarded route, and also a public `GET` sent with a token, which is most of
  what the signed-in dashboard sends. A request with no `Authorization` header
  to a public route never reaches auth-service and keeps working, so the
  signed-out view still reads; so do automation-service's `GET`s, which ignore
  credentials by declaration. The autopilot's calls carry its M2M token, so it stops too.
- **st-gateway lanes everything `background`** and keeps proxying; it never
  rejects on auth-service's account. An auth-service that hangs rather than
  refuses costs each credentialed call up to 250 ms before the gateway settles.
- **The game token follows.** st-gateway serves the agent token from its cache
  (`AUTH_SERVICE_TOKEN_CACHE_MS`, 30 s by default); once that expires, every
  game call answers `503 auth-service unavailable: cannot obtain a SpaceTraders
  credential`. That is distinct from `SpaceTraders credential not configured`,
  which means auth-service answered and holds no token — an operator's problem,
  not an outage.

The fix is auth-service itself (`docker logs auth-service` on the host).
Nothing downstream needs touching, and nothing downstream is to be given the
Clerk key as a stopgap: a service that verifies locally when auth-service does
not answer is the second verification path auth-design decisions 10 and 21
forbid.

## CI and deploys

Every service's CI job set is split the same way: a `test` job runs the
service's real test suite on pull requests **and** on pushes to main, and a
`docker` job never runs for a pull request (build, push to GHCR, then trigger
an SSM redeploy on the host) and `needs` the test job, so a merge whose tests
fail deploys nothing. For most services that means a push; st-gateway's
`docker` job and command-interface's `deploy` job also run on a manual
`workflow_dispatch`, still behind the test job. command-interface deploys via
S3 sync plus CloudFront invalidation instead, behind the same gate, with both
jobs on the same Node version and both installing with `npm ci`. agent-service
adds a third, pull-request-only `image` job that builds the Dockerfile without
pushing, so a broken image is found before the merge rather than mid-deploy.

Both halves of that are corrections. The `test` job used to be gated to
`pull_request`, so a merge to main went straight to build-and-deploy with no
suite run against what was actually being deployed; and the `docker` job did not
`need` it, so nothing was waiting on a test result even where one existed. The
`pull_request` trigger also carries no branch filter now, because filtering it
to main meant a pull request stacked on another branch ran no checks at all and
looked green by default.

Deploy permissions are a third correction, found by review of the first two.
`packages: write` and `id-token: write` are declared on the deploy job, never at
workflow level. The deploy role trusts the `refs/heads/main` subject alone, and
the test job now runs on exactly that ref: with workflow-level permissions,
dependency install scripts and test code could have assumed the role that
re-runs the production bootstrap documents.

One exception: **ai-service has no CI workflow at all** — see "Deployment
gaps" above.

st-gateway's `docker` job sends st-gateway's own SSM document
(`st-gateway-bootstrap-*`, since meta#58) with the image's `sha-<commit>` tag,
so a st-gateway deploy restarts st-gateway alone.

## Testing philosophy

One seam per service, at the outermost boundary: tests drive the service's
real HTTP API with in-process stub servers standing in for its dependencies,
and assert observable behavior only. See
[architecture.md](architecture.md#testing-one-seam-per-service) for the
rationale. automation-service's suite runs against a real Postgres (started
via a one-line `docker run`, see its README) with an injectable clock.

The one deliberate exception is automation-service's scoring model
(`src/scoring.ts`), which is unit-tested directly — it's pure arithmetic with
no I/O, it's the part most worth being certain about, and reaching it only
through HTTP would mean constructing a fleet to assert a multiplication.

## Tuning the autopilot

Knobs are edited through the dashboard's Knobs panel or
`PUT /api/automation/v1/planner/knobs/:name`, and they're grouped into three
classes — `policy` (yours to tune), `alert` (operator-only thresholds), and
`model` (values the fleet measures for itself). See
[automation-service's README](https://github.com/V-M-Pioneer-Trading/automation-service#knobs).

Before changing a knob in production, replay it against what the fleet has
already decided:

```bash
npm run replay -- --since 6h --set mine.taskWeight=2
```

It needs `DATABASE_URL` pointing at automation-service's Postgres and makes no
network calls of its own. What it re-scores, what it deliberately doesn't, and
how to read the result are in
[algorithms.md](algorithms.md#shadow-mode-and-replay).
