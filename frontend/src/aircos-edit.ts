// More air conditioners not from the battery (OPDRACHT-meerdere-aircos §6): pure helpers for
// Instellingen → Grote verbruikers (group key `corrections`) and the card Now.
import type { EntityChoice } from "./settings-edit";

export type MeterKind = "power" | "current";

/** One air conditioner as ``settings/get`` gives it (``aircos``). */
export interface AircoSetting {
  id: string;
  name: string;
  energy_entity: string;
  power_entity: string | null;
  voltage_entity: string | null;
  climate_entity: string | null;
  floor: string | null;
  meter_kind?: MeterKind | null;
  power_factor?: number | null;
  meter_measures_more?: boolean;
  suggestions?: { meter: string[]; voltage: string[] };
  /** Forecast on the outdoor temperature (OPDRACHT-verbruikers-temperatuur, 0.8.242). */
  temperature?: boolean;
  heating_limit_c?: number;
  /** OPDRACHT-airco-koelgrens: above this the airco cools; only when ``can_cool``. */
  cooling_limit_c?: number;
  can_cool?: boolean;
  outdoor_entity?: string | null;
  learned?: AircoLearned | null;
  /** Heat pump and other large consumers (0.8.246); missing = airco. */
  kind?: ConsumerKind;
  /** Never from the battery (airco: in the blocked modes). Default: on for an airco, off otherwise. */
  not_from_battery?: boolean;
  /** All counters; the first is ``energy_entity``. */
  energy_entities?: string[];
  /** Airco: the climate modes in which it is kept off the battery; empty = never (OPDRACHT-airco-standen). */
  excluded_modes?: string[];
  /** OPDRACHT-airco-buitenunit-stroom: ids whose power meter reports the same outdoor unit. */
  power_shared_with?: string[];
}

/** The climate modes an airco can be kept off the battery in, in display order. */
export const HVAC_MODES = [
  "heat",
  "cool",
  "dry",
  "fan_only",
  "heat_cool",
  "auto",
] as const;

/** An airco with a climate entity chooses its modes; without one, the switch decides. */
export function choosesModes(d: AircoDraft): boolean {
  return d.kind === "airco" && Boolean(d.climate_entity);
}

/** Toggle a mode; "not from the battery" follows: on with at least one mode. */
export function toggleMode(
  d: AircoDraft,
  mode: string,
): Pick<AircoDraft, "excluded_modes" | "not_from_battery"> {
  const set = new Set(d.excluded_modes);
  if (set.has(mode)) set.delete(mode);
  else set.add(mode);
  const modes = HVAC_MODES.filter((m) => set.has(m));
  return { excluded_modes: modes, not_from_battery: modes.length > 0 };
}

export type ConsumerKind = "airco" | "heat_pump" | "ev" | "quooker" | "other";
/** The order of the kinds in the list: heat pumps first, then air conditioners, then the rest. */
export const KIND_ORDER: ConsumerKind[] = [
  "heat_pump",
  "airco",
  "ev",
  "quooker",
  "other",
];

/** What ZEPHYR learned against the outdoor temperature (``learned`` in ``settings/get``). */
export interface AircoLearned {
  kwh_per_degree_day: number | null;
  standby_w: number | null;
  /** Cold days seen (degree days > 1) and how many are needed. */
  days: number | null;
  needed_days: number | null;
  active: boolean | null;
  /** Why not active: too_few_cold_days | too_little_spread | no_slope. */
  reason: string | null;
  yesterday_expected: number | null;
  yesterday_measured: number | null;
  today_kwh: number | null;
  /** Per mode (OPDRACHT-airco-koelgrens); ``cool`` only when the climate entity can cool. */
  modes?: Partial<Record<"heat" | "cool", LearnedMode>>;
  can_cool?: boolean;
}

/** What ZEPHYR learned for one mode (heating or cooling). */
export interface LearnedMode {
  kwh_per_degree_day: number | null;
  standby_w: number | null;
  days: number | null;
  needed_days: number | null;
  active: boolean | null;
  reason: string | null;
  /** First and last learned day (ISO date): for *zomer 2026*. */
  first: string | null;
  last: string | null;
}

/** The season of a date: winter (Dec–Feb, named by both years), spring, summer, autumn. */
export function seasonOf(iso: string): { season: string; year: string } | null {
  const m = /^(\d{4})-(\d{2})/.exec(iso);
  if (!m) return null;
  const y = Number(m[1]);
  const month = Number(m[2]);
  if (month === 12 || month <= 2) {
    const from = month === 12 ? y : y - 1;
    return { season: "winter", year: `${from}/${String(from + 1).slice(2)}` };
  }
  const season = month <= 5 ? "spring" : month <= 8 ? "summer" : "autumn";
  return { season, year: String(y) };
}

