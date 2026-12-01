# Environment for study-031

Fresh machine setup (macOS or Linux, no Docker, no credentials needed):

1. Install uv (0.11.31 used here).
2. Get the released code at the pinned commit, outside this package:
   ```
   git clone https://github.com/BU-DiSC/endure.git <root>/cache/repos/endure
   git -C <root>/cache/repos/endure checkout 6a67d12ba60cb546cc5dc747312ed2e30025ae28
   ```
   `src/endure_bridge.py` expects it at `<workspace>/cache/repos/endure`; change `ROOT` there if the root differs. The bridge refuses to import if the three pinned files do not match their sha256.
3. Build the environment from the lockfile:
   ```
   cd environment
   uv sync --python 3.12
   ```
4. Check it: `environment/.venv/bin/python -m pytest -q tests` from the package root (10 tests).

License: the code in `src/`, `scripts/` and `tests/` imports GPL-3.0 code from BU-DiSC/endure and is distributed under GPL-3.0 as well. The released files are not copied into this package.
