// Screen "Accu" (one set) / "Sets" (several): sets, batteries in the set, cell balance (SPEC-ui §4.3, UI-4).
import { element } from "./define";
import "./set-edit";
import { LitElement, css, html, nothing, type TemplateResult } from "lit";
import { property, state } from "lit/decorators.js";

import {
  clock,
  day,
  euro,
  kwh,
  percent,
  sameDay,
  signedWatts,
  watts,
} from "./format";
import { t, type Lang } from "./i18n";
import { actionFill } from "./theme";

export interface PackDay {
  day: string;
  max_mv: number | null;
  status: CellStatus | null;
  full: boolean;
  /** Lowest and highest cell difference of all readings that day (judged or not). */
  low_mv?: number | null;
  high_mv?: number | null;
}

export type CellStatus = "good" | "balancing" | "imbalance";

export interface Pack {
  index: number;
  model: string | null;
  built_in: boolean;
  number: number;
  capacity_kwh: number | null;
  soc: number;
  energy_kwh: number | null;
  power_w: number;
  /** packData.state: 0 = rest, 1 = charging, 2 = delivering; absent with an older backend. */
  state?: number | null;
  temp: number | null;
  cell_min_v: number | null;
  cell_max_v: number | null;
  cell_delta_mv: number | null;
  cell_judged: boolean;
  cell_status: CellStatus | null;
  history: PackDay[];
}

export type Phase = "L1" | "L2" | "L3";

/** What the distributor does with a set (M7c §11); null with one set. */
export interface SetDistributor {
  /** Asked of this set, W (− = deliver); null when nothing is asked. */
  setpoint: number | null;
  active: boolean;
  starts_1h?: number;
  failed_starts?: number;
  /** Skipped after a failed start, seconds left. */
  blocked_s?: number;
  learned_start_s?: { cold_s: number | null; awake_s: number | null };
}

export type FuseGroupName = "A" | "B" | "C" | "D";

/** A circuit that limits the sets now (`now.fuse_groups`). */
export interface FuseGroup {
  /** ``phase:L3``, ``phase:?``, ``group:A`` or ``all``. */
  name: string;
  sets: number[];
  fuse_a: number;
  cap_w: number;
  /** The 16 A assumed without a group fuse filled in. */
  default: boolean;
}

export interface SetInfo {
  id: string;
  distributor?: SetDistributor | null;
  number: number;
  /** The preferred set of the distributor: delivers and charges first (OPDRACHT-ui-voorkeursset). */
  preferred?: boolean;
  /** Own name (0.8.142); null = "Set n". */
  name?: string | null;
  phase?: Phase | null;
  /** OPDRACHT-groepszekering-per-fase: the circuit the user put the set in; null = by its phase. */
  group?: FuseGroupName | null;
  /** Cycles before ZEPHYR (OPDRACHT-sensoren-pack-cycli §2); the key is only there with a backend that knows it. */
  cycles_before?: number | null;
  /** Running cycle count, as the sensor (sets card). */
  cycles?: number | null;
  /** IP address and full serial: only in the edit dialog, never on the card (screenshots). */
  host?: string | null;
  serial?: string | null;
  model: string;
  online: boolean;
  status: string | null;
  soc: number | null;
  capacity_kwh: number | null;
  energy_kwh: number | null;
  power_w: number | null;
  solar_w: number | null;
  enclosure_temp: number | null;
  limits: { min: number | null; max: number | null } | null;
  /** Max charge/deliver power: what the set reports and what its model can (OPDRACHT-ui-setgrenzen). */
  power_limits?: { charge: PowerLimit; deliver: PowerLimit } | null;
  /** Last change of a reported limit by someone else, with the value before. */
  limit_changed_at?: string | null;
  limit_previous?: { charge?: number | null; deliver?: number | null } | null;
  last_full: string | null;
  /** What the set did (acStatus, else packState). */
  relays_24h: number | null;
  /** Of which ZEPHYR asked. */
  relays_commanded_24h?: number | null;
  packs: Pack[];
  /** Set delivers or charges less than asked (OPDRACHT-set-vermogen-temperatuur §2.2). */
  shortfall?: ShortfallView | null;
  /** The set calibrates by itself (socStatus 1): delivering waits until it is done, at most until ``until``. */
  calibration?: { since: string; until: string } | null;
  /** Off-grid socket (``gridOffMode``); absent when the set does not report it (OPDRACHT-offgrid-stopcontact). */
  offgrid?: OffGrid | null;
}

export interface OffGrid {
  /** What the set reports: 0 = on, 1 = economic, 2 = off. */
  mode: "on" | "eco" | "off";
  /** ``gridOffPower`` now (W). */
  power_w: number | null;
  /** Written by the user, not yet reported back (within 15 s, one retry). */
  pending?: "on" | "off" | null;
  /** The set did not take the last write (after the retry). */
  failed_at?: string | null;
  /** Shadow mode: ZEPHYR writes nothing. */
  shadow?: boolean;
}

export interface ShortfallPeriod {
  direction: "charge" | "deliver";
  start: string;
  end: string | null;
  limit_w: number;
  low_w: number;
  mean_w: number | null;
  soc_start: number;
  soc_end: number | null;
  inv_temp_start_c: number | null;
  pack_temp_start_c: number | null;
  inv_temp_max_c: number | null;
  pack_temp_max_c: number | null;
  cause: "heat" | "low_soc" | "stuck" | "unknown";
  /** Stuck: the highest W ZEPHYR asked while the set stayed flat (OPDRACHT-set-hangt-tekort-en-herstart). */
  asked_w?: number | null;
  /** The period began shortly after the set came from standby. */
  from_standby?: boolean;
  /** The packs when the period began: power, state, highest cell voltage. */
  packs_start?: {
    power_w: number;
    state: number | null;
    cell_max_v: number | null;
    soc: number;
  }[];
}

export interface ShortfallView {
  shortfall_24h: number;
  active: ShortfallPeriod | null;
  periods: ShortfallPeriod[];
}

export interface PowerLimit {
  reported: number | null;
  model: number | null;
}

/** Sum of the reported limits of the online sets (as ZEPHYR uses them), or null when none known. */
export function limitTotal(
  sets: SetInfo[],
  key: "charge" | "deliver",
): number | null {
  const v = sets
    .filter((s) => s.online)
    .map((s) => s.power_limits?.[key]?.reported)
    .filter((x): x is number => typeof x === "number");
  return v.length ? v.reduce((a, b) => a + b, 0) : null;
}

/** Changed by someone else in the last 24 h. */
export function limitRecent(
  at: string | null | undefined,
  nowMs: number,
): boolean {
  if (!at) return false;
  const t = Date.parse(at);
  return Number.isFinite(t) && nowMs - t < 24 * 3600_000 && nowMs >= t;
}

export interface Activity {
  action: string;
  start: string;
  end: string;
}

export interface SetsView {
  now: string;
  sets: SetInfo[];
  activity_24h: Activity[];
  /** The distributor's current order per direction, set numbers (OPDRACHT-verdeler-voorkeursset). */
  distributor_rank?: { deliver: number[]; charge: number[] } | null;
}

/** The name of a set: its own name, else "Set n" (OPDRACHT-ui-sets-naam-fase §4). */
export function setLabel(
  s: { number: number; name?: string | null },
  lang: Lang,
): string {
  const own = (s.name ?? "").trim();
  return own || t(lang, "sets.set", { n: s.number });
}

/** Own names by set number, for texts that only know the number (events, blockers, diagnostics). */
export function setNames(view: SetsView | undefined): Record<number, string> {
  const out: Record<number, string> = {};
  for (const s of view?.sets ?? []) {
    const own = (s.name ?? "").trim();
    if (own) out[s.number] = own;
  }
  return out;
}

/** Last 4 characters of the serial, for the card ("…1234"). */
export function shortSerial(serial: string | null | undefined): string | null {
  const v = (serial ?? "").trim();
  return v.length >= 4 ? `…${v.slice(-4)}` : null;
}

/** Sets per phase for the overview line; "?" for the ones without a phase. */
export function byPhase(
  sets: SetInfo[],
): { phase: Phase | "?"; sets: SetInfo[] }[] {
  const order: (Phase | "?")[] = ["L1", "L2", "L3", "?"];
  return order
    .map((phase) => ({
      phase,
      sets: sets.filter((s) => (s.phase ?? "?") === phase),
    }))
    .filter((g) => g.sets.length);
}

