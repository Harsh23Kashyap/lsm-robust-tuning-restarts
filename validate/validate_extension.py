"""Separately implemented validator for one extension run (cells.jsonl, summary.json, progress.jsonl).

Written from PROTOCOL.md and the cost model of Huynh et al. (leveling and tiering, as released at
6a67d12), without importing anything from src/ or scripts/. The KL-ball worst case is computed by the
primal exponential tilt with bisection, a different method from the producer's dual minimisation.

Usage: python validate/validate_extension.py <package_dir> <run_name> <output_json>
"""
import copy
import hashlib
import json
import math
import os
import random
import sys

N, BITS_PER_ELEMENT, E, B, PHI, S = 1e7, 10.0, 8192, 4, 1.0, 0.0
M = BITS_PER_ELEMENT * N
H_MAX = M / N - 8 * 2 ** 20 / N
RHOS = [0.25 * k for k in range(16)]
DEV = {(wi, r) for wi in (0, 1, 7, 11) for r in (0.0, 0.25, 0.5, 1.0, 2.0)}
THRESHOLD, TARGET, TIE_MARGIN, STUCK_OBJ, MECHANISM_FLOOR = 0.01, 0.10, 0.05, 1e6, 0.9
WC_RTOL = 1e-6


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def n_levels(h, T, ceil=True):
    lv = math.log(N * E / (M - h * N) + 1) / math.log(T)
    return math.ceil(lv) if ceil else lv


def false_positive(h, T, level, L):
    return T ** (T / (T - 1)) / T ** (L + 1 - level) * math.exp(-h * math.log(2) ** 2)


def cost_vector(h, T, leveling):
    """Per-operation costs (empty point read, non-empty point read, range read, write)."""
    mbuff = M - h * N
    L = n_levels(h, T)
    fps = {i: false_positive(h, T, i, L) for i in range(1, L + 1)}
    z0 = sum(fps.values()) * (1 if leveling else T - 1)
    n_full = sum((T - 1) * T ** (i - 1) * mbuff / E for i in range(1, L + 1))
    z1 = 0.0
    for i in range(1, L + 1):
        run_prob = mbuff * T ** (i - 1) / (n_full * E)
        earlier = sum(fps[k] for k in range(1, i - 1))
        own = 0.0 if leveling else (T - 2) / 2 * fps[i]
        z1 += (T - 1) * run_prob * (1 + earlier + own)
    lr = n_levels(h, T, ceil=False)
    q = S * N / B + (lr if leveling else lr * (T - 1))
    wr = (T - 1) * (1 + PHI) * lr / B
    wr = wr / 2 if leveling else wr / T
    return [z0, z1, q, wr]


def worst_case(w, c, rho):
    """sup of p . c over KL(p || w) <= rho; the maximiser is p_t proportional to w exp(t c)."""
    supp = [i for i in range(len(w)) if w[i] > 0]
    if rho <= 0:
        return sum(w[i] * c[i] for i in supp)
    cmax = max(c[i] for i in supp)
    top = sum(w[i] for i in supp if c[i] == cmax)
    if rho >= -math.log(top):
        return cmax

    def tilt(t):
        a = [math.log(w[i]) + t * (c[i] - cmax) for i in supp]
        m = max(a)
        z = [math.exp(x - m) for x in a]
        s = sum(z)
        p = [x / s for x in z]
        kl = sum(pj * (math.log(pj) - math.log(w[i])) for pj, i in zip(p, supp) if pj > 0)
        return kl, sum(pj * c[i] for pj, i in zip(p, supp))

    lo, hi = 0.0, 1.0
    while tilt(hi)[0] < rho and hi < 1e15:
        hi *= 2
    for _ in range(300):
        mid = 0.5 * (lo + hi)
        if tilt(mid)[0] < rho:
            lo = mid
        else:
            hi = mid
    return tilt(0.5 * (lo + hi))[1]


def wilson(k, n, z=1.959963984540054):
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [centre - half, centre + half]


