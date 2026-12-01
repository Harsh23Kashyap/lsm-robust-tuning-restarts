# Findings: study-031

Paper: Huynh et al., "Towards Flexibility and Robustness of LSM Trees", VLDB Journal 33(4) 2024 (arXiv 2311.10005v1). Code: BU-DiSC/endure at commit 6a67d12. Question: does the released robust tuning solver return worse robust tunings than its own objective allows because of where it starts? Protocol sealed 2026-12-01 at 15:05:39 +0530, before either arm solved a cohort cell.

## Primary result

Label: actual local execution, separately implemented local validation, clean rerun.

Restarting both policies (leveling and tiering) from 19 starts each lowered the exact worst-case KL-ball cost by more than 1% in 3 of 220 cells (share 0.014; Wilson 95% interval 0.005 to 0.039; workload-cluster bootstrap 95% interval 0.000 to 0.027). The pre-registered target was a share of at least 0.10, and it was missed. Under the pre-registered rule the result is a tie: the bootstrap upper bound (0.027) is below the 5-point equivalence margin. 0 of 220 cells failed.

The 3 improved cells are all at rho = 0: w4 (write share 0.97, reduction 36%), w9 (write share 0.49, 15%) and w12 (write share 0.33, 11%). In each, the treatment picks tiering. Outside these 3 cells the largest reduction is 0.39%, and the median reduction over all 220 cells is 3.4e-9.

## Control beside it

The control is the released single-start solve, called the way create_workload_uncertainty_tunings.py calls it: tiering from (h 5, T 20, lambda 1e20), leveling from (h 5, T 20, lambda 1), keep the lower dual objective. It picks leveling in 220 of 220 cells. Its tiering branch never moves from the lambda = 1e20 start: in 209 of 209 cells with rho > 0 the tiering dual objective equals rho x 1e20 (predicted 100%, observed 100%). The treatment includes the control's starts, so no cell can get worse on the primary endpoint, and none did beyond solver noise (smallest recomputed reduction -1.3e-16).

So the stuck branch is real, but for rho > 0 it costs less than 1% of the worst-case objective in every cell. Leveling wins those cells anyway.

## The rho = 0 cells

At rho = 0 the KL ball has radius 0, so the worst-case cost is the expected cost and the robust problem is the nominal one. In w4, w9 and w12 the nominal tuning is tiering, and the treatment's tuning has the nominal cost to 4 decimals (1.6152, 1.6337, 1.2762). The control returns leveling at a higher cost (2.5213, 1.9226, 1.4326). In this setup the released robust solve at rho = 0 differs in policy from the nominal tuning in 3 of the 11 rho = 0 cohort cells. Page 13 of the paper says robust tunings at rho = 0 are very close to the nominal ones. The setup differs from the paper's text (N = 1e7 instead of 1e10, the code's sampler instead of the text's), and which cost model produced the journal's Figure 6 is still open, so this is a difference found in the released code under the code's own settings, not a test of Figure 6.

## Benchmark secondary

Label: actual local execution only. The validator recounted and re-averaged these numbers but did not recompute the 10,000-workload benchmark.

Over 10,000 benchmark workloads, the mean normalized delta throughput against the nominal tuning is 0.977 for the control and 0.962 for the treatment. Treatment against control averages -0.0065. The treatment is worse than the control on the benchmark mean in 84 of 220 cells, and worse by more than 1% in 3: the same 3 improved cells (-0.62, -0.43, -0.36). In those 3 cells the control's mean delta against nominal is 1.808, 0.879 and 0.618, and the treatment's is 0.002, 0.001 and 0.001. The 3 cells where restarts lower the worst-case cost by more than 1% are the same 3 cells where they lose more than 1% on the benchmark mean.

## What failed

- The hypothesis. The target share of 0.10 needed at least 22 improved cells; 3 improved.
- The predicted mechanism. The mechanism check covered rho > 0 cells (209 of 209 stuck), but none of those cells improved by more than 1%; all 3 gains are at rho = 0. The write-share and tiering parts of the prediction held in 3 of 3.
- SLSQP convergence in the treatment: 2,149 of 8,360 treatment starts ended with a non-zero exit mode, with at least one in each of the 220 cells. 0 of 220 chosen control solves did. Each kept tuning is inside the bounds and scored by its exact worst-case cost whatever its exit mode, so what these failures can cost is better tunings the search missed.

## Checks

- Validation (separately implemented local validation, validate/validate_extension.py, imports nothing from src/ or scripts/): 21 of 21 checks pass and 8 of 8 planted corruptions are rejected. It recomputes the worst case by the primal exponential tilt with bisection, not the producer's dual. Worst-case costs match within a relative 6.7e-16 over 440 tunings, and 0 of 440 exceed the solver's dual objective. The closest cell sits 0.0061 from the 1% threshold. Its own cluster bootstrap gives 0.000 to 0.0273 and the same tie.
- Clean rerun (empty bytecode and numba caches, same locked environment): cells.jsonl is byte-identical to run 1, and 440 of 440 worst-case values are bitwise equal. Run 1 took 94.3 s and the rerun 96.6 s.
- Baseline on the 20-cell development slice: the reported ordering holds (9 of 9 skewed cells positive at rho >= 0.5; uniform -0.0507 against the text's "modest 5%").

## Limits

- Scope: the analytical cost model of the released commit, leveling and tiering only, relaxed (real) T, the code's sampler (counts randint(100)), N = 1e7 at 10 bits per element. Nothing here covers RocksDB measurements, K-LSM designs, integer T or the paper-text sampler.
- The validator took its cost formulas from the released cost_function.py. A misreading shared by the paper code and the validator would not be caught.
- The treatment grid has 19 starts per policy. A finer search could find lower worst-case costs that this one misses.
- The cohort has 15 expected workloads. The design resolves an effect spread over 4 or more of them and cannot resolve one confined to 3 or fewer (results/power-check-mde.txt); the tie call rests on the bootstrap upper bound of 0.027.
- The benchmark figures were not independently recomputed.

## Unrun

- Candidate ideas 2 and 3 in IDEAS.md (integer T; the paper-text sampler). No runner is written.
- The full 15 x 16 x 10,000 baseline replication of Figure 6. Only the 20-cell development slice ran (scripts/baseline_dev_slice.py).
- An independent reimplementation of the benchmark sampler, needed before the benchmark figures can carry a validation label.
- The system experiments of Section 9 (RocksDB build).
