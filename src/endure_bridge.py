"""Thin layer over the released Endure solvers (BU-DiSC/endure at 6a67d12, GPL-3.0).

The released modules are imported from the shared cache, never copied. Their sha256
values are pinned here and checked before import, so a changed checkout fails loudly.
This file is part of a GPL-3.0 derivative work; see environment/README.md.
"""
import hashlib
import math
import os
import sys

import numpy as np
from scipy.optimize import minimize_scalar

ROOT = "../.."
ENDURE = os.path.join(ROOT, "cache/repos/endure/endure")
ENDURE_COMMIT = "6a67d12ba60cb546cc5dc747312ed2e30025ae28"
PINNED = {
    "lsm_tree/cost_function.py": "2ac9f6f0870a13dbe79b813ce7a32ef8cf9ed0beb3d27b3c7d21f7ffceb36b65",
    "lsm_tree/nominal.py": "7421f77e5cbeeac8c30dcff9bbac1f19bd80ccf49245981f4da3fa8c0116d752",
    "robust/workload_uncertainty.py": "7fcf2b8cb011a928976a8fe95d484864941565ba86714ebaade1d6bdfb1e6169",
}

# Table 4 of the paper; same order and values as experiments/experiment_01.py.
EXPECTED_WORKLOADS = [
    (0.25, 0.25, 0.25, 0.25),
    (0.97, 0.01, 0.01, 0.01), (0.01, 0.97, 0.01, 0.01), (0.01, 0.01, 0.97, 0.01), (0.01, 0.01, 0.01, 0.97),
    (0.49, 0.49, 0.01, 0.01), (0.49, 0.01, 0.49, 0.01), (0.49, 0.01, 0.01, 0.49),
    (0.01, 0.49, 0.49, 0.01), (0.01, 0.49, 0.01, 0.49), (0.01, 0.01, 0.49, 0.49),
    (0.33, 0.33, 0.33, 0.01), (0.33, 0.33, 0.01, 0.33), (0.33, 0.01, 0.33, 0.33), (0.01, 0.33, 0.33, 0.33),
]
CATEGORY = ["uniform"] + ["unimodal"] * 4 + ["bimodal"] * 6 + ["trimodal"] * 4

# experiment_01.py sets N = 1e7 and 10 bits per element; the other values are config/robust-lsm-trees.yaml.
LSM = {"N": 1e7, "phi": 1.0, "s": 0.0, "B": 4, "E": 8192, "M": 10 * 1e7}
RHO_GRID = [i * 0.25 for i in range(16)]  # np.arange(0, 4, 0.25) in experiment_01.py

DEV_WORKLOADS = (0, 1, 7, 11)
DEV_RHOS = (0.0, 0.25, 0.5, 1.0, 2.0)


def verify_release():
    problems = []
    for rel, digest in PINNED.items():
        with open(os.path.join(ENDURE, rel), "rb") as f:
            got = hashlib.sha256(f.read()).hexdigest()
        if got != digest:
            problems.append(f"{rel}: sha256 {got} != pinned {digest}")
    return problems


def _load():
    problems = verify_release()
    if problems:
        raise RuntimeError("released Endure files changed: " + "; ".join(problems))
    if ENDURE not in sys.path:
        sys.path.insert(0, ENDURE)
    from lsm_tree.cost_function import CostFunction
    from lsm_tree.nominal import NominalWorkloadTuning
    from robust.workload_uncertainty import WorkloadUncertainty
    return CostFunction, NominalWorkloadTuning, WorkloadUncertainty


CostFunction, NominalWorkloadTuning, WorkloadUncertainty = _load()


def make_cf(w, leveling=True):
    z0, z1, q, wr = w
    return CostFunction(LSM["N"], LSM["phi"], LSM["s"], LSM["B"], LSM["E"], LSM["M"], leveling, z0, z1, q, wr)


def cost_vector(h, T, leveling):
    """Expected I/Os per operation (Z0, Z1, Q, W); C(w, Phi) is the dot product with w."""
    cf = make_cf((0.25, 0.25, 0.25, 0.25), leveling)
    return np.array([cf.Z0(h, T), cf.Z1(h, T), cf.Q(h, T), cf.W(h, T)], dtype=float)


def sample_benchmark(n, seed=0):
    """Same draws as jobs/sample_uncertain_workloads.py: counts randint(100), normalized, rounded to 4 places."""
    np.random.seed(seed)
    out = np.empty((n, 4))
    for i in range(n):
        counts = np.random.randint(100, size=4)
        out[i] = np.around(counts / np.sum(counts), 4)
    return out


def nominal_design(w):
    """Released NominalWorkloadTuning over leveling and tiering, as in create_workload_uncertainty_tunings.py."""
    d = NominalWorkloadTuning(make_cf(w)).get_nominal_design(is_leveling_policy=None)
    return {"h": float(d["M_h"]), "T": float(d["T"]), "leveling": bool(d["is_leveling_policy"]), "cost": float(d["cost"])}


def robust_design_released(w, rho):
    """Released single-start robust solve: tiering and leveling from (h, T) = (5, 20), keep the lower dual objective."""
    ru = WorkloadUncertainty(make_cf(w))
    tier = ru.get_robust_tiering_design(rho, nominal_design=None)
    lev = ru.get_robust_leveling_design(rho, nominal_design=None)
    d = tier if tier["obj"] < lev["obj"] else lev
    return {"h": float(d["M_h"]), "T": float(d["T"]), "leveling": bool(d["is_leveling_policy"]),
            "obj": float(d["obj"]), "exit_mode": int(d["exit_mode"]),
            "obj_tiering": float(tier["obj"]), "obj_leveling": float(lev["obj"])}


def worst_case_cost(w, c, rho):
    """sup of w_hat . c over {w_hat : KL(w_hat || w) <= rho}, by the convex dual
    min over lam > 0 of lam * rho + lam * log(sum_i w_i exp(c_i / lam))."""
    w = np.asarray(w, dtype=float)
    c = np.asarray(c, dtype=float)
    if not np.all(np.isfinite(c)):
        return math.inf
    if rho <= 0:
        return float(w @ c)
    cmax = float(c.max())

    def dual(log_lam):
        lam = math.exp(log_lam)
        z = (c - cmax) / lam
        return lam * rho + cmax + lam * math.log(float(w @ np.exp(z)))

    res = minimize_scalar(dual, bounds=(-25.0, 25.0), method="bounded", options={"xatol": 1e-10})
    return float(min(res.fun, cmax))


def delta(cost_nominal, cost_robust):
    """Normalized delta throughput of Section 8.1: (1/C_R - 1/C_N) / (1/C_N); positive when robust is better."""
    return cost_nominal / cost_robust - 1.0
