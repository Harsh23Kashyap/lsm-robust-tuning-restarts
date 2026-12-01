# Baseline fidelity: study-031

Sections Reported, Ours and Tolerance were written on 2026-12-01 at about 14:57, before the dev-slice ordering run (scripts/baseline_dev_slice.py, started 14:58). Exposure note: a preflight at about 14:55 solved the w11 nominal and robust tunings while checking that numba 0.68.1 runs the released code, so the Figure 7 tuning comparison below is not blind. The ordering check (Delta over benchmark workloads) had not been run when the tolerance was written. Both are logged in results/exposure-ledger.md.

## Reported

- Figure 6 (page 13) and its text: the mean normalized delta throughput Delta_w(Phi_N, Phi_R) over the benchmark set B is positive for unimodal, bimodal and trimodal expected workloads when rho >= 0.5 (text: "over 95%" improvement on average), and slightly negative for the uniform expected workload (text: nominal wins by "a modest 5%"). Plateau values read from the plot for rho >= 1.5: about 1.5 (unimodal), 1.15 (bimodal), 0.65 (trimodal), -0.05 (uniform). These are category averages read by eye, not printed numbers.
- Figure 7 (page 14), printed tunings for w11 = (33%, 33%, 33%, 1%): nominal leveling T 47.0, h 4.4 (Figure 8a); robust rho = 0: leveling T 46.3, h 4.4; rho = 0.25: T 11.9, h 2.3; rho = 1: T 8.2, h 1.0; rho = 2: T 5.5, h 1.0.
- The authors release code only. There are no released outputs, logs or checkpoints in the repository at 6a67d12, so this is a small rerun of the released solvers, not a replay.

## Ours

- Released solvers imported unchanged from BU-DiSC/endure at 6a67d12 (cost_function.py, nominal.py, workload_uncertainty.py, sha256 pinned in src/endure_bridge.py). The robust design is the released choice: tiering and leveling solved from (h, T) = (5, 20), keep the lower dual objective.
- Settings follow experiments/experiment_01.py, not the paper text: N = 1e7 entries, 10 bits per element (M = 1e8 bits), E = 8192 bits, B = 4, phi = 1, s = 0; rho grid 0 to 3.75 in steps of 0.25 (16 values). The cost model is scale free in N when bits per element are fixed, except for the 1 MiB buffer floor in the h bound, so N = 1e7 versus the paper's 1e10 should change little; not checked at 1e10.
- Benchmark: the released sampler (counts randint(100), not the paper's (0, 10000)), seed 0, first 2,000 of the 10,000 draws.
- Development slice only: expected workloads w0 (uniform), w1 (unimodal), w7 (bimodal), w11 (trimodal); rho in {0, 0.25, 0.5, 1, 2}; 20 cells. One workload per category, so category averages from Figure 6 are not directly comparable.
- Cost per benchmark workload is computed as w_hat . c(Phi) with c(Phi) = (Z0, Z1, Q, W) from the released CostFunction, once per tuning. The released calculate_cost is the same linear sum, so this only changes summation order.
- Relaxed (real) T is evaluated, as experiment_01.py does; no ceiling.

## Tolerance

Stated before the ordering run.

1. Ordering (pass or fail): mean Delta over the 2,000-workload slice is above 0 for w1, w7 and w11 at each rho in {0.5, 1, 2} (9 of 9 cells), and at most +0.02 for w0 at rho in {1, 2}.
2. Magnitude (reported, not gating): for the skewed workloads at rho = 2, mean Delta within a factor of 2 of the Figure 6 plateau read for its category (unimodal 1.5, bimodal 1.15, trimodal 0.65).
3. Figure 7 tunings (not blind, see the exposure note): same policy, |T difference| <= 0.5 and |h difference| <= 0.2 for the nominal tuning and the four robust tunings.

## Verdict

Run: results/baseline/run-1/dev-slice.json, receipt results/baseline/receipt-dev-slice.json.gz (return code 0, 7.4 s wall, 3.5 s inside the script), progress log results/baseline/run-1/progress.jsonl. Label: actual local execution.

1. Ordering: within tolerance. Mean Delta is positive in 9 of 9 skewed cells at rho >= 0.5 (smallest +0.151, w1 at rho = 0.5, standard error 0.0011). For w0 it is -0.0507 at rho = 1 and rho = 2 (standard error 0.0015), which matches the text's "modest 5%".
2. Magnitude at rho = 2: 2 of 3 within a factor of 2. w7 (bimodal) +1.78 against a plateau read of 1.15; w11 (trimodal) +1.26 against 0.65 (factor 1.94). w1 (unimodal, 97% empty lookups) is +0.18 against 1.5, outside. One unimodal workload of 4 cannot stand for the category average, so this stays a note, not a failure.
3. Figure 7 tunings: within tolerance (not blind); 9 of the 10 numbers equal the printed values after rounding to one decimal, and robust T at rho = 0 is 46.246, which rounds to 46.2 against the printed 46.3. Nominal leveling T 47.00, h 4.45; robust rho = 0: T 46.25, h 4.44; rho = 0.25: T 11.85, h 2.26; rho = 1: T 8.18, h 1.00; rho = 2: T 5.49, h 1.00.

Decision: the baseline reproduces the reported ordering on the development slice. Two things seen here feed the extension. First, the released tiering branch never moves from its start at lambda = 1e20: its dual objective equals rho times 1e20 in 16 of 16 cells with rho > 0 and is about 3e4 to 4e4 in the 4 cells with rho = 0, so every robust tuning in the slice is leveling. Second, the nominal tuning of w7 is tiering (T 8.01, h 7.77), so for w7 the robust and nominal tunings differ in policy even at rho = 0 (mean Delta +0.93 at rho = 0, where the paper's text says the two should be close).
