# Data and licenses: study-031

## Inputs

- Paper: Huynh et al., "Towards Flexibility and Robustness of LSM Trees", VLDB Journal 33(4) 2024, read as arXiv 2311.10005v1. Cited only; the PDF is not part of this folder or its public release.
- Code: BU-DiSC/endure at commit 6a67d12, GNU GPL v3. Imported at run time from a separate clone, with sha256 pins on the three files used (src/endure_bridge.py). No endure file is copied here.
- Workloads: no external dataset. The study uses the 15 expected workloads of the paper's Table 4 and benchmark workloads drawn at run time by the released code's sampler (counts from randint(100)), as called by scripts/run_extension.py.

## Outputs written by this study

- results/: run records, receipts, cells.jsonl and summary.json for run-1 and rerun-1, the validation and rerun records, and the power check. Produced on 2026-12-01 by the scripts in this folder. MIT License.
- website/public/data.json and website/dist/: a projection of claims.json and results/extension/run-1/cells.jsonl made by website/build/project_data.py. MIT License.
- qa/: QA report, axe and Lighthouse summaries, screenshots and the export check log, all from local runs. MIT License.

## Code written by this study

- src/, scripts/, tests/: GNU GPL v3, because they import GPL-3.0 code from BU-DiSC/endure.
- validate/, website/ (source, build and tools): MIT License. validate/validate_extension.py imports nothing from endure; it reimplements the leveling and tiering cost formulas of the released cost_function.py in plain Python.

Both license texts are in LICENSE. Third-party tools and packages are listed in THIRD_PARTY_NOTICES.md.
