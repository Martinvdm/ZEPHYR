// Screen "Stroom" (M6): the flow now, how well the meter stayed at zero today, energy per route and the airco.
import { aircoPending } from "./airco";
import { element } from "./define";
import { LitElement, css, html, nothing, svg, type TemplateResult } from "lit";
import { property, state } from "lit/decorators.js";

import "./house";
import "./scheme";
import { euro, kwh, percent, watts } from "./format";
import { t, type Lang } from "./i18n";
import type { Now } from "./types";

export type RouteKey =
  | "solar_house"
  | "solar_battery"
  | "solar_grid"
  | "grid_house"
  | "grid_battery"
  | "battery_house"
  | "battery_grid";

export interface StroomToday {
  routes: Record<RouteKey, number>;
  house_kwh: number;
  solar_kwh: number;
  self_use: number | null;
  own_source: number | null;
  grid_battery_price: number | null;
  airco: {
    kwh: number;
    share: number | null;
    solar_kwh: number;
    grid_kwh: number;
    grid_cost: number | null;
    grid_price: number | null;
  } | null;
  /** Start (UTC ISO) of the last closed quarter. */
  last_quarter: string | null;
  quarters: number;
}

/** One 5-minute cell: [steering s, in band s, import Wh, export Wh]; null = no data. */
export type ZeroCell = [number, number, number, number] | null;

export interface ZeroView {
  date: string | null;
  band_w: number;
  bucket_s: number;
  score: number | null;
  steering_s: number;
  import_kwh: number;
  export_kwh: number;
  mean_dev_w: number | null;
  buckets: ZeroCell[];
}

/** One second: [s before now, P1 W, target W, setpoint W (+ charging), battery W (+ charging), steering]. */
export type RegSample = [
  number,
  number | null,
  number,
  number,
  number | null,
  boolean,
];

export interface RegulationView {
  window_s: number;
  band_w: number;
  samples: RegSample[];
  follow_w: number | null;
  peaks: number;
  recovery_s: number | null;
}

/** A consumer in view: an appliance with a plug (B36) or the airco (B41). */
/** An own house picture: boxes and spots as fractions (0–1) of the picture. */
export interface HousePicture {
  custom: boolean;
  /** Built-in house: default (3 storeys), alt (2) or old. */
  style?: "default" | "alt" | "old" | "schema";
  has_image: boolean;
  version: number;
  width: number;
  height: number;
  items: Partial<
    Record<string, { box?: [number, number]; point?: [number, number] }>
  >;
  hidden: string[];
}

export interface HouseDevice {
  id: string;
  /** null for the airco: the panel names it. */
  name: string | null;
  kind: string;
  floor: "attic" | "first" | "ground" | "shed" | "outside" | string;
  shown: boolean;
  power_w: number | null;
  today_kwh: number | null;
  /** Air conditioner (0.8.219): the part the battery may not feed, now and today. */
  excluded_w?: number;
  today_excluded_kwh?: number | null;
  /** False when today has quarters from before the measured use was logged. */
  today_complete?: boolean;
  blocked_modes?: string[];
  /** Air conditioners on the same meter: power and kWh are of the whole meter. */
  shared_with?: string[];
  /** OPDRACHT-airco-buitenunit-stroom: own counter, but the power meter reports one outdoor unit
   * with these: the power is split like a shared meter, the kWh stay per unit. */
  power_shared_with?: string[];
  /** Air conditioner: its own climate state (a shared meter cannot tell the units apart). */
  hvac?: { mode: string; action: string | null } | null;
  /** Set by splitMeters (house picture): what a unit on a shared meter shows instead of watts. */
  meter_note?: { kind: "shared" } | { kind: "with"; name: string };
  /** Set by perMeter on a shared meter: each indoor unit with its climate state. */
  units?: { name: string; state: HvacState | null }[];
}

export type HvacState = "heating" | "cooling" | "on" | "idle" | "off";

/** What an indoor unit is doing, from its climate entity; null when unknown. */
export function hvacState(h: HouseDevice["hvac"]): HvacState | null {
  if (!h) return null;
  if (h.mode === "off" || h.action === "off") return "off";
  if (h.action === "heating" || h.action === "preheating") return "heating";
  if (h.action === "cooling") return "cooling";
  if (h.action === "idle") return "idle";
  if (h.mode === "heat") return "heating";
  if (h.mode === "cool") return "cooling";
  return "on";
}

/**
 * The consumers once per meter: air conditioners on a shared meter become one entry named
 * "A + B" (their power and kWh are of the whole meter; OPDRACHT-ui-airco-gedeelde-meter).
 */
export function perMeter(
  devices: HouseDevice[],
  tr: (key: string) => string,
): HouseDevice[] {
  const out: HouseDevice[] = [];
  const done = new Set<string>();
  for (const d of devices) {
    if (done.has(d.id)) continue;
    const mates = (d.shared_with ?? []).filter((id) => !done.has(id));
    if (!mates.length) {
      out.push(d);
      continue;
    }
    const group = [d, ...devices.filter((x) => mates.includes(x.id))];
    group.forEach((x) => done.add(x.id));
    const { lead, rest } = commonLead(group.map((x) => deviceName(x, tr)));
    out.push({
      ...d,
      name: lead + rest.join(" + "),
      shown: group.some((x) => x.shown),
      units: group.map((x, i) => ({
        name: rest[i],
        state: hvacState(x.hvac),
      })),
    });
  }
  return out;
}

