// Calculations for the chart "Prijzen en plan" (SPEC-ui §4.2). Pure functions, tested with vitest.
import { dateFormat } from "./format";
import type { PlanAction } from "./types";

export interface Quarter {
  start: string;
  past: boolean;
  market: number | null;
  buy: number | null;
  sell: number | null;
  action: PlanAction | null;
  soc: number | null;
  solar: number | null;
  load: number | null;
  /** kWh of the air conditioner outside the battery (B41); absent without the counter. */
  excluded?: number | null;
  /** kWh of planned appliance runs in this quarter (B36). */
  appliances?: number | null;
  /** Solar surplus the planner counts as curtailed at a negative export price (B45). */
  curtail_kwh?: number;
  /** Cost of exporting that surplus when nothing is curtailed (€, B45). */
  export_cost?: number;
  indicative: boolean;
  /** The plan says deliver but the battery is at its floor (min_SOC + buffer): shown as *Accu leeg*. */
  empty?: boolean;
}

export interface PlanBlock {
  action: PlanAction;
  start: string;
  end: string;
  kwh: number;
  price: number;
  indicative: boolean;
  /** kWh from the sun into the battery in the block (0.8.114); missing with an older backend. */
  solar_kwh?: number;
  /** Why this block (OPDRACHT-waarom-dit-plan, 0.8.207); missing with an older backend. */
  why?: BlockWhy | null;
}

/** Codes and numbers from ``core/plan_why.py``; the panel makes the sentences. € per kWh unless noted. */
export interface BlockWhy {
  code:
    | "charge_grid"
    | "charge_solar"
    | "hold_for_later"
    | "hold_wait_cheaper"
    | "hold_empty"
    | "hold_full"
    | "hold_no_gain"
    | "hold_calibration"
    | "hold_export"
    | "deliver"
    | "export"
    | "deliver_room_solar"
    | "export_room_solar"
    | "deliver_room_negative"
    | "export_room_negative";
  cost_in_battery?: number;
  /** Making room (OPDRACHT-waarom-ruimte-maken): kWh this block frees before the window. */
  room_kwh?: number;
  /** Solar: when the battery would otherwise be full, the sun that would not fit, and its sell price then. */
  full_at?: string;
  solar_from?: string;
  surplus_kwh?: number;
  sell_then?: number;
  sell_now?: number;
  /** Negative price: the window and its lowest buy price. */
  neg_from?: string;
  neg_to?: string;
  buy_min?: number;
  value_later?: number;
  later_from?: string;
  later_to?: string;
  peak?: { start: string; price: number };
  /** € for the whole block. */
  gain?: number;
  wait_for?: { start: string; price: number };
  /** "solar": grid charging stops earlier because the sun fills the battery later (0.8.213). */
  limit?: "full" | "enough" | "solar";
  solar_kwh_later?: number;
  soc_end?: number;
}

/** A note on the whole plan (``why_notes``). */
export type WhyNote =
  | { code: "limit_full"; at: string; soc: number | null }
  | { code: "earlier_dearer"; before: string; price: number }
  | { code: "buffer"; from: string; buffer_pct: number; min_soc: number }
  | {
      code: "buffer_used";
      from: string;
      kwh: number;
      refill_at: string | null;
      buffer_pct: number;
      min_soc: number;
    }
  | { code: "no_grid_charge"; best_gain: number }
  | {
      code: "solar_day";
      day: string;
      kwh: number;
      to_battery_kwh: number;
      to_house_kwh: number;
      to_grid_kwh: number;
    }
  | { code: "day_saving"; day: string; cost: number; cost_no_battery: number }
  | {
      code: "make_room";
      reason: "solar" | "negative";
      kwh: number | null;
      by: string | null;
      at: string | null;
    };