/** Short name of a set's own model for its built-in battery: "SolarFlow 2400 Pro" → "2400 Pro". */
export function builtInName(
  setModel: string | null | undefined,
): string | null {
  const name = (setModel ?? "").replace(/^SolarFlow\s+/i, "").trim();
  return name || null;
}

/**
 * Display name of a pack: "2400 Pro" (the built-in battery, after its set; "Ingebouwd" without a
 * model), "AB3000L 2" (number only when the model occurs more than once).
 */
/**
 * A pack that rests while its set charges or delivers (6-12: one of four packs stood still at 0 W
 * while the set hung at 445 W). Not near the end of the direction: there a resting pack is normal.
 * +1: the set charges, −1: it delivers, 0: the pack takes part (or nothing to judge).
 */
export function packIdle(
  pack: Pack,
  set: Pick<SetInfo, "online" | "power_w" | "limits">,
): -1 | 0 | 1 {
  if (!set.online || set.power_w === null || Math.abs(set.power_w) < 100)
    return 0;
  if (pack.state !== 0 || Math.abs(pack.power_w) >= 10) return 0;
  const min = set.limits?.min ?? 10;
  const max = set.limits?.max ?? 100;
  if (set.power_w < 0) return pack.soc > min + 3 ? -1 : 0;
  return pack.soc < max - 3 ? 1 : 0;
}

export function packName(
  pack: Pack,
  packs: Pack[],
  lang: Lang,
  setModel?: string | null,
): string {
  if (pack.built_in) return builtInName(setModel) ?? t(lang, "sets.built_in");
  if (!pack.model) return t(lang, "sets.pack", { n: pack.index + 1 });
  const same = packs.filter((p) => p.model === pack.model).length;
  return same > 1 ? `${pack.model} ${pack.number}` : pack.model;
}

/** One local day from \`zephyr/battery_days\` (kWh at the inverter's AC side). */
export interface BatteryDay {
  date: string;
  solar_battery: number;
  grid_battery: number;
  battery_house: number;
  battery_grid: number;
  soc_min: number | null;
  soc_max: number | null;
  cycles: number | null;
  quarters: number;
}

export interface BatteryDaysView {
  days: BatteryDay[];
  week: {
    solar_battery: number;
    grid_battery: number;
    charged: number;
    delivered: number;
    cycles: number | null;
    efficiency: number | null;
    /** Days the efficiency covers (from the first to the last quarter with a SoC); null without efficiency. */
    efficiency_days?: number | null;
    grid_price: number | null;
  };
  usable_kwh: number | null;
}

/** Heights (px) of the four parts of each day's bar: charged up, delivered down, on one scale. */
export function dayBars(
  days: BatteryDay[],
  half: number,
): { solar: number; grid: number; house: number; export: number }[] {
  const top = Math.max(
    0.5,
    ...days.map((d) =>
      Math.max(
        d.solar_battery + d.grid_battery,
        d.battery_house + d.battery_grid,
      ),
    ),
  );
  const h = (v: number): number =>
    Math.round((Math.max(v, 0) / top) * half * 10) / 10;
  return days.map((d) => ({
    solar: h(d.solar_battery),
    grid: h(d.grid_battery),
    house: h(d.battery_house),
    export: h(d.battery_grid),
  }));
}

export interface Summary {
  packs: number;
  online: boolean;
  socMin: number | null;
  socMax: number | null;
  /** Warmest inverter (enclosure) over the sets. */
  inverter: number | null;
  /** Largest cell difference judged right now (near full, small current); null when none is judged now. */
  now: { pack: Pack; mv: number; status: CellStatus } | null;
  /** Largest judged difference of the most recent judged day, when nothing is judged now. */
  lastDay: { day: string; mv: number; status: CellStatus } | null;
  /** Pack with the most imbalance days in the last 7 days, and how many. */
  imbalance: { pack: Pack; days: number; lastDay: string; mv: number } | null;
  /** Spread of the cell difference today over all packs (all readings, also the live ones), with the judged label. */
  today: { low: number; high: number; status: CellStatus | null } | null;
  /** No judged day in the last 7 days and nothing judged now. */
  notFull: boolean;
  offline: SetInfo[];
}

/** SoC colour bands (kleurspecificatie, 02-12): below 20 % red, below 50 % yellow, else green. */
export function socBand(soc: number | null): "low" | "mid" | "good" | null {
  if (soc === null || soc === undefined || Number.isNaN(soc)) return null;
  return soc < 20 ? "low" : soc < 50 ? "mid" : "good";
}

/** Inverter temperature bands: below 5 °C cold (blue), up to 45 °C normal (green), up to 50 °C raised (orange), else hot (red). */
export function tempBand(
  t: number | null,
): "cold" | "normal" | "warm" | "hot" | null {
  if (t === null || t === undefined || Number.isNaN(t)) return null;
  return t < 5 ? "cold" : t < 45 ? "normal" : t < 50 ? "warm" : "hot";
}

/**
 * The fill of a SoC bar: one smooth gradient over the whole track (red 0 %, red→yellow around 20 %,
 * yellow 35 %, yellow→green around 50 %, green to 100 %), cut off at the SoC, so the tip has the colour of its level.
 */
export function socFill(soc: number): string {
  const w = Math.max(soc, 1);
  return `width:${soc}%;background:linear-gradient(90deg,var(--z-soc-low,#e06c6c) 0%,var(--z-soc-low,#e06c6c) 10%,var(--z-soc-mid,#e3c45a) 35%,var(--z-soc-good,#5fb37f) 65%,var(--z-soc-good,#5fb37f) 100%);background-size:${(100 / w) * 100}% 100%`;
}

const STATUS_FOR = (mv: number): CellStatus =>
  mv <= 30 ? "good" : mv <= 100 ? "balancing" : "imbalance";

export function summarize(sets: SetInfo[]): Summary {
  const packs = sets.flatMap((s) => s.packs);
  const socs = packs.map((p) => p.soc);
  const temps = sets
    .map((s) => s.enclosure_temp)
    .filter((v): v is number => v !== null);
  let now: Summary["now"] = null;
  for (const p of packs) {
    if (!p.cell_judged || p.cell_delta_mv === null || p.cell_status === null)
      continue;
    if (!now || p.cell_delta_mv > now.mv)
      now = { pack: p, mv: p.cell_delta_mv, status: p.cell_status };
  }
  let lastDay: Summary["lastDay"] = null;
  const days = packs[0]?.history.map((d) => d.day) ?? [];
  for (let i = days.length - 1; i >= 0 && !lastDay; i--) {
    const values = packs
      .map((p) => p.history[i]?.max_mv)
      .filter((v): v is number => v !== null && v !== undefined);
    if (values.length) {
      const mv = Math.max(...values);
      lastDay = { day: days[i], mv, status: STATUS_FOR(mv) };
    }
  }
  let imbalance: Summary["imbalance"] = null;
  for (const p of packs) {
    const bad = p.history.filter((d) => d.status === "imbalance");
    if (!bad.length) continue;
    const last = bad[bad.length - 1];
    if (!imbalance || bad.length > imbalance.days)
      imbalance = {
        pack: p,
        days: bad.length,
        lastDay: last.day,
        mv: last.max_mv as number,
      };
  }
  const seen: number[] = [];
  let judgedToday: number | null = null;
  for (const p of packs) {
    const d = p.history[p.history.length - 1];
    // The judged maximum counts too: the label comes from it, so the range must show it
    // (before low/high were kept, a judged 120 mV next to "0–30 mV"; 02-12).
    for (const v of [d?.low_mv, d?.high_mv, d?.max_mv, p.cell_delta_mv])
      if (v !== null && v !== undefined) seen.push(v);
    if (d?.max_mv !== null && d?.max_mv !== undefined)
      judgedToday = Math.max(judgedToday ?? 0, d.max_mv);
  }
  const judgedNow = now?.mv ?? null;
  const judged =
    judgedToday === null && judgedNow === null
      ? null
      : Math.max(judgedToday ?? 0, judgedNow ?? 0);
  const today: Summary["today"] = seen.length
    ? {
        low: Math.min(...seen),
        high: Math.max(...seen),
        status: judged === null ? null : STATUS_FOR(judged),
      }
    : null;
  const judgedDays = packs.some((p) =>
    p.history.some((d) => d.max_mv !== null),
  );
  return {
    packs: packs.length,
    online: sets.every((s) => s.online),
    socMin: socs.length ? Math.min(...socs) : null,
    socMax: socs.length ? Math.max(...socs) : null,
    inverter: temps.length ? Math.max(...temps) : null,
    now,
    lastDay,
    imbalance,
    today,
    notFull: !now && !judgedDays,
    offline: sets.filter((s) => !s.online),
  };
}

