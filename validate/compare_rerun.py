"""Compare a clean rerun against the first run under the PROTOCOL.md rerun tolerance.

Rule: the same improved-cell count and decision; per-cell worst-case costs within a relative 1e-9.
Every other cell field is also compared (exact for labels and counts, relative 1e-9 for floats);
timings are excluded. Imports nothing from src/ or scripts/.

Usage: python validate/compare_rerun.py <package_dir> <first_run> <rerun> <output_json>
"""
import hashlib
import json
import math
import os
import sys

RTOL = 1e-9
EXCLUDED = ["summary.seconds", "progress.t"]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def flatten(obj, prefix=""):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            out.update(flatten(v, f"{prefix}.{k}" if prefix else k))
        return out
    if isinstance(obj, list):
        out = {}
        for i, v in enumerate(obj):
            out.update(flatten(v, f"{prefix}[{i}]"))
        return out
    return {prefix: obj}


def same(a, b):
    if isinstance(a, float) or isinstance(b, float):
        if math.isnan(a) and math.isnan(b):
            return True
        return a == b or abs(a - b) <= RTOL * max(abs(a), abs(b))
    return a == b


def main(pkg, first, rerun, out_path):
    base = os.path.join(pkg, "results", "extension")
    load = lambda run: ([json.loads(x) for x in open(os.path.join(base, run, "cells.jsonl"))],
                        json.load(open(os.path.join(base, run, "summary.json"))))
    cells_a, sum_a = load(first)
    cells_b, sum_b = load(rerun)
    differences = []
    if len(cells_a) != len(cells_b):
        differences.append({"field": "cells", "first": len(cells_a), "rerun": len(cells_b)})
    exact_wc, max_wc = 0, 0.0
    for i, (a, b) in enumerate(zip(cells_a, cells_b)):
        fa, fb = flatten(a), flatten(b)
        for key in sorted(set(fa) | set(fb)):
            if key not in fa or key not in fb or not same(fa[key], fb[key]):
                differences.append({"field": f"cells[{i}].{key}", "first": fa.get(key), "rerun": fb.get(key)})
        for arm in ("control", "treatment"):
            x, y = a[arm]["worst_case"], b[arm]["worst_case"]
            exact_wc += x == y
            max_wc = max(max_wc, abs(x - y) / abs(x))
    fa, fb = flatten(sum_a), flatten(sum_b)
    for key in sorted(set(fa) | set(fb)):
        if key == "seconds":
            continue
        if key not in fa or key not in fb or not same(fa[key], fb[key]):
            differences.append({"field": f"summary.{key}", "first": fa.get(key), "rerun": fb.get(key)})
    rule_ok = (sum_a["n_improved"] == sum_b["n_improved"] and sum_a["decision"] == sum_b["decision"]
               and max_wc <= RTOL)
    files = {}
    for run in (first, rerun):
        for name in ("cells.jsonl", "summary.json", "progress.jsonl"):
            files[f"results/extension/{run}/{name}"] = sha256(os.path.join(base, run, name))
    identical_cells = files[f"results/extension/{first}/cells.jsonl"] == files[f"results/extension/{rerun}/cells.jsonl"]
    record = {
        "label": "clean rerun",
        "environment": ("same locked environment (environment/.venv from uv.lock, no new build); python -B, "
                        "PYTHONDONTWRITEBYTECODE=1, PYTHONPYCACHEPREFIX and NUMBA_CACHE_DIR pointed at empty "
                        "directories under private/rerun-empty-cache (still empty after the run)"),
        "commands": [cmd.replace("<pkg>", pkg) for cmd in [
            "cd ../../toolkit && PYTHONDONTWRITEBYTECODE=1 "
            "PYTHONPYCACHEPREFIX=<pkg>/private/rerun-empty-cache/pycache NUMBA_CACHE_DIR=<pkg>/private/rerun-empty-cache/numba "
            "python3 -m prt heavy -- <pkg>/environment/.venv/bin/python -B <pkg>/scripts/receipt_run.py "
            "<pkg>/results/extension/receipt-rerun-1.json.gz 3600 -- <pkg>/environment/.venv/bin/python -B "
            "<pkg>/scripts/run_extension.py <pkg> rerun-1",
            f"<pkg>/environment/.venv/bin/python -B validate/compare_rerun.py <pkg> {first} {rerun} results/rerun.json",
        ]],
        "runs": {"first": f"results/extension/{first}", "rerun": f"results/extension/{rerun}"},
        "compared": ["cells[*].* (every field of all 220 cells)", "summary.* except seconds",
                     "summary.n_improved", "summary.decision", "cells[*].control.worst_case",
                     "cells[*].treatment.worst_case"],
        "excluded_fields": ["summary.seconds", "progress.jsonl t (wall-clock offsets)"],
        "tolerances": {"summary.n_improved": "exact", "summary.decision": "exact",
                       "cells[*].*.worst_case": f"relative {RTOL}", "other floats": f"relative {RTOL}",
                       "labels and integers": "exact"},
        "protocol_rule_met": rule_ok,
        "worst_case_bitwise_equal": f"{exact_wc} of {2 * len(cells_a)}",
        "max_relative_worst_case_diff": max_wc,
        "cells_jsonl_byte_identical": identical_cells,
        "files_sha256": files,
        "matched": rule_ok and not differences,
        "differences": differences,
    }
    with open(out_path, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({k: record[k] for k in ("matched", "protocol_rule_met", "worst_case_bitwise_equal",
                                             "max_relative_worst_case_diff", "cells_jsonl_byte_identical")}))
    print(f"{len(differences)} differences")
    return 0 if record["matched"] else 1


if __name__ == "__main__":
    sys.exit(main(os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]))
