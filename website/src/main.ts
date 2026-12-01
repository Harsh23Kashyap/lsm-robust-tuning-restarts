import "./base.css";
import "./style.css";
import { loadData, type StudyData } from "./data";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";

interface Tuning { policy: "leveling" | "tiering"; T: number; h: number; cost: number }
interface Cell {
  workload_idx: number; category: string; w: number[]; rho: number;
  nominal: Tuning; control: Tuning & { obj_tiering: number; exit_mode: number }; treatment: Tuning & { exit_mode: number };
  relative_reduction: number; improved: boolean; mean_delta_control: number; mean_delta_treatment: number;
  n_starts: number; n_exit_nonzero: number; evidence: string;
}
interface Validation { file: string; passed: boolean; label: string; checks_passed: number; checks_total: number; corruptions_rejected: number; corruptions_total: number }
interface SiteData extends StudyData {
  cells: Cell[];
  saved_example: { workload_idx: number; rho: number };
  cells_source: { file: string; sha256: string; lines: number };
  validations: Validation[];
  rerun: { file: string; matched: boolean; worst_case_bitwise_equal: string };
  claims: { id: string; text: string; display_values: string[]; label: string; evidence: string[] }[];
}

const PREFS_KEY = "study-031-prefs";
const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const pickWorkload = document.querySelector<HTMLSelectElement>("#pick-workload")!;
const pickRho = document.querySelector<HTMLSelectElement>("#pick-rho")!;
const playBtn = document.querySelector<HTMLButtonElement>("#play")!;
const pauseBtn = document.querySelector<HTMLButtonElement>("#pause")!;
const playState = document.querySelector<HTMLElement>("#playstate")!;
const exportBtn = document.querySelector<HTMLButtonElement>("#export")!;

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
const fixed = (x: number, d: number) => x.toFixed(d);
const rhoText = (r: number) => String(r);
const pct = (x: number) => (Math.abs(x) < 1e-4 ? x.toExponential(1) : `${(x * 100).toFixed(1)}%`);
const workloadName = (c: Cell) => `w${c.workload_idx}`;
const ARM_TITLE = { nominal: "Nominal tuning", control: "Released solve", treatment: "Restarted solve" } as const;
const COST_LABEL = { nominal: "Expected cost", control: "Worst-case cost", treatment: "Worst-case cost" } as const;

// Schematic only: four levels whose widths grow faster for a larger size ratio; tiering cuts each level into runs.
function levelStack(t: Tuning, title: string): string {
  const W = 220, rowH = 18, gap = 8, levels = 4;
  const growth = Math.log(Math.max(t.T, 1.5));
  const widths = Array.from({ length: levels }, (_, i) => (W * (1 + i * growth)) / (1 + (levels - 1) * growth));
  const rows = widths.map((w, i) => {
    const y = i * (rowH + gap), x = (W - w) / 2;
    if (t.policy === "leveling") return `<rect class="run" x="${x.toFixed(1)}" y="${y}" width="${w.toFixed(1)}" height="${rowH}" rx="3"/>`;
    const runs = 4, runGap = 3, rw = (w - runGap * (runs - 1)) / runs;
    return Array.from({ length: runs }, (_, k) => `<rect class="run" x="${(x + k * (rw + runGap)).toFixed(1)}" y="${y}" width="${rw.toFixed(1)}" height="${rowH}" rx="2"/>`).join("");
  }).join("");
  const H = levels * rowH + (levels - 1) * gap;
  return `<svg class="stack ${t.policy}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(`${title}: ${t.policy}, size ratio ${fixed(t.T, 2)}`)}">${rows}</svg>`;
}

function tuningCard(arm: "nominal" | "control" | "treatment", t: Tuning, highlight: boolean): string {
  return `<article class="tuning${highlight ? " is-better" : ""}">
    <h4>${ARM_TITLE[arm]}</h4>
    ${levelStack(t, ARM_TITLE[arm])}
    <dl class="pair-list figures">
      <dt>Policy</dt><dd>${t.policy}</dd>
      <dt>Size ratio T</dt><dd class="num">${fixed(t.T, 2)}</dd>
      <dt>Filter bits h</dt><dd class="num">${fixed(t.h, 2)}</dd>
      <dt>${COST_LABEL[arm]}</dt><dd class="num">${fixed(t.cost, 4)}</dd>
    </dl>
  </article>`;
}

function mixText(c: Cell): string {
  const [z0, z1, q, w] = c.w.map((x) => fixed(x, 2));
  return `Expected mix: empty point reads ${z0}, non-empty point reads ${z1}, range reads ${q}, writes ${w}`;
}

function claimIds(c: Cell): string[] {
  return c.improved ? ["C1", "C5", "C6", "C7", "C9", "C11", "C12"] : ["C1", "C3", "C4", "C8", "C11", "C12"];
}