export interface PlanView {
  now: string;
  state: string | null;
  calculated_at: string | null;
  reason: { nl: string; en: string } | null;
  soc_now: number | null;
  tomorrow_known_at: string | null;
  quarters: Quarter[];
  blocks: PlanBlock[];
  /** curtail_off / curtail_external / curtail_zephyr (B45). */
  curtail_mode?: string | null;
  /** jeroen.nl forecast after the known prices (OPDRACHT-ui-prijsvoorspelling); null when off. */
  price_forecast?: PriceForecast | null;
  /** Notes on the whole plan (0.8.207); missing with an older backend. */
  why_notes?: WhyNote[];
}

export interface ForecastSlot {
  start: string;
  market: number;
  low: number;
  high: number;
  /** All-in buy price from market, low and high (own tariffs). */
  buy: number;
  buy_low: number;
  buy_high: number;
}

export interface PriceForecast {
  source: { name: string; url: string };
  mode: "indicative" | "use";
  value: "low" | "mid";
  slots: ForecastSlot[];
  /** OPDRACHT-prijsverwachting §2.6: when the run was made, its age at the first used quarter, and
   * the alignment with the last known prices when that option is on. */
  made?: string | null;
  run_age_h?: number | null;
  anchor?: { d: number; basis: string } | null;
  compare: {
    action_without: string;
    action_with: string;
    first_action_differs: boolean;
    expected_cost_without: number;
    expected_cost_with: number;
    grid_charge_kwh_without: number;
    grid_charge_kwh_with: number;
  } | null;
}

/** Height (0–100 %, from the bottom) of a price on the chart's scale, clamped. */
export function level(price: number, s: Scale): number {
  return Math.max(0, Math.min(100, ((price - s.lo) / (s.hi - s.lo)) * 100));
}

/**
 * Dashed line and band (svg points, viewBox 0..n × 0..100) of the forecast over the chart's
 * quarters, in runs of consecutive quarters. Quarters without a forecast break the line.
 */
export function forecastPaths(
  quarters: Quarter[],
  forecast: ForecastSlot[] | undefined,
  s: Scale,
): { line: string; band: string }[] {
  if (!forecast?.length) return [];
  const byStart = new Map(
    forecast.map((f) => [new Date(f.start).getTime(), f]),
  );
  const out: { line: string; band: string }[] = [];
  let run: { i: number; f: ForecastSlot }[] = [];
  const flush = () => {
    if (run.length) {
      const y = (v: number) => (100 - level(v, s)).toFixed(2);
      const line = run.map(({ i, f }) => `${i + 0.5},${y(f.buy)}`).join(" ");
      const top = run.map(({ i, f }) => `${i + 0.5},${y(f.buy_high)}`);
      const bottom = run
        .map(({ i, f }) => `${i + 0.5},${y(f.buy_low)}`)
        .reverse();
      out.push({ line, band: [...top, ...bottom].join(" ") });
    }
    run = [];
  };
  quarters.forEach((q, i) => {
    const f = byStart.get(new Date(q.start).getTime());
    if (f) run.push({ i, f });
    else flush();
  });
  flush();
  return out;
}

/** A run older than this at its first used quarter gets a line under the chart (§2.6). */
export const OLD_RUN_H = 36;

/** What the forecast does for the plan, as a text key under `plan.` (one short phrase). */
export function forecastMode(
  f: PriceForecast,
): "fc_used" | "fc_would" | "fc_info" {
  if (f.mode === "use") return "fc_used";
  return f.compare?.first_action_differs ? "fc_would" : "fc_info";
}

/** Per local day of the forecast that the chart does not show: mean and the dearest quarter. */
export function forecastDays(
  forecast: ForecastSlot[] | undefined,
  shown: Quarter[],
  timeZone: string,
): { day: string; avg: number; max: ForecastSlot; min: ForecastSlot }[] {
  if (!forecast?.length) return [];
  const shownDays = new Set(shown.map((q) => dayKey(q.start, timeZone)));
  const groups = new Map<string, ForecastSlot[]>();
  for (const f of forecast) {
    const key = dayKey(f.start, timeZone);
    if (shownDays.has(key)) continue;
    groups.set(key, [...(groups.get(key) ?? []), f]);
  }
  return [...groups.entries()].map(([day, list]) => ({
    day,
    avg: list.reduce((a, f) => a + f.buy, 0) / list.length,
    max: list.reduce((a, f) => (f.buy > a.buy ? f : a)),
    min: list.reduce((a, f) => (f.buy < a.buy ? f : a)),
  }));
}

