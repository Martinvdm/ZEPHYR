// Screen "Diagnose" and the controls (SPEC-ui §4.1, §4.2 point 4, §4.5; UI-8). Pure helpers.
import { kindText } from "./airco";
import { watts } from "./format";
import { t, type Lang } from "./i18n";
import type { Localized } from "./types";

export interface DiagEvent {
  time: string;
  kind:
    | "reason"
    | "mode"
    | "live"
    | "shadow"
    | "test"
    | "test_end"
    | "second_controller"
    | "smartmode_reverted"
    | "excluded_on"
    | "excluded_off"
    | "flash"
    | "max_limit"
    | "packs";
  code?: string;
  text?: Localized | null;
  setpoint?: number | null;
  mode?: string;
  power?: number;
  /** excluded_on/off: which consumers, ``[id, kind]`` (0.8.355). */
  by?: [string, string][];
  cause?: string;
  set?: number;
  /** smartmode_reverted: fall-backs in the last hour (0.8.188). */
  count?: number;
  /** max_limit: [old, new] W per direction, null when unchanged (0.8.175). */
  charge?: [number | null, number | null] | null;
  deliver?: [number | null, number | null] | null;
  /** packs: [old, new] pack count and capacity (kWh) of a set. */
  packs?: [number, number];
  kwh?: [number, number];
}

export interface DiagSet {
  number: number;
  ram_24h: number;
  flash_24h: number;
  /** Relay switches ZEPHYR sent (or would send in shadow mode). */
  relay_commanded_24h: number;
  /** What the set did: acStatus changes, else packState changes; missing when it reports neither. */
  set_switches_24h?: number | null;
  set_source?: "ac_status" | "pack_state" | null;
  failed_24h: number;
  last_error: string | null;
  /** Per day (oldest first): own relay switches by cause, and what the set did itself. */
  days?: CounterDay[];
}

export const RELAY_CAUSES = [
  "start",
  "stop",
  "direction",
  "standby",
  "set",
] as const;

export interface CounterDay {
  day: string;
  /** acStatus changes; only when the set reports acStatus. */
  relay?: number;
  relay_commanded: number;
  pack_state?: number;
  /** What the set did that day (acStatus, else packState); missing when it reports neither. */
  set_switches?: number;
  relay_by_cause: Partial<Record<(typeof RELAY_CAUSES)[number], number>>;
  relay_mismatch?: boolean;
}

/**
 * The cells of one row of "Relay per day": per cause, then what the set did (acStatus, else
 * packState). null = not known ("–"); 0 stays 0 (OPDRACHT-ui-relais-kolommen).
 */
/** From this many switches of the relay in a day it is a real problem (wear), not only above the expectation. */
export const RELAY_PROBLEM_PER_DAY = 100;

/** A day worth a "!": far more switches than asked, and many in absolute terms. */
export function relayProblem(d: CounterDay): boolean {
  return !!d.relay_mismatch && (d.set_switches ?? 0) >= RELAY_PROBLEM_PER_DAY;
}

export function relayDayCells(d: CounterDay): (number | null)[] {
  return [
    ...RELAY_CAUSES.map((c) => d.relay_by_cause[c] ?? null),
    d.set_switches ?? null,
  ];
}

export interface ProfileDay {
  /** kWh per hour of the day (0–23), house without the air conditioner. */
  house: number[];
  /** kWh per hour of the air conditioner outside the battery (B41); empty without the counter. */
  airco: number[];
  /** Hours measured per hour of the day. */
  counts: number[];
  /** Measurements before an hour counts (workday 3, weekend 2); until then the planner uses the mean. */
  min_count: number;
}

export interface ProfileView {
  source: string;
  hours: number;
  /** kWh per hour the planner uses for an hour that is not learned yet. */
  mean: number;
  workday: ProfileDay;
  weekend: ProfileDay;
}

