# website

Static study page built with vite and TypeScript.

- `npm ci`, then `npm run build`: build/project_data.py writes public/data.json from validated results only, then vite writes dist/.
- `npm run check`: build/check_projection.py compares data.json back to claims.json and results/.
- `npm run preview`: serves dist/ on 127.0.0.1.
- tools/check_export.py (also shipped as dist/check_export.py): checks a cell export against data.json and, inside the package, against cells.jsonl.
- `SITE_BASE` sets the base path (default `./`).

UI-SPEC.md, palette.json, design-entry.json, UNSLOP_REVIEW.md and qa.config.json record the design and QA set-up. MIT License (see LICENSE).