export type Period = "today" | "tomorrow" | "both";

export const dayKey = (iso: string, timeZone: string): string =>
  dateFormat("en-CA", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    timeZone,
  }).format(new Date(iso));

/** Local calendar days present in the view, in order (normally today and tomorrow). */
export function days(quarters: Quarter[], timeZone: string): string[] {
  const out: string[] = [];
  for (const q of quarters) {
    const key = dayKey(q.start, timeZone);
    if (out[out.length - 1] !== key) out.push(key);
  }
  return out;
}

export function quartersOf(
  quarters: Quarter[],
  period: Period,
  timeZone: string,
): Quarter[] {
  if (period === "both") return quarters;
  const wanted = days(quarters, timeZone)[period === "today" ? 0 : 1];
  return wanted
    ? quarters.filter((q) => dayKey(q.start, timeZone) === wanted)
    : [];
}

export function dayOf(
  quarters: Quarter[],
  index: number,
  timeZone: string,
): Quarter[] {
  const wanted = days(quarters, timeZone)[index];
  return wanted
    ? quarters.filter((q) => dayKey(q.start, timeZone) === wanted)
    : [];
}

export interface PriceStats {
  min: Quarter;
  max: Quarter;
  avg: number;
}

/** Lowest, highest and mean all-in price of the known (not indicative) quarters; null when none. */
export function stats(quarters: Quarter[]): PriceStats | null {
  const known = quarters.filter((q) => q.buy !== null && !q.indicative);
  if (!known.length) return null;
  let min = known[0];
  let max = known[0];
  let sum = 0;
  for (const q of known) {
    const price = q.buy as number;
    if (price < (min.buy as number)) min = q;
    if (price > (max.buy as number)) max = q;
    sum += price;
  }
  return { min, max, avg: sum / known.length };
}

/** Index of the running quarter (the first one that is not past), or -1. */
export function currentIndex(
  quarters: Quarter[],
  nowMs: number = Date.now(),
): number {
  const i = quarters.findIndex((q) => !q.past);
  if (i !== 0) return i;
  // Without a past quarter in view (the view "tomorrow") the first quarter is only "now" when it is.
  const start = new Date(quarters[0].start).getTime();
  return nowMs >= start && nowMs < start + 15 * 60_000 ? 0 : -1;
}

export interface Band {
  action: PlanAction | "empty" | null;
  past: boolean;
  from: number;
  count: number;
}

/** Consecutive quarters with the same action (and past/future) as one segment. */
export function bands(quarters: Quarter[]): Band[] {
  const out: Band[] = [];
  quarters.forEach((q, i) => {
    const last = out[out.length - 1];
    const action = q.empty && !q.past ? "empty" : q.action;
    if (last && last.action === action && last.past === q.past) last.count += 1;
    else out.push({ action, past: q.past, from: i, count: 1 });
  });
  return out;
}

export interface Scale {
  lo: number;
  hi: number;
}

/** Price axis: from 0 (or the lowest negative price) to the highest price, on 5-cent steps. */
export function scale(quarters: Quarter[]): Scale {
  // A negative export price is drawn below zero too (B45).
  const prices = quarters
    .flatMap((q) => [q.buy, q.sell !== null && q.sell < 0 ? q.sell : null])
    .filter((p): p is number => p !== null);
  if (!prices.length) return { lo: 0, hi: 0.4 };
  const lo = Math.min(0, Math.floor(Math.min(...prices) * 20) / 20);
  const hi = Math.max(lo + 0.05, Math.ceil(Math.max(...prices) * 20) / 20);
  return { lo, hi };
}

