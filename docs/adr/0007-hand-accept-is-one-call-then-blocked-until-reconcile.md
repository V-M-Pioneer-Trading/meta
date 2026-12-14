# A hand accept makes one game call, and a call that is not confirmed blocks the contract until a copy reconcile has settled

The operator can accept a passed-over contract by hand (meta#193). Accepting commits the agent in the real game and cannot be undone, so one press must make one call and nothing may repeat it: not a second press, a retry, a second tab, a replica, a restart or a process that died mid-call. automation-service therefore commits a marker event (`contract_accept_attempted`) on its own connection before the call, holds the contract's row under `SELECT ... FOR UPDATE` across the call, and answers every later press with 409 `outcome-pending` and no call until agent-service's `lastReconciledAt` is more than 135 s after the call started. At most two presses run at once per process (409 `busy`). A press first reads agent-service's stored copy: a contract the game already shows accepted is recorded with no call.

## Considered Options

1. Retry on an unknown outcome. Lost because the first request may still be running at the game or queued at the gateway; a retry is the second call this decision exists to prevent.
2. An in-process lock around the call. Lost because the service is built for a standby replica and a lock does not hold across processes or a restart.
3. A status column (`accepting`). Lost because a crash leaves it stuck and needs its own recovery; the event log already survives a restart.
4. Unblock after a fixed time. Lost because only the game's own answer tells whether the call took effect; the copy reconcile is the cheap way to read it.
5. **A marker before the call, a row lock, and unblock by reconcile (chosen).** The price is that an operator whose call timed out waits for the next reconcile (minutes) before pressing again, and that the margin is arithmetic over three other services' timeouts: 35 s our own wait, 30 s gateway slack, 70 s for a copy walk of about 2,000 contracts and clock skew (`lastReconciledAt` is the settle time after the walks, not the time a contract was read).

## Consequences

A second call remains possible only for a new press at least 135 s after the first call started, after a reconcile that still showed the contract unaccepted, while that first request was still executing at the game: a request held more than 65 s, a walk longer than its budget (raise `COPY_WALK_BUDGET_MS` when the copy holds more than about 2,000 contracts) or clocks more than 10 s apart. The press holds a pooled connection for up to 35 s and takes a second for the marker, hence the cap of two. A change to the reconcile cadence or to agent-service's timeouts changes how long a press stays blocked. A contract accepted outside this path (the old Accept button, a crash after the call) is promoted from `declined` to `accepted` with no call when discovery next reads the copy.

Source: meta#193, task #295 and the validator's rounds on automation-service#83; the user's rule that a repeat press or retry must not call the game again.