/** "Airco woonkamer", "Airco slaapkamer" → lead "Airco ", rest ["woonkamer", "slaapkamer"]. */
export function commonLead(names: string[]): { lead: string; rest: string[] } {
  const words = names.map((n) => n.split(" "));
  let k = 0;
  while (words.every((w) => w.length > k + 1 && w[k] === words[0][k])) k++;
  const lead = k ? `${words[0].slice(0, k).join(" ")} ` : "";
  return { lead, rest: words.map((w) => w.slice(k).join(" ")) };
}

/**
 * What one air conditioner on a shared meter shows in the house picture. A unit that is off uses
 * nothing, so with one unit on the meter's power is its own; with all off the first holds the
 * standby; with more on the power cannot be split and stays at the first running one. Without a
 * climate state for every unit: the power at the first, the others "shared meter".
 */
export type MeterShare =
  | { kind: "w"; w: number | null }
  | { kind: "shared" }
  | { kind: "with"; name: string };

export function meterShare(
  d: HouseDevice,
  all: HouseDevice[],
  tr: (key: string) => string,
): MeterShare {
  const ids = new Set([
    d.id,
    ...(d.shared_with ?? []),
    ...(d.power_shared_with ?? []),
  ]);
  const group = all.filter((x) => ids.has(x.id));
  if (group.length < 2) return { kind: "w", w: d.power_w };
  const states = group.map((x) => hvacState(x.hvac));
  if (states.some((s) => s === null))
    return group[0].id === d.id
      ? { kind: "w", w: d.power_w }
      : { kind: "shared" };
  const running = group.filter((_, i) => states[i] !== "off");
  const holder = running[0] ?? group[0];
  if (holder.id === d.id) return { kind: "w", w: d.power_w };
  if (running.some((x) => x.id === d.id)) {
    const { rest } = commonLead([deviceName(holder, tr), deviceName(d, tr)]);
    return { kind: "with", name: rest[0] };
  }
  return { kind: "w", w: 0 };
}

/**
 * The consumers for the house picture: each shared meter's power once, at the unit that holds it
 * (meterShare); the others 0 W or a note. Sums per floor and the rest of the house add up.
 */
export function splitMeters(
  all: HouseDevice[],
  tr: (key: string) => string,
): HouseDevice[] {
  return all.map((d) => {
    if (!d.shared_with?.length && !d.power_shared_with?.length) return d;
    const share = meterShare(d, all, tr);
    return share.kind === "w"
      ? { ...d, power_w: share.w }
      : { ...d, power_w: 0, meter_note: share };
  });
}

/** splitMeters for the consumer rows: only the outdoor-unit groups; a shared meter is joined by perMeter. */
export function splitOutdoor(
  all: HouseDevice[],
  tr: (key: string) => string,
): HouseDevice[] {
  const split = splitMeters(all, tr);
  return split.map((d, i) => (all[i].shared_with?.length ? all[i] : d));
}

/** The names of the other units on the same outdoor unit, for the note under a consumer row. */
export function outdoorMates(
  d: HouseDevice,
  all: HouseDevice[],
  tr: (key: string) => string,
): string[] {
  const ids = d.power_shared_with ?? [];
  const names = all
    .filter((x) => ids.includes(x.id))
    .map((x) => deviceName(x, tr));
  const { rest } = commonLead([deviceName(d, tr), ...names]);
  return rest.slice(1);
}

/** The excluded kWh of the air conditioners today, a shared meter once; null without data. */
export function aircoExcludedToday(devices: HouseDevice[]): number | null {
  const seen = new Set<string>();
  let total: number | null = null;
  for (const d of devices) {
    // Every large consumer kept off the battery, whatever its kind (0.8.355).
    if (d.today_excluded_kwh === undefined) continue;
    const key = [d.id, ...(d.shared_with ?? [])].sort().join("|");
    if (seen.has(key)) continue;
    seen.add(key);
    if (d.today_excluded_kwh !== null)
      total = (total ?? 0) + d.today_excluded_kwh;
  }
  return total;
}

/** A name that is really an entity id (``sensor.energy_socket_vermogen``): no name given yet. */
export function looksLikeEntity(name: string | null | undefined): boolean {
  return !!name && /^[a-z_]+\.[a-z0-9_]+$/.test(name);
}

/** Where its name is set: an appliance in *Apparaten*, a large consumer in *Grote verbruikers*. */
export function nameGroup(d: HouseDevice): "house" | "corrections" {
  return d.kind === "airco" ||
    d.excluded_w !== undefined ||
    d.today_excluded_kwh !== undefined
    ? "corrections"
    : "house";
}

/** Name of a consumer: its own name, or the kind's text. An entity id as name shows as its friendly name. */
export function deviceName(
  d: HouseDevice,
  tr: (key: string) => string,
  friendly?: (entityId: string) => string | undefined,
): string {
  if (looksLikeEntity(d.name)) return friendly?.(d.name!) ?? d.name!;
  // A large consumer of the kind "other" is a *Verbruiker*; an appliance of that kind an *Apparaat*.
  if (
    d.name == null &&
    d.kind === "other" &&
    (d.excluded_w !== undefined || d.today_excluded_kwh !== undefined)
  )
    return tr("aircos.kind_text_other");
  return d.name ?? tr(`stroom.kind_${d.kind}`);
}

/** How many consumers "Verbruikers vandaag" shows before "Toon alle". */
export const DEVICE_ROWS = 6;

