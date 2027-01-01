# command-interface redesign (LCARS frame, five sections)

Status: decided by the operator, 2026-12-09. Parent ticket: V-M-Pioneer-Trading/meta#200.
This file is the source of truth for the redesign. Where it and a mock disagree, this file wins. Where it and `command-interface/docs/agents/heinzelwerk/design.md` or `command-interface/CLAUDE.md` disagree, **those win** unless a section below says "changes the rule".

## Why

The fleet is meant to run on autopilot. The operator comes in to see what is happening and to judge how well the autopilot does, and can still take any ship by hand. The UI has to stay usable with many systems and 50 to 100 ships. Today's single dashboard does not: one long ship column, every control of a ship visible at once, panels stacked over the map.

## What is in this folder

`command-interface-redesign/`

- `screens/<name>.png`: what each screen looks like. Rendered without the sprite images and without the Antonio font (grey boxes and a fallback font are artefacts of the render, not design).
- `mock/<name>.html`: the mock behind each picture. It is a design-tool template (`<x-dc>`, `<sc-if>`, `<sc-for>`, `{{holes}}`, inline styles, a small script with example state). **Read it for structure, copy, sizes and behaviour. Do not copy its markup, inline styles or script into the app.** Its `/_blob/...` images do not exist outside the design tool; the app draws sprites with `src/map/sprites`.

| name | section | menu entry |
|---|---|---|
| `overview`, `overview-pick`, `overview-galaxy` | Overview, the start screen: one map on three levels (the same mock in three starting states) | 01 |
| `fleet` (mock and picture), `fleet-ticked` (picture) | Fleet: the table and the card of the picked ship, or of the ticked ships | 02 |
| `autopilot-status`, `autopilot-knobs`, `autopilot-log`, `autopilot-routines` (mocks and pictures), `autopilot-knobs-model` (picture) | Autopilot, four tabs | 03 |
| `ship-routine` (mock and picture) | a ship's routine where its phase stood: in full, in one line, and when it does not run | none |
| `fleet-routes` (mock and picture) | Fleet, the Routes view: what the fleet flies and what it earns | 02 |
| `trading` (mock and picture), `trading-prices` (picture) | Trading: opportunities and prices, each a list with the card of the picked row | 05 |
| `contracts` (mock and picture), `contracts-history` (picture) | Contracts: a short list and the card of the picked contract | 06 |
| `system-map` | superseded 2026-12-11: a system is a level of the Overview map. Kept for the details of the ship panel | none |
| `overview-place` (mock and picture), `overview-place-market`, `overview-place-shipyard` (pictures) | Overview with a place picked: the panel stays, the middle is the map, the market or the shipyard | 01 |
| `ship` (mock), `ship-fly`, `ship-fly-other-systems`, `ship-work`, `ship-cargo`, `ship-parts` (pictures) | one ship, opened from Fleet or a map: the panel stays, the middle is the tool | none |
| `frame-states` | states of the frame: autopilot button, arming, services, operator, panel states | |

Numbers in the mocks that describe a fleet of 64 ships, routes between systems, trade goods and price history are invented to show scale. Bracketed text like `[price]` marks a value nobody had when the mock was drawn. Real at the time: the home system X1-PZ26 (83 waypoints, their types and positions), two ships, 175,000 credits, the knob list.

## Rules that hold on every screen

### The frame