@element("zephyr-sets")
export class ZephyrSets extends LitElement {
  @property({ attribute: false }) days?: BatteryDaysView;
  @property({ attribute: false }) view?: SetsView;
  /** The circuits that limit the sets now (OPDRACHT-groepszekering-per-fase §3). */
  @property({ attribute: false }) fuseGroups?: FuseGroup[] | null;
  @property({ attribute: false }) uiLang: Lang = "en";
  @property() locale = "en";
  @property() timeZone = "UTC";
  @property({ type: Boolean }) admin = false;
  /** ``zephyr/sets/update`` (name and phase, no restart). */
  @property({ attribute: false }) save?: (
    sets: { id: string; name: string | null; phase: Phase | null }[],
  ) => Promise<void>;
  /** ``zephyr/sets/offgrid``: switch the off-grid socket of a set. */
  @property({ attribute: false }) setOffgrid?: (
    id: string,
    mode: "on" | "off",
  ) => Promise<void>;
  /** Reload the view (faster while the edit dialog is open, for the live power). */
  @property({ attribute: false }) reload?: () => Promise<void>;
  /** With 2 or more sets: the set whose batteries are shown under the cards. */
  @state() private openSet: string | null = null;
  @state() private limitTip: string | null = null;
  @state() private editing: string | null = null;
  /** Open the shared edit dialog for a set. */
  private openEdit(s: SetInfo): void {
    this.editing = s.id;
  }

  private tr(
    key: string,
    params: Record<string, string | number> = {},
  ): string {
    return t(this.uiLang, key, params);
  }

  private num(value: number, digits = 0): string {
    return new Intl.NumberFormat(this.locale, {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }).format(value);
  }

  protected override render(): TemplateResult {
    const view = this.view;
    if (!view)
      return html`<div class="card skeleton" aria-hidden="true"></div>`;
    if (!view.sets.length)
      return html`<section class="card">
        <p class="text">${this.tr("sets.none")}</p>
      </section>`;
    const sum = summarize(view.sets);
    const many = view.sets.length > 1;
    const open = many
      ? view.sets.find((s) => s.id === this.openSet)
      : undefined;
    const editing = view.sets.find((s) => s.id === this.editing);
    return html`
      ${this.renderSummary(sum)}
      ${
        many
          ? html`${this.renderPhases(view.sets)} ${this.renderTotal(view.sets)}
              <div class="grid">
                ${view.sets.map((s) => this.renderCompact(s))}
              </div>
              ${
                open
                  ? html`<div class="row">
                      ${this.renderSet(open, view.sets.length)}
                      ${this.renderPacks(open)}
                    </div>`
                  : nothing
              }`
          : view.sets.map(
              (s) =>
                html`<div class="row">
                  ${this.renderSet(s, view.sets.length)} ${this.renderPacks(s)}
                </div>`,
            )
      }
      ${this.days ? this.renderDays(this.days) : nothing}
      ${view.sets.length === 1 ? this.renderActivity(view) : nothing}
      ${
        editing
          ? html`<zephyr-set-edit
              .set=${editing}
              .uiLang=${this.uiLang}
              .locale=${this.locale}
              .save=${this.save}
              .reload=${this.reload}
              @close=${() => (this.editing = null)}
            ></zephyr-set-edit>`
          : nothing
      }
    `;
  }

  private stat(
    label: string,
    value: string,
    tone: string | null = null,
  ): TemplateResult {
    return html`<div class="stat">
      <span class="cap">${label}</span
      ><span class="value ${tone ? `t-${tone}` : ""}">${value}</span>
    </div>`;
  }

  private renderSummary(sum: Summary): TemplateResult {
    // The spread of the cell difference today (02-12); the label only from a judged moment.
    const t = sum.today;
    const cells = t
      ? `${t.low === t.high ? this.num(t.high) : `${this.num(t.low)}–${this.num(t.high)}`} mV${
          t.status ? ` · ${this.tr(`sets.cell.${t.status}`)}` : ""
        }`
      : "–";
    return html`<section
      class="card summary"
      aria-label=${this.tr("sets.summary")}
    >
      ${this.stat(this.tr("sets.batteries"), this.tr(sum.online ? "sets.all_online" : "sets.some_offline", { n: sum.packs }))}
      ${this.stat(
        this.tr("sets.soc_spread"),
        sum.socMin === null
          ? "–"
          : sum.socMin === sum.socMax
            ? percent(sum.socMin, this.locale)
            : `${this.num(sum.socMin)}–${percent(sum.socMax as number, this.locale)}`,
        // The lowest pack decides the colour (kleurspecificatie: the overview follows the same rules).
        socBand(sum.socMin),
      )}
      ${this.stat(this.tr("sets.inverter"), sum.inverter === null ? "–" : `${this.num(sum.inverter)} °C`, tempBand(sum.inverter))}
      ${this.stat(this.tr("sets.cell_spread_today"), cells)}
      ${
        this.view?.distributor_rank && (this.view.sets.length ?? 0) > 1
          ? this.stat(
              this.tr("sets.rank"),
              this.tr("sets.rank_v", {
                deliver: this.view.distributor_rank.deliver.join(", "),
                charge: this.view.distributor_rank.charge.join(", "),
              }),
            )
          : nothing
      }
      ${
        this.view?.sets.some((x) => x.calibration)
          ? this.stat(
              this.tr("sets.cal_stat"),
              this.tr("sets.cal_stat_v", {
                until: clock(
                  this.view.sets.find((x) => x.calibration)!.calibration!.until,
                  this.locale,
                  this.timeZone,
                ),
              }),
              "warm",
            )
          : nothing
      }
    </section>`;
  }

  /** Name with the pencil (admin). */
  private renderName(s: SetInfo, tag: "h2" | "h3"): TemplateResult {
    const label = setLabel(s, this.uiLang);
    const pen =
      this.admin && this.save
        ? html`<button
            type="button"
            class="pen"
            aria-label=${this.tr("sets.edit_aria", { name: label })}
            @click=${(e: Event) => {
              e.stopPropagation();
              this.openEdit(s);
            }}
          >
            ✎
          </button>`
        : nothing;
    return tag === "h2"
      ? html`<h2 class="nm">${label} ${pen}</h2>`
      : html`<h3 class="nm">${label} ${pen}</h3>`;
  }

  /** Model · …1234 · phase badge (never the full serial or the IP on a card). */
  private renderId(s: SetInfo): TemplateResult {
    const short = shortSerial(s.serial);
    return html`${s.model}${short ? ` · ${short}` : ""} ·
    ${this.badge(s.phase ?? null)}`;
  }

  private badge(phase: Phase | "?" | null): TemplateResult {
    const p = phase ?? "?";
    return html`<span class="ph ${p === "?" ? "unk" : p}"
      >${p === "?" ? this.tr("sets.phase_unknown") : p}</span
    >`;
  }

  /** "Laden max 800 W · Leveren max 800 W", the model when lower, a block at 0 W, a recent change. */
  private renderLimits(s: SetInfo): TemplateResult | typeof nothing {
    const pl = s.power_limits;
    // For now only with more than one set (1-12); a blocked set (0 W) is always shown.
    if (!pl || (this.view?.sets.length ?? 0) < 2) return this.renderBlocked(s);
    const open = this.limitTip === s.id;
    const prev = s.limit_previous;
    const recent = limitRecent(s.limit_changed_at, Date.now()) && prev;
    const part = (key: "charge" | "deliver") => {
      const l = pl[key];
      if (l.reported === null) return nothing;
      const lower = l.model !== null && l.reported > 0 && l.reported < l.model;
      return html`<span class=${l.reported === 0 ? "lim zero" : "lim"}
        >${this.tr(`sets.max_${key}`, { w: watts(l.reported, this.locale) })}${
          lower
            ? html` <span class="muted"
                  >${this.tr("sets.model_max", { w: watts(l.model as number, this.locale) })}</span
                >
                <button
                  type="button"
                  class=${open ? "info on" : "info"}
                  aria-expanded=${open ? "true" : "false"}
                  aria-label=${this.tr("sets.limits_more")}
                  @click=${(e: Event) => {
                    e.stopPropagation();
                    this.limitTip = open ? null : s.id;
                  }}
                >
                  i
                </button>`
            : nothing
        }</span
      >`;
    };
    return html`<div class="limits">
      ${part("charge")} ${part("deliver")}
      ${
        open
          ? html`<p class="more" role="note">
              ${this.tr("sets.limits_lower", {
                w: watts(
                  (pl.charge.reported ?? pl.deliver.reported) as number,
                  this.locale,
                ),
              })}
            </p>`
          : nothing
      }
      ${this.renderBlocked(s)}
      ${
        recent
          ? html`<span class="muted small"
              >${(["charge", "deliver"] as const)
                .filter((k) => prev?.[k] != null)
                .map((k) =>
                  this.tr(`sets.limit_changed_${k}`, {
                    time: clock(
                      s.limit_changed_at as string,
                      this.locale,
                      this.timeZone,
                    ),
                    w: watts(prev?.[k] as number, this.locale),
                  }),
                )
                .join(" · ")}</span
            >`
          : nothing
      }
    </div>`;
  }