/** Rows of "Verbruikers vandaag": the shown consumers by kWh today (largest first), then the rest of the house. */
export function deviceRows(
  devices: HouseDevice[],
  rest: number | null,
): { id: string; device: HouseDevice | null; kwh: number | null }[] {
  const rows = devices
    .filter((d) => d.shown)
    .map((d) => ({
      id: d.id,
      device: d as HouseDevice | null,
      kwh: d.today_kwh,
    }))
    .sort((a, b) => (b.kwh ?? -1) - (a.kwh ?? -1));
  if (rest !== null) rows.push({ id: "rest", device: null, kwh: rest });
  return rows;
}

export interface StroomView {
  devices?: HouseDevice[];
  /** "SolarFlow 2400 Pro + 3 × AB3000L" per set. */
  battery_label?: string | null;
  picture?: HousePicture | null;
  /** Built-in house when there is no own picture: default (3 storeys), alt (2) or old. */
  house_style?: "default" | "alt" | "old" | "schema";
  rest_today_kwh?: number | null;
  today: StroomToday;
  zero: ZeroView | null;
  regulation?: RegulationView | null;
  live: boolean;
  airco_set: boolean;
}

/** SVG path through the points; a gap (null) breaks the line. */
export function linePath(
  points: [number, number | null][],
  x: (t: number) => number,
  y: (v: number) => number,
): string {
  let d = "";
  let pen = false;
  for (const [t, v] of points) {
    if (v === null) {
      pen = false;
      continue;
    }
    d += `${pen ? "L" : "M"}${x(t).toFixed(1)},${y(v).toFixed(1)}`;
    pen = true;
  }
  return d;
}

/** Axis label with sign: +600 W, 0 W, −1.250 W. */
export function signedW(v: number, locale: string): string {
  const n = Math.round(v);
  return `${n > 0 ? "+" : n < 0 ? "−" : ""}${Math.abs(n).toLocaleString(locale)} W`;
}

/** Symmetric axis limit for the P1 deviation chart: at least 200 W, rounded up to 100 W. */
export function devLimit(samples: RegSample[]): number {
  let m = 200;
  for (const [, g, target] of samples)
    if (g !== null) m = Math.max(m, Math.abs(g - target));
  return Math.ceil(m / 100) * 100;
}

/** Goal for the share of steering time within the band (PLAN-M4b). */
export const ZERO_GOAL = 0.8;

export type CellKind = "none" | "idle" | "good" | "import" | "export";

/** Colour of a 5-minute cell: mostly in band, else the side it mostly missed to; not steering = idle. */
export function cellKind(cell: ZeroCell): CellKind {
  if (!cell) return "none";
  const [steering, inBand, imp, exp] = cell;
  if (steering < 30) return "idle";
  if (inBand / steering >= 0.8) return "good";
  return imp >= exp ? "import" : "export";
}

/** Rows per source for "Energie per route", in the screen's order. */
export const ROUTE_GROUPS: [string, [RouteKey, string][]][] = [
  [
    "solar",
    [
      ["solar_house", "house"],
      ["solar_battery", "battery"],
      ["solar_grid", "grid"],
    ],
  ],
  [
    "grid",
    [
      ["grid_house", "house"],
      ["grid_battery", "battery"],
    ],
  ],
  [
    "battery",
    [
      ["battery_house", "house"],
      ["battery_grid", "grid"],
    ],
  ],
];

@element("zephyr-stroom")
export class ZephyrStroom extends LitElement {
  @property({ attribute: false }) now?: Now;
  @property({ attribute: false }) view?: StroomView;
  /** "Verbruikers vandaag" shows all consumers (after "Toon alle"). */
  @state() private allDevices = false;
  @property({ attribute: false }) uiLang: Lang = "en";
  @property() locale = "en";
  @property() timeZone = "UTC";
  /** URL of the panel's files (the house picture). */
  @property() base = "";
  @property({ attribute: false }) sign?: (path: string) => Promise<string>;
  /** HA states, for the friendly name of a consumer named after its entity id. */
  @property({ attribute: false }) states?: Record<
    string,
    { attributes: Record<string, unknown> }
  >;

  private friendly = (id: string): string | undefined => {
    const n = this.states?.[id]?.attributes.friendly_name;
    return typeof n === "string" && n ? n : undefined;
  };

  private openName(d: HouseDevice): void {
    this.dispatchEvent(
      new CustomEvent("zephyr-open-settings", {
        detail: nameGroup(d),
        bubbles: true,
        composed: true,
      }),
    );
  }

  private tr(
    key: string,
    params: Record<string, string | number> = {},
  ): string {
    return t(this.uiLang, key, params);
  }

  protected override render(): TemplateResult {
    const v = this.view;
    const pic = v?.picture;
    const ar =
      pic && pic.width && pic.height ? pic.width / pic.height : 1800 / 1150;
    const scheme = v?.house_style === "schema" && !pic;
    const routes = v
      ? this.renderRoutes(v.today)
      : html`<section class="card skeleton"></section>`;
    const devices =
      v && (v.devices?.length || v.airco_set) ? this.renderDevices(v) : nothing;
    const regulation = v?.regulation
      ? this.renderRegulation(v.regulation, v.live)
      : nothing;
    const zero = v ? this.renderZero(v) : nothing;
    if (scheme)
      // No picture to keep in proportion: two columns that each take their own height
      // (the scheme and the regulation left, today's cards right), no gaps (OPDRACHT-ui-nu-zonder-huis).
      return html`<div class="layout scheme">
        <div class="scol">
          <zephyr-scheme
            .now=${this.now}
            .view=${v}
            .uiLang=${this.uiLang}
            .locale=${this.locale}
          ></zephyr-scheme>
          <div class="o4">${regulation}</div>
        </div>
        <div class="scol">
          <div class="o2">${routes}</div>
          <div class="o3">${devices}</div>
          <div class="o5">${zero}</div>
        </div>
      </div>`;
    return html`<div class="layout" style=${`--house-ar:${ar.toFixed(4)}`}>
      <zephyr-house
        .sign=${this.sign}
        .now=${this.now}
        .view=${v}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .base=${this.base}
      ></zephyr-house>
      ${routes} ${devices} ${regulation} ${zero}
    </div>`;
  }

