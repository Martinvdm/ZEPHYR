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
  /** Why it cannot start right now (shown before a click; the button is then off). */
  blocked?: SmallPowerRefusal[];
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

/** Raw shape of ``zephyr/small_power`` as the backend sends it (0.8.27x). */
interface RawStep {
  power?: number;
  ac_w?: number | null;
  deviation_w?: number | null;
  stdev_w?: number | null;
  within_10w_s?: number | null;
  dc_w?: number | null;
  efficiency?: number | null;
}
interface RawRun {
  started?: string;
  finished?: string | null;
  status?: string;
  reason?: string | null;
  soc_start?: number | null;
  steps?: RawStep[];
  proposal?: { deliver?: number | null; charge?: number | null } | null;
}
interface RawBand {
  count?: number;
  within_share?: number;
  median_ratio?: number | null;
  last?: string | null;
}
export interface RawSmallPower {
  shadow?: boolean;
  blocked?: Record<string, unknown>[];
  refused?: Record<string, unknown>[];
  running?: {
    step?: number;
    of?: number;
    asked_w?: number;
    reached_w?: number | null;
    left_s?: number;
    step_left_s?: number;
    step_s?: number;
  } | null;
  runs?: RawRun[];
  passive?:
    | { set?: number; bands?: Record<string, RawBand> }[]
    | Record<string, unknown>
    | null;
}

const REFUSE_CODE: Record<string, string> = {
  fault: "set_error",
  low_load: "low_use",
};
const ABORT_REASON: Record<string, string> = {
  fault: "set_error",
  load_jump: "jump",
  user: "stop",
};

/** The backend's view to the card's shape. Tolerant: anything missing or of another shape is left out. */
export function normalizeSmallPower(
  raw: RawSmallPower | null | undefined,
): SmallPowerView | undefined {
  if (!raw || typeof raw !== "object") return undefined;
  const refusal = (list: unknown): SmallPowerRefusal[] =>
    Array.isArray(list)
      ? list
          .filter(
            (x): x is Record<string, unknown> => !!x && typeof x === "object",
          )
          .map((x) => {
            const code = String(x.code ?? "");
            const value = [x.value, x.soc, x.house_w, x.solar_w].find(
              (v) => typeof v === "number",
            );
            return {
              code: REFUSE_CODE[code] ?? code,
              value: (value as number | undefined) ?? null,
            };
          })
      : [];
  const r = raw.running;
  const running: SmallPowerRunning | null =
    r && typeof r === "object"
      ? {
          started: "",
          step: Number(r.step) || 1,
          of: Number(r.of) || 7,
          asked_w: Number(r.asked_w) || 0,
          got_w:
            typeof r.reached_w === "number"
              ? (Number(r.asked_w) < 0 ? -1 : 1) * Math.abs(r.reached_w)
              : null,
          remaining_s: Number(r.left_s) || 0,
          step_remaining_s:
            typeof r.step_left_s === "number" ? r.step_left_s : undefined,
          step_s: typeof r.step_s === "number" ? r.step_s : undefined,
          pause: Number(r.asked_w) === 0,
        }
      : null;
  const runs: SmallPowerRun[] = (Array.isArray(raw.runs) ? [...raw.runs] : [])
    .reverse()
    .map((run) => ({
      start: run.started ?? "",
      end: run.finished ?? null,
      status: run.status === "done" ? "done" : "aborted",
      reason: run.reason ? (ABORT_REASON[run.reason] ?? run.reason) : null,
      soc_start: run.soc_start ?? null,
      steps: (Array.isArray(run.steps) ? run.steps : []).map((s) => ({
        asked_w: Number(s.power) || 0,
        ac_w: typeof s.ac_w === "number" ? s.ac_w : null,
        deviation_w: s.deviation_w ?? null,
        stdev_w: s.stdev_w ?? null,
        within_10w_s: s.within_10w_s ?? null,
        dc_w: s.dc_w ?? null,
        efficiency: s.efficiency ?? null,
      })),
      proposal: run.proposal
        ? {
            deliver: run.proposal.deliver ?? null,
            charge: run.proposal.charge ?? null,
          }
        : null,
    }));
  // Passive: per set {set, bands: {"charge 30-60": {...}}}, added up over the sets.
  let passive: SmallPowerView["passive"] = null;
  if (Array.isArray(raw.passive)) {
    const sum: Record<
      string,
      { n: number; within: number; ratio: number[]; last: string | null }
    > = {};
    for (const set of raw.passive)
      for (const [key, b] of Object.entries(set?.bands ?? {})) {
        const n = Number(b?.count) || 0;
        if (!n) continue;
        const acc = (sum[key] ??= { n: 0, within: 0, ratio: [], last: null });
        acc.n += n;
        acc.within += (Number(b.within_share) || 0) * n;
        if (typeof b.median_ratio === "number") acc.ratio.push(b.median_ratio);
        if (b.last && (!acc.last || b.last > acc.last)) acc.last = b.last;
      }
    const out: Record<Direction, PassiveBand[]> = { deliver: [], charge: [] };
    for (const [key, acc] of Object.entries(sum)) {
      const [dir, band] = key.split(" ");
      if (
        (dir !== "deliver" && dir !== "charge") ||
        !BAND_ORDER.includes(band as PassiveBand["band"])
      )
        continue;
      out[dir].push({
        band: band as PassiveBand["band"],
        samples: acc.n,
        within: acc.within / acc.n,
        median_ratio: acc.ratio.length ? acc.ratio[0] : null,
        last: acc.last,
      });
    }
    if (out.deliver.length || out.charge.length) passive = out;
  }
  const refused = refusal(raw.refused);
  return {
    shadow: Boolean(raw.shadow),
    running,
    runs,
    passive,
    refused: refused.length ? refused : null,
    blocked: refusal(raw.blocked),
  };
}
