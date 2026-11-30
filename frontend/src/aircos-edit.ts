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
}

/** What the form edits; ``id`` empty for a new one (the backend gives it one). */
export interface AircoDraft {
  id: string;
  name: string;
  energy_entity: string;
  power_entity: string;
  voltage_entity: string;
  climate_entity: string;
  floor: string;
}

export const AIRCO_FIELDS = [
  "energy_entity",
  "power_entity",
  "voltage_entity",
  "climate_entity",
] as const;
export type AircoField = (typeof AIRCO_FIELDS)[number];

export function toDrafts(list: AircoSetting[]): AircoDraft[] {
  return list.map((a) => ({
    id: a.id,
    name: a.name ?? "",
    energy_entity: a.energy_entity ?? "",
    power_entity: a.power_entity ?? "",
    voltage_entity: a.voltage_entity ?? "",
    climate_entity: a.climate_entity ?? "",
    floor: a.floor ?? "",
  }));
}

export function newDraft(): AircoDraft {
  return {
    id: "",
    name: "",
    energy_entity: "",
    power_entity: "",
    voltage_entity: "",
    climate_entity: "",
    floor: "",
  };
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
      climate_entity: d.climate_entity || null,
      floor: d.floor || null,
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
