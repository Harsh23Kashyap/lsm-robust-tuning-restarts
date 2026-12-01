# UI spec: study-031 site

Written before any markup. The site covers one paper (Huynh, Chaudhari, Terzi, Athanassoulis, "Towards Flexibility and Robustness of LSM Trees") and one study of its released solver.

## Audience and job

A database researcher, most likely the paper's last author, who has two minutes. The page has one job: show what the paper set out to do, how close our rerun of its released code came, and what restarting the released solver changed, then let the reader open any one of the 220 cohort cells and check it.

## Direction

- Product: a reproduction and extension report for Endure, the robust LSM-tree tuner, with a cell inspector.
- Character: layered, exact, patient.
- World: the inside of a key-value store. Levels of sorted runs that grow by a size ratio, compaction merging them, Bloom filter bits beside each level. Neutrals are a graphite ramp tinted slightly toward green-grey, the colour of a drive bay label.
- Moments: the level stacks of the selected cell (nominal, released solve, restarted solve side by side), and the one measured chart.
- Signature: the level stack. A tuning is drawn as its levels; leveling is one solid run per level, tiering is a level cut into several runs. It appears in the selected-cell comparison and nowhere else.

## Type pairing

- Headings and labels: Avenir Next Condensed 500 and 600 (fallback: Arial Narrow, system sans). Condensed labels echo the dense part numbers on storage hardware and keep long workload labels on one line.
- Text: Iowan Old Style 400 (fallback: Palatino, Georgia, serif) at 1.0625rem with 1.65 line height, measure capped at 68ch.
- Tuning figures (T, h, costs): Andale Mono (fallback: ui-monospace, Menlo) with tabular figures, so columns of numbers align.
- Scale: 0.8125, 0.9375, 1.0625, 1.375, 1.75, 2.375 rem. Two weights in use, 400 and 500, 600 for headings only.

## Palette and contrast

All pairs are in palette.json and checked by `python3 -m prt contrast` (32 of 32 pass).

| Role | Light | Dark |
| --- | --- | --- |
| Page | #f5f6f2 | #141613 |
| Surface | #ffffff | #1c1f1a |
| Text | #1b1e19 (15.5 on page) | #e5e8e1 (14.7) |
| Secondary | #434a40 (8.4) | #b8beb1 (9.6) |
| Muted | #586053 (6.0) | #9ba291 (6.9) |
| Accent, moss | #487800 (4.9 on page, 5.3 on surface) | #9fcf5c (10.0) |
| Chart dots | #767d6c (3.9, ui) | #858c7b (5.2, ui) |
| Threshold line | #848b7a (3.25, ui) | #7a8170 (4.5, ui) |

The accent is claimed in the design registry (CIEDE2000 at least 19 from every entry in the check window). It marks three things only: the selected cell, the cells above the 1% line in the chart, and the primary button.

## Spacing

4px grid. Steps used: 4, 8, 12, 16, 24, 32, 48, 64. Inside a group 8 to 12, between groups 24 to 32, between sections 48 to 64. Cards pad 20 to 24. Controls are at least 44px tall.

## Layout archetype

Level-stack split. The first screen is two columns on desktop: left, the question, what the paper showed, our finding with its denominator and the control result; right, one saved cell (w11 at rho 1.5, a trimodal cohort cell where both solves agree and the released tiering branch is stuck) drawn as level stacks with an Inspect action. On tablet and phone the columns stack in reading order. Below the fold: the paper, our extension with the chart and a "Results by setting" disclosure, the cell inspector with an "Evidence for this cell" disclosure, then disclosures for methods and limits, evidence, sources and licenses.

```
| question              |  saved cell: w11, rho 1   |
| paper result          |  [nominal][released][restart] level stacks |
| finding 3 of 220, tie |  Inspect this cell        |
| control result        |                           |
```

## Signature visualisation

Level stacks drawn in SVG from each tuning's policy, size ratio T and filter bits h as stored in cells.jsonl. The number of levels is schematic (four drawn levels, widths growing with T on a log scale), and the legend says so, because the cell records do not store a level count and the site computes nothing new. Leveling draws one run per level; tiering draws each level as several runs. The h value sits beside the stack as text, not as a drawn quantity.

## The one measured chart

Strip chart of the relative worst-case cost reduction from restarting, all 220 cells, grouped by rho on the x axis (16 groups, 0 to 3.75) with the 15 workloads in fixed positions inside each group. A labelled 1% threshold line. The 3 cells above it are in the accent and labelled with their reductions from claim C5; every other dot is neutral. The selected cell gets a dark ring. Values come from the validated cells.jsonl through data.json.

## Control states

Selects and buttons: rest (hairline border in muted), hover (surface step), focus (3px outline in the text colour, 2px offset), active (1px press), disabled (not used). Loading shows "Loading saved results" with aria-busy; the error state explains the failure and offers Retry. The playback control (stepping through rho for the selected workload) shows Play, Pause and its state in text.

## Motion

One user-started playback: stepping through the cohort's rho values for the selected workload (11 or 16 steps) at 700 ms each, finite, pausable, paused when the tab is hidden, and replaced by a static jump to the last step under reduced motion (the Play button is hidden there). No entrance animation, no looping motion, no hover movement.

## Copy tone

Plain and specific. Sentence case headings without trailing periods. Every number comes from claims.json (prose) or from the validated cells.jsonl (inspector and chart), with denominators. Limitations sit next to the claims they limit. The rho = 0 policy difference sits in the extension section, framed as a difference in setup, and is not on the first screen.

## Not used from the /ui skill

The floating toolbar, inline editor and custom cursor from /ui are left out: the page is a static research report whose QA requires the skip link as the first tab stop, and browser zoom already scales the text (checked at 200% and 250%).

## References and the decision each informed

1. unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e), SKILL.md and references/signs.md: quiet chrome with one accent, one main chart with the accent only on the cells that matter, sentence case, no glows or gradients; the five-line direction above.
2. /ui SKILL.md design-lead method and colour rule: an earthy accent (moss) instead of the purple or neon defaults, a type pairing chosen for the subject, boldness spent in one place (the level stack).
3. Figure 6 of the paper (normalized delta throughput against rho by workload category): the chart keeps rho on the x axis so a reader can hold it against the paper's own figure.
4. Figure 7 of the paper (printed tunings with T and h by rho): a tuning is identified by policy, T and h, so the inspector and the level stacks show exactly those three.
5. The released cost_function.py (leveling and tiering cost branches): the level stack distinguishes only the two policies the released code models.