  /** Orange line when a set reports 0 W: charging (or delivering) is blocked by someone else. */
  private renderBlocked(s: SetInfo): TemplateResult | typeof nothing {
    const pl = s.power_limits;
    if (!pl) return nothing;
    const keys = (["charge", "deliver"] as const).filter(
      (k) => pl[k].reported === 0,
    );
    return keys.length
      ? html`${keys.map(
          (k) =>
            html`<span class="warnl">${this.tr(`sets.blocked_${k}`)}</span>`,
        )}`
      : nothing;
  }

  /** With 2 or more sets: what they can together (as the planner uses it). */
  private renderTotal(sets: SetInfo[]): TemplateResult | typeof nothing {
    const c = limitTotal(sets, "charge");
    const d = limitTotal(sets, "deliver");
    if (c === null && d === null) return nothing;
    const groups = this.fuseGroups ?? [];
    return html`<section class="card phases total">
      <b>${this.tr("sets.together")}</b>
      <span
        >${this.tr("sets.max_charge", { w: c === null ? "–" : watts(c, this.locale) })}
        ·
        ${this.tr("sets.max_deliver", { w: d === null ? "–" : watts(d, this.locale) })}</span
      >
      ${groups.map((g) => html`<span class="fuse">${this.fuseText(g)}</span>`)}
    </section>`;
  }

  /** Why the sets together ask less: the circuit and its fuse (OPDRACHT-groepszekering-per-fase §3). */
  private fuseText(g: FuseGroup): string {
    const [kind, which] = g.name.split(":");
    const where =
      kind === "group"
        ? this.tr("sets.fuse_group", { group: which })
        : kind === "phase" && which && which !== "?"
          ? this.tr("sets.fuse_phase", { phase: which })
          : kind === "phase"
            ? this.tr("sets.fuse_unknown")
            : this.tr("sets.fuse_all");
    return this.tr(
      g.default ? "sets.fuse_capped_default" : "sets.fuse_capped",
      {
        w: watts(g.cap_w, this.locale),
        a: g.fuse_a,
        where,
        sets: g.sets
        .map((n) => {
          const set = this.view?.sets.find((x) => x.number === n);
          return set ? setLabel(set, this.uiLang) : String(n);
        })
        .join(" + "),
      },
    );
  }

  /** With 2 or more sets: the sets per phase (OPDRACHT-ui-sets-naam-fase §5). */
  private renderPhases(sets: SetInfo[]): TemplateResult {
    const groups = byPhase(sets);
    const unknown = groups.some((g) => g.phase === "?");
    return html`<section
      class="card phases"
      aria-label=${this.tr("sets.phases")}
    >
      <b>${this.tr("sets.phases")}</b>
      ${groups.map(
        (g) =>
          html`<span class="pg"
            >${this.badge(g.phase === "?" ? "?" : g.phase)}
            ${g.sets.map((s) => setLabel(s, this.uiLang)).join(", ")}</span
          >`,
      )}
      ${unknown ? html`<span class="warn">${this.tr("sets.phase_unknown_note")}</span>` : nothing}
    </section>`;
  }

  /** Compact card for 2 or more sets; a tap shows its batteries below the cards. */
  private renderCompact(s: SetInfo): TemplateResult {
    const status = s.online
      ? s.calibration
        ? "calibrating"
        : (s.status ?? "standby")
      : "offline";
    const open = this.openSet === s.id;
    const toggle = () => (this.openSet = open ? null : s.id);
    return html`<article
      class=${`card compact${open ? " open" : ""}${s.online ? "" : " off"}`}
      role="button"
      tabindex="0"
      aria-expanded=${open ? "true" : "false"}
      @click=${toggle}
      @keydown=${(e: KeyboardEvent) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          toggle();
        }
      }}
    >
      <div class="head">
        <div>
          ${this.renderName(s, "h3")}
          <span class="muted idl">${this.renderId(s)}</span>
        </div>
        <span class="heads"
          >${this.renderPref(s)}<span class="chip ${status}"
            >${this.tr(`sets.status.${status}`)}</span
          ></span
        >
      </div>
      <div class="crow">
        <span class="csoc t-${socBand(s.soc) ?? "none"}"
          >${s.soc === null ? "–" : percent(s.soc, this.locale)}</span
        >
        <span class="muted"
          >${s.power_w === null ? "–" : signedWatts(s.power_w, this.locale)}</span
        >
        ${this.renderAsked(s)}
        <span class="muted cmeta"
          >${this.tr(s.packs.length === 1 ? "sets.packs_1" : "sets.packs_n", { n: s.packs.length })}${s.capacity_kwh ? ` · ${kwh(s.capacity_kwh, this.locale)}` : ""}${
            s.enclosure_temp === null
              ? ""
              : ` · ${this.num(s.enclosure_temp)} °C`
          }</span
        >
      </div>
      <div class="bar thin" aria-hidden="true">
        <div class="fill" style=${socFill(s.soc ?? 0)}></div>
      </div>
      ${this.renderCalibration(s, true)} ${this.renderBlocked(s)}
      ${this.renderDistBlocked(s)}
      ${
        s.distributor?.learned_start_s
          ? html`<p class="cstart muted">
              ${this.tr("sets.start_time")}:
              ${this.tr("sets.start_time_v", {
                cold: this.num(
                  Math.round(s.distributor.learned_start_s.cold_s ?? 0),
                ),
                awake: this.num(
                  Math.round(s.distributor.learned_start_s.awake_s ?? 0),
                ),
              })}
            </p>`
          : nothing
      }
    </article>`;
  }

  /** "gevraagd −420 W" with a dot: active (the distributor uses it now) or resting. */
  private renderAsked(
    s: SetInfo,
    bare = false,
  ): TemplateResult | typeof nothing {
    const d = s.distributor;
    if (!d) return nothing;
    const w =
      d.setpoint === null || d.setpoint === undefined
        ? "–"
        : signedWatts(d.setpoint, this.locale);
    return html`<span class="asked"
      ><i
        class=${d.active ? "dot on" : "dot"}
        title=${this.tr(d.active ? "sets.dist_active" : "sets.dist_rest")}
      ></i
      >${d.setpoint === null || d.setpoint === undefined ? "" : `${bare ? w : this.tr("sets.asked", { w })} · `}${this.tr(d.active ? "sets.dist_active" : "sets.dist_rest")}</span
    >`;
  }

  /** After a failed start the distributor skips the set for a while. */
  private renderDistBlocked(s: SetInfo): TemplateResult | typeof nothing {
    const b = s.distributor?.blocked_s ?? 0;
    if (b <= 0) return nothing;
    return html`<p class="distnote" role="status">
      ${this.tr("sets.dist_blocked", { min: Math.max(1, Math.round(b / 60)) })}
    </p>`;
  }