  private renderZero(v: StroomView): TemplateResult {
    const z = v.zero;
    const score = z?.score ?? null;
    const good = score !== null && score >= ZERO_GOAL;
    return html`<section class="card" aria-labelledby="zr-title">
      <div>
        <h2 id="zr-title">${this.tr("stroom.zero_title")}</h2>
        <p class="sub">
          ${this.tr("stroom.zero_sub", { band: z?.band_w ?? 50 })}
        </p>
      </div>
      ${
        score === null
          ? html`<p class="empty">
              ${this.tr(v.live ? "stroom.zero_empty" : "stroom.zero_shadow")}
            </p>`
          : html`<div class="row">
              <span class="big">${percent(score * 100, this.locale)}</span>
              <span class=${good ? "pill good" : "pill warn"}
                >${this.tr(good ? "stroom.zero_good" : "stroom.zero_low", { goal: percent(ZERO_GOAL * 100, this.locale) })}</span
              >
            </div>`
      }
      ${z ? this.strip(z) : nothing}
      <div class="legend">
        <span
          ><i class="k good"></i
          >${this.tr("stroom.zero_in", { band: z?.band_w ?? 50 })}</span
        >
        <span><i class="k import"></i>${this.tr("stroom.zero_import")}</span>
        <span><i class="k export"></i>${this.tr("stroom.zero_export")}</span>
        <span><i class="k idle"></i>${this.tr("stroom.zero_idle")}</span>
      </div>
      ${
        z && score !== null
          ? html`<div class="facts">
              <span
                ><span class="k-l">${this.tr("stroom.zero_imported")}</span
                ><b>${kwh(z.import_kwh, this.locale, 2)}</b></span
              >
              <span
                ><span class="k-l">${this.tr("stroom.zero_exported")}</span
                ><b>${kwh(z.export_kwh, this.locale, 2)}</b></span
              >
              <span
                ><span class="k-l">${this.tr("stroom.zero_mean")}</span
                ><b>${watts(z.mean_dev_w ?? 0, this.locale)}</b></span
              >
            </div>`
          : nothing
      }
    </section>`;
  }

  private strip(z: ZeroView): TemplateResult {
    const n = z.buckets.length || 288;
    const w = 360 / n;
    const cells = z.buckets.map((cell, i) => {
      const kind = cellKind(cell);
      return kind === "none"
        ? nothing
        : svg`<rect x=${(i * w).toFixed(2)} y="2" width=${(w + 0.3).toFixed(2)} height="22" class=${`c ${kind}`}></rect>`;
    });
    const label = this.tr("stroom.zero_strip");
    return html`<svg
      class="strip"
      viewBox="0 0 360 40"
      role="img"
      aria-label=${label}
    >
      <rect x="0" y="2" width="360" height="22" class="frame-bg"></rect>
      ${cells}
      <rect x="0" y="2" width="360" height="22" rx="3" class="frame"></rect>
      ${[0, 6, 12, 18, 24].map(
        (h) =>
          svg`<text x=${Math.min(358, Math.max(1, h * 15))} y="37" text-anchor=${h === 0 ? "start" : h === 24 ? "end" : "middle"}>${String(h).padStart(2, "0")}:00</text>`,
      )}
    </svg>`;
  }

  private renderRoutes(d: StroomToday): TemplateResult {
    const max = Math.max(0.5, ...Object.values(d.routes));
    const until = d.last_quarter
      ? new Date(
          new Date(d.last_quarter).getTime() + 15 * 60_000,
        ).toLocaleTimeString(this.locale, {
          hour: "2-digit",
          minute: "2-digit",
          timeZone: this.timeZone,
        })
      : null;
    return html`<section class="card tight" aria-labelledby="rt-title">
      <div>
        <h2 id="rt-title">${this.tr("stroom.routes_title")}</h2>
        <p class="sub">
          ${until ? this.tr("stroom.routes_sub", { until }) : this.tr("stroom.routes_none")}
        </p>
      </div>
      ${ROUTE_GROUPS.map(
        ([src, rows]) =>
          html`<div class="grp">${this.tr(`stroom.src_${src}`)}</div>
            ${rows.map(
              ([key, to]) =>
                html`<div class="route">
                  <span>→ ${this.tr(`stroom.to_${to}`)}</span>
                  <div class="bar">
                    <div
                      class=${`fill ${src}`}
                      style=${`width:${Math.min(100, (d.routes[key] / max) * 100)}%`}
                    ></div>
                  </div>
                  <span class="num">${kwh(d.routes[key], this.locale)}</span>
                </div>`,
            )}`,
      )}
      <div class="facts">
        ${
          d.self_use !== null
            ? html`<span
                ><span class="k-l">${this.tr("stroom.self_use")}</span
                ><b>${percent(d.self_use * 100, this.locale)}</b></span
              >`
            : nothing
        }
        ${
          d.own_source !== null
            ? html`<span
                ><span class="k-l">${this.tr("stroom.own_source")}</span
                ><b>${percent(d.own_source * 100, this.locale)}</b></span
              >`
            : nothing
        }
        ${
          d.grid_battery_price !== null
            ? html`<span
                ><span class="k-l">${this.tr("stroom.grid_battery_price")}</span
                ><b>${euro(d.grid_battery_price, this.locale)}/kWh</b></span
              >`
            : nothing
        }
      </div>
    </section>`;
  }

