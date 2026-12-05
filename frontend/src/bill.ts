// Card "Energierekening" on Besparing (OPDRACHT-energierekening): types and pure helpers.

export interface BillYear {
  since: string | null;
  cost: number | null;
  fixed: number | null;
  /** The capacity tariff of the months this year (Flanders); null elsewhere. */
  capacity?: number | null;
  total: number | null;
  total_no_battery: number | null;
  total_no_solar: number | null;
}

export interface Bill {
  month: string;
  days_in_month: number;
  days_passed: number;
  days_left: number;
  cost_so_far: number | null;
  cost_no_battery_so_far: number | null;
  cost_no_solar_so_far: number | null;
  mean_day_cost: number | null;
  mean_day_cost_no_battery: number | null;
  mean_day_cost_no_solar: number | null;
  mean_days: number;
  rest: number | null;
  /** Null when *Vast per maand* is not filled in. */
  fixed_month: number | null;
  /** Null without fixed costs or in the first days of the month. */
  expected: number | null;
  expected_no_battery: number | null;
  expected_no_solar: number | null;
  /** The capacity tariff of this month (Flanders), incl. VAT; null elsewhere. */
  capacity_month?: number | null;
  /** The average monthly peak it is billed on (kW). */
  capacity_avg_kw?: number | null;
  /** Null when the advance payment is not filled in. */
  advance_month: number | null;
  import_kwh: number | null;
  export_kwh: number | null;
  year: BillYear;
}

export type BillState = "full" | "no_fixed" | "early";

/** What the month part can show: the expectation, a request for the fixed costs, or "follows". */
export function billState(b: Bill): BillState {
  if (b.fixed_month === null) return "no_fixed";
  if (b.expected === null) return "early";
  return "full";
}

/** Shares (0–1) of so far · rest · fixed for the bar; null without an expectation. */
export function billShares(
  b: Bill,
): { soFar: number; rest: number; fixed: number } | null {
  if (b.expected === null || b.expected <= 0) return null;
  const parts = [
    Math.max(b.cost_so_far ?? 0, 0),
    Math.max(b.rest ?? 0, 0),
    // The capacity tariff (Flanders) counts with the fixed costs in the bar; it has its own row.
    Math.max(b.fixed_month ?? 0, 0) + Math.max(b.capacity_month ?? 0, 0),
  ];
  const sum = parts[0] + parts[1] + parts[2];
  if (sum <= 0) return null;
  return { soFar: parts[0] / sum, rest: parts[1] / sum, fixed: parts[2] / sum };
}

/** Against the advance payment: positive = lower than the advance. Null without both. */
export function belowAdvance(b: Bill): number | null {
  if (b.advance_month === null || b.expected === null) return null;
  return b.advance_month - b.expected;
}

/** What the battery saves this month by the expectation. */
export function batteryWorth(b: Bill): number | null {
  if (b.expected === null || b.expected_no_battery === null) return null;
  return b.expected_no_battery - b.expected;
}

/** Whole euros for the estimated amounts ("≈ € 142"). */
export function roundEuro(v: number): number {
  return Math.round(v);
}
