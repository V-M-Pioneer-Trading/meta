# Spec: routes with roles (step 2 of the routine rework)

*Decided with the operator on 2026-12-30, one question at a time. Follows meta#425 (step 1: the three kinds of work as routines, nothing changes outside). Replaces the stubs meta#389 (refining) and meta#390 (haulers serve miners) as kinds of work of their own. Not built. Tickets are cut from this spec once it is approved.*

Pictures (invented numbers, a proposal to react to): `autopilot-routes/route-running.png`, `autopilot-routes/route-hauler-late.png`; the clickable mock is `autopilot-routes/route-roles-mock.html`.

## Problem

Every ship works alone: a miner fills its hold, flies to the market, sells, flies back. On a field far from its market most of a miner's time is flight. The game allows cargo to be handed from ship to ship and ore or gas to be refined on board, so a field can be worked by ships that stay and one that carries. The autopilot has no way to say that, and the operator has no way to try it on one route without changing the others.

## What the operator gets

A **route** is where the goods come from, what they are and where they are sold: a field or a gas giant, and a market. Today's mining and siphoning routes are routes with one kind of ship that does everything. A route can be upgraded:

- **Roles.** Two of them.
  - **Extracts**: the ship stays at the source, extracts until its hold is full, hands the cargo to a hauler and goes on. It never flies to the market while the route has a hauler.
  - **Hauls**: the ship goes between the source and the market, takes cargo from the extracting ships and sells it.
  - A route with no hauling role is today's route: every ship flies its own cargo to the market. That is a route that never had a hauler, or one whose roles were ended. A route with roles whose hauler is gone is not that: see "Waiting" below.
- **Refining is a switch of the route**, "Refine on this route". When it is on, whichever ship of the route has a refinery refines before it hands over or sells. No ship of its own for it in this version.
- Roles exist for mining and siphoning only. Trade and contract work stay one ship's work.
- A ship is on one route. Ships at one source that sell at one market are one route.

## Who runs a route

Every route with roles says who runs it, on its row and on its card.

- **By hand.** As soon as the operator assigns a ship to the route, takes one off, or sets the refining switch, the route is run by hand. The autopilot then changes nothing on it: no hauler added, no ship moved, no switch touched. It only reports problems. "Give back to the autopilot" ends that.
- **Autopilot.** The autopilot keeps the line-up: it adds a hauler when the route's net credits per hour with it are higher than without it (counting what that ship earns where it is now), changes the mix of extracting and hauling ships, switches refining on when stored prices say the refined good is worth more than what goes into it, and takes the roles away again when they stop paying. In Live it does so by itself at a replan; in Shadow it proposes each change and the operator confirms it with "Assign", like every other proposal.
- A ship the operator assigned stays in its role until he takes it off. A ship under manual control is never part of a line-up.
- What refining yields (how much goes in for one unit out) is measured from the game's answers, not assumed.

## Waiting is a problem, not a fallback

An extracting ship with a full hold waits for the hauler. It does not go to the market by itself.

- Its state reads "waits for the hauler" in the fleet list and on the route's card. The idle-ship problem does not fire for it.
- **Two problems, one after the other**, each with a knob for its time:
  1. *Ships wait for a hauler* (default 10 minutes).
  2. *The route stands still* (default 30 minutes): the serious one.
- **Ways out**, offered on the problem's card: "Assign a hauler…" (the ships that can, with what each would add), "Each ship hauls for itself" (the roles of this route end), and changing the mix on the route's card.
- On a route the autopilot runs, it takes the first way out by itself when a free ship pays for it, and the problem ends. On a route run by hand it does nothing; the problem stays until the operator acts or acknowledges it (meta#513).
- A hauler that is taken into manual control, or that fails, is no longer a hauler of the route at once. On an autopilot route the autopilot puts another hauler there or ends the roles at the next replan, so the ships haul for themselves again. On a route run by hand the roles stay, the extracting ships wait, and the problem says why.

## Money

- A route's earnings are one number: what its ships sold, minus goods and fuel, per hour (the work label of meta#476 names the route, meta#492 reads it).
- A ship in a role shows its share of the route in "Earned", marked as a share. Otherwise every extracting ship would read zero and the hauler would carry it all.

## What the autopilot has to be able to do that step 1 does not give

From the prototype of meta#425, which ran a group of miners and a hauler on a simulator:

- A routine that does not end, so a ship stays in its role instead of going back to the planner after each cycle.
- A score and a record for a route, not only for one ship.
- Two ships must not hand cargo into the same free room: one view of the fleet per walk is not enough.
- A step that waits for another ship, and a waiting ship that does not count as idle.
- A handover needs both ships at the same waypoint in the same state; the action takes care of that, the routine does not say orbit or dock.
- The stored task has to hold a role and a route (the task model of meta#388).

## Interface

- **Fleet → Routes**: the list gets a column "Run by" (By hand, Autopilot, a dash for a route without roles) and shows the ships as "3 + 1" (extract + haul). The card of a route with roles lists the ships by role with their state and "Take off", the refining switch with what it would bring, "Assign a ship to this route…" with the role to give ("Hauls" or "Extracts") and what each ship would add, and "Give back to the autopilot" on a route run by hand.
- **Fleet → Ships**: the work column says the role ("Mining · hauls for B12 → H51", "waits for the hauler").
- **Autopilot → Status**: the two waiting problems with their ways out; in Shadow, the autopilot's proposals for a route with "Assign".
- A visitor sees all of it; every control is disabled with its reason.

## Out of scope

- A ship of its own that only refines at the source.
- One hauler for several routes; roles for trade or contract work; routes across systems.
- Routines written by the operator or the AI supervisor.
- Buying a ship because a route needs one: the ship proposal (meta#518) scores a ship for the work that is free, and a role on a route becomes such work once this is built.

## Order of building

After meta#447 and meta#448 (all three kinds are routines), meta#476 and meta#492 (labels and earnings per route), and the task model (meta#388) at least as far as a task can hold a role and a route. Siphoning as a plain kind of work (meta#515) does not wait for this.
