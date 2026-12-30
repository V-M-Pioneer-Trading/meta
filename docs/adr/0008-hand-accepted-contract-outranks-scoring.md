# A hand-accepted contract outranks the planner's scoring, and carries a flag on its row

An operator who accepts a passed-over contract (meta#193) bypasses `contract.minProfitThreshold` only. With the default threshold of 0 every passed-over offer has an expected profit of 0 or less, and the planner never assigns work that scores at or below zero, so scoring alone would leave a hand-accepted contract waiting for its deadline. The contract row therefore carries `operator_accepted`, and the planner treats a flagged contract as viable whatever its score and assigns it ahead of mining, scouting and unflagged contracts, as long as `contract.taskWeight` is above 0 and the reserve floor allows it. A pin to another kind still wins; a ship in manual control is not assigned. The Evaluate read lists such a contract first at 0% with its real credits per hour.

## Considered Options

1. Leave scoring alone. Lost because the operator's acceptance would never turn into work at the default threshold; the criterion "a ship is assigned on the next assignment" could not hold.
2. Allow "Accept anyway" only for offers with a positive expected profit. Lost because at the default threshold no offer qualifies and the button is dead.
3. Score a flagged contract at a fixed high value. Lost because Evaluate would report a made-up credits-per-hour figure, and the planner's decision record would stop meaning what it says.
4. **A flag on the row and precedence in the choice (chosen).** The price is a second ranking rule in shared scoring (`assignTarget`, `evaluateShip`, the shadow preview, replan, `release()`) and one boolean column that previous images ignore.

## Consequences

The operator's per-contract choice beats the weights, but not the knobs that express a prohibition: `contract.taskWeight` 0 refuses the press, the reserve floor gates the assignment, and a pin or manual control still outranks it. The floor gate is assignment-time on the estimate frozen at evaluation (`totalPayment - expectedProfit`); `contractTask.ts` buys with no floor check, for hand-accepted and autopilot contracts alike. An offer the planner cannot work (no market sells the good, no route) is not acceptable by hand.

A confirmed cycle (meta#484) may work an accepted contract at `contract.taskWeight` 0, because the operator chose it for that one cycle. The hand-accept press still answers `contracts-off`.

Source: meta#193, operator decisions of 2026-12-13 and tech-lead plan rulings confirmed by product.
