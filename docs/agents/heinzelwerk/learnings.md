# Agent learnings

Curated by tech-lead at the end of each team run, merged by a human. Max 80 lines. Hard-to-reverse decisions go to docs/adr/, terms to `GLOSSARY.md`. This file holds the rest. Verified against cd0b1eb 2026-10-29.

<!-- format: - **<warning|discovery|codebase>** (#<ticket> | adopted: <path>): <one line>, see <path:line> | (unverified) | (verified <date> @ <sha>: <how>) -->

## meta
- **warning** (adopted: meta/docs/design/auth-design.md): auth-service down refuses every token-carrying request with 503, public GETs included; only tokenless reads survive, see fixtures/introspection.json:668
- **codebase** (adopted: meta/docs/design/upstream-errors.md): a gateway-errors case bounding a message length must also assert `messageNotEmpty`, else an empty message passes, see fixtures/gateway-errors.json:101
- **warning** (adopted: meta/dev-keys/README.md): dev keypair covers backend only (CI never uses it; auth-service tests generate ephemeral keys, ../auth-service/src/testSupport/keyCases.ts:91); the real dashboard locally needs a Clerk development instance, no fake-session path, see ../command-interface/src/main.tsx:24

## infrastructure
- **warning** (adopted: meta/docs/design/auth-design.md): authnet iptables guards must match auth-service's single IP (a /32), never the subnet; a subnet rule broke CloudFront ingress and st-gateway DNS on 2026-08-23 with every `/health` 200, see ../V-M-Pioneer-Trading_infrastructure/auth-service/main.tf:346
- **warning** (adopted: infrastructure/README.md): set `anomaly_webhook_format`/`anomaly_telegram_chat_id` in automation-service's terraform.tfvars, never `-var`; the next apply silently reverts to `generic`, see ../V-M-Pioneer-Trading_infrastructure/automation-service/variables.tf:46
- **warning** (adopted: infrastructure/README.md): bootstrap scripts must `docker stop -t 9 <svc>` before `docker rm -f` (SIGKILL skips graceful shutdown), see ../V-M-Pioneer-Trading_infrastructure/automation-service/main.tf:338

## agent-service
- **codebase** (adopted: agent-service/README.md): keep `GET /api/agent/health`; CloudFront routes only `/api/agent/v1/*` and this path, so it is the only public health path, see ../agent-service/src/auth.ts:24
- **discovery** (adopted: agent-service/README.md): table `contracts` is insert-only; no query reads it, see ../agent-service/src/db/history.ts:85
- **codebase** (adopted: agent-service/README.md): `GET /current-agent` makes three serial gateway calls (shared rate budget); worst case 3x the 30 s timeout, see ../agent-service/src/controllers/agent.controller.ts:30
- **warning** (adopted: agent-service/README.md): an upstream 401 (st-gateway's injected credential rejected) is relayed like an invalid session; only the text/plain body differs, see ../agent-service/src/gateway/errors.ts:145
- **warning** (adopted: agent-service/README.md): migration is check-then-create with no lock; two boots on a fresh DB can race on `CREATE INDEX` (prod runs one instance); test migration changes on an empty DB, since `IF NOT EXISTS` hides schema drift, see ../agent-service/src/db/migrate.ts:97
- **codebase** (adopted: agent-service/contract/README.md): no 405 under `/api/agent`: wrong method is 404 `404 page not found\n`; outside the prefix it is a bare 405. `GET /ships/purchase` is the ship named "purchase"; `/ships/purchase` is POST-only (../agent-service/src/auth.ts:29), see ../agent-service/src/http/muxCompat.ts:167
- **codebase** (adopted: agent-service/contract/README.md): HEAD runs the GET handler, so HEAD on a proxied route calls st-gateway and spends rate budget, see ../agent-service/contract/suites/head.ts:2
- **warning** (adopted: meta/docs/operations.md): login shows bare "Failed to fetch" with green health when a backend omits `Authorization` from `Access-Control-Allow-Headers`; every backend must list it, see ../agent-service/src/http/cors.ts:13

## auth-service
- **warning** (adopted: auth-service/README.md): never delete `/data/auth.db` to fix a deploy; its `credential` row is the only copy of the agent and account tokens, see ../auth-service/src/db/schema.ts:1
- **codebase** (adopted: auth-service/contract/README.md): `/introspect` parse errors in the URL query (`?%zz`, `;`) or body make the whole request `{active:false}` even with a valid token, see ../auth-service/src/introspection.ts:87
- **codebase** (adopted: auth-service/contract/README.md): the 10 s forced-poll cooldown is one global window armed before the poll runs, so a failing forced poll still consumes it, see ../auth-service/src/poller.ts:128
- **warning** (adopted: auth-service/contract/README.md): a SpaceTraders root lacking `resetDate` overwrites stored dates with null, and a null stored date hides the next wipe, see ../auth-service/src/poller.ts:172
- **codebase** (adopted: auth-service/contract/fixtures/SOURCE.txt): in the fixture only the `contract` block and each case's `center` object are normative; client `cases`/`gatewayCases` are not implemented here, see ../auth-service/contract/fixtures/SOURCE.txt:19
- **warning** (adopted: meta/docs/design/auth-design.md): disabling a caller or dropping a scope does not revoke minted M2M tokens; they live to `exp` (24 h); only rotating the Clerk instance key kills them, see ../auth-service/src/m2m/clerk.ts:23
- **codebase** (adopted: meta/docs/design/auth-design.md): re-registration reuses the stored call sign and email; never drop `email` from the register call, see ../auth-service/src/poller.ts:186

## automation-service
- **warning** (adopted: meta/docs/design/auth-design.md): the policy-only knob fence keys on `kind`; `planner:advise` also writes `model` and `alert` knobs, so never grant it to a narrower human account without revisiting the fence, see ../automation-service/src/controllers/planner.controller.ts:39
- **warning** (adopted: automation-service/README.md): keep `ANOMALY_INTERVAL_MS` below `anomaly.dedupeCooldownMinutes`; `repeated_denied` reads only events inside the window, see ../automation-service/src/anomaly.ts:341
- **codebase** (adopted: automation-service/CHANGELOG.md): with no webhook configured, delivery attempts are deliberately not counted, else the retry budget burns and the full history pages once a URL appears, see ../automation-service/src/anomalyScheduler.ts:218
- **codebase** (adopted: meta/docs/algorithms.md): a never-mined field scores on the fleet-wide average (or prior), a mean with no uncertainty, see ../automation-service/src/observations.ts:80
- **codebase** (adopted: meta/docs/algorithms.md): `npm run replay` re-scores only field choice, not contract/scout wins; zero flips means the knob change does nothing, see ../automation-service/src/replay.ts:28
- **warning** (#152): a typed tsoa `@Query`/`@Body` answers 400 where the old inline handler clamped or defaulted (`limit=1&limit=2`, an array body); declare such params `unknown` or read them through `@Request()`, see ../automation-service/src/controllers/autopilot.controller.ts:79
- **warning** (#153): never add tsoa `@Security` in automation-service: with no `routes.authenticationModule` its generated `authenticateMiddleware` calls an undefined function and crashes the process on the first scoped request; the spec's `security` is derived from `x-auth` instead, see ../automation-service/scripts/write-openapi.cjs:22
- **codebase** (#153): `openapi.test.ts` reads the committed `openapi.json`, so a controller `x-auth` that disagrees with `routePolicy` passes locally until `npm run openapi`; only CI's currency check catches it, see ../automation-service/src/__tests__/openapi.test.ts:9
- **warning** (#154): a red `sync-openapi` job is recovered with "Re-run failed jobs", never `workflow_dispatch`: a dispatch on main reruns `docker` and redeploys production; the re-run syncs only while that commit is still the tip of main, see ../automation-service/.github/workflows/container.yml:117
- **warning** (#152): automation-service src/generated is gitignored and built by `../automation-service/scripts/codegen.cjs`; a build context or CI job that skips codegen (Dockerfile COPY set, lint before tests) breaks only after the fact, see ../automation-service/Dockerfile
- **warning** (#168): tsoa takes a route's 2xx schema from the method's declared return type, so `Promise<X | ErrorBody>` puts the error body into the success response; answer a 4xx with `throw new HttpError(...)` plus `@Response<ErrorBody>(status)`, see ../automation-service/src/controllers/support.ts:30

## st-gateway
- **warning** (adopted: st-gateway/README.md): queues drain strictly interactive-first, no fairness cap; sustained operator traffic can starve background (autopilot), see ../st-gateway/src/tokenBucket.ts:76
- **warning** (adopted: st-gateway/README.md): a failing center (rotated `AUTH_INTROSPECTION_SECRET`, trailing-slash URL) silently demotes every operator to background; one `console.warn` per minute is the only signal, see ../st-gateway/src/server.ts:64

## fleet-service
- **discovery** (adopted: fleet-service/README.md): no retries on any upstream call; one failed fetch fails the request, see ../fleet-service/src/spacetraders/client.ts:73
- **warning** (#170): fleet-service response types only feed the spec; bodies still pass through unvalidated, so an upstream change reaches consumers unannounced and the spec goes stale silently. Spec paths get `/api/fleet/v1` from the openapi script, not from `@Route`, see ../fleet-service/scripts/write-openapi.cjs:16
- **codebase** (adopted: fleet-service/README.md): `CORS_ALLOWED_ORIGIN` is a single string, not a list, see ../fleet-service/src/config.ts:25

## navigation-service
- **warning** (adopted: navigation-service/README.md): waypoints and shipyards have no TTL (a mutated object stays wrong until `forceRefresh=true`), and `markets`/`shipyards` rows are never evicted, so the SQLite file grows with every waypoint visited, see ../navigation-service/src/main/java/de/vnm/navigation/service/WaypointService.java:25
- **discovery** (adopted: navigation-service/README.md): first listing of a system walks every upstream page before answering (all-or-nothing), see ../navigation-service/src/main/java/de/vnm/navigation/service/WaypointService.java:118
- **warning** (#172): navigation-service `../navigation-service/src/main/java/de/vnm/navigation/api/schema` records only feed the spec; handlers still return the raw upstream JSON, old cache rows included, so the spec can drift from what is served. springdoc 2.7.0 drops `@Schema(additionalProperties = TRUE)` under OAS 3.0.1; the `openBodyModels` customizer sets it instead and opens every component schema that has properties, see ../navigation-service/src/main/java/de/vnm/navigation/config/OpenApiConfig.java:58
- **codebase** (#173): navigation-service errors are Spring ProblemDetail `{type,title,status,detail}` (`{error:{message}}` only for auth rejections) or body-less; command-interface's `errorMessage` reads neither `detail` nor `title`, so the UI shows the status text, see ../navigation-service/src/main/java/de/vnm/navigation/exception/GlobalExceptionHandler.java:33

## command-interface
- **warning** (#169, #173): only `npm run openapi:generate`/`openapi:check` generate or check `../command-interface/src/generated` (one openapi-typescript run per spec, temp cwd); `redocly.yaml` is gone, so the bare CLI is not set up here. The CLI is pinned exactly: a Dependabot bump that changes its output reds `npm test`, so regenerate in the same PR, see ../command-interface/scripts/openapi-check.mjs:1
- **warning** (#167, #171): `unwrap` returns `undefined` (typed `T`) for a 204 or empty 2xx, where `readResponse` returned `null`; an "absent" answer uses `unwrapOrNull(result, 404)` or `(result, 204)`, which also drops the `undefined` openapi-fetch adds to a declared 204. fleet-service answers 204 on any route whose upstream body is empty (../fleet-service/src/spacetraders/client.ts:96) although its spec declares one only on cooldown, see ../command-interface/src/api/serviceClient.ts:73
- **warning** (#174): a check run from a `workflow_dispatch` run attaches to the commit but never counts toward a PR's required checks, and a PR pushed with `GITHUB_TOKEN` starts no `pull_request` runs; such a PR needs a human close and reopen to start its checks (verified 2026-11-07: throwaway command-interface#53, dispatched `test` on the head sha, rollup empty, mergeStateStatus BLOCKED)
- **warning** (#202): `normalizeHash` rewrites an empty hash to `#/overview` with a relative `replaceState` before `ClerkProvider` mounts; an absolute URL built from `pathname` would drop Clerk's query params (OAuth return, dev-browser token). OperatorBadge's OAuth `redirectUrl` keeps the hash; the round trip was not exercised by an agent (unverified), see ../command-interface/src/routing/route.ts:159
- **warning** (#203, #208): the react-hooks compiler lint rules reject reading a ref inside a function handed to a render prop, a `useCallback` that refers to itself, and `Date.now()` during render (`purity`); `BandMenu` focuses its trigger by element id and keys its one-open handle on a `Symbol` instead, and time-derived state reads the shared `useNow` clock, see ../command-interface/src/components/common/BandMenu.tsx:46
- **warning** (#205, #206): two file-system traps on this Windows machine: case is ignored, so a pure `helm.ts` beside `Helm.tsx` is one import path and TypeScript fails with TS1149 (give a pure rules module its own name, `helmRows.ts`; ../command-interface/tsconfig.json:15); and `git worktree remove` deletes through a junctioned or symlinked `node_modules` (it emptied a task worktree's bin folder), so a throwaway screenshot worktree runs its own `npm ci` or drops the link first (verified 2026-12-10: frontend-206's harness worktree, PR command-interface#71 done note)
- **warning** (#203, #204, #207, #208): a PR that adds or removes lines in a cited file shifts every later `file:NN` citation of it in CLAUDE.md, design.md, repo-map.md and team.md, and `check-refs` stays green because the shifted line still exists; re-derive every citation past the edit by content, and after a docs rebase with conflicts take the upstream docs whole, redo the prose, then re-map old citations from the `git diff -U0` hunks (verified 2026-12-10: stale refs failed a validation round of command-interface#68, #69, #72 and twice of #73, the second time from the fix round's own one-line import)
- **warning** (#208): TanStack Query re-renders a component only when a property it read changed, so a refetch that returns equal data renders nothing: state derived from the clock (a deadline passing) needs its own tick (`useNow`), and a test asserting that nothing is drawn must first await the query's settled state, not the call, else it passes vacuously, see ../command-interface/src/hooks/useNow.ts:6-8

## eslint-config
- **warning** (adopted: eslint-config/README.md): one eslint-config release does not lint identically across consumers: caret peers (typescript-eslint, react-hooks deps) resolve per lockfile (../eslint-config/package.json:47). A `vite.config.ts` gets type info via the project service and must be in a tsconfig, else ESLint reports it not found; command-interface keeps `vite.config.js`, see ../eslint-config/index.js:137

## clerk-client
- **codebase** (adopted: meta/docs/design/token-introspection.md): any center non-2xx is `unavailable` (503), including the center's 401 (about our secret); never relay it as 401, see ../ts-introspection-client/src/center.ts:197
- **codebase** (adopted: meta/docs/design/token-introspection.md): scopes split on SPACE/TAB/CR/LF only (not `/\s+/`); an active answer may omit `scope`, read as "", see ../ts-introspection-client/src/center.ts:39
- **codebase** (adopted: meta/docs/design/token-introspection.md): HEAD/OPTIONS are exempt from default-deny only; HEAD on a guarded route still needs its GET requirement, see ../ts-introspection-client/src/core.ts:18
