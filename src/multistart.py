"""Treatment arm: the released robust dual objective solved from a fixed grid of starts per policy.

Same objective, bounds, method and ftol as robust/workload_uncertainty.py; only the starting points differ.
The released starts are included, so the treatment can never pick a worse tuning than the control.
"""
import itertools

import numpy as np
from scipy.optimize import Bounds, minimize

import endure_bridge as eb

H0 = (1.5, 5.0, 8.5)
T0 = (4.0, 20.0, 60.0)
LAMBDA0 = (1.0, 100.0)
ONE_MIB_BITS = 1024 * 1024 * 8


def starts(leveling):
    released = (5.0, 20.0, 1.0, 1.0) if leveling else (5.0, 20.0, 1e20, 1.0)
    grid = [(h, t, lam, 1.0) for h, t, lam in itertools.product(H0, T0, LAMBDA0)]
    return [released] + grid


def solve_one(w, rho, leveling, x0):
    cf = eb.make_cf(w, leveling)
    ru = eb.WorkloadUncertainty(cf)
    ru.rho = rho
    cf.is_leveling_policy = leveling
    h_upper = (cf.M / cf.N) - (ONE_MIB_BITS / cf.N)
    bounds = Bounds([1, 2, 0.1, -np.inf], [h_upper, 100, np.inf, np.inf], keep_feasible=True)
    sol = minimize(fun=ru.calculate_objective, x0=np.array(x0, dtype=float), method="SLSQP",
                   bounds=bounds, options={"ftol": 1e-12, "disp": False})
    h, T = float(sol.x[0]), float(sol.x[1])
    c = eb.cost_vector(h, T, leveling)
    return {"h": h, "T": T, "leveling": leveling, "obj": float(sol.fun), "exit_mode": int(sol.status),
            "x0": list(x0), "worst_case": eb.worst_case_cost(w, c, rho)}


def robust_design_multistart(w, rho):
    """Best tuning over all starts and both policies, ranked by the exact worst-case KL-ball cost."""
    runs = [solve_one(w, rho, lev, x0) for lev in (False, True) for x0 in starts(lev)]
    finite = [r for r in runs if np.isfinite(r["worst_case"])]
    if not finite:
        return None, runs
    best = min(finite, key=lambda r: r["worst_case"])
    return best, runs
