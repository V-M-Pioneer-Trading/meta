# A ship's pin is a hard constraint stored on its task row and enforced in the assignment write

An operator can pin a ship to one kind of work (meta#192). The pin is a hard constraint (never another kind, even when it scores higher; no fallback when its kind has no worthwhile work), it holds until released and survives restart, pause and abort, and it is a nullable column on `ship_task` that only the pin and unpin routes write. Whatever assigns a task (tick, fleet replan, shadow preview) passes the pin to the planner, and the write that saves an assignment re-reads the pin under the row lock and discards a decision the pin has since outlawed.

## Considered Options

1. A weight (`prefer trade`) beside the knob weights. Lost because the operator asked for "only mining", and a weight can be outscored by a rich contract, which would make a pinned ship earn for work its operator moved it away from.
2. A pin held in memory or only in the planner's inputs. Lost because a restart must not release it, and because a pin read by the planner alone leaves a window between the planner's read and the save in which a ship gets a foreign task.
3. A separate `ship_pin` table. Lost because every task read would join it and `manual` already shows the pattern for an operator flag on the row.
4. **A column on `ship_task`, enforced in the assignment write (chosen).** It rides every task read, survives for free, and the row lock serializes the pin routes with the assignment. Price: pinning a ship that has no row creates an idle row, and a pin committed after the assignment's lock lets that one assignment finish (no preemption, by the operator's decision).

## Consequences

Contract discovery accepts contracts for a ship and is a spend path, so it is skipped for a ship pinned away from contracts and re-reads the pin right before it; a pin committing during the accept itself still lets that accept finish. Since meta#198 the autopilot drives every ship of the stored copy, so a pin takes effect on any ship; the planner also drops every kind the stored ship cannot do (`cannotDo`), so a ship pinned to a kind it can no longer do gets no task rather than that kind (the pin itself stays, meta#362).

Source: meta#192, operator decisions of 2026-12-09 and 2026-12-13.
