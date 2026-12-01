# Substance: study-031

## What an expert learns

In the released endure code the robust tiering solve never leaves its lambda = 1e20 start when rho > 0, yet restarting both policies from 19 starts each lowers the exact worst-case cost by more than 1% in only 3 of 220 cells, all at rho = 0, so for rho > 0 the leveling tunings the solver returns hold up against its own objective in this setup.

## Strongest objection

The check uses the released analytical cost model, the code's sampler and N = 1e7, and the validator took its cost formulas from the same cost_function.py, so it cannot say whether the journal's Figure 6 came from this model, and a grid of 19 starts per policy (2,149 of 8,360 of them ending with a non-zero SLSQP exit mode) could still miss lower worst-case tunings that a finer search would find.

## Auditor verdict

Accept (auditor, 2026-12-01). All 14 claims trace to their evidence with no disagreeing number, the primary endpoint was separately recomputed (3 of 220 cells, decision tie) and the clean rerun is byte identical, so this is a validated null result with a concrete mechanism, not a thin package. The objection above stands as the main limit: the check covers the released analytical cost model under the code's settings, and its validator shares that model's formulas.