export interface EnergyGap {
  start: string;
  end: string;
  seconds: number;
  method: "none" | "interpolate" | "soc" | string;
  restart: boolean;
  kwh: Record<string, number>;
  pack_delta_kwh: number | null;
}

export interface EnergySet {
  set?: number | null;
  kwh: Record<string, number>;
  estimated: Record<string, number>;
  failed_reads: number;
  open_gap: { start: string; restart: boolean; pack_kwh: number | null } | null;
  gaps: EnergyGap[];
}

/** ZEPHYR's own energy counters per set (SPEC-tellers). */
export interface EnergyView {
  totals: Record<string, number>;
  sets: EnergySet[];
}

/** The counters shown per set, in the table's order. */
export const ENERGY_KEYS = ["charged", "discharged", "solar"] as const;

/** Estimated (gap-filled) kWh of the shown counters, and its share of their total. */
export function estimatedShare(s: EnergySet): {
  kwh: number;
  share: number | null;
} {
  let est = 0;
  let all = 0;
  for (const k of ENERGY_KEYS) {
    est += s.estimated[k] ?? 0;
    all += s.kwh[k] ?? 0;
  }
  return { kwh: est, share: all > 0 ? est / all : null };
}

/** Gaps of all sets, newest first, with the set number. */
export function allGaps(
  view: EnergyView,
): (EnergyGap & { set: number | null })[] {
  return view.sets
    .flatMap((s, i) => s.gaps.map((g) => ({ ...g, set: s.set ?? i + 1 })))
    .sort((a, b) => b.end.localeCompare(a.end));
}

export interface PeakDay {
  day: string;
  kwh: number;
  holds: number;
}

/** Short peaks (B20): today and the mean per day over the days known (today included). */
export function peakStats(
  days: PeakDay[],
  today: string,
): { today: PeakDay | null; mean: number | null } {
  const t = days.find((d) => d.day === today) ?? null;
  const done = days.filter((d) => d.day !== today);
  const pool = done.length ? done : days;
  return {
    today: t,
    mean: pool.length
      ? pool.reduce((s, d) => s + d.kwh, 0) / pool.length
      : null,
  };
}

export interface EventsView {
  entry_id: string;
  peaks?: PeakDay[];
  energy?: EnergyView | null;
  profile?: ProfileView | null;
  shadow: boolean;
  events: DiagEvent[];
  sets: DiagSet[];
}

/** One sentence per event, in the panel's language. */
/** "Set n", or the set's own name when there is one (OPDRACHT-ui-sets-naam-fase §4). */
export function setText(
  n: number | string | null | undefined,
  lang: Lang,
  names: Record<number, string> = {},
): string {
  if (n === null || n === undefined || n === "")
    return t(lang, "sets.set", { n: "?" });
  return names[Number(n)] ?? t(lang, "sets.set", { n });
}

export function eventText(
  e: DiagEvent,
  lang: Lang,
  locale: string,
  names: Record<number, string> = {},
): string {
  const kw = (w: number) => watts(w, locale);
  switch (e.kind) {
    case "reason":
      return (
        e.text?.[lang] ??
        t(lang, "diag.event.reason_code", { code: e.code ?? "?" })
      );
    case "mode":
      return t(lang, "diag.event.mode", {
        mode: t(lang, `mode.${e.mode ?? ""}`),
      });
    case "test":
      return t(lang, "diag.event.test", {
        power: new Intl.NumberFormat(locale).format(e.power ?? 0),
      });
    case "excluded_on":
      return t(lang, "diag.event.excluded_on", {
        name: excludedWho(e, lang),
        kw: kw(e.power ?? 0),
      });
    case "excluded_off":
      return t(lang, "diag.event.excluded_off", { name: excludedWho(e, lang) });
    case "flash":
      return t(lang, "diag.event.flash", {
        set: setText(e.set, lang, names),
        cause: t(lang, `diag.cause.${e.cause ?? ""}`),
      });
    case "max_limit":
      return maxLimitText(e, lang, locale, names);
    case "packs": {
      const kwhFmt = (v: number | undefined) =>
        new Intl.NumberFormat(locale, { maximumFractionDigits: 2 }).format(
          v ?? 0,
        );
      return t(lang, "diag.event.packs", {
        set: setText(e.set, lang, names),
        from: String(e.packs?.[0] ?? "–"),
        to: String(e.packs?.[1] ?? "–"),
        kwh_from: kwhFmt(e.kwh?.[0]),
        kwh_to: kwhFmt(e.kwh?.[1]),
      });
    }
    case "smartmode_reverted":
      return t(lang, "diag.event.smartmode_reverted", {
        set: setText(e.set, lang, names),
        count: String(e.count ?? 0),
      });
    default:
      return t(lang, `diag.event.${e.kind}`);
  }
}

