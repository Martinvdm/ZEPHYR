// Small power: the measurement with one button and what is seen during normal use
// (OPDRACHT-meting-klein-vermogen §C). Types and pure helpers; the card is in diagnostics.ts.

export type Direction = "deliver" | "charge";

export interface SmallPowerStep {
  /** Asked AC power: negative delivers, positive charges (as the steps in §A.3). */
  asked_w: number;
  ac_w: number | null;
  deviation_w: number | null;
  stdev_w: number | null;
  within_10w_s: number | null;
  dc_w: number | null;
  efficiency: number | null;
}

export interface SmallPowerRun {
  start: string;
  end: string | null;
  status: "done" | "aborted";
  /** Why it was aborted: foreign, p1, jump, soc, set_error, restart, stop. */
  reason?: string | null;
  soc_start: number | null;
  steps: SmallPowerStep[];
  proposal: { deliver: number | null; charge: number | null } | null;
}

export interface SmallPowerRunning {
  started: string;
  /** 1-based step and the number of steps. */
  step: number;
  of: number;
  asked_w: number;
  got_w: number | null;
  /** Seconds left for the whole series. */
  remaining_s: number;
  /** Seconds left in the current step (or pause), and its length (60 s, a pause 20 s). */
  step_remaining_s?: number;
  step_s?: number;
  /** In the pause of 20 s at 0 W between two steps. */
  pause?: boolean;
}

/** "0:42", "6:20". */
export function mmss(s: number): string {
  const t = Math.max(0, Math.round(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
}

/** The running series a number of seconds after it was read: what is left, and the progress 0–1. */
export function runningNow(
  r: SmallPowerRunning,
  elapsedS: number,
): { stepLeft: number | null; totalLeft: number; progress: number } {
  const totalLeft = Math.max(0, r.remaining_s - elapsedS);
  const stepLeft =
    r.step_remaining_s === undefined
      ? null
      : Math.max(0, r.step_remaining_s - elapsedS);
  const inStep =
    stepLeft !== null && r.step_s && !r.pause
      ? Math.min(1, 1 - stepLeft / r.step_s)
      : 0;
  return {
    stepLeft,
    totalLeft,
    progress: Math.min(1, (r.step - 1 + inStep) / r.of),
  };
}

export interface PassiveBand {
  band: "1-30" | "30-60" | "60-100" | "100-150";
  samples: number;
  /** Share of the samples within ±10 W or ±10 % (0–1). */
  within: number;
  median_ratio: number | null;
  last: string | null;
}

export interface SmallPowerRefusal {
  /** live, set_error, soc, solar, low_use, p1, foreign, busy, flash. */
  code: string;
  value?: number | null;
}

export interface SmallPowerView {
  shadow: boolean;
  running: SmallPowerRunning | null;
  /** Latest first; at most 5. */
  runs: SmallPowerRun[];
  passive: Record<Direction, PassiveBand[]> | null;
  /** Set by a start that was refused (the reasons of §A.2). */
  refused?: SmallPowerRefusal[] | null;
}

export type SmallPowerAction = { kind: "start" } | { kind: "stop" };

/** A step reached its power: within ±10 W or ±10 %, and steady (standard deviation < 10 W). */
export function stepReached(s: SmallPowerStep): boolean | null {
  if (s.ac_w === null) return null;
  const want = Math.abs(s.asked_w);
  const dev = Math.abs(Math.abs(s.ac_w) - want);
  const within = dev <= 10 || dev <= want * 0.1;
  return within && (s.stdev_w === null || s.stdev_w < 10);
}

export const BAND_ORDER: PassiveBand["band"][] = [
  "1-30",
  "30-60",
  "60-100",
  "100-150",
];
