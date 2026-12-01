# src

- endure_bridge.py: imports the released BU-DiSC/endure solvers and cost model from a separate clone at commit 6a67d12 and refuses to run if the three pinned files fail their sha256 check.
- multistart.py: the treatment's start grid (19 starts per policy) and the multi-start robust solve.
- analysis.py: the cohort rule, the Wilson interval, the workload-cluster bootstrap and the pre-registered decision.

Sealed in PROTOCOL.md on 2026-12-01. GNU GPL v3 (see LICENSE). Tests: tests/test_study.py.