  private renderSet(s: SetInfo, count: number): TemplateResult {
    const soc = s.soc ?? 0;
    const status = s.online
      ? s.calibration
        ? "calibrating"
        : (s.status ?? "standby")
      : "offline";
    const dl = (
      label: string,
      value: string,
      tone: string | null = null,
    ): TemplateResult =>
      html`<div>
        <dt>${label}</dt>
        <dd class=${tone ? `t-${tone}` : ""}>${value}</dd>
      </div>`;
    const lastFull = s.last_full
      ? sameDay(s.last_full, Date.now(), this.timeZone)
        ? `${this.tr("sets.today")} ${clock(s.last_full, this.locale, this.timeZone)}`
        : day(s.last_full, this.locale, this.timeZone)
      : this.tr("sets.unknown");
    return html`<article class="card set">
      <div class="head">
        <div>
          ${this.renderName(s, "h2")}
          <span class="muted idl"
            >${this.badge(s.phase ?? null)}${s.packs.length ? ` · ${this.tr(s.packs.length === 1 ? "sets.packs_1" : "sets.packs_n", { n: s.packs.length })}` : ""}${
              s.capacity_kwh ? ` · ${kwh(s.capacity_kwh, this.locale)}` : ""
            }</span
          >
        </div>
        <span class="heads"
          >${this.renderPref(s)}<span class="chip ${status}"
            >${this.tr(`sets.status.${status}`)}</span
          ></span
        >
      </div>
      ${this.renderLimits(s)}
      ${
        s.soc === null
          ? html`<p class="text">${this.tr("battery.unknown")}</p>`
          : html`<div class="big-row">
                <span class="big t-${socBand(soc)}"
                  >${percent(soc, this.locale)}</span
                >
                ${
                  s.energy_kwh !== null && s.capacity_kwh
                    ? html`<span class="muted"
                        >${this.tr("battery.of", { energy: kwh(s.energy_kwh, this.locale), capacity: kwh(s.capacity_kwh, this.locale) })}</span
                      >`
                    : nothing
                }
              </div>
              <div
                class="bar"
                role="meter"
                aria-valuemin="0"
                aria-valuemax="100"
                aria-valuenow=${Math.round(soc)}
                aria-label=${this.tr("battery.title")}
              >
                <div class="fill" style=${socFill(soc)}></div>
                ${s.limits?.min != null ? html`<div class="mark" style="left:${s.limits.min}%"></div>` : nothing}
                ${s.limits?.max != null ? html`<div class="mark" style="left:${s.limits.max}%"></div>` : nothing}
              </div>`
      }
      ${this.renderCalibration(s)}
      <dl>
        ${dl(this.tr("sets.power"), s.power_w === null ? "–" : signedWatts(s.power_w, this.locale))}
        ${
          s.distributor
            ? html`<div>
                <dt>${this.tr("sets.asked_label")}</dt>
                <dd>${this.renderAsked(s, true)}</dd>
              </div>`
            : nothing
        }
        ${s.solar_w ? dl(this.tr("sets.solar"), signedWatts(s.solar_w, this.locale).replace("+", "")) : nothing}
        ${dl(this.tr("sets.inverter"), s.enclosure_temp === null ? "–" : `${this.num(s.enclosure_temp)} °C`, tempBand(s.enclosure_temp))}
        ${dl(this.tr("sets.last_full"), lastFull)}
        <div
          title=${s.relays_commanded_24h == null ? nothing : this.tr("sets.switches_tip", { n: s.relays_commanded_24h })}
        >
          <dt>${this.tr("sets.switches")}</dt>
          <dd>
            ${s.relays_24h == null ? "–" : this.tr("sets.switches_n", { n: s.relays_24h })}
          </dd>
        </div>
        ${dl(
          this.tr("sets.limits"),
          s.limits?.min != null && s.limits?.max != null
            ? `${this.num(s.limits.min)}–${this.num(s.limits.max)} %`
            : "–",
        )}
        ${
          s.distributor?.learned_start_s
            ? dl(
                this.tr("sets.start_time"),
                this.tr("sets.start_time_v", {
                  cold: this.num(
                    Math.round(s.distributor.learned_start_s.cold_s ?? 0),
                  ),
                  awake: this.num(
                    Math.round(s.distributor.learned_start_s.awake_s ?? 0),
                  ),
                }),
              )
            : nothing
        }
      </dl>
      ${this.renderShortfall(s)} ${this.renderOffgrid(s)}
      ${this.renderDistBlocked(s)}
      <div class="foot">
        <span>${count >= 6 ? this.tr("sets.max_sets") : ""}</span>
        ${count < 6 ? html`<a class="button" href="/config/integrations/integration/zephyr">${this.tr("sets.add")}</a>` : nothing}
      </div>
    </article>`;
  }

  private renderOffgrid(s: SetInfo): TemplateResult | typeof nothing {
    const og = s.offgrid;
    if (!og) return nothing;
    const busy = !!og.pending || !!og.shadow || !s.online;
    const shown = og.pending ?? og.mode;
    const awake = !og.pending && og.mode !== "off" && (og.power_w ?? 0) > 5;
    const sub = og.pending
      ? this.tr("sets.og.waiting")
      : og.mode === "off"
        ? this.tr("sets.og.off_now")
        : og.power_w === null
          ? "–"
          : this.tr("sets.og.power_now", {
              w: signedWatts(og.power_w, this.locale).replace("+", ""),
            });
    const btn = (m: "on" | "off"): TemplateResult =>
      html`<button
        type="button"
        class=${shown === m ? "on" : ""}
        aria-pressed=${shown === m ? "true" : "false"}
        ?disabled=${busy}
        @click=${() => {
          if (shown !== m) void this.setOffgrid?.(s.id, m);
        }}
      >
        ${this.tr(`sets.og.${m}`)}
      </button>`;
    return html`<div class="og">
      <div class="og-row">
        <div>
          <div class="og-title">${this.tr("sets.og.title")}</div>
          <div class="muted og-sub">
            ${
              og.mode === "eco" && !og.pending
                ? `${this.tr("sets.og.eco")} · `
                : ""
            }${sub}
          </div>
        </div>
        ${
          this.admin
            ? html`<div
                class="seg"
                role="group"
                aria-label=${this.tr("sets.og.title")}
              >
                ${btn("on")}${btn("off")}
              </div>`
            : html`<span class="chip">${this.tr(`sets.og.${og.mode}`)}</span>`
        }
      </div>
      ${
        og.failed_at && !og.pending
          ? html`<p class="og-note og-warn">
              ${this.tr("sets.og.failed", {
                state: this.tr(`sets.og.${og.mode}`).toLowerCase(),
              })}
            </p>`
          : nothing
      }
      ${
        og.shadow
          ? html`<p class="og-note muted">${this.tr("sets.og.shadow")}</p>`
          : awake
            ? html`<p class="og-note muted">${this.tr("sets.og.awake")}</p>`
            : nothing
      }
    </div>`;
  }

  private renderShortfall(s: SetInfo): TemplateResult | typeof nothing {
    const sf = s.shortfall;
    if (!sf) return nothing;
    const kw = (w: number | null): string =>
      w === null
        ? "–"
        : (w / 1000).toLocaleString(this.locale, {
            minimumFractionDigits: 1,
            maximumFractionDigits: 1,
          });
    const temps = (p: ShortfallPeriod): string =>
      [
        p.inv_temp_max_c !== null
          ? this.tr("sets.sf.inv", {
              c: this.num(Math.round(p.inv_temp_max_c)),
            })
          : "",
        p.pack_temp_max_c !== null
          ? this.tr("sets.sf.pack", {
              c: this.num(Math.round(p.pack_temp_max_c)),
            })
          : "",
      ]
        .filter(Boolean)
        .join(", ");
    const cause = (p: ShortfallPeriod): string =>
      p.cause === "heat"
        ? this.tr("sets.sf.cause_heat", { temps: temps(p) })
        : this.tr(`sets.sf.cause_${p.cause}`);
    const a = sf.active;
    if (a) {
      const now = s.power_w === null ? a.mean_w : Math.abs(s.power_w);
      return html`<div class="sf">
        <div class="sf-title">
          ${this.tr(`sets.sf.now_${a.direction}`, {
            w: kw(now),
            limit: kw(a.cause === "stuck" && a.asked_w ? a.asked_w : a.limit_w),
            since: clock(a.start, this.locale, this.timeZone),
          })}
        </div>
        <div>${cause(a)}</div>
        <div class="muted">
          ${this.tr(a.cause === "heat" ? "sets.sf.holds_heat" : "sets.sf.holds")}
        </div>
      </div>`;
    }
    const last = sf.periods.at(-1);
    if (!sf.shortfall_24h || !last) return nothing;
    return html`<p class="sf-past muted">
      ${this.tr(sf.shortfall_24h === 1 ? "sets.sf.past_1" : "sets.sf.past_n", {
        n: sf.shortfall_24h,
      })}
      ${this.tr("sets.sf.last", {
        from: clock(last.start, this.locale, this.timeZone),
        until: last.end ? clock(last.end, this.locale, this.timeZone) : "…",
        mean: kw(last.mean_w),
        limit: kw(last.limit_w),
        cause: this.tr(`sets.sf.short_${last.cause}`),
      })}
    </p>`;
  }

