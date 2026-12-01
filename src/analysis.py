"""Analysis for the sealed protocol: cohort rule, Wilson interval, workload-cluster bootstrap, decision."""
import math

import numpy as np

import endure_bridge as eb

THRESHOLD = 0.01          # a cell counts as improved when worst-case cost drops by more than 1%
SUPPORT_POINT = 0.10      # hypothesis supported: at least 10% of cells improved ...
SUPPORT_LOWER = 0.05      # ... and the cluster bootstrap 95% lower bound above 5%
TIE_UPPER = 0.05          # tie: cluster bootstrap 95% upper bound below 5%
BOOT_REPS = 5000
BOOT_SEED = 20261201


def cohort():
    """All 15 expected workloads x 16 rho values, minus the 20 development cells: 220 cells."""
    dev = {(wi, rho) for wi in eb.DEV_WORKLOADS for rho in eb.DEV_RHOS}
    return [(wi, rho) for wi in range(len(eb.EXPECTED_WORKLOADS)) for rho in eb.RHO_GRID if (wi, rho) not in dev]


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def cluster_bootstrap(improved_by_workload, reps=BOOT_REPS, seed=BOOT_SEED):
    """Resample expected workloads with replacement; the statistic is the pooled share of improved cells."""
    keys = sorted(improved_by_workload)
    k = np.array([sum(improved_by_workload[w]) for w in keys], dtype=float)
    n = np.array([len(improved_by_workload[w]) for w in keys], dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(keys), size=(reps, len(keys)))
    stats = k[idx].sum(axis=1) / n[idx].sum(axis=1)
    return (float(np.quantile(stats, 0.025)), float(np.quantile(stats, 0.975)))


def decide(share, boot_ci):
    lo, hi = boot_ci
    if share >= SUPPORT_POINT and lo > SUPPORT_LOWER:
        return "supported"
    if hi < TIE_UPPER:
        return "tie"
    return "inconclusive"
