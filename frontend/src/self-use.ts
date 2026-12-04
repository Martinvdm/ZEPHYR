// Card "Meting eigenverbruik" on Diagnose (OPDRACHT-ui-meting-eigenverbruik): pure helpers.

export type SelfUseBlocked = "live" | "mode" | "busy" | "no_sets";
export type SelfUseStop =
  "live" | "mode" | "solar" | "offline" | "user" | "restart";

export interface SelfUseSet {
  standby_w: number | null;
  awake_w: number | null;
  extra_awake_w: number | null;
  standby_packs_w: number | null;
  awake_packs_w: number | null;
}

export interface SelfUseResult {
  minutes: number;
  started: string;
  finished: string | null;
  stopped: SelfUseStop | string | null;
  complete: boolean;
  sets: Record<string, SelfUseSet>;
  last_attempt?: SelfUseResult | null;
  /** "no_data": only zeros came back; the measurement does not count (0.8.227). */
  reason?: string | null;
}

/** A period between two full (or two empty) batteries, used for the estimate. */
export interface SelfUsePeriod {
  kind: "full" | "empty";
  start: string;
  end: string;
  hours: number;
  drain_kwh: number;
  w: number;
}

export interface SelfUseDay {
  day: string;
  drain_kwh: number;
  hours: number;
  recalibrated: boolean;
  /** False: the day does not count (0.8.240); ``why`` says why. */
  used?: boolean;
  why?: "first_day" | "outlier" | string;
}

export interface SelfUseRunning {
  phase: "standby" | "awake";
  minutes: number;
  started: string;
  phase_left_s: number;
}

export interface SelfUseView {
  shadow: boolean;
  blocked: SelfUseBlocked | string | null;
  running: SelfUseRunning | null;
  last: SelfUseResult | null;
  /** The estimate from the energy balance (0.8.223/0.8.227); missing with an older backend. */
  estimated_w?: number | null;
  method?: "anchors" | "days" | "both" | "none";
  /** Both estimates, for ``both`` (0.8.240). */
  anchors_w?: number | null;
  days_w?: number | null;
  periods?: SelfUsePeriod[];
  estimate_days?: SelfUseDay[];
  estimate_reason?: string | null;
  /** What the planner and the balance use, and where it comes from. */
  used_w?: number;
  source?: "measured" | "estimated" | "none";
}

export const SELF_USE_MINUTES = [30, 60, 120] as const;
/** Settling time per phase (s), before the phase itself is measured. */
const SETTLE_S = 30;
/** Counters and packs further apart than this (W) → measure again. */
export const DIVERGE_W = 5;

/** Seconds left of the whole measurement (the awake phase still to come while in standby). */
export function totalLeftS(r: SelfUseRunning): number {
  return (
    r.phase_left_s + (r.phase === "standby" ? r.minutes * 60 + SETTLE_S : 0)
  );
}

/** Share done (0–1) of the whole measurement. */
export function progress(r: SelfUseRunning): number {
  const phase = r.minutes * 60;
  const done = Math.min(1, Math.max(0, 1 - r.phase_left_s / phase));
  return ((r.phase === "awake" ? 1 : 0) + done) / 2;
}

/** Whole minutes, rounded up (never shows 0 while running). */
export function minutesLeft(s: number): number {
  return Math.max(s > 0 ? 1 : 0, Math.ceil(s / 60));
}

/** The counters and the packs disagree by more than ``DIVERGE_W`` in a phase. */
export function diverges(s: SelfUseSet): boolean {
  const off = (a: number | null, b: number | null) =>
    a !== null && b !== null && Math.abs(a - b) > DIVERGE_W;
  return off(s.standby_w, s.standby_packs_w) || off(s.awake_w, s.awake_packs_w);
}

/** kWh per day of a constant extra (W). */
export function perDayKwh(w: number): number {
  return (w * 24) / 1000;
}

/** The result to show (the last full one) and an aborted later attempt, if any. */
export function shownResult(last: SelfUseResult | null): {
  result: SelfUseResult | null;
  attempt: SelfUseResult | null;
} {
  if (!last) return { result: null, attempt: null };
  if (!last.complete && last.stopped) return { result: null, attempt: last };
  return {
    result: last,
    attempt:
      last.last_attempt && last.last_attempt.stopped ? last.last_attempt : null,
  };
}

/** Locale key of the stop reason (unknown reasons → "other"). */
export function stopKey(reason: string | null): string {
  const known = ["live", "mode", "solar", "offline", "user", "restart"];
  return `selfuse.stop.${reason && known.includes(reason) ? reason : "other"}`;
}

/** Name per set key: the own name, else "Set <n>" from the sets view, else by position. */
export function setLabels(
  keys: string[],
  numbers: Record<string, number>,
  names: Record<number, string> = {},
  base = "Set",
): Record<string, string> {
  const out: Record<string, string> = {};
  keys.forEach((k, i) => {
    const n = numbers[k] ?? i + 1;
    out[k] = names[n] ?? `${base} ${n}`;
  });
  return out;
}

/** The card shows only in shadow mode (never live, not even greyed out with an old result). */
export function selfUseShown(
  v: SelfUseView | undefined,
  live: boolean | undefined,
): v is SelfUseView {
  // The estimate (what the plan uses) is always worth showing; the measurement only in shadow mode.
  return Boolean(v?.source) || (Boolean(v?.shadow) && live !== true);
}

/** Locale key of the line that says what must happen first (``live`` hides the card). */
export function blockedKey(b: string): string {
  return `selfuse.blocked.${b === "mode" || b === "busy" || b === "no_sets" ? b : "other"}`;
}
