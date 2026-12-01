"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def load(rel):
    return json.load(open(os.path.join(PKG, rel)))


def main():
    data = json.load(open(DIST))
    problems = []
    claims = {c["id"]: c for c in load("claims.json")["claims"]}
    if [c["id"] for c in data["claims"]] != list(claims):
        problems.append("claim ids or their order differ from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
            continue
        for key in ("text", "display_values", "label", "evidence"):
            if src[key] != c[key]:
                problems.append(f"claim {c['id']} {key} differs from claims.json")

    src_path = os.path.join(PKG, data["cells_source"]["file"])
    raw = open(src_path, "rb").read()
    if hashlib.sha256(raw).hexdigest() != data["cells_source"]["sha256"]:
        problems.append("cells_source sha256 differs from the file")
    rows = [json.loads(line) for line in raw.decode().splitlines()]
    if len(rows) != len(data["cells"]) or data["cells_source"]["lines"] != len(rows):
        problems.append("cell count differs from cells.jsonl")
    for i, (row, cell) in enumerate(zip(rows, data["cells"])):
        expect = {
            "workload_idx": row["workload_idx"], "category": row["category"], "w": row["w"], "rho": row["rho"],
            "relative_reduction": row["relative_reduction"], "improved": row["improved"],
            "mean_delta_control": row["mean_delta_control"], "mean_delta_treatment": row["mean_delta_treatment"],
            "n_starts": row["n_starts"], "n_exit_nonzero": row["n_exit_nonzero"],
            "evidence": f"{data['cells_source']['file']}#L{i + 1}",
        }
        for key, value in expect.items():
            if cell[key] != value:
                problems.append(f"cell line {i + 1} {key} differs")
        for arm, cost_key in (("nominal", "cost"), ("control", "worst_case"), ("treatment", "worst_case")):
            got, src = cell[arm], row[arm]
            if got["policy"] != ("leveling" if src["leveling"] else "tiering") or got["T"] != src["T"] or got["h"] != src["h"] or got["cost"] != src[cost_key]:
                problems.append(f"cell line {i + 1} {arm} differs")
        if cell["control"]["obj_tiering"] != row["control"]["obj_tiering"] or cell["control"]["exit_mode"] != row["control"]["exit_mode"]:
            problems.append(f"cell line {i + 1} control solver fields differ")
        if cell["treatment"]["exit_mode"] != row["treatment"]["exit_mode"]:
            problems.append(f"cell line {i + 1} treatment exit mode differs")

    for v in data["validations"]:
        rec = load(v["file"])
        expect = {"passed": rec["passed"], "label": rec["label"], "checks_passed": sum(1 for c in rec["checks"] if c["ok"]),
                  "checks_total": len(rec["checks"]), "corruptions_rejected": sum(1 for t in rec["corruption_tests"] if t["rejected"]),
                  "corruptions_total": len(rec["corruption_tests"])}
        for key, value in expect.items():
            if v[key] != value:
                problems.append(f"{v['file']} {key} differs")
    rerun = load(data["rerun"]["file"])
    if rerun["matched"] != data["rerun"]["matched"] or rerun["worst_case_bitwise_equal"] != data["rerun"]["worst_case_bitwise_equal"]:
        problems.append("rerun fields differ from results/rerun.json")

    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the projected body")
    for p in problems[:40]:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(data['claims'])} claims, {len(data['cells'])} cells)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
