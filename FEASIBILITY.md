# Feasibility: study-031

Checked 2026-12-01 on this laptop (Apple silicon, macOS 25.6).

## Tools

- uv 0.11.31 (Homebrew); Python 3.12.13 managed by uv (the system Python 3.14 was not used, to stay inside numba's supported range).
- Locked packages (environment/uv.lock): numba 0.68.1, llvmlite 0.50.0, numpy 2.5.5, scipy 1.18.1, pytest 9.2.0 and their pytest dependencies. 11 packages resolved.

## Install commands used

```
cd projects/study-031/environment
uv lock --python 3.12
uv sync --python 3.12
```

## Pinned inputs

- BU-DiSC/endure, commit 6a67d12ba60cb546cc5dc747312ed2e30025ae28, GPL-3.0, shallow clone in cache/repos/endure. Imported unchanged, with sha256 checked before import (src/endure_bridge.py):
  - endure/lsm_tree/cost_function.py 2ac9f6f0870a13dbe79b813ce7a32ef8cf9ed0beb3d27b3c7d21f7ffceb36b65
  - endure/lsm_tree/nominal.py 7421f77e5cbeeac8c30dcff9bbac1f19bd80ccf49245981f4da3fa8c0116d752
  - endure/robust/workload_uncertainty.py 7fcf2b8cb011a928976a8fe95d484864941565ba86714ebaade1d6bdfb1e6169
- Read for settings, not imported: experiments/experiment_01.py (c8a63f9a...2d9d7b4a), jobs/create_workload_uncertainty_tunings.py (f0d1a8a4...5111ce06), jobs/sample_uncertain_workloads.py (aca9bbbc...5788c43b). The benchmark sampler is reimplemented in src/endure_bridge.py because the released one imports dill through its exporter; a test checks the first 300 draws are identical.
- Paper: arXiv 2311.10005v1, sha256 53adaf7e01175c42775aab57cd359bb73b8cc54e25236b05971a231736664104.

## Preflight results

- numba 0.68.1 compiles and runs the released jitclass cost model; the first call took about 4 s including compilation.
- Tests: 10 of 10 passed (tests/test_study.py), covering the pins, the sampler match, the exact worst-case cost against a sampled bound, the cohort rule, the decision rule, the runner refusals and the runner plumbing with a stub treatment.
- Dev-slice baseline: 4 nominal solves and 40 robust branch solves plus 20 x 2,000 cost evaluations in 3.5 s (results/baseline/receipt-dev-slice.json.gz).
- Extension: 220 cells, 38 SLSQP solves per cell (19 starts per policy). Not timed; unrun.
- Disk: the environment is the only sizeable item (.venv, excluded from manifests).