  private renderRegulation(r: RegulationView, live: boolean): TemplateResult {
    // A narrower drawing on a phone keeps the labels readable (the view refreshes every few seconds).
    const narrow =
      typeof window !== "undefined" &&
      window.matchMedia?.("(max-width: 600px)").matches;
    const W = narrow ? 360 : 760;
    const L = narrow ? 50 : 52;
    const R = W - 8;
    const win = r.window_s;
    const x = (t: number): number => L + ((t + win) / win) * (R - L);
    // top: P1 minus its target (0 W, or the airco), with the band
    const T0 = 14;
    const H1 = 110;
    const lim = devLimit(r.samples);
    const y1 = (v: number): number =>
      T0 + H1 / 2 - (Math.max(-lim, Math.min(lim, v)) / lim) * (H1 / 2);
    // bottom: setpoint and battery, + charging
    const T2 = T0 + H1 + 34;
    const H2 = 90;
    let lo = 0;
    let hi = 0;
    for (const [, , , sp, b] of r.samples) {
      lo = Math.min(lo, sp, b ?? 0);
      hi = Math.max(hi, sp, b ?? 0);
    }
    const span = Math.max(500, Math.ceil((hi - lo) / 250) * 250);
    const base = Math.floor(lo / 250) * 250;
    const y2 = (v: number): number => T2 + H2 - ((v - base) / span) * H2;
    const dev = linePath(
      r.samples.map(([t, g, target]) => [t, g === null ? null : g - target]),
      x,
      y1,
    );
    const sp = linePath(
      r.samples.map(([t, , , s]) => [t, s]),
      x,
      y2,
    );
    const bat = linePath(
      r.samples.map(([t, , , , b]) => [t, b]),
      x,
      y2,
    );
    const idle: TemplateResult[] = [];
    let from: number | null = null;
    r.samples.forEach(([t, , , , , steer], i) => {
      const last = i === r.samples.length - 1;
      if (!steer && from === null) from = t;
      if ((steer || last) && from !== null) {
        idle.push(
          svg`<rect x=${x(from)} y=${T0} width=${Math.max(1, x(t) - x(from))} height=${T2 + H2 - T0} class="idle"></rect>`,
        );
        from = null;
      }
    });
    const ticks2 = [base, base + span / 2, base + span];
    const label = this.tr("stroom.reg_title");
    return html`<section class="card" aria-labelledby="rg-title">
      <div>
        <h2 id="rg-title">${label}</h2>
        <p class="sub">${this.tr("stroom.reg_sub")}</p>
      </div>
      ${
        r.samples.length < 2
          ? html`<p class="empty">${this.tr("stroom.reg_empty")}</p>`
          : html`<svg
                class="reg"
                viewBox="0 0 ${W} ${T2 + H2 + 22}"
                role="img"
                aria-label=${label}
              >
                ${idle}
                <rect
                  x=${L}
                  y=${y1(r.band_w)}
                  width=${R - L}
                  height=${y1(-r.band_w) - y1(r.band_w)}
                  class="band"
                ></rect>
                <line
                  x1=${L}
                  x2=${R}
                  y1=${y1(0)}
                  y2=${y1(0)}
                  class="axis"
                ></line>
                ${[lim, 0, -lim].map(
                  (v) =>
                    svg`<text x=${L - 6} y=${y1(v) + 3} text-anchor="end">${signedW(v, this.locale)}</text>`,
                )}
                <text x=${L} y=${T0 - 3} class="cap">
                  ${this.tr("stroom.reg_p1")}
                </text>
                <path d=${dev} class="dev"></path>
                ${ticks2.map(
                  (
                    v,
                  ) => svg`<line x1=${L} x2=${R} y1=${y2(v)} y2=${y2(v)} class="grid"></line>
                  <text x=${L - 6} y=${y2(v) + 3} text-anchor="end">${signedW(v, this.locale)}</text>`,
                )}
                <text x=${L} y=${T2 - 5} class="cap">
                  ${this.tr("stroom.reg_battery")}
                </text>
                <path d=${sp} class="sp"></path>
                <path d=${bat} class="bat"></path>
                ${[
                  [
                    -win,
                    this.tr("stroom.reg_ago", { m: Math.round(win / 60) }),
                  ],
                  [
                    -win / 2,
                    this.tr("stroom.reg_ago", { m: Math.round(win / 120) }),
                  ],
                  [0, this.tr("stroom.reg_now")],
                ].map(
                  ([t, text]) =>
                    svg`<text x=${x(t as number)} y=${T2 + H2 + 16} text-anchor=${t === 0 ? "end" : t === -win ? "start" : "middle"}>${text}</text>`,
                )}
              </svg>
              <div class="legend">
                <span><i class="k dev"></i>${this.tr("stroom.reg_dev")}</span>
                <span><i class="k band"></i>±${r.band_w} W</span>
                <span><i class="k sp"></i>${this.tr("stroom.reg_sp")}</span>
                <span><i class="k bat"></i>${this.tr("stroom.reg_bat")}</span>
                <span
                  ><i class="k idle"></i
                  >${this.tr(live ? "stroom.reg_idle" : "stroom.reg_shadow")}</span
                >
              </div>
              <div class="facts">
                <span
                  ><span class="k-l">${this.tr("stroom.reg_recovery")}</span
                  ><b
                    >${r.recovery_s === null ? "–" : this.tr("stroom.reg_seconds", { s: r.recovery_s.toLocaleString(this.locale) })}</b
                  ></span
                >
                <span
                  ><span class="k-l">${this.tr("stroom.reg_follow")}</span
                  ><b
                    >${r.follow_w === null ? "–" : watts(r.follow_w, this.locale)}</b
                  ></span
                >
                <span
                  ><span class="k-l">${this.tr("stroom.reg_peaks")}</span
                  ><b>${r.peaks}</b></span
                >
                ${this.idleSmall()}
              </div>`
      }
    </section>`;
  }