  /** Only with a preferred set: "★ first" on it, "after" on the others (OPDRACHT-ui-voorkeursset §4). */
  private renderPref(s: SetInfo): TemplateResult | typeof nothing {
    if (!this.view?.sets.some((x) => x.preferred) || this.view.sets.length < 2)
      return nothing;
    return s.preferred
      ? html`<span class="pref on" title=${this.tr("sets.pref_title")}
          >★ ${this.tr("sets.pref_first")}</span
        >`
      : html`<span class="pref">${this.tr("sets.pref_after")}</span>`;
  }

  /**
   * The set calibrates by itself (socStatus 1): since when, how long delivering waits at most,
   * and a bar from start to that latest end. ``compact``: one line on the small set card.
   */
  private renderCalibration(
    s: SetInfo,
    compact = false,
  ): TemplateResult | typeof nothing {
    const c = s.calibration;
    if (!c) return nothing;
    const since = Date.parse(c.since);
    const until = Date.parse(c.until);
    const share =
      until > since
        ? Math.min(1, Math.max(0, (Date.now() - since) / (until - since)))
        : 0;
    const at = (iso: string) => clock(iso, this.locale, this.timeZone);
    if (compact)
      return html`<p class="cal small">
        ${this.tr("sets.cal_short", { until: at(c.until) })}
      </p>`;
    return html`<div class="cal" role="status">
      <div class="cal-title">
        ${this.tr("sets.calibrating_since", { since: at(c.since) })}
      </div>
      <div class="cal-bar" aria-hidden="true">
        <div style=${`width:${(share * 100).toFixed(1)}%`}></div>
      </div>
      <div class="cal-ends muted">
        <span>${at(c.since)}</span
        ><span>${this.tr("sets.cal_latest", { until: at(c.until) })}</span>
      </div>
      <p class="muted">${this.tr("sets.cal_what")}</p>
    </div>`;
  }

  private renderPacks(s: SetInfo): TemplateResult {
    if (!s.packs.length) return html``;
    return html`<section
      class="card packs"
      aria-label=${this.tr("sets.in_set")}
    >
      <div class="head">
        <h2>${this.tr("sets.in_set")}</h2>
        <span class="muted">${this.tr("sets.pack_power_note")}</span>
      </div>
      ${
        s.calibration
          ? html`<p class="muted calpacks">
              ${this.tr("sets.calibrating_packs")}
            </p>`
          : nothing
      }
      <div class="grid">
        ${s.packs.map((p) => {
          const status = p.cell_status;
          const idle = packIdle(p, s);
          return html`<div class="pack ${s.online ? "" : "off"}">
            <div class="ph">
              <strong>${packName(p, s.packs, this.uiLang, s.model)}</strong
              ><span class="muted"
                >${p.capacity_kwh ? kwh(p.capacity_kwh, this.locale, 2) : this.tr("sets.unknown_type")}</span
              >
            </div>
            <div class="big-row">
              <span class="mid t-${socBand(p.soc)}"
                >${percent(p.soc, this.locale)}</span
              >
              ${p.energy_kwh !== null ? html`<span class="muted">${kwh(p.energy_kwh, this.locale, 2)}</span>` : nothing}
            </div>
            <div class="bar thin">
              <div class="fill" style=${socFill(p.soc)}></div>
            </div>
            <dl>
              <div>
                <dt>${this.tr("sets.power")}</dt>
                <dd>
                  ${signedWatts(p.power_w, this.locale)}
                  ${
                    idle
                      ? html`<span
                          class="tag imbalance"
                          title=${this.tr(idle < 0 ? "sets.pack_idle_deliver" : "sets.pack_idle_charge")}
                          >${this.tr("sets.pack_idle")}</span
                        >`
                      : nothing
                  }
                </dd>
              </div>
              <div>
                <dt>${this.tr("sets.temp")}</dt>
                <dd class="t-${tempBand(p.temp) ?? "none"}">
                  ${p.temp === null ? "–" : `${this.num(p.temp)} °C`}
                </dd>
              </div>
              <div>
                <dt>${this.tr("sets.cells")}</dt>
                <dd>
                  ${p.cell_min_v === null || p.cell_max_v === null ? "–" : `${this.num(p.cell_min_v, 2)}–${this.num(p.cell_max_v, 2)} V`}
                </dd>
              </div>
              <div>
                <dt>${this.tr("sets.cell_delta")}</dt>
                <dd class="delta">
                  ${p.cell_delta_mv === null ? "–" : `${this.num(p.cell_delta_mv)} mV`}
                  ${
                    status
                      ? html`<span class="tag ${status}"
                          >${this.tr(`sets.cell.${status}`)}</span
                        >`
                      : p.cell_delta_mv !== null
                        ? html`<span
                            class="tag none"
                            title=${this.tr("sets.not_judged_title")}
                            >${this.tr("sets.not_judged")}</span
                          >`
                        : nothing
                  }
                </dd>
              </div>
            </dl>
          </div>`;
        })}
      </div>
      <p class="text small">${this.tr("sets.cell_note")}</p>
    </section>`;
  }

  private renderDays(v: BatteryDaysView): TemplateResult {
    const HALF = 80;
    const bars = dayBars(v.days, HALF);
    const k = (x: number): string => this.num(x, 1);
    const todayIso = v.days[v.days.length - 1]?.date;
    const row = (
      label: string,
      sub: string | null,
      cell: (d: BatteryDay) => string,
    ): TemplateResult =>
      html`<div class="tr" role="row">
        <span role="rowheader" class="rh"
          >${label}${sub ? html`<small>${sub}</small>` : nothing}</span
        >
        ${v.days.map((d) => {
          const text = d.quarters ? cell(d) : "–";
          return html`<span
            role="cell"
            class="cell val ${text === "–" ? "empty" : ""}"
            >${text}</span
          >`;
        })}
      </div>`;
    const w = v.week;
    const first = v.days[0]?.date;
    const dayName = (iso: string): string =>
      day(`${iso}T12:00:00Z`, this.locale, this.timeZone);
    const weekParts = [
      this.tr("sets.days_week_charged", {
        kwh: k(w.charged),
        solar: k(w.solar_battery),
        grid: k(w.grid_battery),
      }),
      this.tr("sets.days_week_delivered", { kwh: k(w.delivered) }),
      w.cycles === null
        ? null
        : this.tr("sets.days_week_cycles", { n: this.num(w.cycles, 1) }),
      w.efficiency === null
        ? null
        : this.tr("sets.days_week_efficiency", {
            pct: percent(w.efficiency * 100, this.locale),
          }) +
          (w.efficiency_days && w.efficiency_days < 7
            ? ` (${this.tr("sets.days_n", { n: w.efficiency_days })})`
            : ""),
      w.grid_price === null
        ? null
        : this.tr("sets.days_week_price", {
            price: euro(w.grid_price, this.locale),
          }),
    ].filter((x): x is string => x !== null);
    return html`<section class="card" aria-label=${this.tr("sets.days_title")}>
      <div class="head">
        <h2>${this.tr("sets.days_title")}</h2>
        <div class="legend">
          <span
            ><i style="background:var(--z-solar)"></i
            >${this.tr("sets.days_solar")}</span
          >
          <span
            ><i style="background:var(--z-charge)"></i
            >${this.tr("sets.days_grid")}</span
          >
          <span
            ><i style="background:var(--z-deliver)"></i
            >${this.tr("sets.days_house")}</span
          >
          <span
            ><i style="background:var(--z-export)"></i
            >${this.tr("sets.days_export")}</span
          >
        </div>
      </div>
      <span class="muted">${this.tr("sets.days_note")}</span>
      <div class="table" role="table">
        <div class="tr" role="row">
          <span role="columnheader"></span>
          ${v.days.map((d) => html`<span role="columnheader" class="dh ${d.date === todayIso ? "today" : ""}">${dayName(d.date)}</span>`)}
        </div>
        <div class="tr bars" aria-hidden="true">
          <span class="rh axis"
            ><small>${this.tr("sets.days_up")}</small
            ><small>${this.tr("sets.days_down")}</small></span
          >
          ${bars.map(
            (b, i) =>
              html`<div class="daybar" style="--half:${HALF}px">
                <div class="up">
                  <i style="height:${b.solar}px;background:var(--z-solar)"></i
                  ><i style="height:${b.grid}px;background:var(--z-charge)"></i>
                </div>
                <div class="dn">
                  <i style="height:${b.house}px;background:var(--z-deliver)"></i
                  ><i
                    style="height:${b.export}px;background:var(--z-export)"
                  ></i>
                </div>
                <span class="sr">${dayName(v.days[i].date)}</span>
              </div>`,
          )}
        </div>
        ${row(this.tr("sets.days_charged"), this.tr("sets.days_charged_sub"), (d) => k(d.solar_battery + d.grid_battery))}
        ${row(this.tr("sets.days_delivered"), this.tr("sets.days_delivered_sub"), (d) => k(d.battery_house + d.battery_grid))}
        ${row(this.tr("sets.days_cycles"), null, (d) => (d.cycles === null ? "–" : this.num(d.cycles, 2)))}
        ${row(this.tr("sets.days_soc"), this.tr("sets.days_soc_sub"), (d) =>
          d.soc_min === null || d.soc_max === null
            ? "–"
            : `${this.num(d.soc_min)}–${percent(d.soc_max, this.locale)}`,
        )}
      </div>
      <div class="week">
        <span class="rh"
          >${this.tr("sets.days_week")}<small
            >${first && todayIso ? `${dayName(first)} – ${dayName(todayIso)}` : ""}</small
          ></span
        >
        <span>${weekParts.join(" · ")}</span>
      </div>
      <p class="text small">
        ${this.tr("sets.days_explain", { usable: v.usable_kwh === null ? "–" : k(v.usable_kwh) })}
      </p>
    </section>`;
  }

