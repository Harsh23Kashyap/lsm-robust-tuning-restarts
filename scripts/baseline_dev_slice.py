"""Baseline on the development slice: released nominal and robust tunings, mean Delta over 2,000 benchmark draws.

Usage: python scripts/baseline_dev_slice.py <out_dir>   (out_dir must not exist yet)
"""
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")

import endure_bridge as eb  # noqa: E402
from prt import integrity  # noqa: E402

N_BENCH = 2000


def main(out_dir):
    os.makedirs(out_dir, exist_ok=False)
    progress = os.path.join(out_dir, "progress.jsonl")
    started = time.time()
    bench = eb.sample_benchmark(10000, seed=0)[:N_BENCH]
    cells = []
    for wi in eb.DEV_WORKLOADS:
        w = eb.EXPECTED_WORKLOADS[wi]
        nom = eb.nominal_design(w)
        c_nom = eb.cost_vector(nom["h"], nom["T"], nom["leveling"])
        cost_nom = bench @ c_nom
        for rho in eb.DEV_RHOS:
            rob = eb.robust_design_released(w, rho)
            c_rob = eb.cost_vector(rob["h"], rob["T"], rob["leveling"])
            d = eb.delta(cost_nom, bench @ c_rob)
            cell = {"workload_idx": wi, "category": eb.CATEGORY[wi], "w": w, "rho": rho,
                    "nominal": nom, "robust": rob,
                    "mean_delta": float(d.mean()), "sd_delta": float(d.std(ddof=1)),
                    "se_delta": float(d.std(ddof=1) / np.sqrt(len(d))),
                    "frac_robust_better": float((d > 0).mean()), "n_bench": int(len(d))}
            cells.append(cell)
            integrity.append_progress(progress, {"t": round(time.time() - started, 2), "workload_idx": wi,
                                                 "rho": rho, "mean_delta": cell["mean_delta"]})
    record = {"slice": {"workloads": list(eb.DEV_WORKLOADS), "rhos": list(eb.DEV_RHOS), "n_bench": N_BENCH,
                        "bench_seed": 0, "lsm": eb.LSM, "endure_commit": eb.ENDURE_COMMIT},
              "seconds": round(time.time() - started, 2), "cells": cells}
    with integrity.open_new(os.path.join(out_dir, "dev-slice.json")) as f:
        json.dump(record, f, indent=1)
    for c in cells:
        print(f"w{c['workload_idx']:<2} {c['category']:<9} rho={c['rho']:<4} "
              f"robust={'lev' if c['robust']['leveling'] else 'tier'} T={c['robust']['T']:.2f} h={c['robust']['h']:.2f} "
              f"mean_delta={c['mean_delta']:+.4f} se={c['se_delta']:.4f}")
    print(f"seconds {record['seconds']}")


if __name__ == "__main__":
    main(sys.argv[1])
