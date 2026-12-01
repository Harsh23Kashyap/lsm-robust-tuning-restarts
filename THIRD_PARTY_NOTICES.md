# Third-party notices

## unslop (design review method)

The site's design review (website/UNSLOP_REVIEW.md) and parts of its direction in website/UI-SPEC.md follow unslop by Damir Sokolovsky (https://x.com/heydamir, https://heydamir.design/unslop), read at commit 620163e: skills/unslop/SKILL.md and references/signs.md. unslop is licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). No unslop text or code is copied into the site; the review applies its passes and checklist to this site.

## BU-DiSC/endure (analytical cost model and solvers)

https://github.com/BU-DiSC/endure at commit 6a67d12, GNU General Public License v3. The study imports the released solvers from the shared cache with sha256 pins (src/endure_bridge.py); none of that code is copied into website/ or its build output.

## Site build tools (development only, not shipped in dist/)

- vite 7.3.8, MIT License
- typescript 5.9.3, Apache License 2.0
- esbuild 0.28.2, MIT License (installed by vite)
- rollup 4.69.2, MIT License (installed by vite)

## Python environment (environment/uv.lock, installed, not copied into this folder)

License fields as read from each installed package's METADATA on 2026-12-01:

- numba 0.68.1: BSD
- llvmlite 0.50.0 (installed by numba): BSD-2-Clause AND Apache-2.0 WITH LLVM-exception
- numpy 2.5.5: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
- scipy 1.18.1: BSD License (trove classifier)
- pytest 9.2.0: MIT; with iniconfig 2.3.1 (MIT), pluggy 1.7.0 (MIT), packaging 26.4 (Apache-2.0 OR BSD-2-Clause) and pygments 2.21.0 (BSD-2-Clause)

## Paper

Huynh et al., "Towards Flexibility and Robustness of LSM Trees", VLDB Journal 33(4) 2024, arXiv 2311.10005v1. Cited, not redistributed.