  private renderActivity(view: SetsView): TemplateResult {
    const end = new Date(view.now).getTime();
    const start = end - 24 * 3600_000;
    const pct = (iso: string): number =>
      Math.max(
        0,
        Math.min(
          100,
          ((new Date(iso).getTime() - start) / (end - start)) * 100,
        ),
      );
    const totals = { charge: 0, deliver: 0 };
    return html`<section
      class="card"
      aria-label=${this.tr("sets.activity_title")}
    >
      <div class="head">
        <h2>${this.tr("sets.activity_title")}</h2>
        <div class="legend">
          <span
            ><i style="background:${actionFill("charge")}"></i
            >${this.tr("action.charge")}</span
          >
          <span
            ><i style="background:${actionFill("deliver")}"></i
            >${this.tr("action.deliver")}</span
          >
          <span
            ><i style="background:${actionFill("hold")}"></i
            >${this.tr("action.hold")}</span
          >
        </div>
      </div>
      <div class="activity" aria-hidden="true">
        ${view.activity_24h.map((a) => {
          if (a.action in totals) totals[a.action as keyof typeof totals] += 1;
          const left = pct(a.start);
          return html`<div
            title="${clock(a.start, this.locale, this.timeZone)}–${clock(a.end, this.locale, this.timeZone)} · ${this.tr(`action.${a.action}`)}"
            style="left:${left}%;width:${pct(a.end) - left}%;background:${actionFill(a.action)}"
          ></div>`;
        })}
      </div>
      <div class="hours">
        ${[0, 4, 8, 12, 16, 20].map((h) => html`<span>${clock(new Date(start + h * 3600_000).toISOString(), this.locale, this.timeZone)}</span>`)}
        <span>${this.tr("plan.now_short")}</span>
      </div>
      ${view.activity_24h.length ? nothing : html`<p class="text small">${this.tr("sets.no_activity")}</p>`}
    </section>`;
  }