  /** Quiet because the demand was too small, the last 24 h (MEET-W9, 0.8.214). */
  private idleSmall(): TemplateResult | typeof nothing {
    const i = this.now?.idle_small_24h;
    if (!i || !i.times) return nothing;
    const m = Math.round(i.seconds / 60);
    const d =
      m >= 60
        ? this.tr("stroom.hm", { h: Math.floor(m / 60), m: m % 60 })
        : this.tr("stroom.min", { n: m });
    return html`<span
      ><span class="k-l">${this.tr("stroom.idle_small")}</span
      ><b
        >${this.tr("stroom.idle_small_v", { d, kwh: kwh(i.kwh, this.locale, 2), n: i.times })}</b
      ></span
    >`;
  }

  /** Under a shared meter: one meter, and per indoor unit what it does. */
  private renderUnits(
    units: NonNullable<HouseDevice["units"]>,
  ): TemplateResult {
    return html`<div class="units">
      <span>${this.tr("stroom.one_meter")}</span>
      ${units.map(
        (u) =>
          html`<span
            ><i class=${u.state && u.state !== "off" ? "dot on" : "dot"}></i
            >${u.state ? this.tr(`stroom.unit_${u.state}`, { name: u.name }) : u.name}</span
          >`,
      )}
    </div>`;
  }

  private renderDevices(v: StroomView): TemplateResult {
    const tr = (k: string): string => this.tr(k);
    const all = deviceRows(
      // One outdoor unit: its power once, at the unit that runs (as in the picture). A shared meter
      // keeps its power: perMeter joins those rows into one.
      perMeter(splitOutdoor(v.devices ?? [], tr), tr),
      v.rest_today_kwh ?? null,
    );
    // Many consumers: the 6 largest and the rest of the house, the others behind a button.
    const long = all.length > DEVICE_ROWS + 2;
    const rows =
      long && !this.allDevices
        ? [
            ...all.filter((r) => r.device).slice(0, DEVICE_ROWS),
            ...all.filter((r) => !r.device),
          ]
        : all;
    const max = Math.max(0.5, ...all.map((r) => r.kwh ?? 0));
    const a = v.today.airco;
    const excluded = aircoExcludedToday(v.devices ?? []);
    const blocked = [
      ...new Set(
        (v.devices ?? [])
          .filter((d) => d.kind === "airco")
          .flatMap((d) => d.blocked_modes ?? []),
      ),
    ];
    return html`<section class="card tight" aria-labelledby="dv-title">
      <div>
        <h2 id="dv-title">${this.tr("stroom.devices_title")}</h2>
        <p class="sub">${this.tr("stroom.devices_sub")}</p>
      </div>
      ${rows.map(
        (r) =>
          html`<div class="route dev">
              <span class="dname"
                ><span
                  class="nm"
                  title=${r.device ? deviceName(r.device, tr, this.friendly) : nothing}
                  >${r.device ? deviceName(r.device, tr, this.friendly) : this.tr("stroom.rest")}</span
                >${
                  r.device
                    ? html`<button
                        type="button"
                        class="pen"
                        title=${this.tr(looksLikeEntity(r.device.name) ? "stroom.give_name" : "stroom.rename")}
                        aria-label=${this.tr(looksLikeEntity(r.device.name) ? "stroom.give_name" : "stroom.rename")}
                        @click=${() => this.openName(r.device!)}
                      >
                        ✎
                      </button>`
                    : nothing
                }${
                  !!r.device && aircoPending(this.now?.excluded, r.device.id)
                    ? html` <i
                        class="soon"
                        title=${this.tr("airco.pending_more")}
                        >${this.tr("airco.on")}</i
                      >`
                    : nothing
                }${
                  r.device?.meter_note?.kind === "with"
                    ? html` <span class="live"
                        >${this.tr("house.shared_with", {
                          name: r.device.meter_note.name,
                        })}</span
                      >`
                    : r.device &&
                        r.device.power_w !== null &&
                        r.device.power_w >= 10
                      ? html` <span class="live"
                          >${watts(r.device.power_w, this.locale)}</span
                        >`
                      : nothing
                }</span
              >
              <div class="bar">
                <div
                  class=${r.device ? "fill house" : "fill grid"}
                  style=${`width:${Math.min(100, ((r.kwh ?? 0) / max) * 100)}%`}
                ></div>
              </div>
              <span
                class=${r.device?.today_complete === false ? "num dim" : "num"}
                title=${r.device?.today_complete === false ? this.tr("stroom.incomplete_tip") : nothing}
                >${r.kwh === null ? "–" : kwh(r.kwh, this.locale)}${
                  r.device?.today_complete === false
                    ? html`<small> ${this.tr("stroom.incomplete")}</small>`
                    : nothing
                }</span
              >
            </div>
            ${r.device?.units ? this.renderUnits(r.device.units) : nothing}
            ${
              !r.device?.units && r.device?.power_shared_with?.length
                ? html`<div class="units">
                    <span
                      >${this.tr("stroom.outdoor_note", {
                        names: outdoorMates(r.device, v.devices ?? [], tr).join(
                          ", ",
                        ),
                      })}</span
                    >
                  </div>`
                : nothing
            }`,
      )}
      ${
        long
          ? html`<button
              class="more"
              @click=${() => (this.allDevices = !this.allDevices)}
            >
              ${
                this.allDevices
                  ? this.tr("stroom.devices_less")
                  : this.tr("stroom.devices_all", { n: all.length - 1 })
              }
            </button>`
          : nothing
      }
      <div class="facts">
        ${
          a
            ? html`<span
                ><span class="k-l"
                  >${this.tr((v.devices ?? []).filter((d) => d.today_excluded_kwh !== undefined).length > 1 ? "stroom.airco_not_battery_many" : "stroom.airco_not_battery")}</span
                ><b
                  >${excluded !== null ? `${kwh(excluded, this.locale)} · ` : ""}${this.tr("stroom.airco_fed_line", { solar: kwh(a.solar_kwh, this.locale), grid: kwh(a.grid_kwh, this.locale) })}${
                    a.grid_cost !== null
                      ? ` · ${euro(a.grid_cost, this.locale)}`
                      : ""
                  }</b
                >${
                  blocked.length
                    ? html`<small class="k-l"
                        >${this.tr("stroom.airco_blocked_at", { modes: blocked.map((m) => this.tr(`settings.options.${m}`).toLowerCase()).join(", ") })}</small
                      >`
                    : nothing
                }</span
              >`
            : nothing
        }
        <span
          ><span class="k-l">${this.tr("stroom.house_total")}</span
          ><b>${kwh(v.today.house_kwh, this.locale)}</b></span
        >
      </div>
      ${(v.devices ?? []).some((d) => d.kind !== "airco") ? nothing : html`<p class="muted small">${this.tr("stroom.devices_hint")}</p>`}
    </section>`;
  }

