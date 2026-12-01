"""Sealed extension run: released single-start robust tuning (control) versus the multi-start grid (treatment)
on the 220-cell evaluation cohort. Refuses to start if the seal is broken or the output directory exists.

Usage: python scripts/run_extension.py <package_dir> <run_name>
"""
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")

from prt import integrity  # noqa: E402

N_BENCH = 10000
STUCK_OBJ = 1e6
MECHANISM_FLOOR = 0.9


def preflight(pkg, run_name):
    if not os.path.exists(os.path.join(pkg, "results", "freeze.json")):
        raise SystemExit("refusing to run: no seal at results/freeze.json")
    changed = integrity.check_seal(pkg)
    if changed:
        raise SystemExit("refusing to run: seal broken: " + "; ".join(changed))
    out_dir = os.path.join(pkg, "results", "extension", run_name)
    if os.path.exists(out_dir):
        raise SystemExit(f"refusing to overwrite {out_dir}")
    return out_dir


def main(pkg, run_name):
    out_dir = preflight(pkg, run_name)
    import analysis
    import endure_bridge as eb
    import multistart

    os.makedirs(out_dir)
    progress = os.path.join(out_dir, "progress.jsonl")
    started = time.time()
    bench = eb.sample_benchmark(N_BENCH, seed=0)
    nominal = {}
    cells = []
    with integrity.open_new(os.path.join(out_dir, "cells.jsonl")) as out:
        for wi, rho in analysis.cohort():
            w = eb.EXPECTED_WORKLOADS[wi]
            if wi not in nominal:
                nominal[wi] = eb.nominal_design(w)
            nom = nominal[wi]
            cost_nom = bench @ eb.cost_vector(nom["h"], nom["T"], nom["leveling"])
            ctrl = eb.robust_design_released(w, rho)
            c_ctrl = eb.cost_vector(ctrl["h"], ctrl["T"], ctrl["leveling"])
            ctrl["worst_case"] = eb.worst_case_cost(w, c_ctrl, rho)
            treat, runs = multistart.robust_design_multistart(w, rho)
            cell = {"workload_idx": wi, "category": eb.CATEGORY[wi], "w": w, "rho": rho, "nominal": nom,
                    "control": ctrl, "treatment": treat, "failed": treat is None,
                    "control_tiering_stuck": bool(ctrl["obj_tiering"] > STUCK_OBJ),
                    "mean_delta_control": float(eb.delta(cost_nom, bench @ c_ctrl).mean()),
                    "n_starts": len(runs), "n_exit_nonzero": sum(r["exit_mode"] != 0 for r in runs)}
            if treat is None:
                cell.update({"relative_reduction": float("nan"), "improved": False})
            else:
                c_treat = eb.cost_vector(treat["h"], treat["T"], treat["leveling"])
                reduction = (ctrl["worst_case"] - treat["worst_case"]) / ctrl["worst_case"]
                cell.update({"relative_reduction": reduction, "improved": bool(reduction > analysis.THRESHOLD),
                             "mean_delta_treatment": float(eb.delta(cost_nom, bench @ c_treat).mean()),
                             "mean_delta_treatment_vs_control":
                                 float(eb.delta(bench @ c_ctrl, bench @ c_treat).mean())})
            out.write(json.dumps(cell) + "\n")
            out.flush()
            cells.append(cell)
            integrity.append_progress(progress, {"t": round(time.time() - started, 2), "workload_idx": wi,
                                                 "rho": rho, "relative_reduction": cell["relative_reduction"]})

    by_workload = {}
    for c in cells:
        by_workload.setdefault(c["workload_idx"], []).append(c["improved"])
    k, n = sum(c["improved"] for c in cells), len(cells)
    share = k / n
    boot = analysis.cluster_bootstrap(by_workload)
    rho_pos = [c for c in cells if c["rho"] > 0]
    ok = [c for c in cells if not c["failed"]]
    mechanism = float(np.mean([c["control_tiering_stuck"] for c in rho_pos]))
    decision = analysis.decide(share, boot)
    if mechanism < MECHANISM_FLOOR:
        decision = "inconclusive (mechanism check below 0.9)"
    summary = {
        "n_cells": n, "n_improved": k, "share_improved": share,
        "wilson_95": analysis.wilson(k, n), "cluster_bootstrap_95": boot,
        "decision": decision, "failed_cells": len(cells) - len(ok),
        "mechanism_check_tiering_stuck_share_rho_pos": mechanism,
        "treatment_selects_tiering": sum(not c["treatment"]["leveling"] for c in ok),
        "improved_cells_treatment_tiering": sum(c["improved"] and not c["treatment"]["leveling"] for c in ok),
        "improved_cells_write_share_ge_0.33": sum(c["improved"] and c["w"][3] >= 0.33 for c in cells),
        "control_selects_tiering": sum(not c["control"]["leveling"] for c in cells),
        "median_relative_reduction": float(np.median([c["relative_reduction"] for c in ok])),
        "mean_delta_treatment_vs_control": float(np.mean([c["mean_delta_treatment_vs_control"] for c in ok])),
        "cells_treatment_worse_on_benchmark": sum(c["mean_delta_treatment_vs_control"] < 0 for c in ok),
        "seconds": round(time.time() - started, 2),
    }
    with integrity.open_new(os.path.join(out_dir, "summary.json")) as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), sys.argv[2])