/** Default heating limit (°C) and its range, as the backend. */
export const HEATING_LIMIT = { default: 16, min: 10, max: 22 } as const;
/** Default cooling limit (°C) and its range, as the backend. */
export const COOLING_LIMIT = { default: 22, min: 18, max: 28 } as const;

/** What the form edits; ``id`` empty for a new one (the backend gives it one). */
export interface AircoDraft {
  id: string;
  name: string;
  energy_entity: string;
  power_entity: string;
  voltage_entity: string;
  climate_entity: string;
  floor: string;
  kind: ConsumerKind;
  not_from_battery: boolean;
  excluded_modes: string[];
  /** Counters after the first (heat pump: often more, e.g. heating and indoor unit). */
  extra_energy: string[];
  temperature: boolean;
  /** As typed (comma or point); empty = the default. */
  heating_limit_c: string;
  /** As typed; empty = the default. */
  cooling_limit_c: string;
  outdoor_entity: string;
}

export const AIRCO_FIELDS = [
  "energy_entity",
  "power_entity",
  "voltage_entity",
  "climate_entity",
] as const;
export type AircoField = (typeof AIRCO_FIELDS)[number] | "outdoor_entity";

export function toDrafts(list: AircoSetting[]): AircoDraft[] {
  return list.map((a) => ({
    id: a.id,
    name: a.name ?? "",
    energy_entity: a.energy_entity ?? "",
    power_entity: a.power_entity ?? "",
    voltage_entity: a.voltage_entity ?? "",
    climate_entity: a.climate_entity ?? "",
    floor: a.floor ?? "",
    kind: a.kind ?? "airco",
    not_from_battery: a.not_from_battery ?? (a.kind ?? "airco") === "airco",
    // A backend of before OPDRACHT-airco-standen sends no modes: the default when not from the battery.
    excluded_modes:
      a.excluded_modes ??
      ((a.not_from_battery ?? true) && (a.kind ?? "airco") === "airco"
        ? ["heat"]
        : []),
    extra_energy: (a.energy_entities ?? []).slice(1),
    temperature: Boolean(a.temperature),
    heating_limit_c:
      a.heating_limit_c === undefined ||
      a.heating_limit_c === HEATING_LIMIT.default
        ? ""
        : String(a.heating_limit_c),
    cooling_limit_c:
      a.cooling_limit_c === undefined ||
      a.cooling_limit_c === COOLING_LIMIT.default
        ? ""
        : String(a.cooling_limit_c),
    outdoor_entity: a.outdoor_entity ?? "",
  }));
}

export function newDraft(kind: ConsumerKind = "airco"): AircoDraft {
  return {
    id: "",
    name: "",
    energy_entity: "",
    power_entity: "",
    voltage_entity: "",
    climate_entity: "",
    floor: "",
    ...kindDefaults(kind),
    extra_energy: [],
    heating_limit_c: "",
    cooling_limit_c: "",
    outdoor_entity: "",
  };
}

/** Defaults that go with a kind: an airco not from the battery; a heat pump on the outdoor temperature. */
export function kindDefaults(
  kind: ConsumerKind,
): Pick<
  AircoDraft,
  "kind" | "not_from_battery" | "excluded_modes" | "temperature"
> {
  return {
    kind,
    // A car charging never from the home battery (OPDRACHT-ui-verbruiker-naam-per-soort).
    not_from_battery: kind === "airco" || kind === "ev",
    excluded_modes: kind === "airco" ? ["heat"] : [],
    temperature: kind === "heat_pump",
  };
}

/** Indices of the drafts in display order: by kind (KIND_ORDER), then as added. */
export function displayOrder(drafts: AircoDraft[]): number[] {
  return drafts
    .map((_, i) => i)
    .sort(
      (a, b) =>
        KIND_ORDER.indexOf(drafts[a].kind) -
          KIND_ORDER.indexOf(drafts[b].kind) || a - b,
    );
}

/** The heating limit of a draft as a number, or null when it is not a number in range. */
export function heatingLimit(d: AircoDraft): number | null {
  if (!d.heating_limit_c.trim()) return HEATING_LIMIT.default;
  const v = Number(d.heating_limit_c.replace(",", "."));
  return Number.isFinite(v) && v >= HEATING_LIMIT.min && v <= HEATING_LIMIT.max
    ? v
    : null;
}

/** The cooling limit of a draft as a number, or null when it is not a number in range. */
export function coolingLimit(d: AircoDraft): number | null {
  if (!d.cooling_limit_c.trim()) return COOLING_LIMIT.default;
  const v = Number(d.cooling_limit_c.replace(",", "."));
  return Number.isFinite(v) && v >= COOLING_LIMIT.min && v <= COOLING_LIMIT.max
    ? v
    : null;
}

const POWER_UNITS = new Set(["W", "kW"]);
const CURRENT_UNITS = new Set(["A", "mA"]);

