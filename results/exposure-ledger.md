# Exposure ledger: study-031

What was computed or seen before the protocol seal, 2026-12-01.

| Time (about) | What | Cells or data | Arm |
|---|---|---|---|
| 14:55 | Preflight: nominal and released robust tunings of w11 at rho 0, 0.25, 1, 2; tiering branch objectives seen | 4 development cells | control only |
| 14:58 | Dev-slice baseline (results/baseline/run-1) | 20 development cells (w0, w1, w7, w11 x rho 0, 0.25, 0.5, 1, 2), benchmark draws 1 to 2,000 of seed 0 | control and nominal |
| 15:00 | Power check (results/power-check.json) from the dev-slice file plus exact worst-case cost of the 20 control tunings | same 20 cells | control only |
| 15:01 | Cluster-level detectable effect (results/power-check-mde.txt), synthetic improvement patterns only | no solver output | none |

- The treatment (multi-start grid) has not been solved on any cell, development or evaluation.
- No evaluation cell (the 220 cells in analysis.cohort()) has been solved by either arm.
- The evaluation uses all 10,000 benchmark draws of seed 0, which include the 2,000 draws seen on the development slice. The independent unit is the cell, and the development cells are excluded from the cohort.
