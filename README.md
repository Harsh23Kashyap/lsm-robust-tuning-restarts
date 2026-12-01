# Restarting the Endure LSM tuning solver: an independent study

This study checks one question against the released code of Huynh et al., "Towards Flexibility and Robustness of LSM Trees", VLDB Journal 33(4) 2024 (arXiv 2311.10005v1), code BU-DiSC/endure at commit 6a67d12.

Built by Harsh Kashyap. An independent study of "Towards Flexibility and Robustness of LSM Trees"; not affiliated with or endorsed by its authors.

## Question

Does the released robust tuning solver return worse robust tunings than its own objective allows because of where it starts? The protocol (PROTOCOL.md) was sealed on 2026-12-01 at 15:05:39 +0530, before either arm solved a cohort cell.

## Finding

Label: actual local execution, separately implemented local validation, clean rerun.

Restarting both policies (leveling and tiering) from 19 starts each lowered the exact worst-case KL-ball cost by more than 1% in 3 of 220 cells (share 0.014; Wilson 95% interval 0.005 to 0.039; workload-cluster bootstrap 95% interval 0.000 to 0.027). The pre-registered target was a share of at least 0.10, which needed 22 improved cells. It was missed, and under the pre-registered rule the result is a tie.

The control is the released single-start solve, called the way create_workload_uncertainty_tunings.py calls it. It picks leveling in 220 of 220 cells. Its tiering branch never leaves the lambda = 1e20 start in 209 of 209 cells with rho > 0, but in those cells the stuck branch costs less than 1% of the worst-case objective, because leveling wins them anyway.

The 3 improved cells are all at rho = 0 (w4, w9 and w12). In the same 3 cells the treatment is worse than the control by more than 1% on the 10,000-workload benchmark mean (-0.62, -0.43, -0.36; actual local execution only, not independently recomputed). FINDINGS.md also reports a policy difference at rho = 0, found in the released code under the code's own settings (N = 1e7, the code's sampler); it is not a test of the paper's Figure 6.

## What was reproduced, extended and measured

- Reproduced (actual local execution): a 20-cell development slice of the baseline with 2,000 benchmark draws. The reported ordering holds: 9 of 9 skewed cells positive at rho >= 0.5, and the uniform workload at -0.0507 against the text's "modest 5%". The full 15 x 16 x 10,000 replication of Figure 6 was not run.
- Extended: the multi-start treatment (19 starts per policy, which includes the control's starts) against the released single start, on a cohort fixed before the run: 15 expected workloads by 16 values of rho (0 to 3.75 in steps of 0.25), minus the 20 development cells, which leaves 220.
- Measured per cell: the exact worst-case cost of each arm, the chosen policy, the mean over 10,000 benchmark workloads, and the SLSQP exit mode of every start (2,149 of 8,360 treatment starts ended with a non-zero exit mode, against 0 of 220 chosen control solves).

## The site

`website/` builds a static page: the question and what the paper showed, then our finding with its control, one chart, results by setting, and an inspector that opens any of the 220 cells with its source line in `results/extension/run-1/cells.jsonl` and exports it as JSON. `website/tools/check_export.py` checks an export against `data.json` and, inside this folder, against `cells.jsonl`.

## Install and run

Commands run from this folder.

1. Environment: follow `environment/README.md` (uv 0.11.31, Python 3.12, pinned numba, numpy, scipy and pytest, and a clone of BU-DiSC/endure at commit 6a67d12). `src/endure_bridge.py` and the scripts read the clone and the research toolkit (`prt.integrity`, not part of this release) from fixed paths set at the top of each file. Change them if your layout differs; those files are sealed, so record the change as an amendment.
2. Tests: `environment/.venv/bin/python -m pytest -q tests` (10 tests; 10 of 10 passed on 2026-12-01).
3. Validator on the saved run (plain Python 3, standard library only, about 8 s): `python3 -B validate/validate_extension.py . run-1 "$(mktemp -d)/validation.json"`. It prints `"passed": true`.
4. Rerun comparison: `python3 -B validate/compare_rerun.py . run-1 rerun-1 "$(mktemp -d)/rerun.json"`. It prints `0 differences`.
5. A new extension run (about 95 s; the runner refuses an existing run name): `environment/.venv/bin/python -B scripts/run_extension.py . run-2`, then compare it with step 4's command, using `run-2` in place of `rerun-1`.
6. Site: `cd website && npm ci && npm run build && npm run check`, then `npm run preview` (binds 127.0.0.1). `SITE_BASE` sets the base path (default `./`).

## Evidence labels

- actual local execution: run on one laptop on 2026-12-01, with receipts in `results/`.
- separately implemented local validation: recomputed by `validate/validate_extension.py`, which imports nothing from `src/` or `scripts/` (21 of 21 checks pass; 8 of 8 planted corruptions rejected).
- clean rerun: rerun with empty bytecode and numba caches; `cells.jsonl` came out byte-identical.
- locally frozen: fixed in PROTOCOL.md before the run.
- locally QA checked: the site passed 39 of 39 local QA checks on localhost.
- unrun: not executed.

## Limits

- Scope: the analytical cost model of the released commit, leveling and tiering only, relaxed (real) T, the code's sampler, N = 1e7 at 10 bits per element. Nothing here covers RocksDB measurements, K-LSM designs, integer T or the paper-text sampler.
- The validator took its cost formulas from the released cost_function.py, so a misreading shared by the paper code and the validator would not be caught.
- 19 starts per policy: a finer search could find lower worst-case costs.
- The design resolves an effect spread over 4 or more of the 15 workloads, not one confined to 3 or fewer (`results/power-check-mde.txt`).
- The benchmark figures were not independently recomputed.

## Licenses and credits

- `src/`, `scripts/` and `tests/` import GPL-3.0 code from BU-DiSC/endure and are distributed under the GNU GPL v3. Everything else written for this study (`validate/`, `website/`, the documents) is under the MIT License. Both texts are in LICENSE.
- The paper and BU-DiSC/endure belong to their authors. No endure file is copied here. See THIRD_PARTY_NOTICES.md and DATA_AND_LICENSES.md.
