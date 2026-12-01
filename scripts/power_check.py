"""Discriminating-power check on the development slice (before the seal). Uses only control-arm numbers.

Usage: python scripts/power_check.py <dev-slice.json> <out.json>
"""
import json
import math
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")

import analysis  # noqa: E402
import endure_bridge as eb  # noqa: E402
from prt import integrity  # noqa: E402


def main(dev_path, out_path):
    cells = json.load(open(dev_path))["cells"]
    skewed = [c for c in cells if c["workload_idx"] != 0 and c["rho"] >= 0.5]
    uniform = [c for c in cells if c["workload_idx"] == 0 and c["rho"] >= 1.0]
    z_skewed = min(c["mean_delta"] / c["se_delta"] for c in skewed)
    z_uniform = max(c["mean_delta"] / c["se_delta"] for c in uniform)

    gaps = []
    for c in cells:
        r = c["robust"]
        wc = eb.worst_case_cost(c["w"], eb.cost_vector(r["h"], r["T"], r["leveling"]), c["rho"])
        gaps.append((r["obj"] - wc) / wc)

    n = len(analysis.cohort())
    precision = {}
    for p in (0.05, 0.10, 0.50):
        lo, hi = analysis.wilson(round(p * n), n)
        precision[str(p)] = {"wilson_95": [lo, hi], "half_width": (hi - lo) / 2,
                             "half_width_if_15_clusters": 1.96 * math.sqrt(p * (1 - p) / 15)}
    record = {"n_cohort_cells": n,
              "ordering_min_z_skewed_rho_ge_0.5": z_skewed, "ordering_max_z_uniform_rho_ge_1": z_uniform,
              "dual_obj_minus_exact_worst_case_relative": {"min": min(gaps), "max": max(gaps)},
              "threshold": analysis.THRESHOLD, "precision_at_cohort_size": precision}
    with integrity.open_new(out_path) as f:
        json.dump(record, f, indent=1)
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