/** W/kW → power, A/mA → current, else null (as the backend, OPDRACHT §1b). */
export function meterKind(
  unit: unknown,
  deviceClass: unknown = null,
): MeterKind | null {
  if (typeof unit === "string" && POWER_UNITS.has(unit)) return "power";
  if (typeof unit === "string" && CURRENT_UNITS.has(unit)) return "current";
  if (
    (unit === null || unit === undefined) &&
    (deviceClass === "power" || deviceClass === "current")
  )
    return deviceClass;
  return null;
}

type States =
  Record<string, { attributes?: Record<string, unknown> }> | undefined;

/** The kind of the chosen meter from its state ("bad" for another unit, null when none or unknown). */
export function draftMeterKind(
  d: AircoDraft,
  states: States,
): MeterKind | "bad" | null {
  if (!d.power_entity) return null;
  const a = states?.[d.power_entity]?.attributes;
  if (!a) return null;
  return meterKind(a.unit_of_measurement, a.device_class) ?? "bad";
}

/** Required fields per air conditioner; key ``<index>.<field>``. */
export function draftErrors(
  drafts: AircoDraft[],
  states: States,
): Record<string, string> {
  const out: Record<string, string> = {};
  drafts.forEach((d, i) => {
    if (!d.energy_entity) out[`${i}.energy_entity`] = "required";
    if (draftMeterKind(d, states) === "bad")
      out[`${i}.power_entity`] = "bad_unit";
    if (d.temperature && heatingLimit(d) === null)
      out[`${i}.heating_limit_c`] = "heating_limit";
    if (d.temperature && coolingLimit(d) === null)
      out[`${i}.cooling_limit_c`] = "cooling_limit";
  });
  return out;
}

/** The list for ``zephyr/aircos/update``; a voltage only goes with a current meter. */
export function toPayload(
  drafts: AircoDraft[],
  states: States,
): Record<string, unknown>[] {
  return drafts.map((d) => {
    const current = draftMeterKind(d, states) === "current";
    return {
      ...(d.id ? { id: d.id } : {}),
      name: d.name.trim(),
      energy_entity: d.energy_entity,
      power_entity: d.power_entity || null,
      voltage_entity: current ? d.voltage_entity || null : null,
      climate_entity: d.kind === "airco" ? d.climate_entity || null : null,
      floor: d.floor || null,
      kind: d.kind,
      not_from_battery: choosesModes(d)
        ? d.excluded_modes.length > 0
        : d.not_from_battery,
      ...(d.kind === "airco" ? { excluded_modes: d.excluded_modes } : {}),
      energy_entities: [
        d.energy_entity,
        ...d.extra_energy.filter((e) => e && e !== d.energy_entity),
      ],
      temperature: d.temperature,
      heating_limit_c: heatingLimit(d) ?? HEATING_LIMIT.default,
      ...(d.kind === "airco"
        ? { cooling_limit_c: coolingLimit(d) ?? COOLING_LIMIT.default }
        : {}),
      outdoor_entity: d.outdoor_entity || null,
    };
  });
}

export function draftsChanged(a: AircoDraft[], b: AircoDraft[]): boolean {
  return JSON.stringify(a) !== JSON.stringify(b);
}

/** Choices with the suggested ones first, in the suggestions' order. */
export function suggestedFirst(
  choices: EntityChoice[],
  suggested: string[] = [],
): EntityChoice[] {
  const rank = new Map(suggested.map((id, i) => [id, i]));
  return [...choices].sort((a, b) => {
    const ra = rank.get(a.id) ?? Infinity;
    const rb = rank.get(b.id) ?? Infinity;
    return ra === rb ? 0 : ra - rb;
  });
}

/** Name of an air conditioner: its own, else "Airco" for one, "Airco n" for more. */
export function aircoName(
  name: string | null | undefined,
  index: number,
  count: number,
  base: string,
): string {
  if (name && name.trim()) return name.trim();
  return count > 1 ? `${base} ${index + 1}` : base;
}

/** Per consumer the others on the same meter (same energy counter or same power sensor), and
 * whether their energy counters differ (then ZEPHYR would count the meter twice). */
export function sharedMeters(
  drafts: AircoDraft[],
): { mates: number[]; counterDiffers: boolean }[] {
  return drafts.map((d, i) => {
    const mates = drafts
      .map((o, j) => ({ o, j }))
      .filter(
        ({ o, j }) =>
          j !== i &&
          ((d.energy_entity && o.energy_entity === d.energy_entity) ||
            (d.power_entity && o.power_entity === d.power_entity)),
      )
      .map(({ j }) => j);
    const counterDiffers = mates.some(
      (j) =>
        drafts[j].energy_entity !== d.energy_entity &&
        drafts[j].power_entity === d.power_entity,
    );
    return { mates, counterDiffers };
  });
}