- An L-shaped frame: an elbow top left, a band along the top, a menu down the left. Sizes in the mock: menu 128 px wide, band 30 px high, elbow outer radius 44 px, 4 px black gaps between blocks, a peach block fills the rest of the menu column and ends in a rounded bottom-left corner.
- **Menu**, top to bottom: Overview, Fleet, Autopilot, Trading, Contracts (Galaxy was a section until 2026-12-11; it is now a level of the Overview map. Routes was one until 2026-12-29; it is now a view of Fleet). Each block shows a two-digit number and the name. The current section is the light block. There is no menu entry for a ship, a system or a shipyard.
- **Band**, left to right: a filler that joins the elbow, two short decorative blocks, the services button, the autopilot button, the operator block (initials, or "Log in").
- Under the band: agent name, credits, rank, time to reset, faction, ship count (V-M-Pioneer-Trading/meta#526). "Rank 37 of 127" and "Reset in 6 d 9 h" (on the last day hours and minutes, counted on the shared clock) come from agent-service's stored rank read, sent when the frame mounts and then every 10 minutes, with no game call. A value the read did not answer is "—", and so is everything from it after a failed refetch. The rank opens a band menu: the first three with their credits, our line with its place unless we are one of the three, and when the rank was worked out.
- The frame is the same on every section. Only the area right of the menu changes.

### Panels and buttons

- **Bracket**: a panel has a thick left edge with a rounded top-left corner and a thin top line in one accent colour; its title sits in the top line at the right, on black. This replaces the filled title bar of today's `Panel`. *Changes the rule* in design.md "Components / Panel".
- **Solid bar** is kept for the two things that ask for attention only: open problems (red) and "not at default" (yellow).
- **Joined buttons**: tabs, filters and any group of related actions are blocks side by side with a 3 px gap and one shared rounded outline; the chosen block is bright with black text, the others a dark tint of the same colour with coloured text.
- A single action stays a `PillButton`.

### Colour

- Frame, brackets and joined buttons use orange, tan, peach, lavender and blue only.
- **Green, yellow and red mean state, nothing else**: autopilot armed / paused / aborted, problems, changed values, earnings up or down.
- Kinds of work keep one colour everywhere they appear as a small square or a bar: mining orange, trade green, contract lavender, scout blue, idle grey, manual tan.
- New colours go through tokens in `src/styles/theme.css` (existing rule). Tints used by the mock that have no token yet: `#3a2d22` (dark tan), `#1d2140` (dark blue), `#2b1f3a` (dark lavender), `#221a0c` (selected row), `#15151c` (row), `#0c0c10` (panel fill).

### Behaviour

- **Routes, no router library.** The app has no router today and gets no new dependency for one: sections are hash routes (`#/overview`, `#/fleet`, `#/autopilot/<tab>`, `#/fleet/routes` (the Routes view of Fleet; the older `#/routes` opens it too), `#/trading`, `#/contracts`, `#/system/<systemSymbol>`, `#/ship/<shipSymbol>`, `#/ship/<shipSymbol>/<tool>` with the tool one of fly, work, cargo, parts; the older market and cargo open Cargo, systems opens Parts). Static S3 hosting needs no rewrite rule for hashes. `#/system/<systemSymbol>` is the Overview map opened on that system, not a section of its own; `#/overview` opens it on the system with the most ships. An unknown hash shows Overview, and so does the retired `#/shipyard/<waypointSymbol>`: a ship is bought in the Shipyard tool of a picked place on the map, which has no hash of its own.
- **Signed out**: a visitor sees every screen and every number. Nothing is hidden. The operator block reads "Log in". Controls that change something follow the existing rule: rendered disabled with the reason in `title`, never hidden. (An earlier mock sheet says "not drawn"; the existing rule wins.) The backend refuses every POST, PUT, PATCH and DELETE without a session: V-M-Pioneer-Trading/meta#199.
- **Autopilot button** (see `frame-states`): one button, its colour and label are the state: grey "off" (disarmed), blue "shadow" (armed, shadow), green "armed" (armed, live), yellow "paused", red "aborted". A click opens a small menu: the state in words, earnings per hour, open problems, the actions that apply (Arm…, Go live…, To shadow, Pause, Resume, Abort) and a link to the Autopilot section. Arm… and Go live… open the dialog with the shadow / live choice and the warnings. To shadow (decided 2026-12-30, V-M-Pioneer-Trading/meta#535) is offered while armed live and while paused live: one press arms in Shadow, no dialog. The menu says: no new orders; a ship that is under way still arrives, and its task is kept for the next Live unless the operator confirms a cycle for that ship (meta#484).
- **Pause** means: ships finish the action under way (not the whole step) and start no new one (V-M-Pioneer-Trading/meta#197).
- **A ship on autopilot is not flown by hand.** Set course, dock, orbit, refuel, buy, sell and fitting parts are available only for a ship in manual control; otherwise the screen offers one "Take manual control" button. Needs V-M-Pioneer-Trading/meta#191; until it exists there is no manual control and today's scope gating is the only gate.
- **Spending credits** keeps today's two-step confirmation (design.md "Spend confirmation"), except Buy and Sell in a ship's Cargo tool: there the ticket's one button names the action, the amount and the total, and one click sends it (V-M-Pioneer-Trading/meta#397; product ruling on the ticket, listed as spec drift for the owner to confirm).
- No-data states go through `QueryState` as today.

## Screens

Each entry: what it is for, what is on it, where the data comes from today, what waits for the backend.

### Overview (start screen)

For a glance and for work on the map: is the autopilot earning, is anything wrong, where are the ships, and what is at a place. **One map on three levels; nothing on it leads to another page.** Pictures: `screens/overview.png` (a system, nothing picked), `screens/overview-pick.png` (ship picked, course drawn), `screens/overview-galaxy.png` (galaxy, panel hidden).

- **Levels.** Galaxy (the known systems and the gates between them), system (its waypoints and ships), pick (a ship or a waypoint, shown in the right panel). It starts on the system with the most ships. A click on a system in the galaxy opens that system on the same map.
- **Strip above the map.** Inside a system: a "‹ Back to galaxy" button, the system's name, its counts. On the galaxy level there is no button at the left, only the title. At the right, always: credits per hour (last rollup and the average), open problems (the ones nobody acknowledged: the same number in the autopilot menu and on Status), and the button that hides or shows the right panel.
- **Right panel**, nothing picked. Tabs: Activity (ships per kind of work, "Ships worth a look"), Problems (one row per open problem, each with "Acknowledge", as on Status; with none open and some acknowledged it says "None open · n acknowledged", and the strip says the same), then Ships and Waypoints inside a system, or Systems on the galaxy level. A row in any tab picks its ship, waypoint or system on the map. With something picked the panel is the ship panel or the waypoint panel of "The map inside a system" below.
- **The panel folds away** with one button in the strip; the map then takes the full width. The choice holds while the page is open.
- **Galaxy level.** Systems as points with their name; the home system has a thicker ring. The look (mock `mock/overview.html` on its galaxy level, picture `screens/overview-galaxy.png`): the map's ground is one flat near-black (`#03040a`), without the glow of the system map; a system is a 16 px point in a warm star yellow (`#ffdd88`), grey (`#55556a`) when it is not charted, and only the home system has the orange ring; the name stands under the point, bold, upper case like every label of the frame, on a dark plate so a gate line never crosses it, white for the system last shown and grey for the others; the ships' blocks or names stand under the name; the zoom buttons are at the bottom left, as on the system map, with the level's name between them. A name's normal place is under its point. Where systems stand close, room is given in this order: the home system, systems with ships, the system last shown, the others. A name stands under its point; if that place is taken, over it; if that is taken too, it is left out and comes back on hover, keyboard focus or zooming in, for a system with ships as well. A system's ship blocks go with its name; where neither place holds both, the name stands without them. Only the home system is always named: with both places taken its name stands under its point, partly beneath a neighbour's point. A system's point always wins: points are painted above names and take the press where a name lies over them. Whenever a system's ship blocks are not drawn, the number of its ships is a small badge on its own point, overlapping the point's upper right corner and nowhere else, shown without hover. The Ship screen's "Other systems" map is the same drawing. Below the map one layer is chosen: Ships (a block per kind of work with its count, as in "Ships at fleet scale"; up to three ships are named), Money (credits per hour earned in the system), Traffic (line weight and trips per hour between systems).
- **A click on the map never moves the map** (meta#259). A pick made anywhere else (a panel row, a chip in the waypoint panel, "Send a ship here") brings an off-screen mark into view with the fit margin, and changes no zoom.
- **A ship under way** draws its dashed line from the ship to the destination only; the line gets shorter as it flies and is gone within 0.5 map units of the destination (meta#260). The Ship screen's small map does the same.
- Data today: `GET /api/automation/v1/metrics/context` (credits per hour), `GET /anomalies/digest` (problems, grouped by `dedupeKey`), `GET /autopilot/status`, ships and their tasks, system waypoints, waypoint, market, shipyard.
- Built (meta#298): the galaxy level with the Ships layer and "Back to galaxy" (the known systems and gates: meta#201). Waits: the Money and Traffic layers and so the layer switch (meta#124). "By route" (meta#124); who has a problem (not in the digest).

### Fleet

The list of every ship, made for many. Decided 2026-12-21 as a first version (the operator expects to change it again): **the table is only as wide as its columns, and the card of the picked ship sits beside it**. Mock `mock/fleet.html` (clickable), pictures `screens/fleet.png`, `screens/fleet-ticked.png`.

- **Filters** in one row above the table: the kinds of work as a joined group, each block with its colour and its count (they are the legend; there is no separate bar of shares), and the systems as one drop-down ("All systems ▾", each system with its count). A filter with no ships is not shown.
- **Rows**: tick box, ship, where (the status word and the place in one column: "Docked · X1-SV21 · C3", "Transit · X1-SV21 → X1-FH26"), work (the kind's colour, the kind, its phase), fuel, cargo, earned. There is no flag column: what needs a look stands in the work column in red ("failed 3× in a row"), a pin as "pinned". Ships that need a look come first.
- **A click on a row picks the ship** and shows it in the card: where it is as a sentence, its work, what is wrong when something is, its pin, fuel, cargo, earned, and two joined buttons, **Open ship ›** and **Show on map ›** (the Overview map on the ship's system, with the ship picked). The card has no control of the ship: manual control and Release are on the ship's screen. The first row is picked when the screen opens.
- **Ticking ships** turns the card into the group: "n ships ticked", their names, and the actions that apply, each with the number of ticked ships it applies to: Take manual control, Back to autopilot, Set course…, Replan these…; and Clear. There is no action bar above the table. Ticking sends nothing; Set course and Replan open their dialogs as built.
- Every rule of the group actions stays as built (meta#295, meta#192): which ships an action counts, the gates and reasons, one batch at a time, what is read again.
- **Two views**, switched in the strip: **Ships** (all of the above) and **Routes**.
- **Condition and Siphon** (2026-12-30, picture `screens/fleet-condition.png`): the ship card has a line for the condition of frame, reactor and engine, a part under the threshold in the warning colour with the way to Parts (meta#528); Siphon is a kind of work with its own colour in the filter and the table (meta#516).
- **Routes** (decided 2026-12-29; mock `mock/fleet-routes.html`, picture `screens/fleet-routes.png`): what the fleet flies and what it earns. Not a menu entry.
  - The strip says how many routes and the fleet's net credits per hour, and switches the window: the last hour, 6 h, since the reset.
  - The list, best first: the kind of work with its colour, from where to where, what is carried, how many ships, net credits per hour and per ship; a loss in red. Every kind of work is a row: mining (field to market), contract (where it buys to where it delivers), trade, scouting (which only costs). One more row, **By hand**, holds what the operator bought and sold himself, so the rows add up to the fleet's number.
  - The card of the picked route: net per hour over the window as a chart with a labelled axis and a zero line; what came in and what went out; per ship; cycles finished and how long one takes; the ships on it as links; "Show on map ›", and for a trade "Prices of this good ›". A route that lost money says why in one line.
  - **"Assign a ship to this route…"** in the card (picture `screens/fleet-routes-send.png`): the same list and the same one press as on a trade opportunity (see Trading): the ships that can fly this route, what one cycle would earn each, and "Assign <ship> for one cycle". One cycle, then the ship is free again; Shadow for a free ship, Live only for a ship under manual control. Not offered where another ship makes no sense, with the reason: a trade route that is already flown (one ship per good per buying market), a contract (flown by the ship that holds its cargo), the By hand row.
  - Data: earnings per route from agent-service's ledger (the work label names the route), the ships from the task read.
- Data today: ships, the all-ships task read.
- Waits: "earned" per ship (`GET /api/agent/v1/transactions` may be enough: to be checked when built); the idle pool as a kind (meta#198).

### The map inside a system (a level of Overview; was the System map section)

- Nothing picked: the right panel lists Ships and Waypoints (two tabs). A click on a row or on the map picks.
- Ship picked: the panel shows the ship (picture, kind of work, where, fuel, cargo), quick actions, and "Ship details". A click on a waypoint then draws a course; nothing moves until "Fly there" is confirmed.
- **The ship panel, reworked** (decided 2026-12-31; mock `mock/overview-ship-panel.html`, picture `screens/overview-ship-panel.png`, three states side by side). What the operator changes and where he sees the result are one place.
  - **Head**: the ship's picture, its name as the link to the ship screen (the "Ship details" link at the bottom goes), and ✕ in the corner, which deselects (the Deselect button at the bottom goes).
  - **State**: one large sentence in the state's colour ("In orbit of E50", "Docked at E50", "Under way to B43") with the one switch that applies beside it (Dock, or Go to orbit; none under way). The Docked / Orbit pair goes. Docked, Refuel stands under the sentence with the units and the price.
  - **A course**: "Course to <place> · <units> units", then the four flight modes as a list. Each row says the fuel the trip takes in that mode and whether the ship reaches ("reaches", or how much is short); the ship's own mode is marked. The fuel is the game's rule, the one the autopilot plans with: Cruise and Stealth the distance, Burn twice the distance, Drift 1. A time stands beside it only where the fleet's measured speed gives one. Chosen at the start: the ship's own mode when it reaches, else the fastest mode that does. "Fuel after", one sentence of what would help when a mode is short (where fuel is sold), then "Fly there" and Cancel. "Fly there" sends the chosen mode with the flight, as on the ship screen's Fly tool; when no mode reaches it is shut and says so.
  - **The panel is never hidden with something picked.** A pick of a ship or a place shows the panel, and "Hide panel" on the strip is there only while nothing is picked, so nothing that has to be confirmed is out of sight.
  - Not in this version: marks on the map for places out of reach.
- **Construction** (decided 2026-12-31; mock `mock/overview-construction.html`, picture `screens/overview-construction.png`). A site under construction is a project of its system, not a kind of work to pick.
  - **Where**: a fifth tab of the right panel, "Construction", only in a system that has a site; a block on the strip ("Construction · Jump gate · 41 % · 2 ships") that opens it; on the galaxy level each system says whether its gate is built, under construction (with the percentage) or unknown.
  - **One control**: "Ships that work on it": 0, 1, 2, 3, 5. 0 is off. Above 0 the autopilot picks that many ships (free ships first, then the ones that earn least; never a manual ship or one the operator pinned), and they buy a material, fly to the site and supply it until the number is lowered or nothing is left to bring. The ships and what each is doing are listed under the control. By hand nothing changes: buy in Cargo, fly there, Supply.
  - **What it still needs**: each material with "n of m" and one of three states: sold in this system (the market, its stored price and when it was read, and "at least N cr for the rest"); no seller found in this system; unknown, with how many markets are not read yet. A click on a material marks its sellers on the map and says what it is made from.
  - **To finish**: "at least N cr", the sum over the materials that have a seller at the prices stored now, with the sentence that a price rises while we buy and which material is not in the sum. No forecast of time: under it stands what was brought in the last hours and, from that, how long the rest takes at this pace, marked as measured. Only the reserve floor limits what is spent.
- Place picked, no ship (decided 2026-12-21; mock `mock/overview-place.html`, pictures `screens/overview-place*.png`): **the panel stays, the middle is one tool at a time**, as on the Ship screen.
  - **The panel**: symbol and type; tags for what the place has and lacks (the same tags as the place card of the Ship screen's Fly tool, one rule for both); one line of what we know, with the age of the prices; "Our ships here", each row opening that ship (at a place with a shipyard the row keeps its "Fit ›" link to the ship's Parts, `#/ship/<symbol>/parts`); then three rows, **Map, Market, Shipyard**. A row chooses what the middle shows and says the state of its tool ("5 goods · prices read 4 min ago", "3 ships for sale · prices need a ship docked here"). A place without a market or without a shipyard keeps that row, dim, with "No market here" / "No shipyard here". Under the rows: "Send a ship here…".
  - **Map**: the system map as it is. Every new pick starts here.
  - **Market** (`overview-place-market`): a list only as wide as its content (good, sells at, buys at) and beside it the card of the picked good: both prices, the prices of that good at the other stored markets ("Elsewhere") and "Where to go" (below, both directions), and, when one of our ships docked here has the good aboard, "Open its cargo ›" to that ship's Cargo tool. **Nothing is bought or sold on this screen**: trading is done from a ship, in its Cargo tool.
  - **Shipyard** (`overview-place-shipyard`): see Shipyard below.
  - The chosen tool is local state like the pick, not in the hash. Deselect or a click on empty map returns to the nothing-picked panel and the map.
  - With the right panel hidden, a picked place gets the place card of the Fly tool next to it (rule 2 under Ship), so a pick is never unexplained.
- A click on empty map, or Deselect, clears the pick.
- The picked thing gets a ring and a glow.
- **Construction sites** (built, meta#521). A waypoint under construction carries the mark "Under construction" under its label on the map (the yellow of the construction badge; at every zoom at which the label shows), in the Waypoints list and on the Ship screen's Fly map and its list of places; with a stored site it says how far it is ("40 %"). The place panel has a block "Construction": each material with a bar, "n of m" and when it was read, or "Not read yet" with no numbers. A picked material names the system's markets that sell it, from stored prices; nothing is read for that before the pick. Picking a site reads the stored site only, never the game. **"Read site" / "Read again"** in the block is one game call per press, never automatic, gated like "Re-read gate" (`universe:refresh`). "Our ships here" has "Supply ›" for a ship that carries a needed good. A finished site loses mark and block by itself.
- Ships are drawn as their sprite with a small name chip, as long as a place holds at most three ships.
- **Ships at fleet scale** (`screens/ship-names-at-scale.png`, meta#222). What a place with more than three ships shows depends on zoom:
  - Far (the whole system in view): no ship sprites there. One small block per kind of work with its count, in the kind's colour.
  - Near (the body fills about a third of the map): the ships spread on rings around the body, one ring per kind of work. The chip is the ship's number only (the part of the symbol after the last `-`).
  - At any zoom a click on the blocks opens a small list: the count per kind, the first numbers, and a link to Fleet filtered to that place.
  - Always named in full, at any zoom: the picked ship, ships under way, ships alone at their place, ships in manual control.
- Below the map: zoom buttons and the "show on map" filters by waypoint type.
- **Reuse `src/map` and `src/components/map`.** Zoom, pan, fit, sprites that grow less than distances (`ICON_ZOOM_EXPONENT`), orbitals fanned onto rings, and a ship's place in transit from `departureTime` and `arrival` already exist. The mock re-implements them crudely; do not port its code.
- One layout change is decided: distances from the star are compressed so a wide system fits one screen with its inner waypoints still apart: radius on the chart = `R * (r / rmax) ^ 0.45`, direction unchanged. Cards and labels keep saying real units.
- Waits: the manual-control gate (meta#191).

### Ship

Decided 2026-12-21, replacing the three-column screen. **The right panel stays; the middle is one tool at a time.** Mock `mock/ship.html` (clickable), pictures `screens/ship-*.png`.

Why: three columns of equal weight showed every control at once, while the operator needs one thing at a time. Two rules came out of it and hold for every screen that is reworked after this one:

1. **The action sits next to the thing it acts on.** No row that puts a name at the left edge and its button at the right edge of a wide area. A list is only as wide as its content; what is done with the picked row lives in a card beside the list.
2. **What is picked on a map is explained where it is.** If no side panel shows the picked thing, a small card opens next to it.

- **Strip**: Back, the ship's name and type, "Manual control · you" with "Back to autopilot" (or "Take manual control").
- **Right panel** (always there): the ship's state as one sentence ("Docked at A1", "In orbit of A1", "Under way to B6") with the one switch that applies (Go to orbit / Dock); fuel with Refuel; hold. Below it four rows, **Fly, Work, Cargo, Parts**. A row chooses what the middle shows and carries the current state of its tool as a subtitle ("To C40 · 270 units · not sent yet", "1 possible here: negotiate a contract", "22 of 40 in the hold · market at A1"). A row that cannot be used now is dim and says why.
- **Fly** (`ship-fly`): the system map is the destination picker, the standard map of Overview drawing **only this ship** (decided 2026-12-22; the mock draws marks in place of sprites, which is not built: a schematic look may follow later as its own ticket); there is no destination list beside it (a "List of places" button opens one over the map for a crowded system). A click on a place draws the course; only then a bar at the bottom shows the distance, the flight mode (Drift, Cruise, Burn, Stealth) and "Fly there". Nothing is sent before "Fly there"; a docked ship leaves the dock first. Under way the bar says where to, and the line from the ship to its destination gets shorter.
  - **What is at a place**: a click on any place opens a card next to it: its symbol, type and distance, tags for what it has (market, sells fuel, shipyard, faction base, jump gate and where it leads, mining and what is known of the deposits, and what it lacks: no market), and one line of what we know. The click on the place the ship is at shows the card only. Tags come from stored data; what is not known is said as not known, never guessed. The card takes no pointer events and opens on the side with more room.
  - **Other systems** (`ship-fly-other-systems`): a switch above the map, "This system / Other systems". The second shows the known systems and gates; a click on a system opens the same kind of card (markets, shipyard, ships of ours) and the bar: Jump or Warp, the reason when it is not possible, and one button that is the next useful step ("Fly to the gate I52" when the ship is not at the gate, "Jump" when it is).
- **Work** (`ship-work`): everything the ship does with its own equipment: mine, survey, siphon, refine, scan, chart, negotiate a contract. A short list with what is possible now ("Ready", or the first thing missing), and beside it the card of the picked job: one sentence, its conditions as met or not met, and next to each unmet condition the button that fixes it (Go to orbit, Dock, Set course to the nearest fitting place, Open Parts). One button does the job; its result is said under it. Jobs that are not possible stay in the list with their reason.
- **Cargo** (`ship-cargo`): one list, the hold first ("In the hold · 22 of 40", then the free space), then "Also on this market" when the ship is docked at one. Columns: sells at, buys at, in hold. Beside it the ticket of the picked good: Buy or Sell, the amount (stepper, 1, 10, Max), price, total, credits and hold after, one button with the total; Deliver for a good a running contract wants, Jettison; and "Elsewhere" with "Where to go" for the picked good: each other stored market of the system with its price and age (older than 30 minutes is marked old; markets that trade it with no price read are counted, not listed), and the best one by price with its distance from the ship: where to sell a good aboard, else where to buy it ("here" when this market is no worse). No profit is computed, and no reach or fuel is claimed. One read of the system's stored markets after a pick, shared with Trading and the place panel. Away from a market the hold part stays, with Deliver and Jettison.
  - **Supply** (built, meta#521): a good the construction site still needs has the action "Supply" while the ship is at the site: amount (1, 10, Max: what is still needed, at most what is aboard), one button "Supply n GOOD", one call, no second question (nothing is spent). Afterwards the hold and the site are read again. An unread site offers no Supply and says so, with a link to the place panel. After a 5xx or no answer the goods may be gone: Supply stays shut until a copy reconcile has settled 135 s after the failure (as after an unclear ship purchase), then the ticket points at "Read again".
- **Parts** (`ship-parts`): the blueprint (module bay, mounting points, reactor, engine) and beside it the card of the picked part with Remove to hold or the fitting parts in the hold; under it "The ship as a whole": condition, Repair with its price, Scrap behind a second question.
- Every rule of today's screen stays: the hand-control lock (meta#191), the gates and reasons, one action in flight per ship, what each action invalidates, the fee and requirement rules of outfitting (meta#196).

- **A ship's routine instead of the word "phase"** (decided 2026-12-31; mock `mock/ship-routine.html`, picture `screens/ship-routine.png`). Wherever a ship's task is shown, the phase is read as a place in its routine.
  - **In full**, on the Ship screen's task panel: the routine's steps with the ship's own places filled in ("Fly to the field C44"), the step it is on lit with what it waits for (a cooldown, an arrival), each loop with how far it is where a stored number says so (the hold for "until the hold is full", the delivered units for "until everything is delivered"), when this cycle began, and a link to the routine on the Routines tab.
  - **In one line**, on Fleet's ship card, the ship card of Status and the map's ship panel: the steps as short words, a loop in a frame, the current step lit, and under it "Now: <step> · <what it waits for>".
  - **When it does not run**: a step the ship keeps failing at is red and says the reason and how many times in a row; with the autopilot paused the card says whether the ship finishes the action under way or waits (an action, not the whole step: the routine stays on its step); in Shadow, a ship whose confirmed cycle ended or was interrupted shows the step it stopped on as stopped, not as running, and says that nothing is sent until a cycle is confirmed again; a ship in the operator's hands has no routine and says so, and that after "Back to autopilot" the planner may give it a task; a ship without a task says "No task".
  - The table rows (Fleet, Status) keep the kind and the current step as words; they get no step list.

### Autopilot

One section, four tabs: **Status, Knobs, Log, Routines** (Routines decided 2026-12-31, below; the first three decided 2026-12-22; the Model tab is gone, what it showed is part of Knobs). Status and Knobs follow the rule of the other screens: a list only as wide as its content, and the card of the picked row beside it. `#/autopilot/model` is no tab any more: it opens Knobs on the Model class.

- **Status** (`autopilot-status`):
  - **What the autopilot proposes** (2026-12-30, picture `screens/autopilot-status-buy.png`): a proposal to buy a ship is the first row of the list, above the problems, with its card: the type, the yard and the age of its price, the work it was scored for, what it would earn, the payback, the credits after and who flies to the yard; "Buy <type>…" and then Confirm naming the price (meta#519). On the same tab: "Acknowledge" on a problem's card (meta#514) and "Assign" / "Assign instead" on a ship's options (meta#485).
  - One line on top: credits per hour of the last hour, the average, and the chart in a compact form (its table of values stays behind its disclosure, as built).
  - **One list**: the open problems first (one row per problem, as grouped today), then the plan by ship (one row per ship: where it is, its kind of work and phase). The first row is picked when the tab opens.
  - **The card of a problem**: its title in words, where it is, one sentence, since when and how often, who has it (the delivery state in words), Details; when it names a ship, the joined buttons "Open ship ›" and "Show on map ›".
  - **Acknowledge** (meta#514): on a problem's card, one press, one call, no dialog; disabled with its reason for a visitor and without `fleet:control`. An acknowledged problem is not an open one: it leaves the count and the open list once the digest was read again. Under the open problems one closed line, "Acknowledged · n", lists them; the card of a picked one says who acknowledged it ("You", "Operator", never an id) and when, and "Open again" takes it back. With none open the list says "None open · n acknowledged". A picked problem keeps its card when it is acknowledged; when it is gone from the digest the card says so. A problem that comes back as new is open again by itself; the browser keeps nothing.
  - **The card of a ship**: where it is, its task (kind, phase, target, pin), and "Why this and not something else?": one evaluation read for this ship, only on the press, showing what it does now and the best options with their credits per hour and difference, as in the Fleet's Replan dialog. Then "Open ship ›" and "Show on map ›".
  - Gone: the right column "How good are its decisions" and the plan-changes list (both waited for data that does not exist), and every example row with placeholders.
- **Knobs** (`autopilot-knobs`, `autopilot-knobs-model`):
  - Above the list: the three classes as a joined group (Policy, Alerts, Model), each with its count, and "Changed · n" as a filter of its own (the knobs not at their default, all classes).
  - **The list**: the knobs in their groups (Balance of work, Thresholds, Safety, Timing, Other); a row is the knob's description as its main line, its name small under it, its value, and a mark: "changed" (not at default) or "not saved" (a draft is open).
  - **The card** of the picked knob: description, the editor (the value with − and +, or typed), in use now, default, allowed range, who changed it last when known, Save and "Back to <default>". Why Save is disabled stands under it. A draft is kept while other knobs or classes are looked at, and is never overwritten by a poll.
  - **The Model class is what the planner believes**: each belief is the knob that holds its assumption. Its row says "assumed" or "measured" and shows the value the planner really uses; its card says what the planner uses, from how many observations it was measured, and the assumption (the knob's own value, which is what the editor changes). The class button says how many are measured. "Credits per cycle, field by field" is a block in the card of that belief.
  - Changes of the picked knob (who, when, from, to) with Revert, where the event log has them.
- **Log**: the events, as built: the list and the card of the picked event.
- **Routines** (`autopilot-routines`, decided 2026-12-31; `#/autopilot/routines`). Reading only. A routine is what a ship does in one cycle of a kind of work: a list of steps the service runs (meta#425). The tab shows the routines the service has, as it reports them.
  - **The list**: one row per routine: its name, one sentence, how many ships are on it now, how many steps it has, and what its kind of work earned net over 6 h (from the earnings-by-route read, summed by kind; a dash when unknown).
  - **The routine as a flow**, in the middle: its steps in order, numbered. A loop reads "Repeat until <condition>" above the steps it goes round, which are indented; the end reads "End of the cycle: the ship goes back to the planner". A step is its words ("Fly to the assigned field", "Sell the hold") with its stored name small under it (the phase name, the action, the place), so it can be matched with the log.
  - **Ships on their steps**: each step carries one small block per ship that is on it now (the ship's number in the routine's colour; red for a ship that keeps failing there). So the tab shows where the fleet stands in a routine and where it piles up.
  - **The card of the picked step**: what the action does by itself (going to orbit, docking, topping the tank up, waiting out a cooldown are not steps), the action, the place, the phase name, and the ships on the step with what each is waiting for and a link to the ship.
  - How the interface reads a routine: a decision whose last case leads back to an earlier step is a loop, and its first case names the condition that ends it. Words for actions, places and conditions are the interface's; a name it does not know is shown as it is.
  - Not here: changing or writing a routine (not built in the service).
- Data today: status, anomalies digest, events, knobs, model, metrics context, replan, the evaluation read.
- Waits: groups from the API (meta#194; until then the frontend maps knob names to groups); expected against actual per cycle; the supervisor's answer per problem; what a ship earned.

### Trading

Decided 2026-12-29 (mock `mock/trading.html`, pictures `screens/trading.png`, `screens/trading-prices.png`). Everything on it is read from market-service (meta#480, meta#481, meta#482); the menu entry stays disabled until those reads exist. One system at a time, chosen in the strip; the strip also says how many of the system's markets were read in the last 30 minutes. Two views, switched in the strip, each a list with the card of the picked row:

**Made from** (2026-12-30, picture `screens/trading-made-from.png`): beside the card of a good in Prices, what the good is made from, nested down to the raw goods, each with the market of the shown system that makes it, and one line of what it is used for (meta#523).

- **Opportunities**: where a good is cheap and where it is dear.
  - The list, best first: good, from which market to which, the difference per unit and per batch, and a state: "free" (no ship flies it), "flown" (a ship does), "old price" (a price is older than the planner trades on; the row is dim).
  - The card: the price to buy and the price to sell, each with its age; then **one chart with both prices on one scale** since the last reset, so the gap between the two lines is the profit per unit and can be seen (the scale runs from just under the lowest to just over the highest of the two, never from zero, and says its two ends; the time axis is labelled; each line ends in its current price); the batch size, what a batch costs, the distance; then the ship that flies it (a link to the ship), or why none does (a price is too old, or trading is switched off by its weight). Two joined buttons: "Prices of this good ›" (the other view, on this good) and "Show on map ›".
  - **"Assign a ship…"** (decided 2026-12-29, picture `screens/trading-send.png`): opens, inside the card, the ships that can fly this opportunity, each with what it does now, what one run would earn it and how long it takes; a ship that cannot (no hold, busy for the autopilot) is listed dim with the reason. Picking one and pressing "Assign <ship> for one run" starts exactly one buy-and-sell; then the ship is free again. It is the confirmation of meta#484 from the other side, so the same rules hold: in Shadow for any free ship, in Live only for a ship under manual control, operator only. A row is otherwise a fact about prices, not a plan.
- **Prices**: one good across the markets of the system.
  - The list of goods, each with the number of markets that trade it.
  - The card: one row per market with "Sells at" (what a ship pays there), "Buys at" (what a ship gets there) and the age of the read; the best price of each column is marked, and one line on top says where it is cheapest and where it is best paid. Under the table the price history of the picked market's good since the last reset, a point where the price changed, with a labelled time axis and its low and high. "Show this market on the map ›".
- "Sells at" and "Buys at" are the market's side and are the words for these two prices on this screen.

### Contracts

Decided 2026-12-21, replacing the three panels: **a short list and the card of the picked contract beside it**; Now and History share the layout. Mock `mock/contracts.html` (clickable), pictures `screens/contracts.png`, `screens/contracts-history.png`.

- **Strip**: the title, "Running n · Offered n", the Now / History switch.
- **The list**, only as wide as its content. Now: Running first, then Offered. A row says what is to deliver, where to, the one deadline that matters (due, or accept within) and its state as a word: Delivering, Waiting, Offered, Passed over. History: finished contracts, newest first, with Fulfilled or Ran out. The first row is picked when the view opens.
- **The card** of the picked contract: what and where, the deadline; for a running one how much is delivered and the ship that flies it (a link to that ship), or why no ship works it yet; then the money: paid on accept, paid on fulfil, expected cost, expected profit ("not evaluated yet" for an offer the autopilot has not looked at). For a passed-over offer the reason in words, and directly under it the one button: Fulfill, Accept, or Accept anyway. Why a button is disabled stands under it.
- **What the autopilot accepts** (minimum profit, weight against mining, the link to Knobs) is a small block under the list, not a panel of its own.
- No row of steps (get the goods, fly, deliver, fulfill): drawn once, dropped by the operator as too much.
- A History card says what was paid, what was delivered and the expected profit where one is stored. The profit a contract really made is not shown: nothing stores a contract's cost today.
- The game allows one open contract at a time today, so Now mostly holds one row; the list is built for more.
- **The next contract** (meta#512), from `nextContract` of the decisions read, no read of its own. With nothing running and nothing offered, the empty list says what the autopilot does: contract work off (switched off, paused, aborted, or `contract.taskWeight` 0, with the link to Knobs), asking with a named ship, waiting for a ship at a place with a faction, waiting after a request, or unable to tell. A passed-over offer's card says after which time the next contract can be requested: the offer's accept deadline. In armed Shadow (`pressable`) the empty list carries **Assign**: one press asks the game once, with the read's ship and stamp; disabled with its reason for a visitor and without `fleet:control`. In Live there is no button. A missing or failed read, or a state or reason the screen does not know, shows no line.
- Every rule stays as built: where a contract belongs (`contractGroups`) and the clock, the gates and reasons of Accept, Fulfill and Accept anyway (meta#193), what each press reads again.
- Data today: the stored contracts (`GET /api/agent/v1/copy/contracts`), accept, fulfill; the autopilot's decisions (`GET /api/automation/v1/autopilot/contracts`) for cost, profit, reasons and waiting; the ship tasks for who flies a contract (`contractId`).

### Shipyard

The Shipyard tool of a picked place on the Overview map (in the middle; no screen or hash of its own; `screens/overview-place-shipyard.png`). A list only as wide as its content (ship type, price) and beside it the card of the chosen type: its description from the yard read, its fit (frame, reactor, engine, modules, mounts, cargo, fuel, crew), price, credits after the purchase, and Buy. Buy opens an inline Confirm in the card that names the price; nothing is sent before Confirm. The yard is read only for a waypoint with the SHIPYARD trait, and only once the Shipyard row is opened. Every rule of the purchase stays as built (the gates and their order, a purchase under way blocks Buy everywhere, a purchase outlives the pick).

- A purchase that would leave credits below the knob `credit.reserveFloor` is not possible: Buy is disabled and the screen says "Below the cash floor".
- A new ship joins the idle pool (meta#198); the screen only says so.
- Data today: `GET /api/navigation/v1/waypoints/{symbol}/shipyard`, `POST /api/agent/v1/ships/purchase`, knobs. A yard lists its ship types always; prices and fits only after one of the operator's ships has been there.

## Ship and part art

Decided in December 2026 (boards X and Y of the design artifact) and left out of the first version of this document by mistake. The art is data, in `art/`: `ship-art.json` (the pixel grids and the rules), `ships-preview.png` and the SVG sheets (what it looks like), `ships.py` and `ships2.py` (the generator it came from, for reference).

- **A sprite per frame.** Each of the 16 frames has its own outline, recognisable at map size before colour or label (the explorer's ring, the destroyer's forked nose, the carrier's split deck, the freighters' side pods). The five shared families go.
- **Livery by name.** A ship's symbol picks its hull tone (one of three ramps) and its accent colour (one of eight), by the rule in `ship-art.json`, so two ships of one frame usually differ at a glance, and a ship looks the same on every screen. There are 24 liveries, so two ships can share one: the name stays the identifier. The accents leave out green, yellow and red, which the interface keeps for state; the fixed colours inside a sprite (engine glow, a red wing tip) are art, not state. The hull is no longer tinted by its nav status: the status is said in words on the chip, the panel and the lists.
- **Big enough to see.** At the zoom at which a single ship is the subject (a ship picked, or the map zoomed in on it), the ship is drawn large, top view, with what is fitted showing on the hull (variant A, `v_a.svg`).
- **An icon for every kind of part**: modules, mounts, engines and reactors, 28 glyphs, one colour per kind of part (module, mount, engine, reactor: the colours the Parts tool already uses). A tier shows as one, two or three pips under the glyph. A part the table does not know keeps its text.
- **Where the icons go** (variant B, `v_b.svg`): in the slots of the Parts blueprint (icon in the slot, the name under or beside it), in the mounts and modules lists, on the card of a picked part, and in the Shipyard tool's card of a ship type (its fit as icons with names).

### Goods

Decided 2026-12-31: every trade good that is not a ship part has a sprite of its own, 12 x 12 pixels (72 goods; `art/goods-art.json`, preview `art/goods-preview.png`, the generator `art/goods.py` for reference). The eight ores share three rock shapes and differ by the colour of the vein, the metals are bars in the metal's colour, everything else has its own shape. Frames, reactors, engines, modules, mounts and ships that are sold as goods use the ship and part art above. 12 pixels because a list draws a sprite at 24 px, two screen pixels to one; no sprite is drawn at a size that is not a whole multiple of 12.

Where they go: in front of a good's name wherever a good stands in a list or on a card: the Market tool of a place, the ship's Cargo list and ticket, Trading (Opportunities and Prices), a contract's terms, the materials of a construction site, "Made from". A good the table does not know has no sprite and keeps its text.

## Not in this redesign

- Phone and narrow layouts. Sketches exist; the first version is for a desktop screen. Today's ≤1100 px reflow may be dropped where the frame makes it meaningless, as long as the page still scrolls.
- The fleet mix (floors and ceilings per kind of work): designed, then dropped by the operator.
- Replay of knob changes (meta#190, parked).