/** "Schuur links: max laden 1000 → 800 W (niet door ZEPHYR)"; at 0 W "laden geblokkeerd". */
export function maxLimitText(
  e: DiagEvent,
  lang: Lang,
  locale: string,
  names: Record<number, string> = {},
): string {
  const n = (v: number | null) =>
    v === null ? "–" : new Intl.NumberFormat(locale).format(v);
  const parts = (["charge", "deliver"] as const)
    .filter((k) => e[k])
    .map((k) => {
      const [from, to] = e[k] as [number | null, number | null];
      return t(lang, `diag.event.max_${k}`, { from: n(from), to: n(to) });
    });
  const blocked = e.charge?.[1] === 0 || e.deliver?.[1] === 0;
  return t(
    lang,
    blocked ? "diag.event.max_limit_blocked" : "diag.event.max_limit",
    {
      set: setText(e.set, lang, names),
      parts: parts.join(", "),
    },
  );
}

/**
 * Who an excluded_on/off event is about: one consumer by its kind, more as "n consumers"; an event
 * from before 0.8.355 has no ``by`` and was an air conditioner (OPDRACHT-ui-verbruiker-naam-per-soort).
 */
function excludedWho(e: DiagEvent, lang: Lang): string {
  const by = e.by ?? [];
  if (by.length > 1)
    return t(lang, "diag.event.excluded_many", { n: by.length });
  return kindText(by[0]?.[1] ?? "airco", lang);
}

/** Kind label for the list (a word, not only a colour). */
export function eventKind(
  e: DiagEvent,
): "control" | "mode" | "live" | "airco" | "write" | "warning" {
  if (e.kind === "mode") return "mode";
  if (
    e.kind === "live" ||
    e.kind === "shadow" ||
    e.kind === "test" ||
    e.kind === "test_end"
  )
    return "live";
  if (e.kind === "excluded_on" || e.kind === "excluded_off") return "airco";
  if (e.kind === "flash") return "write";
  if (
    e.kind === "second_controller" ||
    e.kind === "max_limit" ||
    e.kind === "packs" ||
    e.kind === "smartmode_reverted"
  )
    return "warning";
  return "control";
}

const BLOCKERS: [RegExp, string][] = [
  [/^no P1 sensor chosen$/, "no_p1"],
  [/^P1 is not reporting$/, "p1_silent"],
  [/^no sets$/, "no_sets"],
  [/^set (\d+) is offline$/, "offline"],
  [/^set (\d+) reports a different serial number$/, "serial"],
  [/^set (\d+) reports an error$/, "fault"],
  [/^a write test is running$/, "test"],
  [/^set (\d+) is controlled by another system$/, "foreign"],
  [/^set (\d+) is also in (\S+)$/, "elsewhere"],
];

/** Why live control cannot start, in the panel's language (the backend gives English sentences). */
export function blockerText(
  blocker: string,
  lang: Lang,
  names: Record<number, string> = {},
): string {
  for (const [re, key] of BLOCKERS) {
    const m = re.exec(blocker);
    if (m)
      return t(lang, `control.blocker.${key}`, {
        set: m[1] ? setText(m[1], lang, names) : "",
        ago: m[2] ?? "",
        integration: m[2] ?? "",
      });
  }
  return blocker;
}

