import json
import os
import sys
import types

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))

import analysis  # noqa: E402
import endure_bridge as eb  # noqa: E402
import multistart  # noqa: E402
import run_extension  # noqa: E402


def test_release_hashes_match_pins():
    assert eb.verify_release() == []


def test_sampler_matches_released_sampler():
    stub = types.ModuleType("data.data_exporter")
    stub.DataExporter = lambda config: None
    sys.modules.setdefault("data", types.ModuleType("data"))
    sys.modules["data.data_exporter"] = stub
    from jobs.sample_uncertain_workloads import SampleUncertainWorkloads
    released = SampleUncertainWorkloads({}).get_uncertain_samples(300)
    ours = eb.sample_benchmark(300, seed=0)
    assert np.array_equal(ours, np.array([[s["z0"], s["z1"], s["q"], s["w"]] for s in released]))


def test_worst_case_cost_limits_and_sampled_bound():
    w = np.array([0.33, 0.33, 0.33, 0.01])
    c = np.array([0.13, 1.0, 1.9, 21.8])
    assert eb.worst_case_cost(w, c, 0.0) == pytest.approx(w @ c)
    values = [eb.worst_case_cost(w, c, r) for r in (0.1, 0.5, 1.0, 4.0, 50.0)]
    assert all(a <= b + 1e-12 for a, b in zip(values, values[1:]))
    assert values[-1] == pytest.approx(c.max(), rel=1e-3)
    rng = np.random.default_rng(0)
    p = rng.dirichlet(np.ones(4) * 0.3, size=200000)
    kl = np.sum(np.where(p > 0, p * np.log(np.maximum(p, 1e-300) / w), 0.0), axis=1)
    inside = p[kl <= 0.5]
    best_sampled = float((inside @ c).max())
    assert best_sampled <= values[1] + 1e-9
    assert best_sampled >= 0.95 * values[1]


def test_cost_vector_matches_released_cost():
    w = eb.EXPECTED_WORKLOADS[11]
    cf = eb.make_cf(w, True)
    assert eb.cost_vector(4.4, 47.0, True) @ np.array(w) == pytest.approx(cf.calculate_cost(4.4, 47.0))


def test_cohort_excludes_dev_cells():
    cells = analysis.cohort()
    assert len(cells) == 220 and len(set(cells)) == 220
    assert not any(wi in eb.DEV_WORKLOADS and rho in eb.DEV_RHOS for wi, rho in cells)


def test_wilson_and_decision():
    lo, hi = analysis.wilson(0, 220)
    assert lo == 0.0 and 0.0 < hi < 0.02
    assert analysis.decide(0.20, (0.08, 0.35)) == "supported"
    assert analysis.decide(0.0, (0.0, 0.0)) == "tie"
    assert analysis.decide(0.08, (0.02, 0.15)) == "inconclusive"
    assert analysis.cluster_bootstrap({0: [False] * 14, 1: [False] * 15}) == (0.0, 0.0)


def test_multistart_includes_released_starts():
    assert multistart.starts(True)[0] == (5.0, 20.0, 1.0, 1.0)
    assert multistart.starts(False)[0] == (5.0, 20.0, 1e20, 1.0)
    assert len(multistart.starts(True)) == 19


def test_runner_refuses_without_seal(tmp_path):
    with pytest.raises(SystemExit, match="no seal"):
        run_extension.preflight(str(tmp_path), "run-1")


def test_runner_refuses_broken_seal_and_overwrite(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("sealed text\n")
    digest = eb.hashlib.sha256(b"sealed text\n").hexdigest()
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"PROTOCOL.md": digest}}))
    os.makedirs(tmp_path / "results" / "extension" / "run-1")
    with pytest.raises(SystemExit, match="refusing to overwrite"):
        run_extension.preflight(str(tmp_path), "run-1")
    (tmp_path / "PROTOCOL.md").write_text("edited after the seal\n")
    with pytest.raises(SystemExit, match="seal broken"):
        run_extension.preflight(str(tmp_path), "run-2")


def test_runner_plumbing_with_stub_treatment(tmp_path, monkeypatch):
    """Exercises run_extension.main on two development cells without ever solving the treatment."""
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("x\n")
    digest = eb.hashlib.sha256(b"x\n").hexdigest()
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"PROTOCOL.md": digest}}))
    stub = {"h": 3.0, "T": 5.0, "leveling": True, "worst_case": float("inf")}
    monkeypatch.setattr(analysis, "cohort", lambda: [(0, 0.0), (0, 0.25)])
    monkeypatch.setattr(multistart, "robust_design_multistart", lambda w, rho: (stub, [{"exit_mode": 0}]))
    monkeypatch.setattr(run_extension, "N_BENCH", 50)
    run_extension.main(str(tmp_path), "run-1")
    out = tmp_path / "results" / "extension" / "run-1"
    summary = json.loads((out / "summary.json").read_text())
    assert summary["n_cells"] == 2 and summary["n_improved"] == 0 and summary["failed_cells"] == 0
    assert len((out / "cells.jsonl").read_text().splitlines()) == 2
    with pytest.raises(SystemExit, match="refusing to overwrite"):
        run_extension.main(str(tmp_path), "run-1")