/** Bottom and height (0–100 %) of a bar from 0 to ``price``; works for negative prices. */
export function bar(
  price: number,
  s: Scale,
): { bottom: number; height: number } {
  const span = s.hi - s.lo;
  const y0 = Math.min(price, 0);
  const y1 = Math.max(price, 0);
  return {
    bottom: ((y0 - s.lo) / span) * 100,
    height: Math.max(((y1 - y0) / span) * 100, 0.8),
  };
}

/** Quarters that start on a full hour divisible by ``everyHours`` (local time): tick positions. */
export function ticks(
  quarters: Quarter[],
  everyHours: number,
  timeZone: string,
): number[] {
  const hour = dateFormat("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone,
  });
  const out: number[] = [];
  quarters.forEach((q, i) => {
    const [h, m] = hour.format(new Date(q.start)).split(":").map(Number);
    if (m === 0 && h % everyHours === 0) out.push(i);
  });
  return out;
}

/** SOC line: points (x = quarter index at the end of the quarter, y = 100 − %) from the running quarter on. */
export function socPoints(quarters: Quarter[], socNow: number | null): string {
  const now = currentIndex(quarters);
  const pts: string[] = [];
  if (now >= 0 && socNow !== null)
    pts.push(`${now},${(100 - socNow).toFixed(1)}`);
  else if (now < 0) {
    // Now is not in view (tomorrow): start the line at the left edge with the first quarter's value.
    const first = quarters.find((q) => !q.past && q.soc !== null);
    if (first && first.soc !== null)
      pts.push(`0,${(100 - first.soc).toFixed(1)}`);
  }
  quarters.forEach((q, i) => {
    if (!q.past && q.soc !== null)
      pts.push(`${i + 1},${(100 - q.soc).toFixed(1)}`);
  });
  return pts.join(" ");
}

/**
 * Measured SOC before now (end of each past quarter), as separate line pieces:
 * a quarter without a value (HA was off) breaks the line. The last piece runs to now.
 */
export function pastSocLines(
  quarters: Quarter[],
  socNow: number | null,
): string[] {
  const now = currentIndex(quarters);
  const lines: string[][] = [];
  let piece: string[] = [];
  quarters.forEach((q, i) => {
    if (!q.past) return;
    if (q.soc === null) {
      if (piece.length) lines.push(piece);
      piece = [];
      return;
    }
    piece.push(`${i + 1},${(100 - q.soc).toFixed(1)}`);
  });
  if (piece.length) {
    if (
      now >= 0 &&
      socNow !== null &&
      piece[piece.length - 1].startsWith(`${now},`)
    )
      piece.push(`${now},${(100 - socNow).toFixed(1)}`);
    lines.push(piece);
  }
  return lines.filter((l) => l.length > 1).map((l) => l.join(" "));
}

/** Future blocks of the plan, the running one first (it may have started before now). */
export function upcomingBlocks(
  blocks: PlanBlock[],
  nowIso: string,
): PlanBlock[] {
  const now = new Date(nowIso).getTime();
  return blocks.filter((b) => new Date(b.end).getTime() > now);
}

/**
 * The blocks the cards *Blokken* and *Waarom dit plan* show for the chosen period:
 * today = still to come today (a block over midnight included), tomorrow = every block that touches tomorrow,
 * 48 uur = everything still to come.
 */
export function blocksFor(
  blocks: PlanBlock[],
  period: Period,
  nowIso: string,
  tomorrowKey: string | null,
  timeZone: string,
): PlanBlock[] {
  const upcoming = upcomingBlocks(blocks, nowIso);
  if (period === "both") return upcoming;
  const wanted = period === "today" ? dayKey(nowIso, timeZone) : tomorrowKey;
  if (!wanted) return [];
  return upcoming.filter((b) => {
    const first = dayKey(b.start, timeZone);
    const last = dayKey(
      new Date(new Date(b.end).getTime() - 1).toISOString(),
      timeZone,
    );
    return first <= wanted && wanted <= last;
  });
}

export interface SunQuarter {
  /** Bar height, % of the lane (the sunniest quarter in view = 100). */
  height: number;
  past: boolean;
  /** More solar than the house and the air conditioner use: solar to spare for the battery. */
  over: boolean;
}

