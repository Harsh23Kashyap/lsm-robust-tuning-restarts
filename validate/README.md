# validate

- validate_extension.py: separately implemented validator for one run. Imports nothing from src/ or scripts/; recomputes worst-case costs by the primal exponential tilt with bisection and checks 8 planted corruptions. Standard library only. `python3 -B validate/validate_extension.py . run-1 "$(mktemp -d)/validation.json"`
- compare_rerun.py: compares a rerun with the first run under the PROTOCOL.md tolerances. `python3 -B validate/compare_rerun.py . run-1 rerun-1 "$(mktemp -d)/rerun.json"`

Both write only to the output path given. MIT License (see LICENSE).
