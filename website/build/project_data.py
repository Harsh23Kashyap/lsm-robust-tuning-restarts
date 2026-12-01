"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os
import shutil

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
CELLS = "results/extension/run-1/cells.jsonl"
SAVED_EXAMPLE = {"workload_idx": 11, "rho": 1.5}


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load(rel):
    return json.load(open(os.path.join(PKG, rel)))


def tuning(rec, cost_key):
    return {"policy": "leveling" if rec["leveling"] else "tiering", "T": rec["T"], "h": rec["h"], "cost": rec[cost_key]}


def project_cell(line_no, c):
    return {
        "workload_idx": c["workload_idx"], "category": c["category"], "w": c["w"], "rho": c["rho"],
        "nominal": tuning(c["nominal"], "cost"),
        "control": {**tuning(c["control"], "worst_case"), "obj_tiering": c["control"]["obj_tiering"], "exit_mode": c["control"]["exit_mode"]},
        "treatment": {**tuning(c["treatment"], "worst_case"), "exit_mode": c["treatment"]["exit_mode"]},
        "relative_reduction": c["relative_reduction"], "improved": c["improved"],
        "mean_delta_control": c["mean_delta_control"], "mean_delta_treatment": c["mean_delta_treatment"],
        "n_starts": c["n_starts"], "n_exit_nonzero": c["n_exit_nonzero"],
        "evidence": f"{CELLS}#L{line_no}",
    }


def main():
    validations = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    assert validations, "no validation results"
    summaries = []
    for name in validations:
        rec = load(f"results/{name}")
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
        summaries.append({"file": f"results/{name}", "passed": rec["passed"], "label": rec["label"],
                          "checks_passed": sum(1 for c in rec["checks"] if c["ok"]), "checks_total": len(rec["checks"]),
                          "corruptions_rejected": sum(1 for t in rec["corruption_tests"] if t["rejected"]), "corruptions_total": len(rec["corruption_tests"])})
    assert CELLS in load("results/extension-validation.json")["inputs"], "cells.jsonl is not covered by the validation"
    rerun = load("results/rerun.json")
    assert rerun["matched"] is True and rerun["cells_jsonl_byte_identical"] is True, "clean rerun did not match"
    lines = open(os.path.join(PKG, CELLS)).read().splitlines()
    cells = [project_cell(i + 1, json.loads(line)) for i, line in enumerate(lines)]
    assert any(c["workload_idx"] == SAVED_EXAMPLE["workload_idx"] and c["rho"] == SAVED_EXAMPLE["rho"] for c in cells), "saved example not in the cohort"
    claims = load("claims.json")["claims"]
    data = {
        "schema": 1, "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "display_values", "label", "evidence")} for c in claims],
        "cells_source": {"file": CELLS, "sha256": sha256(os.path.join(PKG, CELLS)), "lines": len(lines)},
        "validations": summaries,
        "rerun": {"file": "results/rerun.json", "matched": rerun["matched"], "worst_case_bitwise_equal": rerun["worst_case_bitwise_equal"]},
        "saved_example": SAVED_EXAMPLE,
        "cells": cells,
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    shutil.copyfile(os.path.join(os.path.dirname(__file__), "..", "tools", "check_export.py"), os.path.join(os.path.dirname(OUT), "check_export.py"))
    print("wrote", os.path.relpath(OUT, PKG), len(cells), "cells")


if __name__ == "__main__":
    main()