  static override styles = css`
    :host {
      display: block;
      container-type: inline-size;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .layout {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 16px;
      align-items: start;
    }
    .scol {
      display: flex;
      flex-direction: column;
      gap: 16px;
      min-width: 0;
    }
    .scol > div {
      display: contents;
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .wide {
      grid-column: 1 / -1;
    }
    .reg {
      width: 100%;
      max-width: 1000px;
      display: block;
    }
    .reg text {
      font-size: 10px;
      fill: var(--z-muted);
      font-family: var(--z-font);
    }
    .reg .cap {
      font-size: 10.5px;
    }
    .reg .band,
    .k.band {
      fill: var(--z-good-bg);
      background: var(--z-good-bg);
    }
    .reg .idle {
      fill: var(--z-track);
      opacity: 0.45;
    }
    .reg .axis,
    .reg .grid {
      stroke: var(--z-border);
    }
    .reg path {
      fill: none;
      stroke-width: 1.8;
      stroke-linejoin: round;
    }
    .reg .dev {
      stroke: var(--z-bar);
    }
    .reg .sp {
      stroke: var(--z-charge);
      stroke-dasharray: 5 3;
    }
    .reg .bat {
      stroke: var(--z-deliver);
    }
    .k.dev {
      background: var(--z-bar);
    }
    .k.sp {
      background: var(--z-charge);
    }
    .k.bat {
      background: var(--z-deliver);
    }
    .skeleton {
      min-height: 220px;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 18px;
    }
    .sub,
    .empty,
    .muted {
      margin: 2px 0 0;
      color: var(--z-muted);
      font-size: 13px;
    }
    .row {
      display: flex;
      gap: 14px;
      align-items: baseline;
      flex-wrap: wrap;
    }
    .big {
      font-family: var(--z-font-head);
      font-size: 40px;
      font-weight: 600;
      line-height: 1;
    }
    .pill {
      border-radius: 99px;
      padding: 2px 10px;
      font-size: 12px;
      font-weight: 600;
    }
    .pill.good {
      background: var(--z-good-bg);
      color: var(--z-good-text);
    }
    .pill.warn {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .strip {
      width: 100%;
      max-width: 520px;
      display: block;
    }
    .strip text {
      font-size: 9.5px;
      fill: var(--z-muted);
      font-family: var(--z-font);
    }
    .frame-bg {
      fill: var(--z-bg);
    }
    .frame {
      fill: none;
      stroke: var(--z-border);
    }
    .c.good,
    .k.good {
      fill: var(--z-bar);
      background: var(--z-bar);
      opacity: 0.6;
    }
    .c.import,
    .k.import {
      fill: var(--z-deliver);
      background: var(--z-deliver);
    }
    .c.export,
    .k.export {
      fill: var(--z-export);
      background: var(--z-export);
    }
    .c.idle,
    .k.idle {
      fill: var(--z-track);
      background: var(--z-track);
    }
    .legend {
      display: flex;
      gap: 6px 14px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--z-muted);
    }
    .legend .k {
      display: inline-block;
      width: 12px;
      height: 8px;
      border-radius: 2px;
      margin-right: 5px;
    }
    .facts {
      display: flex;
      gap: 8px 22px;
      flex-wrap: wrap;
      margin-top: 4px;
    }
    .facts > span {
      display: flex;
      flex-direction: column;
    }
    .k-l {
      color: var(--z-muted);
      font-size: 12px;
    }
    .grp {
      font-size: 11.5px;
      color: var(--z-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
      margin-top: 4px;
    }
    .route {
      display: grid;
      grid-template-columns: 90px minmax(0, 1fr) 70px;
      gap: 8px;
      align-items: center;
      font-size: 13.5px;
    }
    .bar {
      height: 12px;
      border-radius: 6px;
      background: var(--z-track);
      overflow: hidden;
    }
    .fill {
      height: 100%;
      border-radius: 6px;
    }
    .fill.solar {
      background: var(--z-solar);
    }
    .fill.grid {
      background: var(--z-bar);
    }
    .fill.house {
      background: var(--z-charge);
    }
    .route.dev {
      grid-template-columns: minmax(0, 190px) minmax(0, 1fr) 70px;
    }
    /* OPDRACHT-naam-apparaten-wijzigen §4: a long name is cut off, never under the bar. */
    .dname {
      display: flex;
      align-items: center;
      gap: 4px;
      min-width: 0;
    }
    .dname .nm {
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .dname .live,
    .dname .soon {
      flex: none;
    }
    .pen {
      flex: none;
      padding: 0 2px;
      border: 0;
      background: none;
      color: var(--z-muted);
      font: inherit;
      font-size: 12px;
      cursor: pointer;
      opacity: 0.6;
    }
    .pen:hover,
    .pen:focus-visible {
      opacity: 1;
      color: var(--z-text);
    }
    @media (max-width: 520px) {
      .route.dev {
        grid-template-columns: minmax(0, 1fr) 70px;
      }
      .route.dev .dname {
        grid-column: 1 / -1;
      }
    }
    /* A shared meter: one row, and underneath per unit its climate state. */
    .units {
      display: flex;
      flex-wrap: wrap;
      gap: 2px 12px;
      margin: -3px 0 2px;
      font-size: 11px;
      color: var(--z-muted);
    }
    .units .dot {
      display: inline-block;
      width: 6px;
      height: 6px;
      margin-right: 5px;
      border-radius: 50%;
      background: var(--z-muted);
      opacity: 0.5;
      vertical-align: 1px;
    }
    .units .dot.on {
      background: var(--z-charge);
      opacity: 1;
    }
    /* Energie per route and Verbruikers vandaag: tight, so they line up with the house (28-11). */
    .card.tight {
      gap: 5px;
      padding: 16px 20px;
    }
    .tight h2 {
      font-size: 17px;
    }
    .tight .sub {
      font-size: 12px;
      margin-bottom: 4px;
    }
    .tight .route {
      font-size: 13px;
      line-height: 1.25;
    }
    .tight .bar {
      height: 8px;
    }
    .tight .grp {
      margin-top: 6px;
      font-size: 11px;
    }
    .tight .facts {
      margin-top: 6px;
      gap: 4px 20px;
    }
    .tight .more {
      padding: 2px 0;
      font-size: 13px;
    }
    .soon {
      color: var(--z-muted);
      font-weight: 500;
    }
    .live {
      color: var(--z-charge);
      font-size: 12px;
      font-weight: 600;
    }
    .small {
      font-size: 12px;
    }
    .fill.battery {
      background: var(--z-deliver);
    }
    .more {
      align-self: flex-start;
      background: none;
      border: 0;
      padding: 4px 0;
      color: var(--z-charge);
      font: inherit;
      cursor: pointer;
    }
    .num {
      text-align: right;
      font-variant-numeric: tabular-nums;
    }
    .num.dim {
      color: var(--z-muted);
    }
    .num small,
    .facts small {
      font-size: 11px;
      color: var(--z-muted);
      margin-left: 4px;
    }
    @container (min-width: 1200px) {
      /* Wide panel: picture on the left (as high as the screen allows), today's cards next to it. */
      .layout {
        grid-template-columns:
          minmax(0, calc((100vh - 300px) * var(--house-ar, 1.3878) + 30px))
          minmax(360px, 1fr);
        grid-template-rows: auto 1fr;
        align-items: stretch;
      }
      /* Scheme (no picture): no aspect ratio to keep, the left part simply wider. */
      .layout.scheme {
        grid-template-columns: minmax(0, 1.6fr) minmax(360px, 1fr);
        grid-template-rows: auto;
        align-items: start;
      }
      zephyr-house {
        grid-column: 1;
        grid-row: 1 / span 2;
        /* The bar stays right under the picture, however long the cards next to it are. */
        align-self: start;
      }
    }
    @media (max-width: 900px) {
      .layout {
        grid-template-columns: minmax(0, 1fr);
      }
      /* One column: the scheme, then today's cards, the regulation, the zero score. */
      .layout.scheme {
        display: flex;
        flex-direction: column;
      }
      .layout.scheme .scol {
        display: contents;
      }
      .layout.scheme .o2 > *,
      .layout.scheme .o3 > * {
        order: 2;
      }
      .layout.scheme .o4 > * {
        order: 4;
      }
      .layout.scheme .o5 > * {
        order: 5;
      }
    }
    @media (max-width: 600px) {
      .card {
        padding: 16px;
      }
      .reg.narrow text {
        font-size: 9.5px;
      }
      .big {
        font-size: 34px;
      }
    }
  `;
}