function renderCell(data: SiteData, c: Cell): string {
  const stuck = c.rho > 0 && c.control.obj_tiering >= 1e6;
  const verdict = c.improved
    ? `Restarting lowered the worst-case cost by ${pct(c.relative_reduction)}, above the 1% line. The restarted solve picks ${c.treatment.policy}; the released solve picks ${c.control.policy}.`
    : `Restarting changed the worst-case cost by ${pct(c.relative_reduction)}, below the 1% line. Both solves pick ${c.control.policy}.`;
  return `<div class="cell-head">
      <h3>${workloadName(c)} (${c.category}) at rho ${rhoText(c.rho)}</h3>
      <p class="muted">${mixText(c)}</p>
      <p>${verdict}</p>
    </div>
    <div class="stacks">
      ${tuningCard("nominal", c.nominal, false)}
      ${tuningCard("control", c.control, false)}
      ${tuningCard("treatment", c.treatment, c.improved)}
    </div>
    <p class="legend muted">Level stacks are schematic: four levels, wider for a larger size ratio; leveling keeps one run per level, tiering several.</p>
    <details class="cell-evidence">
      <summary>Evidence for this cell</summary>
    <dl class="pair-list evidence-list">
      <dt>Released tiering branch</dt><dd><span class="num">${c.control.obj_tiering.toExponential(2)}</span> dual objective${stuck ? ", still at its lambda start" : ""}</dd>
      <dt>Solver exits</dt><dd>released solve exit mode <span class="num">${c.control.exit_mode}</span>; restarted starts with a non-zero exit <span class="num">${c.n_exit_nonzero}</span> of <span class="num">${c.n_starts}</span></dd>
      <dt>Benchmark mean delta</dt><dd>released <span class="num">${fixed(c.mean_delta_control, 3)}</span>, restarted <span class="num">${fixed(c.mean_delta_treatment, 3)}</span> (actual local execution only)</dd>
      <dt>Evidence</dt><dd><code>${esc(c.evidence)}</code></dd>
      <dt>Claims</dt><dd>${claimIds(c).join(", ")}</dd>
      <dt>Data</dt><dd><code>sha256 ${data.data_sha256.slice(0, 16)}</code></dd>
    </dl>
    </details>`;
}

function renderExample(c: Cell): string {
  return `<p class="example-title">${workloadName(c)} (${c.category}) at rho ${rhoText(c.rho)}</p>
    <div class="mini-rows">
      ${(["nominal", "control", "treatment"] as const).map((arm) => `<div class="mini-row"><p class="mini-label">${ARM_TITLE[arm]}<br><span class="num">${c[arm].policy}, T ${fixed(c[arm].T, 2)}, h ${fixed(c[arm].h, 2)}</span></p>${levelStack(c[arm], ARM_TITLE[arm])}</div>`).join("")}
    </div>
    <p class="muted">The released and restarted solves agree here (worst-case cost <span class="num">${fixed(c.control.cost, 4)}</span> and <span class="num">${fixed(c.treatment.cost, 4)}</span>), while the released tiering branch sits at <span class="num">${c.control.obj_tiering.toExponential(2)}</span>.</p>`;
}

