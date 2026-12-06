/** OPDRACHT-prijsverwachting §2.6: the quality of the price forecast per source (Diagnose). */

/** One source, one day ahead (`zephyr/price_forecast` → sources.*.quality[ahead]). */
export interface ForecastQuality {
  quarters: number;
  mean_error: number;
  mean_error_anchored?: number;
  inside_band_raw?: number | null;
  inside_band_scaled?: number | null;
  band_scale?: number;
  days?: number;
  rank_corr?: number | null;
  cheap_hit?: number | null;
  dear_hit?: number | null;
  level_bias?: number | null;
  spread_error?: number | null;
}

export interface ForecastSourceView {
  name: string;
  runs: number;
  quality: Record<string, ForecastQuality>;
  suspect_offset: { amount: number; part: string; same_sign?: number } | null;
}

export interface ForecastPanelView {
  mode: string;
  uses_dyntarnl: boolean;
  anchor_on: boolean;
  sources: Record<string, ForecastSourceView>;
  compare: {
    days: number;
    choice?: {
      better: string;
      reasons: string[];
      days: number;
      advice: boolean;
    };
  } | null;
}

/** A row in the table: how to read the value and which way is better. */
export interface QualityRow {
  key: keyof ForecastQuality;
  better: "high" | "low" | "abs_low";
}

export const QUALITY_ROWS: QualityRow[] = [
  { key: "rank_corr", better: "high" },
  { key: "cheap_hit", better: "high" },
  { key: "dear_hit", better: "high" },
  { key: "level_bias", better: "abs_low" },
  { key: "mean_error", better: "low" },
  { key: "mean_error_anchored", better: "low" },
];

/** The days ahead that any source has, in order. */
export function daysAhead(v: ForecastPanelView): string[] {
  const all = new Set<string>();
  for (const s of Object.values(v.sources))
    for (const k of Object.keys(s.quality)) all.add(k);
  return [...all]
    .filter((k) => Number(k) >= 1)
    .sort((a, b) => Number(a) - Number(b));
}

/** Which source is better on this row; null with fewer than two values or a tie. */
export function bestSource(
  values: Record<string, number | null | undefined>,
  better: QualityRow["better"],
): string | null {
  const have = Object.entries(values).filter(
    (e): e is [string, number] => e[1] != null,
  );
  if (have.length < 2) return null;
  const score = ([, v]: [string, number]) =>
    better === "high" ? -v : better === "abs_low" ? Math.abs(v) : v;
  have.sort((a, b) => score(a) - score(b));
  return score(have[0]) === score(have[1]) ? null : have[0][0];
}

/** Sources that have at least one run, jeroen.nl first. */
export function shownSources(v: ForecastPanelView): string[] {
  return Object.keys(v.sources)
    .filter((k) => v.sources[k].runs > 0)
    .sort((a, b) =>
      a === "jeroen" ? -1 : b === "jeroen" ? 1 : a.localeCompare(b),
    );
}
