"""Check a cell export from the study-031 site against the site's data.json and, inside the package, against cells.jsonl.

Usage: python3 check_export.py <export.json> [data.json]
Exit 0 when every check passes, 1 otherwise.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_CANDIDATES = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "data.json"), os.path.join(HERE, "..", "public", "data.json")]
PKG_CELLS = os.path.join(HERE, "..", "..", "results", "extension", "run-1", "cells.jsonl")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    export = json.load(open(argv[1]))
    data_path = argv[2] if len(argv) > 2 else next((p for p in DATA_CANDIDATES if os.path.exists(p)), None)
    if not data_path:
        print("FAIL no data.json found; pass its path as the second argument")
        return 1
    data = json.load(open(data_path))
    problems = []

    for key in ("schema", "package_version", "data_sha256", "claim_ids", "exported_at", "kind", "cell"):
        if key not in export:
            problems.append(f"export lacks {key}")
    if problems:
        return report(problems)
    if export["schema"] != 1 or export["kind"] != "cell-comparison":
        problems.append("unexpected schema or kind")
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data.json does not hash to its own data_sha256")
    if export["data_sha256"] != data["data_sha256"]:
        problems.append("export data_sha256 differs from data.json")
    if export["package_version"] != data["package_version"]:
        problems.append("package_version differs")
    known = {c["id"] for c in data["claims"]}
    missing = [cid for cid in export["claim_ids"] if cid not in known]
    if missing or not export["claim_ids"]:
        problems.append(f"claim ids not in data.json: {missing or 'none given'}")

    cell = export["cell"]
    match = [c for c in data["cells"] if c["workload_idx"] == cell.get("workload_idx") and c["rho"] == cell.get("rho")]
    if len(match) != 1:
        problems.append("the exported cell is not in data.json")
    elif match[0] != cell:
        problems.append("the exported cell differs from data.json")

    checked_source = False
    if os.path.exists(PKG_CELLS) and not problems:
        raw = open(PKG_CELLS, "rb").read()
        if hashlib.sha256(raw).hexdigest() != data["cells_source"]["sha256"]:
            problems.append("cells.jsonl in the package does not match cells_source.sha256")
        else:
            line_no = int(cell["evidence"].rsplit("#L", 1)[1])
            row = json.loads(raw.decode().splitlines()[line_no - 1])
            pairs = [(row["workload_idx"], cell["workload_idx"]), (row["rho"], cell["rho"]), (row["relative_reduction"], cell["relative_reduction"]),
                     (row["control"]["worst_case"], cell["control"]["cost"]), (row["treatment"]["worst_case"], cell["treatment"]["cost"]),
                     (row["nominal"]["cost"], cell["nominal"]["cost"]), (row["improved"], cell["improved"])]
            if any(a != b for a, b in pairs):
                problems.append(f"the exported cell differs from cells.jsonl line {line_no}")
            checked_source = True
    if not problems:
        where = "data.json and cells.jsonl" if checked_source else "data.json"
        print(f"PASS export: w{cell['workload_idx']} at rho {cell['rho']} matches {where}; claims {', '.join(export['claim_ids'])}")
        return 0
    return report(problems)


def report(problems):
    for p in problems:
        print("FAIL", p)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