function renderChart(data: SiteData, selected: Cell): string {
  const rhos = [...new Set(data.cells.map((c) => c.rho))].sort((a, b) => a - b);
  const W = 960, H = 320, left = 56, right = 16, top = 24, bottom = 48;
  const groupW = (W - left - right) / rhos.length;
  const yMax = 0.4;
  const y = (r: number) => top + (H - top - bottom) * (1 - Math.sqrt(Math.max(r, 0) / yMax));
  const x = (c: Cell) => left + rhos.indexOf(c.rho) * groupW + groupW / 2 + (c.workload_idx - 7) * 2.6;
  const yThr = y(0.01);
  const dots = data.cells.map((c) => `<circle class="${c.improved ? "dot hit" : "dot"}" cx="${x(c).toFixed(1)}" cy="${y(c.relative_reduction).toFixed(1)}" r="${c.improved ? 5 : 3}"/>`).join("");
  const labels = data.cells.filter((c) => c.improved).sort((a, b) => b.relative_reduction - a.relative_reduction)
    .map((c, i) => `<text class="hit-label" x="${(x(c) + 10).toFixed(1)}" y="${(y(c.relative_reduction) + 4 + i * 2).toFixed(1)}">${workloadName(c)} ${Math.round(c.relative_reduction * 100)}%</text>`).join("");
  const ticks = rhos.map((r, i) => `<text class="tick" x="${(left + i * groupW + groupW / 2).toFixed(1)}" y="${H - bottom + 20}" text-anchor="middle">${rhoText(r)}</text>`).join("");
  const ring = `<circle class="ring" cx="${x(selected).toFixed(1)}" cy="${y(selected.relative_reduction).toFixed(1)}" r="9"/>`;
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-labelledby="chart-caption">
    <line class="axis" x1="${left}" x2="${W - right}" y1="${y(0)}" y2="${y(0)}"/>
    <line class="threshold" x1="${left}" x2="${W - right}" y1="${yThr.toFixed(1)}" y2="${yThr.toFixed(1)}"/>
    <text class="axis-label" x="${left}" y="${(yThr - 6).toFixed(1)}">1% threshold</text>
    <text class="axis-label" x="${left - 8}" y="${y(0) + 4}" text-anchor="end">0</text>
    ${dots}${labels}${ring}${ticks}
    <text class="axis-title" x="${(W + left) / 2}" y="${H - 6}" text-anchor="middle">rho, the KL radius of the uncertainty ball</text>
    <text class="axis-title" x="${left}" y="${top - 8}">Worst-case cost lowered by restarting (square-root scale)</text>
  </svg>`;
}

function renderEvidence(data: SiteData): string {
  const v = data.validations.map((r) => `<li><code>${esc(r.file)}</code>: ${esc(r.label)}, ${r.checks_passed} of ${r.checks_total} checks pass, ${r.corruptions_rejected} of ${r.corruptions_total} planted corruptions rejected</li>`).join("");
  const claims = data.claims.map((c) => `<li><strong>${c.id}</strong> <span class="label">${esc(c.label)}</span><br>${esc(c.text)}</li>`).join("");
  return `<ul class="measure">${v}
      <li><code>${esc(data.rerun.file)}</code>: clean rerun ${data.rerun.matched ? "matched" : "did not match"}, worst-case values bitwise equal ${esc(data.rerun.worst_case_bitwise_equal)}</li>
      <li>Cell records: <code>${esc(data.cells_source.file)}</code>, ${data.cells_source.lines} lines, sha256 <code>${data.cells_source.sha256.slice(0, 16)}</code></li>
    </ul>
    <h3>Claims</h3>
    <ol class="claims measure">${claims}</ol>`;
}

function render(data: SiteData): void {
  const cells = data.cells;
  const workloads = [...new Map(cells.map((c) => [c.workload_idx, c])).values()].sort((a, b) => a.workload_idx - b.workload_idx);
  const find = (w: number, r: number) => cells.find((c) => c.workload_idx === w && c.rho === r);
  const saved = find(data.saved_example.workload_idx, data.saved_example.rho)!;
  const prefs = readPrefs<{ workload_idx: unknown; rho: unknown }>(PREFS_KEY, { workload_idx: saved.workload_idx, rho: saved.rho });
  let current = (typeof prefs.workload_idx === "number" && typeof prefs.rho === "number" && find(prefs.workload_idx, prefs.rho)) || saved;

  document.querySelector("#example")!.innerHTML = renderExample(saved);
  document.querySelector("#evidence")!.innerHTML = renderEvidence(data);
  pickWorkload.innerHTML = workloads.map((c) => `<option value="${c.workload_idx}">${workloadName(c)}, ${c.category}, writes ${fixed(c.w[3], 2)}</option>`).join("");

  const rhosFor = (w: number) => cells.filter((c) => c.workload_idx === w).map((c) => c.rho);
  const fillRho = () => { pickRho.innerHTML = rhosFor(current.workload_idx).map((r) => `<option value="${r}">${rhoText(r)}</option>`).join(""); };
  const show = () => {
    pickWorkload.value = String(current.workload_idx);
    pickRho.value = String(current.rho);
    document.querySelector("#cell-view")!.innerHTML = renderCell(data, current);
    document.querySelector("#chart")!.innerHTML = renderChart(data, current);
    writePrefs(PREFS_KEY, { workload_idx: current.workload_idx, rho: current.rho });
  };

  const playback = new Playback(1, 700, (i) => {
    const r = rhosFor(current.workload_idx)[i];
    const next = find(current.workload_idx, r);
    if (next) { current = next; show(); }
  }, (s) => {
    playState.textContent = s === "playing" ? "Playing" : s === "paused" ? "Paused" : "Done";
  });
  const resetPlayback = () => { playback.pause(); playback.setSteps(rhosFor(current.workload_idx).length); playState.textContent = "Stopped"; };

  pickWorkload.onchange = () => {
    const w = Number(pickWorkload.value);
    current = find(w, current.rho) ?? find(w, rhosFor(w)[0])!;
    fillRho(); resetPlayback(); show();
  };
  pickRho.onchange = () => { current = find(current.workload_idx, Number(pickRho.value)) ?? current; show(); };
  playBtn.onclick = () => { playback.pause(); playback.setSteps(rhosFor(current.workload_idx).length); playback.jump(0); playback.play(); };
  pauseBtn.onclick = () => playback.pause();
  exportBtn.onclick = () => downloadJson(`study-031-${workloadName(current)}-rho-${rhoText(current.rho)}.json`, { kind: "cell-comparison", cell: current }, data, claimIds(current));

  const applyMotion = () => { const reduce = reducedMotion.matches; playBtn.hidden = reduce; pauseBtn.hidden = reduce; playState.hidden = reduce; };
  reducedMotion.addEventListener("change", applyMotion);
  applyMotion();
  fillRho(); resetPlayback(); show();
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = (await loadData()) as SiteData;
    if (!Array.isArray(data.cells) || !data.cells.length) throw new Error("no cells");
    render(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = `Saved results loaded: ${data.cells.length} cell records, data sha256 ${data.data_sha256.slice(0, 12)}`;
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