/** The solar lane under the action band; null when no quarter has solar data. */
export function sunLane(quarters: Quarter[]): SunQuarter[] | null {
  if (!quarters.some((q) => q.solar !== null)) return null;
  const top = Math.max(0.05, ...quarters.map((q) => q.solar ?? 0));
  return quarters.map((q) => {
    const solar = q.solar ?? 0;
    const use = (q.load ?? 0) + (q.excluded ?? 0) + (q.appliances ?? 0);
    return {
      height: solar > 0 ? Math.round((solar / top) * 1000) / 10 : 0,
      past: q.past,
      over: solar > 0 && q.load !== null && solar > use,
    };
  });
}

/** Spread: how much the highest price is above the day's mean, in %; null when the mean is not above zero (then % means nothing). */
export function spreadPct(avg: number, high: number): number | null {
  if (avg <= 0.005) return null;
  return Math.round(((high - avg) / avg) * 100);
}

export interface RunInput {
  name: string;
  start: string;
  minutes: number;
  fixed: boolean;
}

export interface RunBar {
  name: string;
  fixed: boolean;
  /** Position in quarters from the first quarter shown (may be fractional). */
  left: number;
  width: number;
  /** Row, so overlapping runs do not hide each other. */
  row: number;
}

/** Planned runs as bars on the chart's time axis; runs outside the shown quarters are left out. */
export function runBars(quarters: Quarter[], runs: RunInput[]): RunBar[] {
  if (!quarters.length) return [];
  const t0 = new Date(quarters[0].start).getTime();
  const n = quarters.length;
  const q = 15 * 60_000;
  const out: RunBar[] = [];
  const rowsEnd: number[] = [];
  for (const r of [...runs].sort((a, b) => a.start.localeCompare(b.start))) {
    const left = (new Date(r.start).getTime() - t0) / q;
    const width = Math.max(0.5, r.minutes / 15);
    if (left + width <= 0 || left >= n) continue;
    const from = Math.max(0, left);
    const to = Math.min(n, left + width);
    let row = rowsEnd.findIndex((end) => end <= from);
    if (row < 0) row = rowsEnd.length;
    rowsEnd[row] = to;
    out.push({
      name: r.name,
      fixed: r.fixed,
      left: from,
      width: to - from,
      row,
    });
  }
  return out;
}

export interface NegativeSummary {
  hours: number;
  cost: number;
  /** "today", "tomorrow" or "both": the days with a negative export price still to come. */
  when: "today" | "tomorrow" | "both";
}

/** Negative export prices still to come, and what exporting the surplus then costs (no curtailing); null when none. */
export function negativeAhead(
  quarters: Quarter[],
  timeZone: string,
): NegativeSummary | null {
  const ahead = quarters.filter(
    (q) => !q.past && q.sell !== null && q.sell < 0,
  );
  if (!ahead.length) return null;
  const first = days(quarters, timeZone)[0];
  const today = ahead.some((q) => dayKey(q.start, timeZone) === first);
  const later = ahead.some((q) => dayKey(q.start, timeZone) !== first);
  return {
    hours: ahead.length / 4,
    cost: ahead.reduce((sum, q) => sum + (q.export_cost ?? 0), 0),
    when: today && later ? "both" : today ? "today" : "tomorrow",
  };
}

/** Solar into the battery worth a line (kWh), OPDRACHT-zon-in-blokken. */
export const SOLAR_LINE_KWH = 0.1;

/**
 * When the sun charges the battery in the shown blocks: from the first to the last quarter with a
 * solar surplus inside the blocks with ``solar_kwh`` ≥ 0.1, and the kWh. Null when nothing to say.
 */