def cluster_bootstrap(flags_by_workload, n_boot=5000, seed=20261201):
    rng = random.Random(seed)
    keys = sorted(flags_by_workload)
    shares = []
    for _ in range(n_boot):
        pick = [keys[rng.randrange(len(keys))] for _ in keys]
        k = sum(sum(flags_by_workload[x]) for x in pick)
        n = sum(len(flags_by_workload[x]) for x in pick)
        shares.append(k / n)
    shares.sort()
    return [shares[int(0.025 * n_boot)], shares[int(0.975 * n_boot) - 1]]


def run_checks(cells, summary, progress):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    keys = [(c["workload_idx"], c["rho"]) for c in cells]
    cohort = [(wi, r) for wi in range(15) for r in RHOS if (wi, r) not in DEV]
    check("cohort membership is the protocol rule (15 x 16 minus 20 development cells)",
          sorted(keys) == cohort and len(set(keys)) == len(keys) == 220, f"{len(set(keys))} unique of {len(keys)}")
    check("cells are in cohort order (workload, then rho)", keys == cohort)
    prog_keys = [(p["workload_idx"], p["rho"]) for p in progress]
    prog_rr = all(p["relative_reduction"] == c["relative_reduction"] for p, c in zip(progress, cells))
    check("progress.jsonl matches cells.jsonl line for line", prog_keys == keys and prog_rr,
          f"{len(progress)} progress lines")

    by_w = {}
    for c in cells:
        by_w.setdefault(c["workload_idx"], set()).add((tuple(c["w"]), c["category"]))
    w_ok = all(len(v) == 1 for v in by_w.values()) and all(
        abs(sum(c["w"]) - 1) < 1e-9 and min(c["w"]) >= 0 for c in cells)
    check("each workload has one weight vector and category, weights sum to 1", w_ok)

    bounds_ok = all(1 - 1e-9 <= c[arm]["h"] <= H_MAX + 1e-9 and 2 - 1e-9 <= c[arm]["T"] <= 100 + 1e-9
                    for c in cells for arm in ("control", "treatment") if c[arm])
    check("every tuning is inside the protocol bounds (h in [1, 9.161], T in [2, 100])", bounds_ok)

    sel_ok = all(c["control"]["obj"] == (c["control"]["obj_leveling"] if c["control"]["leveling"]
                                         else c["control"]["obj_tiering"])
                 and c["control"]["obj"] <= max(c["control"]["obj_leveling"], c["control"]["obj_tiering"])
                 and c["control"]["obj"] == min(c["control"]["obj_leveling"], c["control"]["obj_tiering"])
                 for c in cells)
    check("control keeps the policy with the lower dual objective", sel_ok)

    stuck_flag_ok = all(c["control_tiering_stuck"] == (c["control"]["obj_tiering"] > STUCK_OBJ) for c in cells)
    rho_pos = [c for c in cells if c["rho"] > 0]
    stuck = sum(c["control"]["obj_tiering"] > STUCK_OBJ for c in rho_pos)
    at_start = sum(abs(c["control"]["obj_tiering"] / (c["rho"] * 1e20) - 1) < 1e-9 for c in rho_pos)
    mechanism = stuck / len(rho_pos)
    check("mechanism flag recomputed from obj_tiering > 1e6", stuck_flag_ok and
          mechanism == summary["mechanism_check_tiering_stuck_share_rho_pos"],
          f"{stuck} of {len(rho_pos)} rho > 0 cells; obj_tiering equals rho x 1e20 in {at_start} of {len(rho_pos)}")

    max_nom, max_wc, dual_viol, rr_diff = 0.0, 0.0, 0, 0.0
    recomputed_rr = []
    for c in cells:
        nom = c["nominal"]
        cn = cost_vector(nom["h"], nom["T"], nom["leveling"])
        max_nom = max(max_nom, abs(sum(a * b for a, b in zip(c["w"], cn)) / nom["cost"] - 1))
        wc = {}
        for arm in ("control", "treatment"):
            t = c[arm]
            wc[arm] = worst_case(c["w"], cost_vector(t["h"], t["T"], t["leveling"]), c["rho"])
            max_wc = max(max_wc, abs(wc[arm] / t["worst_case"] - 1))
            if wc[arm] > t["obj"] * (1 + 1e-9):
                dual_viol += 1
        rr = (wc["control"] - wc["treatment"]) / wc["control"]
        recomputed_rr.append(rr)
        rr_diff = max(rr_diff, abs(rr - c["relative_reduction"]))
    check("nominal cost recomputed from the cost model (w . c)", max_nom < 1e-9, f"max relative diff {max_nom:.2e}")
    check("worst-case costs recomputed by exponential tilt match cells.jsonl", max_wc < WC_RTOL,
          f"max relative diff {max_wc:.2e} over 440 tunings, tolerance {WC_RTOL}")
    check("weak duality: recomputed worst case never exceeds the solver's dual objective", dual_viol == 0,
          f"{dual_viol} of 440 violations")
    check("relative reductions recomputed", rr_diff < WC_RTOL, f"max absolute diff {rr_diff:.2e}")
    check("no cell gets worse beyond solver noise (treatment includes the control starts)",
          min(recomputed_rr) > -WC_RTOL, f"min recomputed reduction {min(recomputed_rr):.2e}")
    margin = min(abs(r - THRESHOLD) for r in recomputed_rr)
    check("no cell sits within tolerance of the 1% threshold", margin > 1e-4, f"closest distance {margin:.4f}")

    improved = [r > THRESHOLD for r in recomputed_rr]
    flags_ok = all(i == c["improved"] for i, c in zip(improved, cells))
    k, n = sum(improved), len(cells)
    check("improved flags recomputed from the worst-case costs", flags_ok)
    check("n_improved and share recomputed", k == summary["n_improved"] and n == summary["n_cells"]
          and k / n == summary["share_improved"], f"{k} of {n}")
    wl = wilson(k, n)
    check("Wilson 95% interval recomputed", all(abs(a - b) < 1e-12 for a, b in zip(wl, summary["wilson_95"])),
          f"{wl[0]:.4f} to {wl[1]:.4f}")
    flags = {}
    for i, c in zip(improved, cells):
        flags.setdefault(c["workload_idx"], []).append(i)
    boot = cluster_bootstrap(flags)
    if k / n >= TARGET and boot[0] > TIE_MARGIN:
        decision = "supported"
    elif boot[1] < TIE_MARGIN:
        decision = "tie"
    else:
        decision = "inconclusive"
    if mechanism < MECHANISM_FLOOR:
        decision = "inconclusive (mechanism check below 0.9)"
    check("decision recomputed with a separately coded cluster bootstrap", decision == summary["decision"],
          f"own bootstrap {boot[0]:.4f} to {boot[1]:.4f}; producer {summary['cluster_bootstrap_95']}")

    ok_cells = [c for c in cells if not c["failed"]]
    counts = {
        "failed_cells": len(cells) - len(ok_cells),
        "treatment_selects_tiering": sum(not c["treatment"]["leveling"] for c in ok_cells),
        "improved_cells_treatment_tiering": sum(i and not c["treatment"]["leveling"] for i, c in zip(improved, cells)),
        "improved_cells_write_share_ge_0.33": sum(i and c["w"][3] >= 0.33 for i, c in zip(improved, cells)),
        "control_selects_tiering": sum(not c["control"]["leveling"] for c in cells),
        "cells_treatment_worse_on_benchmark": sum(c["mean_delta_treatment_vs_control"] < 0 for c in ok_cells),
    }
    bad = [key for key, v in counts.items() if v != summary[key]]
    check("secondary counts recounted", not bad, json.dumps(counts) + (f" mismatched {bad}" if bad else ""))
    srr = sorted(recomputed_rr)
    med = 0.5 * (srr[n // 2 - 1] + srr[n // 2])
    check("median relative reduction recomputed", abs(med - summary["median_relative_reduction"]) < WC_RTOL,
          f"{med:.3e}")
    mean_tc = sum(c["mean_delta_treatment_vs_control"] for c in ok_cells) / len(ok_cells)
    check("mean treatment versus control benchmark delta re-averaged from per-cell values",
          abs(mean_tc - summary["mean_delta_treatment_vs_control"]) < 1e-12,
          f"{mean_tc:.6f}; the 10,000-workload benchmark itself was not recomputed")
    starts = sum(c["n_starts"] for c in cells)
    nonzero = sum(c["n_exit_nonzero"] for c in cells)
    ctrl_nonzero = sum(c["control"]["exit_mode"] != 0 for c in cells)
    check("start counts", starts == 38 * 220, f"{nonzero} of {starts} treatment starts non-zero exit; "
          f"{ctrl_nonzero} of {n} chosen control solves")
    improved_cells = [(c["workload_idx"], c["rho"], round(r, 4)) for i, r, c in zip(improved, recomputed_rr, cells) if i]
    recomputed = {"primary_endpoint": k / n, "n_improved": k, "n_cells": n, "wilson_95": wl,
                  "cluster_bootstrap_95_own": boot, "decision": decision, "mechanism_share": mechanism,
                  "improved_cells": improved_cells, **counts, "median_relative_reduction": med}
    return checks, recomputed


def corruptions(cells, summary):
    def reorder(cs, s):
        cs[10], cs[11] = cs[11], cs[10]

    def score_change(cs, s):
        cs[50]["treatment"]["worst_case"] *= 0.98

    def swap_scores(cs, s):
        cs[5]["control"]["worst_case"], cs[120]["control"]["worst_case"] = \
            cs[120]["control"]["worst_case"], cs[5]["control"]["worst_case"]

    def membership_drop(cs, s):
        del cs[30]

    def membership_dev_cell(cs, s):
        cs[0]["rho"] = 0.5

    def label_flip(cs, s):
        cs[70]["improved"] = not cs[70]["improved"]

    def summary_count(cs, s):
        s["n_improved"] += 1

    def policy_flip(cs, s):
        cs[90]["treatment"]["leveling"] = not cs[90]["treatment"]["leveling"]

    return [("reorder two cells", reorder), ("change one treatment worst-case score by 2%", score_change),
            ("swap two control scores", swap_scores), ("drop one cell", membership_drop),
            ("replace a cell by a development cell", membership_dev_cell), ("flip one improved label", label_flip),
            ("raise n_improved in summary.json", summary_count), ("flip one treatment policy", policy_flip)]


def main(pkg, run_name, out_path):
    run_dir = os.path.join(pkg, "results", "extension", run_name)
    paths = {name: os.path.join(run_dir, name) for name in ("cells.jsonl", "summary.json", "progress.jsonl")}
    cells = [json.loads(x) for x in open(paths["cells.jsonl"])]
    summary = json.load(open(paths["summary.json"]))
    progress = [json.loads(x) for x in open(paths["progress.jsonl"])]
    checks, recomputed = run_checks(cells, summary, progress)
    tests = []
    for name, corrupt in corruptions(cells, summary):
        cs, s = copy.deepcopy(cells), copy.deepcopy(summary)
        corrupt(cs, s)
        try:
            bad_checks, _ = run_checks(cs, s, progress)
            failed = [c["name"] for c in bad_checks if not c["ok"]]
        except (KeyError, IndexError, ValueError, ZeroDivisionError) as exc:
            failed = [f"error: {type(exc).__name__}"]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed})
    inputs = {os.path.relpath(p, pkg): sha256(p) for p in paths.values()}
    inputs["PROTOCOL.md"] = sha256(os.path.join(pkg, "PROTOCOL.md"))
    record = {"validator": "validate/validate_extension.py", "label": "separately implemented local validation",
              "run": f"results/extension/{run_name}", "inputs": inputs,
              "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
              "checks": checks, "corruption_tests": tests, "recomputed": recomputed}
    with open(out_path, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"passed": record["passed"], "failed": [c["name"] for c in checks if not c["ok"]],
                      "not_rejected": [t["name"] for t in tests if not t["rejected"]],
                      "recomputed": recomputed}, indent=1))
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]))
