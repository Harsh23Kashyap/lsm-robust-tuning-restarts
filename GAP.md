# Gap: study-031

Paper: Huynh, Chaudhari, Terzi, Athanassoulis, "Towards Flexibility and Robustness of LSM Trees", arXiv 2311.10005v1 (VLDB Journal 33(4), 2024). Code: BU-DiSC/endure at 6a67d12 (GPL-3.0).

## Demonstrated

- Section 8 compares robust tunings (minimize the worst-case expected I/O cost over a KL ball of radius rho around the expected workload, solved through the Lagrangian dual with SciPy SLSQP) with nominal tunings (minimize the cost of the expected workload). The tuning is the size ratio T, Bloom filter bits per entry h and the policy (leveling or tiering).
- Data: 15 expected workloads (Table 4), 15 rho values, and a benchmark set of 10,000 sampled workloads, giving over 2 million comparisons (page 13). Metric: normalized delta throughput from the cost model, not measured time.
- Reported result (Figure 6): robust tunings beat nominal ones on average over the benchmark for unimodal, bimodal and trimodal expected workloads once rho >= 0.5; for the uniform workload nominal wins by about 5%.
- Assumptions: the analytical cost model stands in for the system; T is relaxed to a real number; the benchmark is drawn uniformly over the simplex, independent of the expected workload.

## Reproducible here

- The analytical path runs on a laptop CPU in pip-installed Python. On a 20-cell development slice (4 expected workloads, 5 rho values, 2,000 benchmark draws) the released solvers reproduce the Figure 6 ordering (9 of 9 skewed cells positive at rho >= 0.5; uniform -5.07%) and the Figure 7 tunings for w11 (BASELINE_FIDELITY.md). Label: actual local execution.
- Settings follow experiments/experiment_01.py (N = 1e7, 10 bits per element, rho step 0.25, counts drawn from 0 to 99), not the paper text (1e10 entries, counts from (0, 10000)).
- Not reproducible here within this package: the RocksDB system experiments (Section 9, CMake build of a vendored RocksDB) and the flexible K-LSM designs (Section 10, a cost model that nothing in the released commit imports).

## Weakness

- Solver start for tiering. The released robust tiering solve starts at lambda = 1e20, and on the development slice it never moved: its dual objective equals rho times 1e20 in 16 of 16 cells with rho > 0. The robust tuning is then always leveling, even where the nominal tuning is tiering (w7: tiering, T 8.01). Section 11 says tuning quality "can greatly vary" with initialization; this is a concrete instance in the released code.
- The released dual objective is not tight: on the slice it exceeds the exact worst-case cost of the returned tuning by up to 3.1% (results/power-check.json), so comparisons should use the exact worst case, not the solver's objective.
- Benchmark and settings differ from the text (sampler range, rho grid, system scale). The model is scale free in N at fixed bits per element apart from the 1 MiB buffer floor, so the scale gap should matter little; the sampler gap is untested.
- Relaxed T is evaluated, while the paper says the ceiling is taken before deployment.

## Prior work

- The paper itself names initialization sensitivity as a limitation (Section 11) but does not test restarts. No search of citing or later work was done (quick depth). The closest work met in the reading is the same group's AXE (PVLDB 18(13), 2025), which replaces the numerical solver with a learned tuner; only its first page and README were read, so whether it covers this is unknown.

## Outcomes

- Useful: restarting the robust solve from a fixed grid of starts lowers the exact worst-case cost by more than 1% in at least 10% of the 220 evaluation cells, with the workload-cluster bootstrap 95% lower bound above 5%, and tiering appears among the chosen tunings. That would mean the released single start understates what robust tuning can do for some workloads.
- Tie: the cluster bootstrap 95% upper bound is below 5%. The stuck tiering branch would then not matter, because leveling is the better robust design wherever tiering was blocked.
- Failure or inconclusive: anything between the two, a broken run, or improvements in worst-case cost that come with a lower mean throughput over the benchmark in most improved cells.