/** Day total and top of the hour scale (rounded up to 0,5 kWh) of a profile day. */
export function profileStats(d: ProfileDay): {
  total: number;
  aircoTotal: number;
  top: number;
  learned: number;
} {
  const total = d.house.reduce((a, b) => a + b, 0);
  const aircoTotal = d.airco.reduce((a, b) => a + b, 0);
  const peak = Math.max(0, ...d.house.map((h, i) => h + (d.airco[i] ?? 0)));
  return {
    total,
    aircoTotal,
    top: Math.max(0.5, Math.ceil(peak * 2) / 2),
    learned: d.counts.filter((c) => c >= d.min_count).length,
  };
}

export type CheckMetric = "load" | "solar" | "import" | "export" | "cost";

export interface CheckPair {
  expected: number;
  actual: number;
  diff: number;
  mean_abs_day?: number;
}

/** Per plan action: quarters, those not carried out and why (seconds per engine reason, most first). */
export interface CheckAction {
  quarters: number;
  not_executed: number;
  why: Record<string, number>;
}

export const CHECK_ACTIONS = [
  "charge",
  "hold",
  "hold_export",
  "deliver",
  "export",
] as const;

/** The planner's letters (as ``plan_check`` reports them) to the action names of the panel. */
export const PLAN_CODES: Record<string, (typeof CHECK_ACTIONS)[number]> = {
  L: "charge",
  H: "hold",
  H0: "hold_export",
  N: "deliver",
  X: "export",
};

/** An action of a day, whether the backend keys it by letter (it does) or by name. */
export function dayAction(
  d: CheckDay,
  name: (typeof CHECK_ACTIONS)[number],
): CheckAction | undefined {
  const code = Object.keys(PLAN_CODES).find((k) => PLAN_CODES[k] === name);
  return d.actions?.[name] ?? (code ? d.actions?.[code] : undefined);
}

/** "H→N" → ["hold", "deliver"]; unknown letters stay as they are. */
export function changeNames(how: string): [string, string] {
  const [a, b] = how.split("→");
  return [PLAN_CODES[a] ?? a, PLAN_CODES[b ?? ""] ?? b ?? ""];
}

export interface CheckDay extends Partial<Record<CheckMetric, CheckPair>> {
  date: string;
  actions?: Partial<Record<string, CheckAction>>;
  /** Quarters a later plan changed against the day-ahead plan, and how ("H→N": count) (0.8.241). */
  plan_changed?: {
    quarters: number;
    how: Record<string, number>;
    /** Why the plans that changed them were made (0.8.256): settings, prices, forecast, start, replan, unknown. */
    why?: Record<string, number>;
  };
  /** Consumers on the outdoor temperature: forecast against measured (0.8.257). */
  consumers?: CheckConsumer[];
  /** Quarters compared with what ZEPHYR would have done (the twin, shadow mode). */
  against_twin?: number;
  /** Quarters with an expectation, out of the day's quarters. */
  quarters: number;
  of: number;
  soc_end?: { expected: number; actual: number | null };
}

export interface CheckConsumer {
  id: string;
  kind: "airco" | "heat_pump" | "ev" | "other";
  expected: number | null;
  actual: number | null;
  diff?: number;
  degree_days?: number;
}

export interface PlanCheckView {
  days: CheckDay[];
  summary: Partial<Record<CheckMetric, CheckPair>> & {
    days: number;
    consumers?: Record<
      string,
      {
        days: number;
        expected: number;
        actual: number;
        diff: number;
        mean_abs_day: number;
      }
    >;
    consumer_names?: Record<string, string>;
  };
}

/** Difference as a share of what was expected (null when nothing was expected). */
export function relDiff(p: CheckPair): number | null {
  return Math.abs(p.expected) < 0.05
    ? null
    : (p.actual - p.expected) / Math.abs(p.expected);
}
