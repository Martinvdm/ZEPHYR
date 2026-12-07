/** OPDRACHT-afknijpen-meerdere-omvormers: the inverters ZEPHYR curtails at a negative export price. */

export type InverterKind = "limit" | "switch" | "export_limit";
export type InverterRole = "regulator" | "unit" | "export_limit";

export const INVERTER_KINDS: readonly InverterKind[] = [
  "limit",
  "switch",
  "export_limit",
];

/** As `settings/get` gives it (`curtail_inverters`). */
export interface InverterSetting {
  id: string;
  name: string;
  kind: InverterKind;
  entity: string;
  rated_w: number | null;
  role?: InverterRole;
}

/** One inverter being edited; ``id`` empty for a new one. */
export interface InverterDraft {
  id: string;
  name: string;
  kind: InverterKind;
  entity: string;
  /** As typed; "" = none. */
  rated: string;
}

/** On the Now card (`now.curtail.inverters`). */
export interface InverterNow {
  id: string;
  name: string | null;
  kind: InverterKind;
  role: InverterRole;
  rated_w: number | null;
  curtailed: boolean;
  percent: number | null;
  off: boolean;
}

export function toInverterDrafts(list: InverterSetting[]): InverterDraft[] {
  return list.map((i) => ({
    id: i.id,
    name: i.name ?? "",
    kind: i.kind,
    entity: i.entity ?? "",
    rated: i.rated_w ? String(Math.round(i.rated_w)) : "",
  }));
}

export function newInverter(): InverterDraft {
  return { id: "", name: "", kind: "limit", entity: "", rated: "" };
}

export function ratedOf(d: InverterDraft): number | null {
  const v = Number(d.rated.replace(",", "."));
  return d.rated.trim() && Number.isFinite(v) && v > 0 ? v : null;
}

/** The role, as the backend gives it: the largest limit with a rated power regulates. */
export function inverterRoles(list: InverterDraft[]): InverterRole[] {
  let reg = -1;
  list.forEach((d, i) => {
    const w = ratedOf(d);
    if (
      d.kind === "limit" &&
      w !== null &&
      (reg < 0 || w > (ratedOf(list[reg]) ?? 0))
    )
      reg = i;
  });
  return list.map((d, i) =>
    d.kind === "export_limit"
      ? "export_limit"
      : i === reg
        ? "regulator"
        : "unit",
  );
}

export function invertersChanged(
  a: InverterDraft[],
  b: InverterDraft[],
): boolean {
  return JSON.stringify(a) !== JSON.stringify(b);
}

/** Checks before sending; the same keys as the backend (`index.entity`, `index.rated_w`). */
export function inverterErrors(list: InverterDraft[]): Record<string, string> {
  const errors: Record<string, string> = {};
  list.forEach((d, i) => {
    const domain = d.kind === "limit" ? "number" : "switch";
    if (!d.entity) errors[`${i}.entity`] = "required";
    else if (!d.entity.startsWith(`${domain}.`))
      errors[`${i}.entity`] = `not_${domain}`;
    if (d.rated.trim() && ratedOf(d) === null)
      errors[`${i}.rated_w`] = "bad_number";
    else if (d.kind === "limit" && ratedOf(d) === null)
      errors[`${i}.rated_w`] = "required";
  });
  return errors;
}

export function inverterPayload(
  list: InverterDraft[],
): Record<string, unknown>[] {
  return list.map((d) => ({
    ...(d.id ? { id: d.id } : {}),
    name: d.name.trim(),
    kind: d.kind,
    entity: d.entity,
    rated_w: d.kind === "export_limit" ? null : ratedOf(d),
  }));
}
