# Ideas: study-031

## Candidates

1. Multi-start robust solve. Solve the released dual objective from a fixed grid of starts per policy (including the released starts) and keep the tuning with the lowest exact worst-case cost. Tests the Section 11 limitation directly, at no new modelling cost. Chosen.
2. Integer size ratio at evaluation. Evaluate nominal and robust tunings with T rounded up to an integer, as Section 5.2 says deployment does, and count how many comparisons change sign. Cheap, but closer to a fidelity check than a question.
3. Benchmark sampler as written in the paper. Redraw the 10,000 benchmark workloads with counts from (0, 10000) instead of the released 0 to 99 and recompute Figure 6. Resolves a code and paper difference; the expected answer is a tie, since both draws are close to uniform on the simplex.

## Novelty check

Not searched (quick depth). The closest paper met in the reading: AXE, "A Task Decomposition Approach to Learned LSM Tuning" (Huynh, Saha, Chaudhari, Athanassoulis, PVLDB 18(13), 2025, https://www.vldb.org/pvldb/vol18/p5582-huynh.pdf), from the same group; it moves LSM tuning to a learned model. I read only its first page and the repository README, so I cannot say whether it reports restart effects for the robust solver. The paper under study raises initialization sensitivity in Section 11 without testing restarts.

## Chosen hypothesis

Mechanism: the released robust tiering solve starts at lambda = 1e20. The tiering dual objective then stays at about rho times 1e20 (16 of 16 development cells with rho > 0), and the code keeps the leveling branch. Restarting tiering at lambda in {1, 100} and over a 3 by 3 grid of (h, T) should let the tiering branch reach real solutions; this is the prediction under test, not a result.

Prediction: across the 220 evaluation cells, the restart grid lowers the exact worst-case KL-ball cost by more than 1% in at least 10% of cells (workload-cluster bootstrap 95% lower bound above 5%), with the improved cells concentrated in expected workloads with a write share of 33% or more, and with tiering chosen in those cells.

Outcomes that can be told apart:
- Supported: the share and bound above are met, and tiering is chosen in improved cells.
- Tie: the cluster bootstrap 95% upper bound is below 5%. Leveling is the better robust design even when tiering can converge.
- Different mechanism: cells improve but the treatment still picks leveling (a better leveling start, not the tiering branch).
- Inconclusive: anything else, or worst-case gains that come with lower mean throughput over the benchmark in most improved cells.