export function solarCharge(
  blocks: PlanBlock[],
  quarters: Quarter[],
): { start: string; end: string; kwh: number } | null {
  const sun = blocks.filter((b) => (b.solar_kwh ?? 0) >= SOLAR_LINE_KWH);
  if (!sun.length) return null;
  const kwh = sun.reduce((s, b) => s + (b.solar_kwh ?? 0), 0);
  const inSun = (t: number) =>
    sun.some(
      (b) => t >= new Date(b.start).getTime() && t < new Date(b.end).getTime(),
    );
  const surplus = quarters.filter((q) => {
    const t = new Date(q.start).getTime();
    const use = (q.load ?? 0) + (q.excluded ?? 0) + (q.appliances ?? 0);
    return inSun(t) && q.solar !== null && q.solar > use;
  });
  const QUARTER = 15 * 60 * 1000;
  const start = surplus.length ? surplus[0].start : sun[0].start;
  const end = surplus.length
    ? new Date(
        new Date(surplus[surplus.length - 1].start).getTime() + QUARTER,
      ).toISOString()
    : sun[sun.length - 1].end;
  return { start, end, kwh };
}

/**
 * Price colour per quarter (2-12): against the mean of its own day, green from 10 % below,
 * red from 10 % above, grey in between. `k` (0–1) goes from that limit to the day's cheapest or
 * dearest price, for a deeper colour. A flat day stays grey.
 */
export const PRICE_BAND = 0.1;
export type PriceBand = { band: "cheap" | "mid" | "dear"; k: number };

export function priceBands(
  quarters: { start: string; buy: number | null }[],
  timeZone: string,
  share = PRICE_BAND,
): Map<string, PriceBand> {
  const days = new Map<string, number[]>();
  for (const q of quarters) {
    if (q.buy === null) continue;
    const key = dayKey(q.start, timeZone);
    const list = days.get(key);
    if (list) list.push(q.buy);
    else days.set(key, [q.buy]);
  }
  const stats = new Map(
    [...days].map(([key, v]) => {
      const mean = v.reduce((a, b) => a + b, 0) / v.length;
      return [key, { mean, lo: Math.min(...v), hi: Math.max(...v) }];
    }),
  );
  const out = new Map<string, PriceBand>();
  for (const q of quarters) {
    if (q.buy === null) continue;
    const d = stats.get(dayKey(q.start, timeZone));
    if (!d) continue;
    // Below or above the mean by `share` of its size (a mean ≤ 0: no colour).
    const step = Math.abs(d.mean) * share;
    const low = d.mean - step;
    const high = d.mean + step;
    if (d.mean > 0 && q.buy <= low)
      out.set(q.start, {
        band: "cheap",
        k: d.lo < low ? (low - q.buy) / (low - d.lo) : 1,
      });
    else if (d.mean > 0 && q.buy >= high)
      out.set(q.start, {
        band: "dear",
        k: d.hi > high ? (q.buy - high) / (d.hi - high) : 1,
      });
    else out.set(q.start, { band: "mid", k: 0 });
  }
  return out;
}

/** Three steps per side (2-12): light, middle, deep, from the 10 % limit to the day's extreme. */
/** Kleurstijl (02-12): cheap, very cheap; dear, very dear. Grey in between is the theme's bar (#858B89). */
export const CHEAP_STEPS = ["#65A982", "#238B57"] as const;
export const DEAR_STEPS = ["#D77979", "#C74747"] as const;

/** The colour of a price band: one of two greens or reds; grey (the theme's bar) in between. */
export function bandColor(b: PriceBand | undefined): string | null {
  if (!b || b.band === "mid") return null;
  const step = b.k < 0.5 ? 0 : 1;
  return (b.band === "cheap" ? CHEAP_STEPS : DEAR_STEPS)[step];
}

/** Solar of a day in kWh: the whole day and what is still to come (not past quarters). Null without solar data. */
export function sunTotals(
  quarters: Quarter[],
): { total: number; rest: number } | null {
  if (!quarters.some((q) => q.solar !== null)) return null;
  let total = 0;
  let rest = 0;
  for (const q of quarters) {
    total += q.solar ?? 0;
    if (!q.past) rest += q.solar ?? 0;
  }
  return { total, rest };
}
