# Unslop review: study-031 site

Method: unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e), the nine passes in SKILL.md and the sign list in references/signs.md, applied to the built site. Three screenshots were opened as images, the limit for this stage:

1. qa/screenshots/desktop-home.png from QA run 1 (full page, 1440 wide).
2. qa/screenshots/phone-text-250.png from QA run 2 (full page, 390 wide, 36,920 px tall). At that height the page shrank to an unreadable strip, and the capture repeats content further down, so it was used only to judge page length.
3. The top 3,000 px of qa/screenshots/phone-text-250.png from QA run 3 (the final run), cropped for reading.

## Direction

From UI-SPEC.md: product, a reproduction and extension report for Endure with a cell inspector; character, layered, exact, patient; world, the inside of a key-value store; moments, the level stacks and the one chart; signature, the level stack.

## Signs found and what changed

- Layout, dead band on the first screen (desktop, run 1): the saved-cell card was short and its three level stacks were about 110 px wide, so the right column ended well above the text column. The card now lists the three tunings as rows with full-width stacks and their policy, T and h beside each.
- Spacing and text at 250% (QA run 1): the status line was visually hidden as a 1 px box, which the QA reads as text squeezed into a column, and the h1 at 2.375rem became so large at 250% that its column was narrower than four times its font size. The status is now a visible mono provenance line (cell count and data sha256), and the h1 uses clamp(1.625rem, 1rem + 3vw, 2.375rem).
- Motion: the Play button stayed visible under reduced motion because the button's display rule beat the hidden attribute. A [hidden] rule now wins, and the static path shows no playback controls.
- Page length at enlarged text (run 2): the full results by setting made the 250% phone page 36,920 px tall. Those results moved into a "Results by setting" disclosure and the per-cell evidence into "Evidence for this cell", which the package standard asks for anyway; the 250% phone page is now 26,925 px and the 200% tablet page 12,780 px.
- Layout shift (QA run 2, Lighthouse): the footer sat near the top while data loaded and then jumped down (CLS 0.23 on mobile, 0.13 on desktop). main now has a minimum height of one viewport; run 3 measured CLS 0 on both.

## Signs checked and not present

No hue gradients, gradient text, glows, coloured shadows or blobs. No emoji. No uppercase tracked labels; all headings are sentence case. No exclamation marks, hype words or greeting headline. One accent (moss #487800): the primary buttons, the 3 cells above the 1% line, and the restarted tuning when it wins. The chart is the only chart, its other 217 dots are neutral, and its labels are muted mono. Weights 400 to 600. Numbers in mono with tabular figures. No looping motion and no entrance animation; playback is user-started, finite and pausable.

## Template check

Swapping in another product's name would not fit: the first screen names the released Endure solver, size ratio T, filter bits h, rho and the 220 cohort cells, and the visual is this study's own level stacks.

## What the final screenshots show and what was not looked at

The 250% phone crop from run 3 reads cleanly: the provenance line, the citation line, the h1 over 8 lines and the lede, with no clipped or overlapping text. The QA checks passed in run 3 for both enlarged-text captures (no horizontal overflow, no text squeezed into a narrow column at 200% tablet and 250% phone). Not opened as images after the final run: the desktop home page with the new saved-cell rows, the 200% tablet capture, and the dark-scheme capture (axe passed on it). Those rest on the automated checks only.
