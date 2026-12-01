# Protocol: study-031, restarts for the robust LSM tuning solver

## Status at registration

UNRUN; locally frozen. Registered 2026-12-01 before any evaluation cell was solved by either arm (results/exposure-ledger.md). The baseline on the development slice is done (BASELINE_FIDELITY.md, within tolerance on ordering).

## Question

Does the released robust tuning solver of Huynh et al. (BU-DiSC/endure at 6a67d12) return worse robust tunings than its own objective allows, because of where it starts?

## Hypothesis

The released tiering solve starts at lambda = 1e20 and stays there (16 of 16 development cells with rho > 0), so the robust tuning is always leveling. Restarting both policies from a fixed grid of starts lowers the exact worst-case KL-ball cost by more than 1% in at least 10% of the 220 evaluation cells, mostly in expected workloads with a write share of at least 33%, with tiering chosen there.

## Data

- No external data. Expected workloads: the 15 of Table 4 (src/endure_bridge.py, same order as experiment_01.py).
- Benchmark: 10,000 workloads from the released sampler rule (counts randint(100), normalized, rounded to 4 places), seed 0.
- Cost model settings from experiment_01.py: N = 1e7, 10 bits per element, E = 8192, B = 4, phi = 1, s = 0; relaxed T.

## Evaluation cohort

Rule fixed now: every (expected workload, rho) pair over the 15 workloads and rho in {0, 0.25, ..., 3.75} (16 values), minus the 20 development cells (w0, w1, w7, w11 at rho 0, 0.25, 0.5, 1, 2): 220 cells (analysis.cohort(), tested). The development slice was used only for the baseline and the power check before the seal.

## Methods

- Control and treatment share the released objective (WorkloadUncertainty.calculate_objective), bounds (h in [1, M/N minus 1 MiB/N], T in [2, 100], lambda >= 0.1), SLSQP with ftol 1e-12.
- Treatment (src/multistart.py): for each policy, 19 starts: the released start plus (h, T, lambda) over {1.5, 5, 8.5} x {4, 20, 60} x {1, 100}, eta = 1. Keep the solution with the lowest exact worst-case cost across both policies.
- Exact worst-case cost of a tuning: sup of w_hat . c(Phi) over KL(w_hat || w) <= rho, through the one-dimensional convex dual min over lambda of lambda rho + lambda log sum_i w_i exp(c_i / lambda) (src/endure_bridge.worst_case_cost, tested against a sampled bound).
- Mechanism check (one): the share of cohort cells with rho > 0 where the control's tiering branch ends with a dual objective above 1e6. Predicted: 100%. If it is far below, the stated mechanism is wrong even if cells improve.
- Runner: scripts/run_extension.py, launched as `cd toolkit && python3 -m prt heavy -- <venv python> scripts/receipt_run.py results/extension/receipt-run-1.json.gz 3600 -- <venv python> scripts/run_extension.py <pkg> run-1`. It checks the seal, refuses existing output, writes cells.jsonl, progress.jsonl and summary.json.

## Control

The released single-start solve exactly as create_workload_uncertainty_tunings.py calls it: tiering from (5, 20, lambda 1e20, eta 1), leveling from (5, 20, 1, 1), keep the lower dual objective. It is the strongest equally informed control available: same objective, inputs and solver; the released code offers no other start except the nominal design, which create_workload_uncertainty_tunings.py does not use.

## Primary endpoint

Share of the 220 cells where (worst-case cost of control minus worst-case cost of treatment) divided by the control's worst-case cost exceeds 0.01. Numerical target: at least 0.10.

## Analysis plan

- Independent unit: the cell. Cells share an expected workload, so clustering is by expected workload (15 clusters, 14 or 15 cells each after removing development cells).
- Interval: Wilson 95% on cells (reported) and a workload-cluster bootstrap 95% interval (5,000 resamples, seed 20261201) that drives the decision.
- Decision (analysis.decide): supported if the share is at least 0.10 and the bootstrap lower bound is above 0.05; tie if the bootstrap upper bound is below 0.05; otherwise inconclusive. Equivalence margin for a tie: 5 percentage points.
- Minimum detectable effect (results/power-check-mde.txt): with every rho > 0 cell improved in k workloads, k = 4 gives share 0.255 and bootstrap lower bound 0.065 (supported), k = 3 gives 0.205 and lower bound 0 (inconclusive). So the design resolves an effect spread over 4 or more of 15 workloads and cannot resolve one confined to 3 or fewer.
- Discordant-pair floor: the treatment includes the control's starts, so no cell can get worse on the primary endpoint and every discordant cell favours the treatment. A supported call needs at least 22 improved cells (0.10 x 220), which the share rule already implies.
- Precision at this cohort size: Wilson half-width 0.040 at a share of 0.10 and 0.066 at 0.5; under full clustering (15 effective units) 0.152 and 0.253 (results/power-check.json).
- The endpoint is deterministic (no sampling in the solvers); the only seed is the benchmark's (0) and the bootstrap's (20261201).
- Inconclusive also when the mechanism check is below 0.9 (run_extension.py overrides the decision label).

## Secondary measures

- Cells where the treatment picks tiering, and improved cells where it does (mechanism label: tiering branch versus a better leveling start).
- Improved cells with write share at least 0.33.
- Mean Delta over the 10,000 benchmark workloads: treatment robust versus nominal, control robust versus nominal, and treatment versus control; count of cells where the treatment is worse than the control on the benchmark mean.
- Median relative reduction; count of non-zero SLSQP exit modes.

## Costs

220 cells x 38 SLSQP solves (8,360 solves) plus 220 x 3 cost evaluations over 10,000 workloads. Not timed; the development slice solved 44 problems in 3.5 s including compilation. CPU only, no network. The receipt wrapper times out at 3,600 s; it runs under prt heavy.

## Rerun tolerance

A clean rerun must give the same improved-cell count and decision. Per-cell worst-case costs must agree within a relative 1e-9; SLSQP should be deterministic with the same machine and locked versions, so a larger difference counts as a reproducibility failure to report.

## Failure handling

- A crash or timeout keeps the receipt and partial cells.jsonl; the rerun goes into a new run directory with an AMENDMENT-1.md explaining the change.
- A cell where every treatment start gives a non-finite worst-case cost is recorded as a failure of that cell and counted as not improved.
- Any change to the sealed files after the seal makes the runner refuse to start; changes go through an amendment and a new seal file.

## Validation scope

The finding covers the analytical cost model of the released commit, leveling and tiering only, relaxed T, the code's sampler, N = 1e7 at 10 bits per element. It says nothing about RocksDB measurements, K-LSM designs, integer T or the paper-text sampler. A separate validator (a different agent, not importing src/) recomputes the worst-case costs from cells.jsonl.

## Unrun

- The extension run itself (command in Methods). Unrun at registration.
- Candidate ideas 2 and 3 in IDEAS.md (integer T; paper-text sampler).
- Full 15 x 16 x 10,000 baseline replication of Figure 6 (only the 20-cell development slice ran).
- System experiments of Section 9 (RocksDB build).
