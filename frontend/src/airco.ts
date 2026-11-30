// The air conditioner that may not run on the battery, in the card Now (SPEC-ui-airco §3.1, UI-A1).
import { watts } from "./format";
import { t, type Lang } from "./i18n";

export interface Excluded {
  active: boolean;
  power_w: number;
  excluded_w: number;
  mode: string | null;
  action: string | null;
  blocked_modes: string[];
  has_climate: boolean;
  seconds_since_step: number | null;
  mean_step_interval_s: number | null;
  last_step_kwh: number;
  quality: "ok" | "fading" | "starting" | "no_climate";
  /** Every air conditioner (0.8.116); the fields above are the total and airco 1. */
  items?: ExcludedItem[];
}

export interface ExcludedItem {
  id: string;
  name: string | null;
  floor: string | null;
  power_w: number;
  active: boolean;
  quality?: string;
  /** ``power`` (W meter), ``current`` (A meter) or ``counter`` (estimate). */
  power_source?: string;
}

/** Below this the air conditioner has no power yet (W). */
const NO_POWER_W = 10;

/**
 * An air conditioner that runs but has no power yet: no W or A meter and no counter step since a
 * restart. ``id`` of the consumer on Stroom; without ``items`` (older backend) only airco 1.
 */
export function aircoPending(
  ex: Excluded | null | undefined,
  id: string,
): boolean {
  if (!ex) return false;
  const item = ex.items?.find((i) => i.id === id);
  if (item)
    return (
      item.active &&
      item.power_w < NO_POWER_W &&
      (item.power_source ?? "counter") === "counter"
    );
  return (
    !ex.items?.length && id === "airco" && ex.active && ex.power_w < NO_POWER_W
  );
}

export interface AircoLine {
  text: string;
  /** The line is about a load that may use the battery (shown grey). */
  allowed: boolean;
  /** Show the label "estimate" with its explanation. */
  estimate: string | null;
  icon: "heat" | "cool" | null;
  /** With more than one: the ones running, "Woonkamer 1.200 W · Slaapkamer 380 W". */
  detail?: string | null;
  /** Running without power yet: the label "schatting volgt" (OPDRACHT-meerdere-aircos, Bjorn 30-11). */
  pending?: boolean;
}

const IDLE = new Set(["idle", "off"]);

/** Power in whole watts, "1.234 W" (Bjorn 28-11). */
function kw(w: number, locale: string): string {
  return watts(w, locale);
}

/** The line for the card Now, or null when there is nothing to say (not set up, or the airco is off). */
export function aircoLine(
  ex: Excluded | null | undefined,
  lang: Lang,
  locale: string,
): AircoLine | null {
  if (!ex) return null;
  const icon = ex.mode === "heat" ? "heat" : ex.mode === "cool" ? "cool" : null;
  const items = ex.items ?? [];
  const many = items.length > 1;
  if (ex.active) {
    let text =
      ex.power_w > 0
        ? t(lang, many ? "airco.blocked_many" : "airco.blocked", {
            kw: kw(ex.power_w, locale),
          })
        : t(
            lang,
            many ? "airco.blocked_many_unknown" : "airco.blocked_on",
          );
    if (ex.excluded_w > 0 && ex.excluded_w < ex.power_w - 50)
      text += ` ${t(lang, "airco.kept_off", { kw: kw(ex.excluded_w, locale) })}`;
    const estimate =
      ex.quality === "fading" || ex.quality === "starting"
        ? t(lang, "airco.estimate_more", {
            kwh: new Intl.NumberFormat(locale, {
              maximumFractionDigits: 2,
            }).format(ex.last_step_kwh || 0.25),
          })
        : null;
    const detail = many
      ? items
          .map((a, i) => ({ a, i }))
          .filter(({ a }) => a.active)
          .map(
            ({ a, i }) =>
              `${a.name || t(lang, "airco.nth", { n: i + 1 })} ${
                aircoPending(ex, a.id)
                  ? t(lang, "airco.on_pending")
                  : kw(a.power_w, locale)
              }`,
          )
          .join(" · ")
      : null;
    const pending = !many && ex.power_w <= 0;
    return {
      text,
      allowed: false,
      estimate: pending ? null : estimate,
      icon,
      detail,
      pending,
    };
  }
  if (
    ex.has_climate &&
    ex.mode &&
    ex.mode !== "off" &&
    ex.action &&
    !IDLE.has(ex.action)
  ) {
    return {
      text: t(lang, "airco.allowed", {
        mode: t(lang, `settings.options.${ex.mode}`).toLowerCase(),
      }),
      allowed: true,
      estimate: null,
      icon,
    };
  }
  return null;
}
