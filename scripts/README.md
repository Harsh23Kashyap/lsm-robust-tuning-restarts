# scripts

- baseline_dev_slice.py: the 20-cell development-slice baseline (before the seal).
- power_check.py: the discriminating-power check on the development slice (before the seal).
- run_extension.py: the sealed extension run, control against treatment on the 220 cohort cells. Refuses an existing run name.
- receipt_run.py: runs one command and keeps a gzip receipt (command, exit code, time, output).

Each script imports prt.integrity from the research toolkit at a fixed path near the top of the file. run_extension.py and receipt_run.py are sealed. GNU GPL v3 (see LICENSE).