  static override styles = css`
    :host {
      display: flex;
      flex-direction: column;
      gap: 20px;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      min-width: 0;
    }
    .skeleton {
      min-height: 300px;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    .head {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 8px 12px;
    }
    .muted {
      font-size: 13px;
      color: var(--z-muted);
    }
    .text {
      margin: 0;
      font-size: 14px;
      line-height: 1.5;
      color: var(--z-muted);
    }
    .text.small {
      font-size: 13px;
    }
    .summary {
      flex-direction: row;
      flex-wrap: wrap;
      align-items: center;
      gap: 16px 32px;
    }
    .stat {
      display: flex;
      flex-direction: column;
      gap: 2px;
    }
    .cap {
      font-size: 12px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--z-muted);
    }
    .value {
      font-family: var(--z-font-head);
      font-size: 24px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    .nm {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .pen {
      display: inline-grid;
      place-items: center;
      width: 28px;
      height: 28px;
      padding: 0;
      border: 1px solid var(--z-border);
      border-radius: 8px;
      background: none;
      color: var(--z-muted);
      font: inherit;
      font-size: 14px;
      cursor: pointer;
    }
    .idl {
      display: inline-flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px;
    }
    .ph {
      display: inline-block;
      padding: 1px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 600;
    }
    .ph.L1 {
      background: color-mix(in srgb, #f2a900 22%, transparent);
      color: var(--z-text);
    }
    .ph.L2 {
      background: color-mix(in srgb, #3d7be6 26%, transparent);
      color: var(--z-text);
    }
    .ph.L3 {
      background: color-mix(in srgb, #16917a 28%, transparent);
      color: var(--z-text);
    }
    .ph.unk {
      background: var(--z-track);
      color: var(--z-muted);
    }
    .pg {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .card.phases {
      flex-direction: row;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px 16px;
      padding: 12px 16px;
      font-size: 13px;
    }
    .total .fuse {
      flex-basis: 100%;
      color: var(--z-warn-text);
      font-size: 12.5px;
    }
    .limits {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 13.5px;
    }
    .lim {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .lim .muted {
      font-size: 12px;
    }
    .lim.zero {
      color: var(--z-warn-text);
    }
    .warnl {
      display: block;
      margin-top: 4px;
      padding: 4px 10px;
      border-radius: 8px;
      background: var(--z-warn-bg, #fdf0dc);
      color: var(--z-warn-text, #7a4a06);
      font-size: 12.5px;
    }
    .limits .more {
      margin: 0;
      padding: 8px 12px;
      border-radius: 10px;
      background: var(--z-info-bg);
      font-size: 12.5px;
    }
    .small {
      font-size: 12px;
    }
    .info {
      width: 20px;
      height: 20px;
      border-radius: 50%;
      border: 1px solid var(--z-accent, #4a8cff);
      background: none;
      color: var(--z-accent, #4a8cff);
      font: italic 600 11px/1 serif;
      cursor: pointer;
      padding: 0;
    }
    .info.on {
      background: var(--z-accent, #4a8cff);
      color: #fff;
    }
    .phases .warn {
      flex-basis: 100%;
      color: var(--z-warn-text);
      font-size: 12.5px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(min(100%, 380px), 1fr));
      gap: 12px;
    }
    .card.compact {
      gap: 0;
      padding: 12px 16px;
      cursor: pointer;
    }
    .compact h3 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 17px;
    }
    .compact.open {
      border-color: var(--z-charge);
    }
    .compact.off {
      opacity: 0.55;
    }
    .crow {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 4px 14px;
      margin-top: 8px;
    }
    .asked {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      color: var(--z-muted);
    }
    dd .asked {
      font-size: inherit;
      color: var(--z-text);
    }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--z-track);
      border: 1px solid var(--z-muted);
      box-sizing: border-box;
    }
    .dot.on {
      background: var(--z-soc-good, #5fb37f);
      border-color: transparent;
    }
    .cstart {
      margin: 6px 0 0;
      font-size: 12px;
    }
    .distnote {
      margin: 8px 0 0;
      font-size: 13px;
      color: var(--z-temp-warm, #e8954a);
    }
    .csoc {
      font-family: var(--z-font-head);
      font-size: 24px;
      font-weight: 700;
    }
    .cmeta {
      margin-left: auto;
    }
    .bar.thin {
      height: 6px;
      margin-top: 8px;
    }
    .row {
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      align-items: stretch;
    }
    .set {
      flex: 1 1 340px;
      max-width: 460px;
    }
    .packs {
      flex: 999 1 520px;
    }
    .chip {
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 600;
      white-space: nowrap;
      background: var(--z-track);
    }
    .chip.charging {
      background: var(--z-charge);
      color: #fff;
    }
    .chip.discharging {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .chip.offline,
    .heads {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }
    .pref {
      font-size: 11.5px;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid var(--z-border);
      color: var(--z-muted);
      white-space: nowrap;
    }
    .pref.on {
      border-color: var(--z-accent, var(--z-charge));
      color: var(--z-accent, var(--z-charge));
      font-weight: 600;
    }
    .chip.calibrating {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .cal {
      margin: 12px 0 4px;
      padding: 10px 12px;
      border-radius: 10px;
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .cal .muted {
      color: inherit;
      opacity: 0.85;
    }
    .cal-title {
      font-weight: 600;
    }
    .cal-bar {
      height: 6px;
      border-radius: 3px;
      background: color-mix(in srgb, var(--z-warn-text) 22%, transparent);
      margin: 8px 0 4px;
      overflow: hidden;
    }
    .cal-bar > div {
      height: 100%;
      background: var(--z-warn-text);
    }
    .cal-ends {
      display: flex;
      justify-content: space-between;
      font-size: 11.5px;
    }
    .cal p {
      margin: 6px 0 0;
      font-size: 12.5px;
    }
    p.cal.small {
      margin: 6px 0 0;
      padding: 4px 8px;
      font-size: 12px;
    }
    .calpacks {
      margin: 0 0 10px;
      font-size: 12.5px;
    }
    .chip.fault {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .big-row {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 4px 10px;
    }
    .big {
      font-family: var(--z-font-head);
      font-size: 34px;
      font-weight: 700;
    }
    .mid {
      font-family: var(--z-font-head);
      font-size: 26px;
      font-weight: 700;
    }
    .bar {
      position: relative;
      height: 12px;
      background: var(--z-track);
      border-radius: 6px;
      overflow: hidden;
    }
    .bar.thin {
      height: 8px;
    }
    :host {
      --z-soc-low: #e06c6c;
      --z-soc-mid: #e3c45a;
      --z-soc-good: #5fb37f;
      --z-temp-cold: #5aa9e6;
      --z-temp-warm: #e8954a;
    }
    .fill {
      height: 100%;
      background: var(--z-text);
      border-radius: 6px;
    }
    .t-low,
    .t-hot {
      color: var(--z-soc-low);
    }
    .t-mid {
      color: var(--z-soc-mid);
    }
    .t-good,
    .t-normal {
      color: var(--z-soc-good);
    }
    .t-cold {
      color: var(--z-temp-cold);
    }
    .t-warm {
      color: var(--z-temp-warm);
    }
    .mark {
      position: absolute;
      top: 0;
      bottom: 0;
      border-left: 2px solid var(--z-card);
    }
    dl {
      margin: 0;
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px 16px;
    }
    dt {
      font-size: 12px;
      color: var(--z-muted);
    }
    dd {
      margin: 0;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }
    .og {
      margin-top: 14px;
      padding-top: 12px;
      border-top: 1px solid var(--z-border);
    }
    .og-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .og-title {
      font-weight: 600;
    }
    .og-sub {
      font-size: 13px;
    }
    .og-note {
      margin: 8px 0 0;
      font-size: 13px;
    }
    .og-warn {
      padding: 8px 10px;
      border-radius: 8px;
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .seg {
      display: inline-flex;
      padding: 3px;
      border-radius: 999px;
      background: var(--z-track);
    }
    .seg button {
      min-height: 30px;
      padding: 0 14px;
      border: 0;
      border-radius: 999px;
      background: none;
      color: var(--z-text);
      font: inherit;
      cursor: pointer;
    }
    .seg button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .seg button:disabled {
      cursor: default;
      opacity: 0.6;
    }
    .sf {
      margin-top: 14px;
      padding: 10px 12px;
      border-radius: 10px;
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
      font-size: 13px;
      display: grid;
      gap: 3px;
    }
    .sf .muted {
      color: inherit;
      opacity: 0.8;
    }
    .sf-title {
      font-weight: 600;
      font-size: 14px;
    }
    .sf-past {
      margin: 12px 0 0;
      font-size: 13px;
    }
    .foot {
      margin-top: auto;
      padding-top: 12px;
      border-top: 1px solid var(--z-border);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-size: 13px;
      color: var(--z-muted);
    }
    .button {
      min-height: 44px;
      display: inline-flex;
      align-items: center;
      padding: 0 16px;
      border-radius: 999px;
      border: 1px solid var(--z-border);
      text-decoration: none;
      font-size: 14px;
      color: var(--z-text);
    }
    .button:focus-visible {
      outline: 2px solid var(--z-charge);
      outline-offset: 2px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 12px;
    }
    .pack {
      border: 1px solid var(--z-border);
      border-radius: 12px;
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .pack.off {
      opacity: 0.6;
    }
    .ph {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
    }
    .pack dl {
      font-size: 14px;
      gap: 8px 12px;
    }
    .delta {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .tag {
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
    }
    .tag.good,
    .cell.good {
      background: var(--z-good-bg);
      color: var(--z-good-text);
    }
    .tag.balancing,
    .cell.balancing {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .tag.imbalance,
    .cell.imbalance {
      background: var(--z-bad-bg);
      color: var(--z-bad-text);
    }
    .tag.none {
      background: var(--z-track);
      color: var(--z-muted);
    }
    .table {
      display: flex;
      flex-direction: column;
      gap: 6px;
      overflow-x: auto;
    }
    .tr {
      display: grid;
      grid-template-columns: 130px repeat(7, minmax(52px, 1fr));
      gap: 6px;
      align-items: center;
    }
    .dh {
      text-align: center;
      font-size: 12px;
      color: var(--z-muted);
    }
    .rh {
      font-size: 14px;
      font-weight: 600;
    }
    .cell {
      min-height: 36px;
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }
    .cell.val {
      background: var(--z-track);
      font-weight: 400;
      font-size: 14px;
    }
    .cell.val.empty {
      color: var(--z-muted);
    }
    .cell.val {
      white-space: nowrap;
    }
    .dh.today {
      color: var(--z-text);
      font-weight: 600;
    }
    .rh small {
      display: block;
      font-size: 12px;
      font-weight: 400;
      color: var(--z-muted);
    }
    .rh.axis {
      align-self: stretch;
      display: flex;
      flex-direction: column;
      justify-content: space-around;
    }
    .daybar {
      position: relative;
      height: calc(var(--half) * 2 + 8px);
      border-top: 0;
      background: linear-gradient(var(--z-border), var(--z-border)) 0
        calc(var(--half) + 4px) / 100% 1px no-repeat;
    }
    .daybar .up,
    .daybar .dn {
      position: absolute;
      left: 25%;
      right: 25%;
      display: flex;
    }
    .daybar .up {
      bottom: calc(var(--half) + 4px);
      flex-direction: column-reverse;
    }
    .daybar .dn {
      top: calc(var(--half) + 5px);
      flex-direction: column;
    }
    .daybar i {
      display: block;
    }
    .daybar .up i:last-child {
      border-radius: 4px 4px 0 0;
    }
    .daybar .dn i:last-child {
      border-radius: 0 0 4px 4px;
    }
    .sr {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0 0 0 0);
    }
    .week {
      display: grid;
      grid-template-columns: 130px 1fr;
      gap: 6px;
      align-items: center;
      border-top: 1px solid var(--z-border);
      padding-top: 12px;
      font-size: 14px;
    }
    @media (max-width: 600px) {
      .tr {
        grid-template-columns: 84px repeat(7, minmax(64px, 1fr));
      }
      .week {
        grid-template-columns: 1fr;
      }
    }
    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      font-size: 13px;
      color: var(--z-muted);
    }
    .legend span {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .legend i {
      width: 14px;
      height: 14px;
      border-radius: 3px;
      display: inline-block;
    }
    .activity {
      position: relative;
      height: 22px;
      border-radius: 6px;
      overflow: hidden;
      background: var(--z-track);
    }
    .activity div {
      position: absolute;
      top: 0;
      bottom: 0;
    }
    .hours {
      display: flex;
      justify-content: space-between;
      font-size: 11px;
      color: var(--z-muted);
      font-variant-numeric: tabular-nums;
    }
    @media (max-width: 700px) {
      .card {
        padding: 16px;
      }
      .set {
        max-width: none;
      }
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "zephyr-sets": ZephyrSets;
  }
}
