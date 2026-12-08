// Screen "Instellingen" (SPEC-ui §4.4; UI-6 reading, UI-7 changing).
// Live fields save at once; sources and corrections are collected and saved together, because ZEPHYR restarts for them.
import { kindText } from "./airco";
import {
  INVERTER_KINDS,
  type InverterDraft,
  type InverterKind,
  type InverterRole,
  type InverterSetting,
  inverterErrors,
  inverterPayload,
  inverterRoles,
  invertersChanged,
  newInverter,
  toInverterDrafts,
} from "./curtail-inverters";
import { element } from "./define";
import { DAYPARTS, type AppliancesView } from "./appliances";
import { looksLikeEntity } from "./stroom";
import "./house-editor";
import type { HouseDevice, HousePicture } from "./stroom";

interface HouseDraft {
  floor: string;
  shown: boolean;
  from: string;
  until: string;
  /** Parts of the day, comma separated (a string compares simply for "changed"). */
  parts: string;
  after: boolean;
  /** The appliance's own name (OPDRACHT-naam-apparaten-wijzigen). */
  name: string;
}
import { LitElement, css, html, nothing, type TemplateResult } from "lit";
import { property, state } from "lit/decorators.js";
import { live } from "lit/directives/live.js";

import { t, type Lang } from "./i18n";
import "./set-edit";
import "./pick";
import type { PickOption } from "./pick";
import {
  byPhase,
  setLabel,
  shortSerial,
  type Phase,
  type SetInfo,
  type SetsView,
} from "./sets";
import {
  aircoName,
  draftErrors,
  draftMeterKind,
  draftsChanged,
  HEATING_LIMIT,
  COOLING_LIMIT,
  type LearnedMode,
  seasonOf,
  HVAC_MODES,
  KIND_ORDER,
  choosesModes,
  displayOrder,
  sharedMeters,
  kindDefaults,
  newDraft,
  suggestedFirst,
  toDrafts,
  toPayload,
  toggleMode,
  type AircoDraft,
  type AircoField,
  type ConsumerKind,
  type AircoSetting,
} from "./aircos-edit";
import {
  choiceLabel,
  searchChoices,
  wrongDomain,
  entityChoices,
  parseNumber,
  resolveEntity,
  sameValue,
  stepInterval,
  toggleChoice,
  type EntityChoice,
  type SetResult,
} from "./settings-edit";

export interface SourceStatus {
  state: "unset" | "missing" | "ok" | "unavailable" | "error";
  /** With ``error``: ``no_prices`` or ``supplier_all_in`` (OPDRACHT-prijsbron-all-in-dubbel). */
  reason?: string;
  /** Price sensor: the supplier's all-in sensor was replaced by a market source (``to`` null: none found). */
  replaced?: { from: string | null; to: string | null } | null;
  entities?: string[];
  interval_s?: number | null;
  price_slots?: number | null;
  mode?: string;
  action?: string | null;
  no_step?: boolean;
  step_kwh?: number | null;
  step_interval_s?: number | null;
}

type States = Record<string, { attributes?: Record<string, unknown> }>;
export type SaveSettings = (
  changes: Record<string, unknown>,
  reset: string[],
) => Promise<SetResult>;
const RESET = Symbol("reset");

export interface SettingField {
  key: string;
  kind: "number" | "bool" | "select" | "entity" | "entities";
  default: unknown;
  unit: string | null;
  min: number | null;
  max: number | null;
  step: number | string | null;
  options: string[];
  device_class: string | null;
  optional: boolean;
  reload: boolean;
  tariff: boolean;
  domain: string;
  multiple: boolean;
  value: unknown;
  modified: boolean;
  choices?: {
    value: string;
    label: string | null;
    /** Supplier: its country, whether it is well known, and the kind of contract (#359). */
    country?: string;
    popular?: boolean;
    kind?: string;
  }[];
  /** Grid area: the Belgian grid areas per region (#359). */
  grid_areas?: Record<
    string,
    { value: string; label: string; operator?: string }[]
  >;
  active?: boolean;
  in_use?: number | null;
  /** The supplier's table for this tariff field (0.8.146); null with own tariffs. */
  table?: {
    value: number | null;
    incl_vat?: boolean;
    source?: string | null;
    checked?: string | null;
    verified?: boolean;
  } | null;
  status?: SourceStatus | null;
  show_if?: { key: string; values: string[] } | null;
  /** Subtab within a long group (0.8.85). */
  section?: string | null;
  /** Empty = automatic: the value ZEPHYR then uses, and how it is built (max power, OPDRACHT-ui-setgrenzen). */
  /** What ZEPHYR uses when the field is empty (a number; for country and region a choice). */
  auto_value?: number | string | null;
  auto_parts?: number[] | null;
  /** Smallest power: "model" when every set is a measured model (MEET-W9), else "default". */
  auto_source?: "model" | "default" | null;
}

export interface SettingsGroup {
  key: string;
  fields: SettingField[];
  modified: number;
}

export interface VacationView {
  active: boolean;
  /** Switched on by hand (else: on by itself because nobody is home). */
  manual: boolean;
  auto: boolean;
  until: string | null;
  started: string | null;
  entities?: { switch: string | null; until: string | null };
}

/**
 * A field with a condition is only shown when the other field (as entered, before saving) has one
 * of the values; "*" means filled in. Hidden values are kept, not cleared.
 */
export function fieldVisible(
  f: SettingField,
  valueOf: (key: string) => unknown,
): boolean {
  if (!f.show_if) return true;
  const v = valueOf(f.show_if.key);
  if (f.show_if.values.includes("*"))
    return Array.isArray(v)
      ? v.length > 0
      : v !== null && v !== undefined && v !== "";
  return typeof v === "string" && f.show_if.values.includes(v);
}

/** Per-phase sensors: shown together in one box, only with a three-phase connection. */
export const PHASE_KEYS = [
  "p1_l1_entity",
  "p1_l2_entity",
  "p1_l3_entity",
  "p1_l1_export_entity",
  "p1_l2_export_entity",
  "p1_l3_export_entity",
] as const;

/** In the curtail box below the inverter list (OPDRACHT-afknijpen-meerdere-omvormers). */
export const CURTAIL_KEYS = ["curtail_switch_off"] as const;

/** Grid targets: one box in Nul op de meter (OPDRACHT-ui-doel-net). */
export const TARGET_KEYS = [
  "target_grid_deliver",
  "target_grid_charge",
] as const;

/** The direction of a grid power, as on the Now card: + = import, − = export. */
export function gridDirection(w: number): {
  key: "import" | "export" | "zero";
  w: number;
} {
  const r = Math.round(w);
  return r > 0
    ? { key: "import", w: r }
    : r < 0
      ? { key: "export", w: -r }
      : { key: "zero", w: 0 };
}

/** A meter slower than this is DSMR 4 or older (core/settings.py slow_p1_interval). */
export const SLOW_P1_S = 2.5;

/**
 * Grid targets only for a slow meter (1-12: DSMR below 5.0), or once one is changed so it can
 * be set back. Unknown interval (ZEPHYR not running yet) → hidden.
 */
export function targetsShown(
  intervalS: number | null | undefined,
  modified: boolean,
): boolean {
  return modified || (intervalS != null && intervalS > SLOW_P1_S);
}

/** The sets' minimum power when settings/get does not send `min_power`: below it a start still waits for it. */
export const MIN_POWER_W = 100;

/** Start threshold set but below the minimum power (0 = off, no hint). */
export function solarStartBelowMin(w: number, min = MIN_POWER_W): boolean {
  return Number.isFinite(w) && w > 0 && w < min;
}

/** Charge target above the deliver target: works, but the battery may swap more often. */
export function targetsCrossed(charge: unknown, deliver: unknown): boolean {
  const c = Number(charge);
  const d = Number(deliver);
  return (
    filled(charge) &&
    filled(deliver) &&
    Number.isFinite(c) &&
    Number.isFinite(d) &&
    c > d
  );
}

const filled = (v: unknown) => v !== null && v !== undefined && v !== "";

/** The subtabs of a group, in the order of their first field; empty when the group has none. */
/** Max charge/deliver power for all sets together (OPDRACHT-ui-setgrenzen). */
export const MAX_POWER_KEYS = [
  "max_charge_power",
  "max_deliver_power",
] as const;

/** Settings that only do something with more than one set (OPDRACHT-verdeler-opties). */
export const MULTI_SET_KEYS = [
  "preferred_set",
  "swap_kwh",
  "all_sets_active",
  "equal_power",
] as const;

/**
 * The grid guard in Bronnen → Meter (0.8.177): main fuse, margin, circuit and current/voltage per
 * phase. Not *Maximale netafname*: that one stays for everyone (1-12).
 */
export function isGridGuardKey(key: string): boolean {
  return (
    ["main_fuse", "fuse_margin", "group_fuse"].includes(key) ||
    /^p1_l[123]_(current|voltage)_entity$/.test(key)
  );
}

/**
 * Hidden with one set: the multi-set options and the grid guard, unless changed or holding a
 * sensor (`kept`), so it can still be changed or cleared (OPDRACHT-ui-netbewaking-velden-en-sensorveld §1).
 */
export function onlyWithMoreSets(
  key: string,
  sets: number,
  kept: boolean,
): boolean {
  return (
    ((MULTI_SET_KEYS as readonly string[]).includes(key) ||
      isGridGuardKey(key)) &&
    sets < 2 &&
    !kept
  );
}

/** "Equal power" or "all sets active" switched on while a preferred set is chosen: that option wins. */
export function overrulesPreferred(
  key: string,
  preferred: unknown,
  on: unknown,
): boolean {
  return (
    (key === "equal_power" || key === "all_sets_active") &&
    typeof preferred === "string" &&
    preferred !== "" &&
    on === true
  );
}

/**
 * A sensor field that holds a sensor, stored or in the draft (a field just cleared stays until
 * saved). Not the same as isModified: a chosen sensor is no deviation from a standard.
 */
export function filledEntity(f: SettingField, shown: unknown): boolean {
  if (f.kind !== "entity" && f.kind !== "entities") return false;
  const filled = (v: unknown) =>
    Array.isArray(v) ? v.length > 0 : typeof v === "string" && v !== "";
  return filled(f.value) || filled(shown);
}

/** Saldering has ended: the backend says so with `saldering_until: null` (an older backend sends nothing). */
export function salderingEnded(view: SettingsView | null | undefined): boolean {
  return !!view && "saldering_until" in view && view.saldering_until === null;
}

export function groupSections(fields: SettingField[]): string[] {
  const out: string[] = [];
  for (const f of fields)
    if (f.section && !out.includes(f.section)) out.push(f.section);
  return out;
}

/** Charging from solar (Bronnen → Zon, 1-12): these fields together in a box. */
export const SOLAR_CHARGE_KEYS = [
  "solar_start_power",
  "solar_start_window",
  "solar_stop_delay",
  "solar_min_on",
] as const;

/** The changes to save: hidden fields are left out (they are not used, so they never block saving). */
export function draftToSave(
  draft: Record<string, unknown>,
  visible: (key: string) => boolean,
): Record<string, unknown> {
  return Object.fromEntries(Object.entries(draft).filter(([k]) => visible(k)));
}

/** One price source found in HA (``zephyr/price_sources``, 0.8.135). */
export interface PriceSource {
  entity: string;
  name: string;
  integration?: string;
  kind?: string;
  readable: boolean;
  /** Only when readable: bare | vat | cents | markup | different | unknown. */
  status?: string;
  /** Only when not readable: not_supported_yet | supplier_all_in | currency. */
  reason?: string;
  resolution_minutes?: number | null;
}

export interface PriceSourcesView {
  current: string | null;
  recommended: string | null;
  candidates: PriceSource[];
}

/** The notice about a replaced supplier sensor, from the price sensor's status (for Prices and Plan). */
export function priceReplaced(
  view: { groups: { fields: SettingField[] }[] } | null | undefined,
): { from: string | null; to: string | null } | null {
  for (const g of view?.groups ?? [])
    for (const f of g.fields)
      if (f.key === "price_entity") return f.status?.replaced ?? null;
  return null;
}

/** The label of a source: text key and tone; can it be chosen? */
export function sourceLabel(c: PriceSource): {
  key: string;
  tone: "good" | "bad" | "warn" | "muted";
  pick: boolean;
} {
  if (!c.readable)
    return { key: c.reason ?? "not_supported_yet", tone: "muted", pick: false };
  switch (c.status) {
    case "bare":
      return { key: "bare", tone: "good", pick: true };
    case "vat":
    case "markup":
    case "cents":
      return { key: c.status, tone: "bad", pick: false };
    case "different":
      return { key: "different", tone: "warn", pick: true };
    default:
      return { key: "unknown", tone: "muted", pick: true };
  }
}

export interface SettingsView {
  /** OPDRACHT-tarieven-land-netgebied: the country the supplier list shows (#359). */
  tariff_country?: string;
  /** The capacity tariff of the chosen Flemish grid area, or null. */
  /** A contract without Belgian rules yet (a fixed contract in Belgium). */
  supplier_unsupported?: boolean;
  /** Core 0.12: what the tariffs miss now (``grid_area`` for Belgian prices, …). */
  tariffs_missing?: string[];
  capacity_tariff?: {
    eur_per_kw_year: number;
    /** false: the amount is excl. VAT (the Flemish tariff lists). */
    incl_vat?: boolean;
    min_kw?: number;
    from?: string;
    area?: string;
  } | null;
  /** The sets' minimum power (W), for the hint under Laden uit zon (0.8.170). */
  min_power?: number | null;
  /** End of saldering while still ahead; null once ended (then the markup within it is hidden). */
  saldering_until?: string | null;
  groups: SettingsGroup[];
  house?: HouseDevice[];
  house_picture?: HousePicture | null;
  vacation?: VacationView | null;
  /** The air conditioners not from the battery (0.8.116); absent with an older backend. */
  aircos?: AircoSetting[];
  /** The inverters ZEPHYR curtails (OPDRACHT-afknijpen-meerdere-omvormers); absent with an older backend. */
  curtail_inverters?: InverterSetting[];
  /** Weather forecast for the outdoor temperature: chosen (null = automatic) and the one in use. */
  weather?: { chosen: string | null; used: string | null } | null;
  supplier: string;
  tariffs_source: string | null;
  /** The P1 sensor reports a change only (OPDRACHT-p1-stil-in-balans §2.3, 0.8.228). */
  p1_reports_on_change_only?: boolean;
  /** With a supplier only the table counts; own amounts are kept for Eigen tarieven (OPDRACHT-eigen-tarieven-apart). */
  tariffs_own_kept?: boolean;
  can_edit: boolean;
}

/** Number with as many decimals as the step allows (at most 5), in the user's notation. */
export function formatNumber(
  value: number,
  step: number | string | null,
  locale: string,
): string {
  const digits =
    typeof step === "number" && step < 1
      ? Math.min(5, Math.max(0, Math.ceil(-Math.log10(step) - 1e-9)))
      : step === "any"
        ? 5
        : 0;
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: 0,
    maximumFractionDigits: digits,
  }).format(value);
}

/**
 * The value in the input. A tariff field that the supplier's table fills shows the amount in use
 * (greyed out), not the own value behind it (0.8.74).
 */
export function controlValue(f: SettingField, shown: unknown): unknown {
  // An empty tariff field follows the table: show the amount ZEPHYR uses (1-12).
  if (
    f.tariff &&
    (shown === null || shown === undefined || shown === "") &&
    f.in_use !== undefined &&
    f.in_use !== null
  )
    return f.in_use;
  return shown;
}

/** The tariff field shows the table's amount, not an own one. */
export function fromTable(f: SettingField, shown: unknown): boolean {
  return (
    Boolean(f.tariff && f.table) &&
    (shown === null || shown === undefined || shown === "") &&
    f.in_use !== undefined &&
    f.in_use !== null
  );
}

@element("zephyr-settings")
export class ZephyrSettings extends LitElement {
  @property({ attribute: false }) view?: SettingsView;
  @property({ attribute: false }) uiLang: Lang = "en";
  @property() locale = "en";
  @property({ attribute: false }) friendlyName: (
    entityId: string,
  ) => string | undefined = () => undefined;
  @property({ attribute: false }) states?: States;
  /** Entity → integration (HA's entity registry), for the forecast suggestions. */
  @property({ attribute: false }) platforms?: Record<string, string>;
  @property({ attribute: false }) save?: SaveSettings;

  @state() private group = 0;
  /** Open this group once (set from a link elsewhere in the panel). */
  @property({ attribute: false }) openGroup: string | null = null;
  /** The sets, for the block *Sets* in Accu en grenzen (OPDRACHT-ui-sets-naam-fase §2). */
  @property({ attribute: false }) sets?: SetsView;
  @property({ attribute: false }) saveSets?: (
    sets: { id: string; name: string | null; phase: Phase | null }[],
  ) => Promise<void>;
  @property({ attribute: false }) reloadSets?: () => Promise<void>;
  /** Finds the price sources in HA (can take a few seconds). */
  @property({ attribute: false })
  loadPriceSources?: () => Promise<PriceSourcesView>;
  @state() private sources: PriceSourcesView | null | "loading" | "error" =
    null;
  @state() private otherSource = false;
  /** The list is open: no choice yet, the choice is not bare, or the user wants to change it. */
  @state() private sourcesOpen = false;
  @state() private sourcePicked = false;
  @state() private editingSet: string | null = null;
  private openedFor: string | null = null;

  private applyOpenGroup(changed: Map<string, unknown>): void {
    if (
      (changed.has("openGroup") || changed.has("view")) &&
      this.openGroup &&
      this.view &&
      this.openedFor !== this.openGroup
    ) {
      // "group" or "group:section" (a link to a subtab, e.g. planner:curtail).
      const [key, section] = this.openGroup.split(":");
      const i = this.view.groups.findIndex((g) => g.key === key);
      if (i >= 0) {
        this.group = i;
        if (section) this.sectionOf = { ...this.sectionOf, [key]: section };
        this.openedFor = this.openGroup;
      }
    }
  }
  @state() private tip: string | null = null;
  /** Chosen subtab per group (kept while switching groups). */
  @state() private sectionOf: Record<string, string> = {};
  /** Unsaved changes of fields that need a restart (value, or RESET for the standard value). */
  @state() private draft: Record<string, unknown> = {};
  /** The supplier the tariffs were taken over from when switching to Eigen tarieven by typing. */
  @state() private switchedFrom: string | null = null;
  @state() private errors: Record<string, string> = {};
  @state() private busy = false;
  @state() private saved: string | null = null;
  @state() private restarting = false;
  private savedTimer?: number;

  protected override willUpdate(changed: Map<string, unknown>): void {
    // A fresh view after a restart: the drafts are saved, the note can go.
    if (changed.has("view") && changed.get("view") !== undefined) {
      this.restarting = false;
      this.aircoNote = null;
    }
    this.applyOpenGroup(changed);
  }

  /** ZEPHYR restarts: nothing to edit until the fresh settings are there (no draft on old values). */
  @property({ type: Boolean }) reloading = false;

  private get editable(): boolean {
    return Boolean(this.view?.can_edit && this.save && !this.reloading);
  }

  private shown(f: SettingField): unknown {
    // Country and region: without a stored choice, the one ZEPHYR takes (auto_value), so the
    // Belgian fields and the chosen button follow it (OPDRACHT-instellingen-eigen-waarde §2).
    if (!(f.key in this.draft))
      return (
        f.value ??
        (f.key === "tariff_country" || f.key === "tariff_region"
          ? (f.auto_value ?? null)
          : f.value)
      );
    const v = this.draft[f.key];
    return v === RESET ? f.default : v;
  }

  private isModified(f: SettingField): boolean {
    // A chosen entity is a choice, not a change from a standard: no dot, no "standard: empty".
    if (f.kind === "entity" || f.kind === "entities") return false;
    if (!(f.key in this.draft)) return f.modified;
    const v = this.draft[f.key];
    return (
      v !== RESET &&
      !sameValue(v, f.default) &&
      !(f.optional && (v === null || v === ""))
    );
  }

  /** A supplier from the table is chosen (not own, not a fixed contract). */
  private tableSupplier(): boolean {
    const s = this.supplier();
    return s !== "own" && s !== "fixed";
  }

  /** The table knows this amount for the chosen supplier: then it counts, not an own amount. */
  private tableKnows(f: SettingField): boolean {
    return (
      Boolean(this.view?.tariffs_own_kept) &&
      f.tariff &&
      this.tableSupplier() &&
      this.supplier() === this.view?.supplier &&
      f.table?.value !== null &&
      f.table?.value !== undefined
    );
  }

  /** The value behind a tariff field: with a supplier the kept own amount does not show (it does not count). */
  private shownTariff(f: SettingField): unknown {
    return this.tableKnows(f) && !(f.key in this.draft) ? null : this.shown(f);
  }

  /**
   * An own amount where the table has one: switch to Eigen tarieven, with the supplier's amounts
   * in the fields without an own amount, plus this one (02-12).
   */
  private toOwnTariffs(f: SettingField, value: unknown): boolean {
    if (!this.tableKnows(f) || sameValue(value, f.in_use)) return false;
    const name =
      this.fieldByKey("tariff_supplier")?.choices?.find(
        (c) => c.value === this.view?.supplier,
      )?.label ??
      this.view?.supplier ??
      "";
    const draft: Record<string, unknown> = {
      ...this.draft,
      tariff_supplier: "own",
    };
    for (const g of this.view?.groups.flatMap((x) => x.fields) ?? []) {
      if (!g.tariff || g.key === f.key || !this.tableKnows(g)) continue;
      const own = g.value;
      if ((own === null || own === undefined || own === "") && g.in_use != null)
        draft[g.key] = g.in_use;
    }
    draft[f.key] = value;
    this.draft = draft;
    this.switchedFrom = name;
    return true;
  }

  private change(f: SettingField, value: unknown): void {
    if (f.tariff && this.toOwnTariffs(f, value)) return;
    if (f.key === "tariff_supplier") this.switchedFrom = null;
    const { [f.key]: _old, ...errors } = this.errors;
    this.errors = errors;
    if (f.reload) {
      const { [f.key]: _prev, ...rest } = this.draft;
      this.draft = sameValue(value, f.value)
        ? rest
        : { ...rest, [f.key]: value };
      return;
    }
    if (sameValue(value, f.value)) return;
    void this.send({ [f.key]: value }, [], f.key);
  }

  private reset(f: SettingField): void {
    if (f.reload) {
      this.draft = { ...this.draft, [f.key]: RESET };
      return;
    }
    void this.send({}, [f.key], f.key);
  }

  /** An error on another subtab: open that subtab, so the message is seen. */
  private showErrorSection(keys: string[]): void {
    for (const key of keys) {
      const f = this.fieldByKey(key);
      const g = this.view?.groups.find((x) =>
        x.fields.some((y) => y.key === key),
      );
      if (f?.section && g) {
        this.sectionOf = { ...this.sectionOf, [g.key]: f.section };
        return;
      }
    }
  }

  private localError(f: SettingField, code: string): void {
    this.errors = { ...this.errors, [f.key]: code };
    this.requestUpdate();
  }

  private async send(
    changes: Record<string, unknown>,
    reset: string[],
    key: string | null,
  ): Promise<boolean> {
    if (!this.save || this.busy) return false;
    this.busy = true;
    try {
      const result = await this.save(changes, reset);
      if (!result.ok) {
        this.errors = {
          ...this.errors,
          ...(result.errors ?? { base: "failed" }),
        };
        this.showErrorSection(Object.keys(result.errors ?? {}));
        return false;
      }
      if (key) {
        this.saved = key;
        window.clearTimeout(this.savedTimer);
        this.savedTimer = window.setTimeout(() => (this.saved = null), 2500);
      }
      return true;
    } catch {
      this.errors = { ...this.errors, [key ?? "base"]: "failed" };
      return false;
    } finally {
      this.busy = false;
    }
  }

  private async saveDraft(): Promise<void> {
    const changes: Record<string, unknown> = {};
    const reset: string[] = [];
    const visible = (key: string) => {
      const f = this.fieldByKey(key);
      return !f || this.visible(f);
    };
    for (const [key, value] of Object.entries(
      draftToSave(this.draft, visible),
    )) {
      if (value === RESET) reset.push(key);
      else changes[key] = value;
    }
    const { base: _base, ...errors } = this.errors;
    this.errors = errors;
    if (await this.send(changes, reset, null)) {
      this.draft = {};
      this.switchedFrom = null;
      this.restarting = true;
    } else if (!this.errors.base) {
      // A field was refused: say so in the bar too, the message at the field is easy to miss.
      this.errors = { ...this.errors, base: "draft_refused" };
    }
  }

  private cancelDraft(): void {
    this.draft = {};
    this.switchedFrom = null;
    this.errors = {};
  }

  private tr(
    key: string,
    params: Record<string, string | number> = {},
  ): string {
    return t(this.uiLang, key, params);
  }

  private label(key: string): string {
    return this.tr(`settings.fields.${key}.label`);
  }

  protected override render(): TemplateResult {
    const view = this.view;
    if (!view)
      return html`<div class="card skeleton" aria-hidden="true"></div>`;
    const index = Math.min(this.group, view.groups.length - 1);
    const current = view.groups[index];
    return html`<div class="layout">
      <nav class="card groups" aria-label=${this.tr("settings.title")}>
        ${view.groups.map(
          (g, i) =>
            html`<button
              type="button"
              class=${i === index ? "on" : ""}
              aria-current=${i === index ? "true" : "false"}
              @click=${() => {
                this.group = i;
                this.tip = null;
              }}
            >
              <span>${this.tr(`settings.groups.${g.key}`)}</span>
              ${this.groupSub(g)}
            </button>`,
        )}
      </nav>
      <section class="card fields" aria-labelledby="group-title">
        <div class="head">
          <h2 id="group-title">${this.tr(`settings.groups.${current.key}`)}</h2>
        </div>
        ${view.can_edit ? nothing : html`<p class="note">${this.tr("settings.readonly")}</p>`}
        ${this.restarting || this.reloading ? html`<p class="note" role="status">${this.tr("settings.restarting")}</p>` : nothing}
        ${current.fields.some((f) => f.reload) ? html`<p class="muted">${this.tr("settings.reload_note")}</p>` : nothing}
        ${
          current.key === "tariffs" && this.supplier() !== "own"
            ? html`<p class="muted">
                ${
                  this.supplier() === "fixed"
                    ? this.tr("settings.fixed_note")
                    : this.tr(
                        view.tariffs_own_kept
                          ? "settings.supplier_note_kept"
                          : "settings.supplier_note",
                        {
                          source: view.tariffs_source ?? "–",
                        },
                      )
                }
              </p>`
            : nothing
        }
        ${
          current.key === "tariffs" &&
          this.switchedFrom !== null &&
          this.supplier() === "own"
            ? html`<p class="note" role="status">
                ${this.tr("settings.switched_own", { supplier: this.switchedFrom })}
              </p>`
            : nothing
        }
        ${current.key === "vacation" && view.vacation ? this.renderVacation(view.vacation, view.can_edit) : nothing}
        ${
          current.key === "house"
            ? html`<zephyr-house-editor
                .picture=${view.house_picture ?? null}
                .canEdit=${view.can_edit}
                .uiLang=${this.uiLang}
                .call=${this.houseCall}
                .sign=${this.sign}
                .base=${this.base}
                .changed=${this.reload}
              ></zephyr-house-editor>`
            : nothing
        }
        ${current.key === "house" ? this.renderHouse(view.house ?? [], view.can_edit) : nothing}
        ${current.key === "corrections" && view.aircos ? this.renderAircos(view.can_edit) : nothing}
        ${current.key === "battery" && this.sets?.sets.length ? this.renderSets(this.sets.sets, view.can_edit) : nothing}
        ${this.renderSections(current)}
        <ul>
          ${this.renderFields(this.sectionFields(current))}
        </ul>
        ${this.renderBar()}
      </section>
    </div>`;
  }

  private activeSection(g: SettingsGroup): string | null {
    const all = groupSections(g.fields);
    if (!all.length) return null;
    const chosen = this.sectionOf[g.key];
    return chosen && all.includes(chosen) ? chosen : all[0];
  }

  private sectionFields(g: SettingsGroup): SettingField[] {
    const active = this.activeSection(g);
    return active ? g.fields.filter((f) => f.section === active) : g.fields;
  }

  /** Under the group name in the menu: its subtabs, or a short line from the translations. */
  private groupSub(g: SettingsGroup): TemplateResult | typeof nothing {
    const sections = groupSections(g.fields);
    const text = sections.length
      ? sections
          .map((s) => this.tr(`settings.sections.${s}`).toLowerCase())
          .join(" · ")
      : this.tr(`settings.group_sub.${g.key}`);
    return text && text !== `settings.group_sub.${g.key}`
      ? html`<small>${text}</small>`
      : nothing;
  }

  private renderSections(g: SettingsGroup): TemplateResult | typeof nothing {
    const sections = groupSections(g.fields);
    if (sections.length < 2) return nothing;
    const active = this.activeSection(g);
    return html`<div
      class="subtabs"
      role="tablist"
      aria-label=${this.tr(`settings.groups.${g.key}`)}
    >
      ${sections.map((s) => {
        return html`<button
          type="button"
          role="tab"
          aria-selected=${s === active ? "true" : "false"}
          class=${s === active ? "on" : ""}
          @click=${() => {
            this.sectionOf = { ...this.sectionOf, [g.key]: s };
            this.tip = null;
          }}
        >
          ${this.tr(`settings.sections.${s}`)}
        </button>`;
      })}
    </div>`;
  }

  /** For the own house picture: a websocket call, a signed URL, and loading the settings again. */
  @property({ attribute: false }) houseCall?: (
    msg: Record<string, unknown>,
  ) => Promise<unknown>;
  @property({ attribute: false }) sign?: (path: string) => Promise<string>;
  @property({ attribute: false }) reload?: () => Promise<void>;
  /** URL of the panel's files (the house pictures for the choice). */
  @property() base = "";
  @property({ attribute: false }) saveHouse?: (
    floors: Record<string, string>,
    hidden: string[],
  ) => Promise<void>;
  @state() private houseDraft: Record<string, HouseDraft> | null = null;
  @property({ attribute: false }) appliances?: AppliancesView;
  @property({ attribute: false }) removeAppliance?: (
    id: string,
  ) => Promise<void>;
  /** Appliances whose name is being edited (✎ clicked). */
  @state() private nameEditing = new Set<string>();
  /** The appliance whose removal waits for a confirmation. */
  @state() private confirmRemove: string | null = null;
  @property({ attribute: false }) saveAppliances?: (
    updates: Record<string, unknown>[],
  ) => Promise<void>;

  private renderHouse(
    devices: HouseDevice[],
    canEdit: boolean,
  ): TemplateResult {
    if (!devices.length)
      return html`<p class="muted">${this.tr("stroom.devices_hint")}</p>`;
    const appl = new Map(
      (this.appliances?.appliances ?? []).map((x) => [x.id, x]),
    );
    const hm = (v: string | null | undefined): string => (v ?? "").slice(0, 5);
    const initial = (d: HouseDevice): HouseDraft => {
      const x = appl.get(d.id);
      return {
        floor: d.floor,
        shown: d.shown,
        from: hm(x?.window.from),
        until: hm(x?.window.until),
        parts: DAYPARTS.filter((p) => x?.parts?.includes(p)).join(","),
        after: !!x?.after_washer,
        // A name that is an entity id starts as its friendly name: one tap on Save names it.
        name: x
          ? looksLikeEntity(x.name)
            ? (this.friendlyName(x.name) ?? x.name)
            : x.name
          : "",
      };
    };
    const draft: Record<string, HouseDraft> =
      this.houseDraft ??
      Object.fromEntries(devices.map((d) => [d.id, initial(d)]));
    const set = (id: string, patch: Partial<HouseDraft>) => {
      this.houseDraft = { ...draft, [id]: { ...draft[id], ...patch } };
    };
    const diff = (d: HouseDevice, k: keyof HouseDraft) =>
      draft[d.id][k] !== initial(d)[k];
    // A name that was an entity id counts as changed: saving gives it the shown name.
    const nameChanged = (d: HouseDevice) => {
      const x = appl.get(d.id);
      return !!x && draft[d.id].name.trim() !== x.name;
    };
    const nameError = (d: HouseDevice): string | null => {
      if (!appl.has(d.id) || !nameChanged(d)) return null;
      const n = draft[d.id].name.trim();
      if (!n) return "settings.appl_name_empty";
      if (n.length > 40) return "settings.appl_name_long";
      if (
        devices.some(
          (o) =>
            o.id !== d.id &&
            appl.has(o.id) &&
            draft[o.id].name.trim().toLowerCase() === n.toLowerCase(),
        )
      )
        return "settings.appl_name_taken";
      return null;
    };
    const invalid = devices.some((d) => nameError(d));
    const changed = devices.some((d) =>
      (Object.keys(draft[d.id]) as (keyof HouseDraft)[]).some((k) =>
        diff(d, k),
      ),
    );
    // The alternative house has no attic: what is there shows on the 1st floor (the choice stays).
    const pic = this.view?.house_picture;
    const twoStoreys = !pic?.custom && pic?.style === "alt";
    // The scheme has no floors: the choice is kept for when a house is picked again.
    const scheme = !pic?.custom && pic?.style === "schema";
    const floors = twoStoreys
      ? ["first", "ground", "shed", "outside"]
      : ["attic", "first", "ground", "shed", "outside"];
    const shownAs = (f: string) => (twoStoreys && f === "attic" ? "first" : f);
    const save = async () => {
      const updates = devices
        .filter(
          (d) =>
            appl.has(d.id) &&
            (diff(d, "parts") || diff(d, "after") || nameChanged(d)),
        )
        .map((d) => ({
          id: d.id,
          ...(nameChanged(d) ? { name: draft[d.id].name.trim() } : {}),
          parts: draft[d.id].parts.split(",").filter(Boolean),
          ...(appl.get(d.id)?.kind.startsWith("dryer")
            ? { after_washer: draft[d.id].after }
            : {}),
        }));
      if (devices.some((d) => diff(d, "floor") || diff(d, "shown")))
        await this.saveHouse?.(
          Object.fromEntries(devices.map((d) => [d.id, draft[d.id].floor])),
          devices.filter((d) => !draft[d.id].shown).map((d) => d.id),
        );
      if (updates.length) await this.saveAppliances?.(updates);
      this.houseDraft = null;
      this.nameEditing = new Set();
    };
    return html`<div class="applintro">
        <p class="muted">${this.tr("settings.appl_which")}</p>
        ${
          canEdit
            ? html`<button
                type="button"
                class="ghost"
                @click=${() => {
                  history.pushState(
                    null,
                    "",
                    "/config/integrations/integration/zephyr",
                  );
                  window.dispatchEvent(new CustomEvent("location-changed"));
                }}
              >
                + ${this.tr("settings.appl_add")}
              </button>`
            : nothing
        }
      </div>
      <p class="muted">${this.tr("settings.house_note")}</p>
      <ul class="house">
        ${devices.map((d) => {
          const x = appl.get(d.id);
          const dr = draft[d.id];
          return html`<li>
            <div class="hname">
              ${
                x &&
                !this.nameEditing.has(d.id) &&
                !looksLikeEntity(x.name) &&
                !nameError(d)
                  ? html`<span class="nameline"
                      ><b>${dr.name}</b>${
                        canEdit
                          ? html`<button
                              type="button"
                              class="pen"
                              title=${this.tr("stroom.rename")}
                              aria-label=${this.tr("stroom.rename")}
                              @click=${async () => {
                                this.nameEditing = new Set([
                                  ...this.nameEditing,
                                  d.id,
                                ]);
                                await this.updateComplete;
                                this.renderRoot
                                  .querySelector<HTMLInputElement>(
                                    `#name-${d.id}`,
                                  )
                                  ?.focus();
                              }}
                            >
                              ✎
                            </button>`
                          : nothing
                      }</span
                    >`
                  : x
                    ? html`<input
                          class="nameinput"
                          id=${`name-${d.id}`}
                          type="text"
                          maxlength="40"
                          aria-label=${this.tr("settings.appl_name")}
                          .value=${dr.name}
                          ?disabled=${!canEdit}
                          @input=${(e: Event) => set(d.id, { name: (e.target as HTMLInputElement).value })}
                        />${
                          looksLikeEntity(x.name)
                            ? html`<small class="warn"
                                >${this.tr("settings.appl_name_hint", { id: x.name })}</small
                              >`
                            : nothing
                        }${
                          nameError(d)
                            ? html`<small class="error" role="alert"
                                >${this.tr(nameError(d)!)}</small
                              >`
                            : nothing
                        }`
                    : html`<b>${d.name ?? this.tr(`stroom.kind_${d.kind}`)}</b>`
              }
              <small
                >${
                  x
                    ? x.profile === "learned"
                      ? this.tr("settings.appl_learned", { n: x.runs_seen })
                      : this.tr("settings.appl_default")
                    : this.tr("settings.appl_airco")
                }</small
              >
              ${
                x && canEdit
                  ? this.confirmRemove === d.id
                    ? html`<span class="confirm" role="alert"
                        >${this.tr("settings.appl_remove_ask")}
                        <button
                          type="button"
                          class="link danger"
                          @click=${async () => {
                            this.confirmRemove = null;
                            await this.removeAppliance?.(d.id);
                          }}
                        >
                          ${this.tr("settings.appl_remove")}
                        </button>
                        <button
                          type="button"
                          class="link"
                          @click=${() => (this.confirmRemove = null)}
                        >
                          ${this.tr("settings.cancel")}
                        </button></span
                      >`
                    : html`<button
                        type="button"
                        class="link small"
                        @click=${() => (this.confirmRemove = d.id)}
                      >
                        ${this.tr("settings.appl_remove")}
                      </button>`
                  : nothing
              }
              ${x?.base_load ? html`<small class="note">${this.tr("settings.appl_base_load")}</small>` : nothing}
            </div>
            <div class="hfields">
              ${
                x
                  ? html`<div
                      class="parts"
                      role="group"
                      aria-label=${this.tr("settings.appl_parts")}
                    >
                      ${DAYPARTS.map((p) => {
                        const on = dr.parts.split(",").includes(p);
                        const toggle = () => {
                          const next = DAYPARTS.filter((q) =>
                            q === p ? !on : dr.parts.split(",").includes(q),
                          );
                          if (next.length) set(d.id, { parts: next.join(",") }); // at least one stays
                        };
                        return html`<button
                          type="button"
                          class="part ${on ? "on" : ""}"
                          aria-pressed=${on ? "true" : "false"}
                          title=${this.tr(`settings.part_hours.${p}`)}
                          ?disabled=${!canEdit}
                          @click=${toggle}
                        >
                          ${this.tr(`settings.parts.${p}`)}
                        </button>`;
                      })}
                    </div>`
                  : nothing
              }
              ${
                scheme
                  ? html`<span class="muted small floorkept"
                      >${this.tr("settings.house_floor")}:
                      ${dr.floor ? this.tr(`settings.floors.${shownAs(dr.floor)}`) : "–"}<br />${this.tr("settings.house_floor_scheme")}</span
                    >`
                  : html`<label
                      title=${d.kind === "airco" && this.view?.aircos ? this.tr("aircos.floor_there") : ""}
                      >${this.tr("settings.house_floor")}<select
                        .value=${shownAs(dr.floor)}
                        ?disabled=${!canEdit || (d.kind === "airco" && Boolean(this.view?.aircos))}
                        @change=${(e: Event) => set(d.id, { floor: (e.target as HTMLSelectElement).value })}
                      >
                        ${floors.map((f) => html`<option value=${f} ?selected=${f === shownAs(dr.floor)}>${this.tr(`settings.floors.${f}`)}</option>`)}
                      </select></label
                    >`
              }
              <label class="check"
                ><input
                  type="checkbox"
                  .checked=${dr.shown}
                  ?disabled=${!canEdit}
                  @change=${(e: Event) => set(d.id, { shown: (e.target as HTMLInputElement).checked })}
                />${this.tr("settings.appl_shown")}</label
              >
              ${
                x?.kind.startsWith("dryer")
                  ? html`<label class="check wide"
                      ><input
                        type="checkbox"
                        .checked=${dr.after}
                        ?disabled=${!canEdit}
                        @change=${(e: Event) => set(d.id, { after: (e.target as HTMLInputElement).checked })}
                      /><span
                        ><b>${this.tr("settings.appl_after")}</b> —
                        ${this.tr("settings.appl_after_help")}</span
                      ></label
                    >`
                  : nothing
              }
            </div>
          </li>`;
        })}
      </ul>
      ${
        changed && canEdit
          ? html`<div class="vacrow">
              <button
                type="button"
                class="primary"
                ?disabled=${invalid}
                @click=${() => void save()}
              >
                ${this.tr("settings.save")}
              </button>
              <button
                type="button"
                class="ghost"
                @click=${() => {
                  this.houseDraft = null;
                  this.nameEditing = new Set();
                }}
              >
                ${this.tr("settings.discard")}
              </button>
            </div>`
          : nothing
      }`;
  }

  @property({ attribute: false }) setVacation?: (
    on: boolean,
    until: string | null,
  ) => Promise<void>;
  @state() private vacUntil: string | null = null;

  @state() private aircoDraft: AircoDraft[] | null = null;
  @state() private aircoBusy = false;
  @state() private aircoErrors: Record<string, string> = {};
  @state() private aircoNote: string | null = null;
  /** Weather entity being edited; null = unchanged, "" = automatic. */
  @state() private weatherDraft: string | null = null;

  private aircoList(): AircoDraft[] {
    return this.aircoDraft ?? toDrafts(this.view?.aircos ?? []);
  }

  private setAirco(i: number, patch: Partial<AircoDraft>): void {
    const list = this.aircoList().map((d, j) =>
      j === i ? { ...d, ...patch } : d,
    );
    this.aircoDraft = list;
    const keys = Object.keys(patch).map((k) => `${i}.${k}`);
    this.aircoErrors = Object.fromEntries(
      Object.entries(this.aircoErrors).filter(([k]) => !keys.includes(k)),
    );
    this.aircoNote = null;
  }

  private aircoField(i: number, key: AircoField): SettingField {
    return {
      key: `airco.${i}.${key}`,
      kind: "entity",
      default: null,
      unit: null,
      min: null,
      max: null,
      step: null,
      options: [],
      device_class:
        key === "energy_entity"
          ? "energy"
          : key === "power_entity"
            ? "power|current"
            : key === "voltage_entity"
              ? "voltage"
              : key === "outdoor_entity"
                ? "temperature"
                : null,
      optional: key !== "energy_entity",
      reload: true,
      tariff: false,
      domain: key === "climate_entity" ? "climate" : "sensor",
      multiple: false,
      value: null,
      modified: false,
    };
  }

  private aircoEntity(
    i: number,
    key: AircoField,
    canEdit: boolean,
  ): TemplateResult {
    const d = this.aircoList()[i];
    const f = this.aircoField(i, key);
    const value = d[key];
    const id = `a-${i}-${key}`;
    const current = value
      ? (this.choices(f).find((c) => c.id === value) ?? {
          id: value,
          name: this.friendlyName(value) ?? value,
        })
      : null;
    const err = this.aircoErrors[`${i}.${key}`] ?? this.errors[f.key];
    return html`<label for=${id}>${this.tr(`aircos.${key}`)}</label>
      <div class="afield">
        <span class="entityrow">
          ${this.picker(
            f,
            id,
            current ? choiceLabel(current) : "",
            !canEdit || this.aircoBusy,
            (entityId, raw) => {
              this.errors = Object.fromEntries(
                Object.entries(this.errors).filter(([k]) => k !== f.key),
              );
              if (entityId) this.setAirco(i, { [key]: entityId });
              else if (!raw.trim()) this.setAirco(i, { [key]: "" });
              else this.localError(f, "entity_missing");
            },
          )}
          ${
            value && key !== "energy_entity" && canEdit
              ? html`<button
                  type="button"
                  class="clear"
                  aria-label=${this.tr("settings.clear")}
                  @click=${() => this.setAirco(i, { [key]: "" })}
                >
                  ×
                </button>`
              : nothing
          }
        </span>
        ${err ? html`<span class="error" role="alert">${this.tr(`aircos.errors.${err}`)}</span>` : nothing}
        ${key === "power_entity" ? this.aircoMeterHint(i) : nothing}
        ${key === "outdoor_entity" && !value ? html`<span class="hint">${this.tr("aircos.outdoor_hint")}</span>` : nothing}
      </div>`;
  }

  private shared: { mates: number[]; counterDiffers: boolean }[] = [];
  private sharedNames: (j: number) => string = () => "";

  /** "Shares the meter with …": one meter for more units (e.g. a Shelly for two indoor units). */
  private renderSharedMeter(
    i: number,
    canEdit: boolean,
  ): TemplateResult | typeof nothing {
    const info = this.shared[i];
    if (!info?.mates.length) return this.renderOutdoorUnit(i);
    const names = info.mates.map((j) => this.sharedNames(j)).join(", ");
    if (info.counterDiffers) {
      const j = info.mates.find(
        (k) =>
          this.aircoList()[k].energy_entity !==
          this.aircoList()[i].energy_entity,
      )!;
      return html`<span></span>
        <div class="afield">
          <p class="snote warn" role="alert">
            ${this.tr("aircos.shared_differs", { names })}
          </p>
          ${
            canEdit
              ? html`<button
                  type="button"
                  class="link small"
                  @click=${() =>
                    this.setAirco(i, {
                      energy_entity: this.aircoList()[j].energy_entity,
                    })}
                >
                  ${this.tr("aircos.shared_take", { name: this.sharedNames(j) })}
                </button>`
              : nothing
          }
        </div>`;
    }
    return html`<span></span>
      <div class="afield">
        <p class="snote">${this.tr("aircos.shared_ok", { names })}</p>
      </div>`;
  }

  /** OPDRACHT-airco-buitenunit-stroom: the power meter reports one outdoor unit with others. */
  private renderOutdoorUnit(i: number): TemplateResult | typeof nothing {
    const d = this.aircoList()[i];
    const ids =
      this.view?.aircos?.find((a) => a.id === d.id)?.power_shared_with ?? [];
    if (!ids.length) return nothing;
    const names = this.aircoList()
      .filter((x) => ids.includes(x.id))
      .map((x) => x.name || x.id)
      .join(", ");
    return html`<span></span>
      <div class="afield">
        <p class="snote">${this.tr("aircos.outdoor_ok", { names })}</p>
      </div>`;
  }

  /** More counters for one consumer (a heat pump often has several); added up for learning. */
  private renderExtraCounters(
    i: number,
    canEdit: boolean,
  ): TemplateResult | typeof nothing {
    const d = this.aircoList()[i];
    if (d.kind === "airco" && !d.extra_energy.length) return nothing;
    const f = this.aircoField(i, "energy_entity");
    return html`${d.extra_energy.map((value, n) => {
      const id = `a-${i}-extra-${n}`;
      const field = { ...f, key: `airco.${i}.extra.${n}`, optional: true };
      const current = value
        ? (this.choices(field).find((c) => c.id === value) ?? {
            id: value,
            name: this.friendlyName(value) ?? value,
          })
        : null;
      const err = this.aircoErrors[`${i}.energy_entities.${n + 1}`];
      const set = (v: string) =>
        this.setAirco(i, {
          extra_energy: d.extra_energy.map((x, k) => (k === n ? v : x)),
        });
      return html`<label for=${id}
          >${this.tr("aircos.extra_counter", { n: n + 2 })}</label
        >
        <div class="afield">
          <span class="entityrow">
            ${this.picker(
              field,
              id,
              current ? choiceLabel(current) : "",
              !canEdit || this.aircoBusy,
              (entityId, raw) => {
                if (entityId) set(entityId);
                else if (!raw.trim()) set("");
                else this.localError(field, "entity_missing");
              },
            )}
            ${
              canEdit
                ? html`<button
                    type="button"
                    class="clear"
                    aria-label=${this.tr("settings.clear")}
                    @click=${() =>
                      this.setAirco(i, {
                        extra_energy: d.extra_energy.filter((_, k) => k !== n),
                      })}
                  >
                    ×
                  </button>`
                : nothing
            }
          </span>
          ${err ? html`<span class="error" role="alert">${this.tr(`aircos.errors.${err}`)}</span>` : nothing}
        </div>`;
    })}
    ${
      canEdit && d.kind !== "airco"
        ? html`<span></span>
            <div class="afield">
              <button
                type="button"
                class="link addcounter"
                ?disabled=${this.aircoBusy}
                @click=${() =>
                  this.setAirco(i, { extra_energy: [...d.extra_energy, ""] })}
              >
                + ${this.tr("aircos.add_counter")}
              </button>
            </div>`
        : nothing
    }`;
  }

  /** OPDRACHT-airco-standen: per airco the modes in which it stays off the battery; none is allowed. */
  private renderAircoModes(
    i: number,
    d: AircoDraft,
    canEdit: boolean,
  ): TemplateResult {
    return html`<span class="alabel" id=${`a-${i}-modes`}
        >${this.tr("aircos.modes_label")}</span
      >
      <div class="afield">
        <div class="chips" role="group" aria-labelledby=${`a-${i}-modes`}>
          ${HVAC_MODES.map((m) => {
            const on = d.excluded_modes.includes(m);
            return html`<button
              type="button"
              class=${on ? "chip on" : "chip"}
              aria-pressed=${on ? "true" : "false"}
              ?disabled=${!canEdit || this.aircoBusy}
              @click=${() => this.setAirco(i, toggleMode(d, m))}
            >
              ${this.tr(`settings.options.${m}`)}
            </button>`;
          })}
        </div>
        <span class="hint"
          >${this.tr(d.excluded_modes.length ? "aircos.modes_on" : "aircos.modes_none")}</span
        >
      </div>`;
  }

  /** *Op buitentemperatuur* with heating limit, outdoor sensor and what was learned (OPDRACHT-verbruikers-temperatuur). */
  private renderAircoTemp(i: number, canEdit: boolean): TemplateResult {
    const d = this.aircoList()[i];
    const id = `a-${i}-temperature`;
    const err = this.aircoErrors[`${i}.heating_limit_c`];
    return html`<label for=${id}>${this.tr("aircos.temperature")}</label>
      <div class="afield">
        <button
          id=${id}
          type="button"
          role="switch"
          class="switch"
          aria-checked=${d.temperature ? "true" : "false"}
          ?disabled=${!canEdit || this.aircoBusy}
          @click=${() => this.setAirco(i, { temperature: !d.temperature })}
        >
          <span></span>
        </button>
        ${d.temperature ? nothing : html`<span class="hint">${this.tr("aircos.temperature_hint")}</span>`}
      </div>
      ${
        d.temperature
          ? html`<div class="tbox">
              <div class="agrid">
                <label for=${`a-${i}-limit`}
                  >${this.tr("aircos.heating_limit")}</label
                >
                <div class="afield">
                  <span class="num">
                    <input
                      id=${`a-${i}-limit`}
                      type="text"
                      inputmode="decimal"
                      placeholder=${String(HEATING_LIMIT.default)}
                      .value=${live(d.heating_limit_c)}
                      ?disabled=${!canEdit || this.aircoBusy}
                      @input=${(e: Event) =>
                        this.setAirco(i, {
                          heating_limit_c: (e.target as HTMLInputElement).value,
                        })}
                    />
                    <span class="unit">°C</span>
                  </span>
                  ${
                    err
                      ? html`<span class="error" role="alert"
                          >${this.tr(`aircos.errors.${err}`, { min: HEATING_LIMIT.min, max: HEATING_LIMIT.max })}</span
                        >`
                      : html`<span class="hint"
                          >${this.tr("aircos.heating_limit_hint")}</span
                        >`
                  }
                </div>
                ${this.renderCoolingLimit(i, canEdit)}
                ${this.aircoEntity(i, "outdoor_entity", canEdit)}
              </div>
              ${this.renderLearned(d)}
            </div>`
          : nothing
      }`;
  }

  /** *Koelgrens* under *Stookgrens*, only for an airco that can cool (OPDRACHT-airco-koelgrens). */
  private renderCoolingLimit(
    i: number,
    canEdit: boolean,
  ): TemplateResult | typeof nothing {
    const d = this.aircoList()[i];
    const saved = this.view?.aircos?.find((a) => a.id === d.id);
    if (d.kind !== "airco" || !(saved?.can_cool ?? saved?.learned?.can_cool))
      return nothing;
    const err = this.aircoErrors[`${i}.cooling_limit_c`];
    return html`<label for=${`a-${i}-cool`}
        >${this.tr("aircos.cooling_limit")}</label
      >
      <div class="afield">
        <span class="num">
          <input
            id=${`a-${i}-cool`}
            type="text"
            inputmode="decimal"
            placeholder=${String(COOLING_LIMIT.default)}
            .value=${live(d.cooling_limit_c)}
            ?disabled=${!canEdit || this.aircoBusy}
            @input=${(e: Event) =>
              this.setAirco(i, {
                cooling_limit_c: (e.target as HTMLInputElement).value,
              })}
          />
          <span class="unit">°C</span>
        </span>
        ${
          err
            ? html`<span class="error" role="alert"
                >${this.tr(`aircos.errors.${err}`, { min: COOLING_LIMIT.min, max: COOLING_LIMIT.max })}</span
              >`
            : html`<span class="hint"
                >${this.tr("aircos.cooling_limit_hint")}</span
              >`
        }
      </div>`;
  }

  /** One line per mode: what was learned, or how far learning is. */
  private learnedModeLine(
    mode: "heat" | "cool",
    m: LearnedMode,
    nf: (v: number | null, digits?: number) => string,
  ): TemplateResult {
    const name = this.tr(`aircos.mode_${mode}`);
    const days = this.tr(`aircos.learned_days_${mode}`, { n: m.days ?? 0 });
    // The season only for an older dataset (a summer seen from the winter), not for the current one.
    const old =
      !!m.last && Date.now() - Date.parse(m.last) > 30 * 24 * 3600 * 1000;
    const season = old && m.last ? seasonOf(m.last) : null;
    const when = season
      ? ` (${this.tr(`aircos.season.${season.season}`)} ${season.year})`
      : "";
    if (m.active)
      return html`<p>
        <b>${name}:</b>
        ${this.tr(`aircos.learned_${mode}`, {
          a: nf(m.kwh_per_degree_day, 2),
          w: nf(m.standby_w, 0),
        })}
        · ${days}${when}
      </p>`;
    return html`<p>
      <b>${name}:</b>
      ${
        m.reason === "too_little_spread"
          ? this.tr("aircos.learning_spread_mode", { n: m.days ?? 0 })
          : m.reason === "no_slope"
            ? this.tr("aircos.learning_no_slope")
            : this.tr(`aircos.learning_${mode}`, {
                n: m.days ?? 0,
                of: m.needed_days ?? 10,
              })
      }
    </p>`;
  }

  private renderLearned(d: AircoDraft): TemplateResult {
    const saved = this.view?.aircos?.find((a) => a.id === d.id);
    const l = saved?.temperature ? saved.learned : null;
    const nf = (v: number | null, digits = 1) =>
      v === null
        ? "–"
        : new Intl.NumberFormat(this.locale, {
            minimumFractionDigits: digits,
            maximumFractionDigits: digits,
          }).format(v);
    const lines: TemplateResult[] = [];
    const modes = l?.modes;
    if (!l) lines.push(html`<p>${this.tr("aircos.learn_after_save")}</p>`);
    else if (modes && (modes.heat || modes.cool))
      (["heat", "cool"] as const).forEach((m) => {
        const v = modes[m];
        if (v) lines.push(this.learnedModeLine(m, v, nf));
      });
    else if (l.active)
      lines.push(
        html`<p>
          <b
            >${this.tr("aircos.learned", {
              a: nf(l.kwh_per_degree_day, 2),
              w: nf(l.standby_w, 0),
            })}</b
          >
          · ${this.tr("aircos.learned_days", { n: l.days ?? 0 })}
        </p>`,
      );
    else
      lines.push(
        html`<p>
          ${
            l.reason === "too_little_spread"
              ? this.tr("aircos.learning_spread", { n: l.days ?? 0 })
              : l.reason === "no_slope"
                ? this.tr("aircos.learning_no_slope")
                : this.tr("aircos.learning", {
                    n: l.days ?? 0,
                    of: l.needed_days ?? 10,
                  })
          }
        </p>`,
      );
    if (l?.yesterday_measured != null || l?.yesterday_expected != null)
      lines.push(
        html`<p>
          ${
            l.yesterday_expected == null
              ? this.tr("aircos.yesterday_measured", {
                  meas: nf(l.yesterday_measured ?? null),
                })
              : this.tr("aircos.yesterday", {
                  exp: nf(l.yesterday_expected),
                  meas: nf(l.yesterday_measured ?? null),
                })
          }${l.today_kwh != null ? ` · ${this.tr("aircos.today", { kwh: nf(l.today_kwh) })}` : ""}
        </p>`,
      );
    lines.push(
      html`<p class="muted">
        ${this.tr(
          l?.active || l?.modes?.heat?.active || l?.modes?.cool?.active
            ? "aircos.in_plan"
            : "aircos.not_in_plan_yet",
        )}
      </p>`,
    );
    return html`<div class="tlearn">${lines}</div>`;
  }

  /** The weather forecast used for the outdoor temperature (one for all). */
  private renderWeather(canEdit: boolean): TemplateResult {
    const w = this.view?.weather;
    const value = this.weatherDraft ?? w?.chosen ?? "";
    const options = Object.keys(this.states ?? {})
      .filter((e) => e.startsWith("weather."))
      .sort();
    const auto = w?.used && !w.chosen ? w.used : options[0];
    return html`<div class="agrid weather">
      <label for="a-weather">${this.tr("aircos.weather")}</label>
      <div class="afield">
        <select
          id="a-weather"
          .value=${live(value)}
          ?disabled=${!canEdit || this.aircoBusy}
          @change=${(e: Event) =>
            (this.weatherDraft = (e.target as HTMLSelectElement).value)}
        >
          <option value="">
            ${this.tr("aircos.weather_auto", { name: auto ? (this.friendlyName(auto) ?? auto) : "–" })}
          </option>
          ${options.map(
            (o) =>
              html`<option value=${o}>${this.friendlyName(o) ?? o}</option>`,
          )}
        </select>
        ${
          this.aircoErrors.weather_entity
            ? html`<span class="error" role="alert"
                >${this.tr(`aircos.errors.${this.aircoErrors.weather_entity}`)}</span
              >`
            : html`<span class="hint">${this.tr("aircos.weather_hint")}</span>`
        }
      </div>
    </div>`;
  }

  /** What the chosen meter is: power, or current × voltage × power factor (OPDRACHT §1b). */
  private aircoMeterHint(i: number): TemplateResult | typeof nothing {
    const d = this.aircoList()[i];
    const kind = draftMeterKind(d, this.states);
    const saved = this.view?.aircos?.find((a) => a.id === d.id);
    const lines: TemplateResult[] = [];
    if (kind === "power")
      lines.push(
        html`<span class="hint">${this.tr("aircos.kind_power")}</span>`,
      );
    else if (kind === "current") {
      const pf = saved?.power_factor;
      lines.push(
        html`<span class="hint"
          >${
            pf
              ? this.tr("aircos.kind_current", {
                  pf: new Intl.NumberFormat(this.locale, {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  }).format(pf),
                })
              : this.tr("aircos.kind_current_new")
          }</span
        >`,
      );
    } else if (!d.power_entity)
      lines.push(
        html`<span class="hint">${this.tr("aircos.kind_none")}</span>`,
      );
    if (saved?.meter_measures_more && saved.power_entity === d.power_entity)
      lines.push(
        html`<span class="warnline">${this.tr("aircos.measures_more")}</span>`,
      );
    return lines.length ? html`${lines}` : nothing;
  }

  /** Instellingen → Grote verbruikers (`corrections`): the air conditioners not from the battery (OPDRACHT-meerdere-aircos §6). */
  private renderAircos(canEdit: boolean): TemplateResult {
    const list = this.aircoList();
    const many = list.length > 1;
    const pic = this.view?.house_picture;
    const twoStoreys = !pic?.custom && pic?.style === "alt";
    const scheme = !pic?.custom && pic?.style === "schema";
    const floors = twoStoreys
      ? ["first", "ground", "shed", "outside"]
      : ["attic", "first", "ground", "shed", "outside"];
    const weatherChanged =
      this.weatherDraft !== null &&
      this.weatherDraft !== (this.view?.weather?.chosen ?? "");
    const changed =
      (this.aircoDraft !== null &&
        draftsChanged(this.aircoDraft, toDrafts(this.view?.aircos ?? []))) ||
      weatherChanged;
    const save = async () => {
      const errors = draftErrors(list, this.states);
      this.aircoErrors = errors;
      if (Object.keys(errors).length || !this.houseCall) return;
      this.aircoBusy = true;
      try {
        const r = (await this.houseCall({
          type: "zephyr/aircos/update",
          aircos: toPayload(list, this.states),
          ...(weatherChanged
            ? { weather_entity: this.weatherDraft || null }
            : {}),
        })) as {
          ok: boolean;
          errors?: Record<string, string>;
          reload?: boolean;
        };
        if (!r.ok) {
          this.aircoErrors = r.errors ?? {};
          return;
        }
        this.aircoDraft = null;
        this.weatherDraft = null;
        this.aircoNote = this.tr(
          r.reload ? "settings.restarting" : "settings.saved",
        );
        if (r.reload) {
          window.setTimeout(() => void this.reload?.(), 3000);
          window.setTimeout(() => void this.reload?.(), 8000);
        } else void this.reload?.();
      } catch (err) {
        this.aircoErrors = {
          base: (err as { message?: string })?.message ?? String(err),
        };
      } finally {
        this.aircoBusy = false;
      }
    };
    // The group is called *Grote verbruikers* too (1-12), so the card has no heading of its own.
    return html`<section
      class="aircos"
      aria-label=${this.tr(many ? "aircos.title_many" : "aircos.title")}
    >
      <p class="muted">${this.tr("aircos.sub")}</p>
      ${(() => {
        // Names for the "shares the meter with …" line (OPDRACHT-ui-airco-gedeelde-meter, 04-12).
        const order0 = displayOrder(list);
        const nameOf = (j: number) => {
          const same0 = order0.filter((k) => list[k].kind === list[j].kind);
          return aircoName(
            list[j].name || null,
            same0.indexOf(j),
            same0.length,
            kindText(list[j].kind, this.uiLang),
          );
        };
        this.sharedNames = nameOf;
        this.shared = sharedMeters(list);
        return nothing;
      })()}
      ${displayOrder(list).map((i, pos, order) => {
        const d = list[i];
        const kind = draftMeterKind(d, this.states);
        const same = order.filter((j) => list[j].kind === d.kind);
        const kinds = new Set(list.map((x) => x.kind));
        const head =
          kinds.size > 1 && (pos === 0 || list[order[pos - 1]].kind !== d.kind)
            ? html`<h3 class="kindhead">
                ${this.tr(`aircos.kinds_head.${d.kind}`)}
              </h3>`
            : nothing;
        const fallback = aircoName(
          null,
          same.indexOf(i),
          same.length,
          kindText(d.kind, this.uiLang),
        );
        return html`${head}
          <div class="ac">
            <div class="achead">
              <input
                class="aname"
                type="text"
                aria-label=${this.tr("aircos.name")}
                placeholder=${fallback}
                .value=${d.name}
                ?disabled=${!canEdit || this.aircoBusy}
                @input=${(e: Event) => this.setAirco(i, { name: (e.target as HTMLInputElement).value })}
              />
              ${
                canEdit
                  ? html`<button
                      type="button"
                      class="link"
                      ?disabled=${this.aircoBusy}
                      @click=${() => {
                        this.aircoDraft = list.filter((_, j) => j !== i);
                        this.aircoErrors = {};
                      }}
                    >
                      ${this.tr("aircos.remove")}
                    </button>`
                  : nothing
              }
            </div>
            <div class="agrid">
              <span class="alabel">${this.tr("aircos.kind")}</span>
              <div
                class="chips"
                role="group"
                aria-label=${this.tr("aircos.kind")}
              >
                ${KIND_ORDER.map(
                  (k: ConsumerKind) =>
                    html`<button
                      type="button"
                      class=${d.kind === k ? "chip on" : "chip"}
                      aria-pressed=${d.kind === k ? "true" : "false"}
                      ?disabled=${!canEdit || this.aircoBusy}
                      @click=${() =>
                        d.kind !== k &&
                        this.setAirco(
                          i,
                          d.id
                            ? {
                                kind: k,
                                not_from_battery:
                                  kindDefaults(k).not_from_battery,
                              }
                            : kindDefaults(k),
                        )}
                    >
                      ${this.tr(`aircos.kinds.${k}`)}
                    </button>`,
                )}
                ${
                  d.kind === "quooker"
                    ? html`<span class="muted small kindsub"
                        >${this.tr("aircos.kind_sub_quooker")}</span
                      >`
                    : nothing
                }
              </div>
              ${this.aircoEntity(i, "energy_entity", canEdit)}
              ${this.renderExtraCounters(i, canEdit)}
              ${this.aircoEntity(i, "power_entity", canEdit)}
              ${kind === "current" ? this.aircoEntity(i, "voltage_entity", canEdit) : nothing}
              ${this.renderSharedMeter(i, canEdit)}
              ${d.kind === "airco" ? this.aircoEntity(i, "climate_entity", canEdit) : nothing}
              <span class="alabel">${this.tr("settings.house_floor")}</span>
              ${
                scheme
                  ? html`<span class="muted small"
                      >${d.floor ? this.tr(`settings.floors.${d.floor}`) : "–"}
                      · ${this.tr("settings.house_floor_scheme")}</span
                    >`
                  : html`<div
                      class="chips"
                      role="group"
                      aria-label=${this.tr("settings.house_floor")}
                    >
                      ${floors.map((f) => {
                        const on =
                          (twoStoreys && d.floor === "attic"
                            ? "first"
                            : d.floor) === f;
                        return html`<button
                          type="button"
                          class=${on ? "chip on" : "chip"}
                          aria-pressed=${on ? "true" : "false"}
                          ?disabled=${!canEdit || this.aircoBusy}
                          @click=${() => this.setAirco(i, { floor: on ? "" : f })}
                        >
                          ${this.tr(`settings.floors.${f}`)}
                        </button>`;
                      })}
                    </div>`
              }
              ${
                choosesModes(d)
                  ? this.renderAircoModes(i, d, canEdit)
                  : html`<label for=${`a-${i}-nfb`}
                        >${this.tr("aircos.not_from_battery")}</label
                      >
                      <div class="afield">
                        <button
                          id=${`a-${i}-nfb`}
                          type="button"
                          role="switch"
                          class="switch"
                          aria-checked=${d.not_from_battery ? "true" : "false"}
                          ?disabled=${!canEdit || this.aircoBusy}
                          @click=${() => this.setAirco(i, { not_from_battery: !d.not_from_battery })}
                        >
                          <span></span>
                        </button>
                        <span class="hint"
                          >${this.tr(
                            d.not_from_battery
                              ? d.kind === "airco"
                                ? "aircos.nfb_on_airco"
                                : d.kind === "ev"
                                  ? "aircos.nfb_on_ev"
                                  : "aircos.nfb_on"
                              : "aircos.nfb_off",
                          )}</span
                        >
                      </div>`
              }
              ${d.kind === "ev" || d.kind === "quooker" ? nothing : this.renderAircoTemp(i, canEdit)}
            </div>
          </div>`;
      })}
      ${
        canEdit
          ? html`<button
              type="button"
              class="addac"
              ?disabled=${this.aircoBusy}
              @click=${() => (this.aircoDraft = [...list, newDraft()])}
            >
              + ${this.tr("aircos.add_consumer")}
            </button>`
          : nothing
      }
      ${list.some((d) => d.temperature) ? this.renderWeather(canEdit) : nothing}
      ${list.some((d) => d.kind === "airco") ? html`<p class="muted small">${this.tr("aircos.estimate_note")}</p>` : nothing}
      ${this.aircoErrors.base ? html`<p class="error" role="alert">${this.aircoErrors.base}</p>` : nothing}
      ${this.aircoNote ? html`<p class="note" role="status">${this.aircoNote}</p>` : nothing}
      ${
        changed
          ? html`<div class="bar">
              <div class="barrow">
                <span>${this.tr("aircos.pending")}</span>
                <span class="buttons">
                  <button
                    type="button"
                    class="ghost"
                    ?disabled=${this.aircoBusy}
                    @click=${() => {
                      this.aircoDraft = null;
                      this.aircoErrors = {};
                    }}
                  >
                    ${this.tr("settings.cancel")}
                  </button>
                  <button
                    type="button"
                    class="primary"
                    ?disabled=${this.aircoBusy || this.reloading}
                    @click=${() => void save()}
                  >
                    ${this.tr(this.aircoBusy ? "settings.saving" : "settings.save_restart")}
                  </button>
                </span>
              </div>
            </div>`
          : nothing
      }
    </section>`;
  }

  /** Block *Sets* at the top of Accu en grenzen: one line per set, the pencil opens the shared dialog. */
  private renderSets(sets: SetInfo[], canEdit: boolean): TemplateResult {
    const many = sets.length > 1;
    const unknown = many
      ? (byPhase(sets).find((g) => g.phase === "?")?.sets ?? [])
      : [];
    const editing = sets.find((s) => s.id === this.editingSet);
    const packs = (n: number) =>
      this.tr(n === 1 ? "sets.packs_1" : "sets.packs_n", { n });
    return html`<section class="setsblk" aria-labelledby="sb-title">
      <div class="sbh">
        <b id="sb-title"
          >${this.tr(many ? "settings.sets_many" : "settings.sets_one")}</b
        >
        <span>${this.tr("settings.sets_sub")}</span>
      </div>
      <ul>
        ${sets.map((s) => {
          const short = shortSerial(s.serial);
          const p = s.phase ?? "?";
          return html`<li class=${s.online ? "" : "off"}>
            <span class="sn">${setLabel(s, this.uiLang)}</span>
            <span class="sm"
              >${s.model}${short ? ` · ${short}` : ""}${!many && s.packs.length ? ` · ${packs(s.packs.length)}` : ""}${
                !many && s.capacity_kwh
                  ? ` · ${new Intl.NumberFormat(this.locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(s.capacity_kwh)} kWh`
                  : ""
              }${s.online ? "" : ` · ${this.tr("sets.status.offline").toLowerCase()}`}</span
            >
            <span class="ph ${p === "?" ? "unk" : p}"
              >${p === "?" ? this.tr("sets.phase_unknown") : p}</span
            >
            ${
              canEdit && this.saveSets
                ? html`<button
                    type="button"
                    class="pen"
                    aria-label=${this.tr("sets.edit_aria", { name: setLabel(s, this.uiLang) })}
                    @click=${() => (this.editingSet = s.id)}
                  >
                    ✎
                  </button>`
                : nothing
            }
          </li>`;
        })}
      </ul>
      ${
        unknown.length
          ? html`<p class="warnl">
              ${this.tr("settings.sets_unknown", {
                sets: unknown.map((s) => setLabel(s, this.uiLang)).join(", "),
              })}
            </p>`
          : nothing
      }
      ${
        editing
          ? html`<zephyr-set-edit
              .set=${editing}
              .uiLang=${this.uiLang}
              .locale=${this.locale}
              .save=${this.saveSets}
              .reload=${this.reloadSets}
              @close=${() => (this.editingSet = null)}
            ></zephyr-set-edit>`
          : nothing
      }
    </section>`;
  }

  private renderVacation(v: VacationView, canEdit: boolean): TemplateResult {
    const fmt = (iso: string) =>
      new Intl.DateTimeFormat(this.locale, {
        weekday: "short",
        day: "numeric",
        month: "long",
        hour: "2-digit",
        minute: "2-digit",
      }).format(new Date(iso));
    const status = v.active
      ? v.auto
        ? this.tr("settings.vac_auto", {
            since: v.started ? fmt(v.started) : "–",
          })
        : v.until
          ? this.tr("settings.vac_until", { until: fmt(v.until) })
          : this.tr("settings.vac_open")
      : this.tr("settings.vac_off");
    const until = this.vacUntil ?? (v.until ? v.until.slice(0, 16) : "");
    return html`<div class=${v.active ? "vac on" : "vac"}>
      <div class="vachead">
        <span class="vacdot" aria-hidden="true"></span>
        <div>
          <strong
            >${this.tr(v.active ? "settings.vac_active" : "settings.vac_home")}</strong
          >
          <p>${status}</p>
        </div>
      </div>
      ${
        canEdit
          ? html`<div class="vacrow">
                <label for="vac-until"
                  >${this.tr("settings.vac_until_label")}</label
                >
                <input
                  id="vac-until"
                  type="datetime-local"
                  .value=${until}
                  @change=${(e: Event) => (this.vacUntil = (e.target as HTMLInputElement).value || null)}
                />
                ${
                  v.active
                    ? html`<button
                        type="button"
                        class="ghost"
                        @click=${() => void this.setVacation?.(false, null)}
                      >
                        ${this.tr("settings.vac_stop")}
                      </button>`
                    : html`<button
                        type="button"
                        class="primary"
                        @click=${() => void this.setVacation?.(true, until || null)}
                      >
                        ${this.tr("settings.vac_start")}
                      </button>`
                }
              </div>
              <p class="muted">${this.tr("settings.vac_help")}</p>`
          : nothing
      }
    </div>`;
  }

  private renderBar(): TemplateResult | typeof nothing {
    const n = Object.keys(
      draftToSave(this.draft, (key) => {
        const f = this.fieldByKey(key);
        return !f || this.visible(f);
      }),
    ).length;
    const base = this.errors.base;
    if (!n && !base) return nothing;
    return html`<div
      class="bar"
      role="region"
      aria-label=${this.tr("settings.pending", { n })}
    >
      ${
        base
          ? html`<p class="error" role="alert">
              ${this.tr(`settings.errors.${base}`, { fields: this.refusedFields() })}
            </p>`
          : nothing
      }
      ${
        n
          ? html`<div class="barrow">
              <span
                >${this.tr(n === 1 ? "settings.pending_one" : "settings.pending", { n })}</span
              >
              <span class="buttons">
                <button
                  type="button"
                  class="ghost"
                  ?disabled=${this.busy}
                  @click=${() => this.cancelDraft()}
                >
                  ${this.tr("settings.cancel")}
                </button>
                <button
                  type="button"
                  class="primary"
                  ?disabled=${this.busy || this.reloading}
                  @click=${() => void this.saveDraft()}
                >
                  ${this.tr(this.busy ? "settings.saving" : "settings.save_restart")}
                </button>
              </span>
            </div>`
          : nothing
      }
    </div>`;
  }

  /** The fields of the draft that the server refused, with their message, for the bar. */
  private refusedFields(): string {
    return Object.entries(this.errors)
      .filter(([key]) => key !== "base" && key in this.draft)
      .map(([key, code]) => {
        const f = this.fieldByKey(key);
        return f ? `${this.label(key)}: ${this.errorText(f, code)}` : key;
      })
      .join(" · ");
  }

  private fieldByKey(key: string): SettingField | undefined {
    return this.view?.groups
      .flatMap((g) => g.fields)
      .find((x) => x.key === key);
  }

  private visible(f: SettingField): boolean {
    // Chosen per inverter in the list of solar power sensors, not as a field of its own.
    if (f.key === "solar_shed_entities") return false;
    // OPDRACHT-prijsbron-all-in-dubbel §3: "Deze bron is al all-in" only for a market sensor that
    // contains VAT or a margin, or when it is on (so it can be switched off).
    if (f.key === "price_all_in") {
      if (this.shown(f)) return true;
      const v = this.sourceList();
      const cur = v?.candidates.find((c) => c.entity === v.current);
      return (
        !!cur?.readable && (cur.status === "vat" || cur.status === "markup")
      );
    }
    // The list of air conditioners replaces the counter and climate fields of airco 1 (OPDRACHT-meerdere-aircos §6).
    if (
      this.view?.aircos &&
      (f.key === "excluded_energy_entity" ||
        f.key === "excluded_climate_entity" ||
        // OPDRACHT-airco-standen: the modes are chosen per airco now.
        f.key === "excluded_hvac_modes")
    )
      return false;
    // A fixed or variable contract (0.8.179): no margins on the market price.
    if (f.tariff && this.supplier() === "fixed") return false;
    // After saldering (1-1-2027) the markup within it no longer applies (OPDRACHT-ui-tarieven-tabel).
    if (f.key === "tariff_markup_export_in_saldo" && salderingEnded(this.view))
      return false;
    // The grid guard and the multi-set options: only with more than one set (1-12, 5-12), or
    // once changed so it can be reset. Max power (total) shows always: also useful with one set.
    if (
      onlyWithMoreSets(
        f.key,
        this.sets?.sets.length ?? 0,
        this.isModified(f) || filledEntity(f, this.shown(f)),
      )
    )
      return false;
    // Smallest deliver and charge power (6-12): measured for every set's model, so nothing to
    // choose. Shown again for an unmeasured model, or once changed so it can be reset.
    if (
      (f.key === "min_power_deliver" || f.key === "min_power_charge") &&
      f.auto_source === "model" &&
      !this.isModified(f)
    )
      return false;
    return fieldVisible(f, (key) => {
      const other = this.fieldByKey(key);
      return other ? this.shown(other) : undefined;
    });
  }

  /** The fields of a (sub)tab; the inverter outside the sets in its own box (30-11). */
  private renderFields(fields: SettingField[]): TemplateResult[] {
    const isCurtail = (f: SettingField) =>
      (CURTAIL_KEYS as readonly string[]).includes(f.key);
    const isPhase = (f: SettingField) =>
      (PHASE_KEYS as readonly string[]).includes(f.key);
    const isTarget = (f: SettingField) =>
      (TARGET_KEYS as readonly string[]).includes(f.key);
    const targetsOn = targetsShown(
      this.p1Interval(),
      fields.some(
        (f) => isTarget(f) && (this.isModified(f) || f.key in this.draft),
      ),
    );
    const targets = targetsOn
      ? fields.filter((f) => isTarget(f) && this.visible(f))
      : [];
    let targetBoxed = false;
    const curtail = fields.filter((f) => isCurtail(f) && this.visible(f));
    const grid = this.fieldByKey("grid_phases");
    const threePhases = grid ? this.shown(grid) === "3" : true;
    const phases = fields.filter((f) => isPhase(f) && this.visible(f));
    // A group with one section next to loose fields (Batterij → Laden uit zon): that section in a box.
    const inBox = (f: SettingField) =>
      (SOLAR_CHARGE_KEYS as readonly string[]).includes(f.key);
    const boxSection = "solar_charge";
    let sectionBoxed = false;
    const out: TemplateResult[] = [];
    let boxed = false;
    let phaseBoxed = false;
    for (const f of fields) {
      if (inBox(f)) {
        if (!sectionBoxed) {
          sectionBoxed = true;
          out.push(
            this.renderSectionBox(
              boxSection,
              fields.filter((x) => inBox(x)),
            ),
          );
        }
      } else if (isTarget(f)) {
        if (!targetBoxed && targets.length) {
          targetBoxed = true;
          out.push(this.renderTargetBox(targets));
        }
      } else if (isPhase(f)) {
        if (!phaseBoxed && threePhases && phases.length) {
          phaseBoxed = true;
          out.push(this.renderPhaseBox(phases));
        }
      } else if (!isCurtail(f)) out.push(this.renderField(f));
      else if (!boxed && curtail.length) {
        boxed = true;
        out.push(this.renderCurtailBox(curtail));
      }
    }
    return out;
  }

  /** Power per phase in one box, L1–L3 with import and export side by side (1-12). */
  private renderPhaseBox(fields: SettingField[]): TemplateResult {
    const by = (key: string) => fields.find((f) => f.key === key);
    const pair = fields.some((f) => f.key.endsWith("_export_entity"));
    const cell = (f: SettingField | undefined) => {
      if (!f) return html`<span></span>`;
      const id = `f-${f.key}`;
      return html`<div class="pcell">
        <label class="sr" for=${id}
          >${this.tr(`settings.fields.${f.key}.label`)}</label
        >
        ${this.control(f, id)}
        ${
          this.errors[f.key]
            ? html`<span class="error" role="alert"
                >${this.errorText(f, this.errors[f.key])}</span
              >`
            : nothing
        }
      </div>`;
    };
    return html`<li class="pbox">
      <div class="cbh">
        <b>${this.tr("settings.phase_box")}</b>
        <span>${this.tr("settings.phase_box_sub")}</span>
      </div>
      <div class=${pair ? "pgrid pair" : "pgrid"}>
        <span></span>
        <span class="ph"
          >${this.tr(pair ? "settings.phase_import" : "settings.phase_power")}</span
        >
        ${pair ? html`<span class="ph">${this.tr("settings.phase_export")}</span>` : nothing}
        ${[1, 2, 3].map(
          (n) =>
            html`<b class="pl">L${n}</b>${cell(by(`p1_l${n}_entity`))}${
                pair ? cell(by(`p1_l${n}_export_entity`)) : nothing
              }`,
        )}
      </div>
    </li>`;
  }

  /** A section of its own in a group without subtabs: title, explanation, its fields, a hint. */
  private renderSectionBox(
    section: string,
    fields: SettingField[],
  ): TemplateResult {
    const hint = this.sectionHint(section);
    return html`<li class="cbox sbox">
      <div class="cbh">
        <b>${this.tr(`settings.sections.${section}`)}</b>
      </div>
      <p class="cbd">${this.tr(`settings.section_sub.${section}`)}</p>
      <ul>
        ${fields.map((f) => this.renderField(f))}
      </ul>
      ${hint ? html`<p class="warnline" role="note">${hint}</p>` : nothing}
    </li>`;
  }

  private sectionHint(section: string): string | null {
    if (section !== "solar_charge") return null;
    const f = this.fieldByKey("solar_start_power");
    const v = f ? Number(this.shown(f)) : NaN;
    const min = this.view?.min_power ?? MIN_POWER_W;
    return solarStartBelowMin(v, min)
      ? this.tr("settings.solar_below_min", { w: min })
      : null;
  }

  /** Grid targets in one box, with the direction next to each number and a warning when crossed. */
  private renderTargetBox(fields: SettingField[]): TemplateResult {
    const value = (key: string) => {
      const f = this.fieldByKey(key);
      return f ? this.shown(f) : null;
    };
    const crossed = targetsCrossed(
      value("target_grid_charge"),
      value("target_grid_deliver"),
    );
    const open = this.tip === "target_grid";
    return html`<li class="cbox tbox">
      <div class="cbh">
        <b>${this.tr("settings.target_box")}</b>
        <button
          type="button"
          class=${open ? "info on" : "info"}
          aria-expanded=${open ? "true" : "false"}
          aria-label=${this.tr("settings.more", {
            label: this.tr("settings.target_box"),
          })}
          @click=${() => (this.tip = open ? null : "target_grid")}
        >
          i
        </button>
      </div>
      <p class="cbd">
        ${this.tr("settings.target_box_sub")}
        ${(() => {
          const s = this.p1Interval();
          return s != null && s > SLOW_P1_S
            ? this.tr("settings.target_slow", {
                s: formatNumber(s, 1, this.locale),
              })
            : this.tr("settings.target_fast");
        })()}
      </p>
      ${
        open
          ? html`<div class="more" role="note">
              <ul class="tmore">
                ${(["t1", "t2", "t3", "t4", "t5"] as const).map(
                  (k) => html`<li>${this.tr(`settings.target_more.${k}`)}</li>`,
                )}
              </ul>
            </div>`
          : nothing
      }
      <ul>
        ${fields.map((f) => this.renderField(f))}
      </ul>
      ${
        crossed
          ? html`<p class="warnline" role="note">
              ${this.tr("settings.target_crossed")}
            </p>`
          : nothing
      }
    </li>`;
  }

  /** How often the P1 meter reports, from the status of its sensor(s). */
  private p1Interval(): number | null {
    for (const key of ["p1_entity", "p1_import_entity", "p1_export_entity"]) {
      const f = this.fieldByKey(key);
      if (f && this.visible(f) && f.status?.interval_s != null)
        return f.status.interval_s;
    }
    return null;
  }

  /** The supplier as typed (so the tariff fields follow the choice before saving). */
  private supplier(): string {
    const f = this.fieldByKey("tariff_supplier");
    return String((f ? this.shown(f) : null) ?? this.view?.supplier ?? "own");
  }

  /** "5 W afname" next to a grid target. */
  private targetDirection(f: SettingField): TemplateResult | typeof nothing {
    if (!(TARGET_KEYS as readonly string[]).includes(f.key)) return nothing;
    const v = Number(this.shown(f));
    if (!Number.isFinite(v)) return nothing;
    const d = gridDirection(v);
    return html`<span class="dir ${d.key}"
      >${this.tr(`settings.target_dir.${d.key}`, { w: d.w })}</span
    >`;
  }

  // OPDRACHT-afknijpen-meerdere-omvormers: the inverters ZEPHYR curtails, edited as a list.
  @state() private invDraft: InverterDraft[] | null = null;
  @state() private invBusy = false;
  @state() private invErrors: Record<string, string> = {};
  @state() private invNote: string | null = null;

  private invList(): InverterDraft[] {
    return (
      this.invDraft ?? toInverterDrafts(this.view?.curtail_inverters ?? [])
    );
  }

  private setInv(i: number, patch: Partial<InverterDraft>): void {
    this.invDraft = this.invList().map((d, j) =>
      j === i ? { ...d, ...patch } : d,
    );
    const keys = Object.keys(patch).map(
      (k) => `${i}.${k === "rated" ? "rated_w" : k}`,
    );
    this.invErrors = Object.fromEntries(
      Object.entries(this.invErrors).filter(([k]) => !keys.includes(k)),
    );
    this.invNote = null;
  }

  private async saveInverters(): Promise<void> {
    const list = this.invList();
    const errors = inverterErrors(list);
    this.invErrors = errors;
    if (Object.keys(errors).length || !this.houseCall) return;
    this.invBusy = true;
    try {
      const r = (await this.houseCall({
        type: "zephyr/curtail/inverters/update",
        inverters: inverterPayload(list),
      })) as { ok: boolean; errors?: Record<string, string>; reload?: boolean };
      if (!r.ok) {
        this.invErrors = r.errors ?? {};
        return;
      }
      this.invDraft = null;
      this.invNote = this.tr(
        r.reload ? "settings.restarting" : "settings.saved",
      );
      if (r.reload) {
        window.setTimeout(() => void this.reload?.(), 3000);
        window.setTimeout(() => void this.reload?.(), 8000);
      } else void this.reload?.();
    } catch (err) {
      this.invErrors = {
        base: (err as { message?: string })?.message ?? String(err),
      };
    } finally {
      this.invBusy = false;
    }
  }

  private invField(i: number, kind: InverterKind): SettingField {
    return {
      key: `inv.${i}.entity`,
      kind: "entity",
      default: null,
      unit: null,
      min: null,
      max: null,
      step: null,
      options: [],
      device_class: null,
      optional: false,
      reload: true,
      tariff: false,
      domain: kind === "limit" ? "number" : "switch",
      multiple: false,
      value: null,
      modified: false,
    };
  }

  /** One card per inverter: name, role, kind, entity and rated power. */
  private renderInverter(
    d: InverterDraft,
    i: number,
    role: InverterRole,
    canEdit: boolean,
  ): TemplateResult {
    const off = !canEdit || this.invBusy;
    const f = this.invField(i, d.kind);
    const id = `inv-${i}-entity`;
    const current = d.entity
      ? (this.choices(f).find((c) => c.id === d.entity) ?? {
          id: d.entity,
          name: this.friendlyName(d.entity) ?? d.entity,
        })
      : null;
    const err = (k: string) => this.invErrors[`${i}.${k}`];
    const errLine = (k: string) =>
      err(k)
        ? html`<span class="error" role="alert"
            >${this.tr(`settings.inverters.errors.${err(k)}`)}</span
          >`
        : nothing;
    return html`<div class="ac inv">
      <div class="achead">
        <input
          class="aname"
          type="text"
          aria-label=${this.tr("settings.inverters.name")}
          placeholder=${this.tr("settings.inverters.name_n", { n: i + 1 })}
          .value=${d.name}
          ?disabled=${off}
          @input=${(e: Event) => this.setInv(i, { name: (e.target as HTMLInputElement).value })}
        />
        <span class="role ${role}"
          >${this.tr(`settings.inverters.roles.${role}`)}</span
        >
        ${
          canEdit
            ? html`<button
                type="button"
                class="link"
                ?disabled=${this.invBusy}
                @click=${() => {
                  this.invDraft = this.invList().filter((_, j) => j !== i);
                  this.invErrors = {};
                  this.invNote = null;
                }}
              >
                ${this.tr("aircos.remove")}
              </button>`
            : nothing
        }
      </div>
      <div class="agrid">
        <span class="alabel">${this.tr("settings.inverters.kind")}</span>
        <div
          class="chips"
          role="group"
          aria-label=${this.tr("settings.inverters.kind")}
        >
          ${INVERTER_KINDS.map(
            (k) =>
              html`<button
                type="button"
                class=${d.kind === k ? "chip on" : "chip"}
                aria-pressed=${d.kind === k ? "true" : "false"}
                ?disabled=${off}
                @click=${() =>
                  d.kind !== k &&
                  this.setInv(i, {
                    kind: k,
                    // A number cannot be a switch: the entity starts over.
                    entity:
                      (k === "limit") === (d.kind === "limit") ? d.entity : "",
                  })}
              >
                ${this.tr(`settings.inverters.kinds.${k}`)}
              </button>`,
          )}
        </div>
        <label for=${id}>${this.tr("settings.inverters.entity")}</label>
        <div class="afield">
          <span class="entityrow">
            ${this.picker(
              f,
              id,
              current ? choiceLabel(current) : "",
              off,
              (entityId, raw) => {
                if (entityId) this.setInv(i, { entity: entityId });
                else if (!raw.trim()) this.setInv(i, { entity: "" });
                else
                  this.invErrors = {
                    ...this.invErrors,
                    [`${i}.entity`]: "not_found",
                  };
              },
            )}
          </span>
          ${errLine("entity")}
          <span class="hint"
            >${this.tr(`settings.inverters.kind_hint.${d.kind}`)}</span
          >
        </div>
        ${
          d.kind === "export_limit"
            ? nothing
            : html`<label for=${`inv-${i}-rated`}
                  >${this.tr("settings.inverters.rated")}</label
                >
                <div class="afield">
                  <span class="entityrow">
                    <input
                      id=${`inv-${i}-rated`}
                      class="num"
                      type="text"
                      inputmode="numeric"
                      .value=${d.rated}
                      placeholder=${d.kind === "limit" ? "5000" : this.tr("settings.inverters.rated_optional")}
                      ?disabled=${off}
                      @input=${(e: Event) => this.setInv(i, { rated: (e.target as HTMLInputElement).value })}
                    />
                    <span class="unit">W</span>
                  </span>
                  ${errLine("rated_w")}
                </div>`
        }
      </div>
    </div>`;
  }

  /** Instellingen → Planner → Afknijpen: the sets' own panels, the inverter list and *Omvormers mogen uit*. */
  private renderCurtailBox(fields: SettingField[]): TemplateResult {
    const canEdit = !!this.view?.can_edit;
    const list = this.invList();
    const roles = inverterRoles(list);
    const sets = this.sets?.sets ?? [];
    const changed =
      this.invDraft !== null &&
      invertersChanged(
        this.invDraft,
        toInverterDrafts(this.view?.curtail_inverters ?? []),
      );
    const count = [
      sets.length
        ? this.tr(
            sets.length === 1
              ? "settings.inverters.count_set"
              : "settings.inverters.count_sets",
            { n: sets.length },
          )
        : "",
      this.tr(
        list.length === 1
          ? "settings.inverters.count_one"
          : "settings.inverters.count",
        { n: list.length },
      ),
    ]
      .filter(Boolean)
      .join(" · ");
    return html`<li class="cbox">
      <div class="cbh">
        <b>${this.tr("settings.inverters.title")}</b>
        <span>${count}</span>
      </div>
      <p class="cbd">${this.tr("settings.inverters.how")}</p>
      <div class="aircos invs">
        ${(sets.length
          ? sets.map((s) => setLabel(s, this.uiLang))
          : [null]
        ).map(
          (name) =>
            html`<div class="ac inv fixed">
              <div class="achead">
                <b class="fixname"
                  >${this.tr("settings.inverters.set_panels", {
                    set: name ?? this.tr("settings.inverters.set"),
                  })}</b
                >
                <span class="role set"
                  >${this.tr("settings.inverters.roles.set")}</span
                >
              </div>
              <span class="hint"
                >${this.tr("settings.inverters.set_hint")}</span
              >
            </div>`,
        )}
        ${list.map((d, i) => this.renderInverter(d, i, roles[i], canEdit))}
        ${
          canEdit
            ? html`<button
                type="button"
                class="addac"
                ?disabled=${this.invBusy}
                @click=${() => (this.invDraft = [...list, newInverter()])}
              >
                + ${this.tr("settings.inverters.add")}
              </button>`
            : nothing
        }
        ${this.invErrors.base ? html`<p class="error" role="alert">${this.invErrors.base}</p>` : nothing}
        ${this.invNote ? html`<p class="note" role="status">${this.invNote}</p>` : nothing}
        ${
          changed
            ? html`<div class="bar">
                <div class="barrow">
                  <span>${this.tr("aircos.pending")}</span>
                  <span class="buttons">
                    <button
                      type="button"
                      class="ghost"
                      ?disabled=${this.invBusy}
                      @click=${() => {
                        this.invDraft = null;
                        this.invErrors = {};
                      }}
                    >
                      ${this.tr("settings.cancel")}
                    </button>
                    <button
                      type="button"
                      class="primary"
                      ?disabled=${this.invBusy || this.reloading}
                      @click=${() => void this.saveInverters()}
                    >
                      ${this.tr(this.invBusy ? "settings.saving" : "settings.save_restart")}
                    </button>
                  </span>
                </div>
              </div>`
            : nothing
        }
      </div>
      <ul>
        ${fields.map((f) => this.renderField(f))}
      </ul>
    </li>`;
  }

  private renderField(f: SettingField): TemplateResult {
    const open = this.tip === f.key;
    const id = `f-${f.key}`;
    if (!this.visible(f)) return html``;
    return html`<li class=${f.active === false ? "inactive" : ""}>
        <div class="text">
          <div class="labelrow">
            <label for=${id}>${this.label(f.key)}</label>
            <button
              type="button"
              class=${open ? "info on" : "info"}
              aria-expanded=${open ? "true" : "false"}
              aria-label=${this.tr("settings.more", { label: this.label(f.key) })}
              @click=${() => (this.tip = open ? null : f.key)}
            >
              i
            </button>
            ${f.key in this.draft ? html`<span class="pending">${this.tr("settings.not_saved")}</span>` : nothing}
            ${this.saved === f.key ? html`<span class="saved" role="status">${this.tr("settings.saved")}</span>` : nothing}
          </div>
          <span class="help">${this.tr(`settings.fields.${f.key}.help`)}</span>
          ${
            open
              ? html`<div class="more" role="note">
                  ${this.tr(`settings.fields.${f.key}.more`, {
                    in_use:
                      f.in_use === undefined || f.in_use === null
                        ? "–"
                        : this.display(f, f.in_use),
                  })}
                </div>`
              : nothing
          }
          ${this.meta(f)} ${this.tariffSource(f)} ${this.autoLine(f)}
          ${this.preferredOverruled(f)} ${this.gridImportTip(f)}
          ${this.p1Notice(f)}
          ${this.errors[f.key] ? html`<span class="error" role="alert">${this.errorText(f, this.errors[f.key])}</span>` : nothing}
        </div>
        <div class="control">
          ${f.key === "price_entity" && this.sourceList() && !this.otherSource ? nothing : this.control(f, id)}${this.targetDirection(f)}
        </div>
      </li>
      ${f.key === "price_entity" ? this.renderSources(f) : nothing}`;
  }

  private sourceList(): PriceSourcesView | null {
    return typeof this.sources === "object" && this.sources?.candidates.length
      ? this.sources
      : null;
  }

  private async fetchSources(): Promise<void> {
    if (!this.loadPriceSources || this.sources !== null) return;
    this.sources = "loading";
    try {
      const v = await this.loadPriceSources();
      this.sources = v;
      const f = this.fieldByKey("price_entity");
      // Nothing chosen yet: the recommended source is pre-selected; it is saved only by the user.
      if (f && !v.current && v.recommended && !(f.key in this.draft))
        this.draft = { ...this.draft, [f.key]: v.recommended };
    } catch {
      this.sources = "error";
    }
  }

  /** Instellingen → Bronnen → Prijzen: the price sources found in HA as a choice (OPDRACHT-ui-prijsbron). */
  private renderSources(f: SettingField): TemplateResult | typeof nothing {
    if (!this.loadPriceSources) return nothing;
    if (this.sources === null) void this.fetchSources();
    if (this.sources === "loading")
      return html`<li class="srcwide">
        <span class="muted">${this.tr("settings.src_loading")}</span>
      </li>`;
    const v = this.sourceList();
    if (!v) return nothing;
    const chosen = String(this.shown(f) ?? "");
    const current = v.candidates.find((c) => c.entity === v.current);
    const notBare =
      current &&
      current.readable &&
      current.status !== "bare" &&
      current.status !== "unknown";
    const rec = v.candidates.find((c) => c.entity === v.recommended);
    // Collapsed after a choice: only the chosen source with "Wijzigen" (03-12).
    const picked = v.candidates.find((c) => c.entity === chosen);
    const open =
      this.sourcesOpen ||
      this.otherSource ||
      !picked ||
      notBare ||
      (!v.current && !this.sourcePicked);
    const shownList = open ? v.candidates : [picked];
    const replaced = f.status?.replaced;
    const allIn = this.fieldByKey("price_all_in");
    return html`<li class="srcwide">
      ${
        replaced
          ? html`<p class="warnline" role="alert">
              ${
                replaced.to
                  ? this.tr("settings.src_replaced", {
                      from: replaced.from ?? "",
                      to: replaced.to,
                    })
                  : this.tr("settings.src_replaced_none", {
                      from: replaced.from ?? "",
                    })
              }
              <button class="linkbtn" @click=${() => (this.sourcesOpen = true)}>
                ${this.tr("settings.src_choose_other")}
              </button>
            </p>`
          : nothing
      }
      ${
        notBare
          ? html`<div class="warnline">
              ${this.tr("settings.src_not_bare", { label: this.tr(`settings.src.${sourceLabel(current).key}`) })}
              ${
                rec && rec.entity !== v.current
                  ? html`<button
                      class="linkbtn"
                      @click=${() => this.change(f, rec.entity)}
                    >
                      ${this.tr("settings.src_use", { name: rec.integration ?? rec.name })}
                    </button>`
                  : nothing
              }
              <details class="srchow">
                <summary>${this.tr("settings.src_bare_how")}</summary>
                <p>${this.tr("settings.src_bare_steps")}</p>
              </details>
              ${
                allIn && !this.shown(allIn)
                  ? html`<span class="muted small"
                      >${this.tr("settings.src_or_all_in")}</span
                    >`
                  : nothing
              }
            </div>`
          : nothing
      }
      <div class="srclist" role="radiogroup" aria-label=${this.label(f.key)}>
        ${shownList.map((c) => {
          const l = sourceLabel(c);
          const on = c.entity === chosen && !this.otherSource;
          return html`<button
              type="button"
              role="radio"
              aria-checked=${on ? "true" : "false"}
              class=${`psrc ${on ? "on" : ""} ${l.pick ? "" : "off"}`}
              ?disabled=${!l.pick || this.reloading}
              @click=${() => {
                this.otherSource = false;
                this.sourcesOpen = false;
                this.sourcePicked = true;
                this.change(f, c.entity);
              }}
            >
              <i class="radio"></i>
              <span class="sname"
                >${c.integration ?? c.name}<small>${c.entity}</small></span
              >
              <span class="chips">
                ${c.entity === v.recommended ? html`<span class="chip rec">${this.tr("settings.src_recommended")}</span>` : nothing}
                <span class=${`chip ${l.tone}`}
                  >${this.tr(`settings.src.${l.key}`)}</span
                >
                ${
                  l.key === "bare" && c.resolution_minutes
                    ? html`<span class="chip muted"
                        >${this.tr(c.resolution_minutes === 15 ? "settings.src_quarter" : "settings.src_hour")}</span
                      >`
                    : nothing
                }
              </span>
            </button>
            ${
              c.reason === "supplier_all_in" && open
                ? html`<p class="muted small srcwhy">
                    ${this.tr("settings.errors.supplier_all_in")}
                  </p>`
                : nothing
            }`;
        })}
        ${
          open
            ? html`<button
                type="button"
                role="radio"
                aria-checked=${this.otherSource ? "true" : "false"}
                class=${`psrc ${this.otherSource ? "on" : ""}`}
                @click=${() => (this.otherSource = true)}
              >
                <i class="radio"></i>
                <span class="sname">${this.tr("settings.src_other")}</span>
              </button>`
            : html`<button
                type="button"
                class="linkbtn srcchange"
                @click=${() => (this.sourcesOpen = true)}
              >
                ${this.tr("settings.src_change", { n: v.candidates.length })}
              </button>`
        }
      </div>
      ${
        v.candidates.some(
          (c) =>
            c.readable && c.resolution_minutes === 60 && c.entity === chosen,
        )
          ? html`<span class="muted small"
              >${this.tr("settings.src_hour_tip")}</span
            >`
          : nothing
      }
    </li>`;
  }

  /**
   * Under *P1-meting*: the sensor only reports a change (nothing is switched automatically). Only
   * with one sensor: the advice is the two DSMR sensors; with those chosen it is followed already.
   */
  private p1Notice(f: SettingField): TemplateResult | typeof nothing {
    if (
      f.key !== "p1_source" ||
      !this.view?.p1_reports_on_change_only ||
      this.shown(f) !== "single"
    )
      return nothing;
    return html`<span class="warnline" role="note"
      >${this.tr("settings.p1_on_change")}</span
    >`;
  }

  /** Under *Maximale netafname*: recommended with a charge point (blue when ZEPHYR knows one). */
  private gridImportTip(f: SettingField): TemplateResult | typeof nothing {
    if (f.key !== "max_grid_import") return nothing;
    const ev = (this.view?.house ?? []).some((d) => d.kind === "ev");
    return html`<span class=${ev ? "tip on" : "tip"}
      >${this.tr("settings.grid_import_tip")}</span
    >`;
  }

  /** "Automatisch: 2 400 W (3 × 800 W, zoals de sets melden)", or a hint when the own value is higher. */
  private autoLine(f: SettingField): TemplateResult | typeof nothing {
    if (typeof f.auto_value !== "number") return nothing;
    const auto = f.auto_value;
    if (f.key === "main_fuse") {
      // Empty = by the connection (1 × 35 A, 3 × 25 A).
      const v = this.shown(f);
      if (v !== null && v !== undefined && v !== "") return nothing;
      const phases = this.fieldByKey("grid_phases");
      const three = phases ? String(this.shown(phases)) === "3" : false;
      return html`<span class="src"
        >${this.tr(three ? "settings.auto_fuse_3" : "settings.auto_fuse_1", {
          a: formatNumber(auto, 1, this.locale),
        })}</span
      >`;
    }
    if (f.key === "group_fuse") {
      // More than one set: 16 A when empty (M7c §6, 0.8.224).
      const v = this.shown(f);
      if (v !== null && v !== undefined && v !== "") return nothing;
      return html`<span class="src"
        >${this.tr("settings.auto_group_fuse", {
          a: formatNumber(auto, 1, this.locale),
        })}</span
      >`;
    }
    // The lines below are about watts (set limits, smallest power); other units only get "terug naar".
    if (f.unit !== "W") return nothing;
    const w = (v: number) => `${formatNumber(v, 1, this.locale)} W`;
    const v = this.shown(f);
    const own = v !== null && v !== undefined && v !== "";
    if (own && Number(v) > auto)
      return html`<span class="warnline" role="note"
        >${this.tr("settings.auto_above", { w: w(auto) })}</span
      >`;
    const parts = f.auto_parts ?? [];
    const same = parts.length > 1 && parts.every((p) => p === parts[0]);
    const build =
      parts.length > 1
        ? same
          ? `${parts.length} × ${w(parts[0])}`
          : parts.map(w).join(" + ")
        : null;
    return html`<span class="src"
      >${this.tr(
        own
          ? "settings.auto_own"
          : build
            ? "settings.auto_sets"
            : "settings.auto_set",
        { w: w(auto), build: build ?? "" },
      )}</span
    >`;
  }

  /** Under a tariff field: where the amount comes from (OPDRACHT-ui-tarieven-tabel). */
  private tariffSource(f: SettingField): TemplateResult | typeof nothing {
    if (!f.tariff || !f.table) return nothing;
    // The table lines belong to the saved supplier: not after switching away in the form.
    if (this.supplier() !== this.view?.supplier) return nothing;
    const t = f.table;
    const own = !fromTable(f, this.shownTariff(f)) && f.in_use !== null;
    const supplier =
      this.fieldByKey("tariff_supplier")?.choices?.find(
        (c) => c.value === this.view?.supplier,
      )?.label ??
      this.view?.supplier ??
      "";
    if (t.value === null && (f.in_use === null || f.in_use === undefined))
      return html`<span class="src"
          >${this.tr("settings.table_unpublished", { supplier })}</span
        >
        <span class="warnline" role="note"
          >${
            f.key === "tariff_certificates_kwh"
              ? this.tr("settings.table_missing_certificates", { supplier })
              : this.tr("settings.table_missing_export")
          }</span
        >`;
    const parts: string[] = [];
    parts.push(this.tr(own ? "settings.table_own" : "settings.table_from"));
    if (t.source)
      parts.push(this.tr("settings.table_source", { source: t.source }));
    if (t.checked)
      parts.push(
        this.tr("settings.table_checked", {
          date: new Intl.DateTimeFormat(this.locale, {
            dateStyle: "short",
          }).format(new Date(`${t.checked.slice(0, 10)}T12:00:00`)),
        }),
      );
    if (t.value !== null && (own || t.incl_vat))
      parts.push(
        this.tr(
          t.incl_vat ? "settings.table_published" : "settings.table_value",
          {
            value: this.display(f, t.value),
          },
        ),
      );
    return html`<span class=${own ? "src" : "src tab"}
      >${parts.join(" · ")}</span
    >`;
  }

  @state() private domainErrors: Record<string, string> = {};

  private errorText(f: SettingField, code: string): string {
    if (code === "entity_domain")
      return this.tr("settings.errors.entity_domain", {
        domain: this.domainErrors[f.key] ?? f.domain,
      });
    if (code === "out_of_range" && f.min !== null && f.max !== null)
      return this.tr("settings.errors.range", {
        min: formatNumber(f.min, f.step, this.locale),
        max: formatNumber(f.max, f.step, this.locale),
        unit: f.unit ? ` ${f.unit}` : "",
      });
    return this.tr(`settings.errors.${code}`);
  }

  /**
   * Where "back" goes for an own value (6-12, no more dot and "standard: empty"): the table, the
   * automatic value, the standard, or empty. Null for a field you always fill in yourself (an amount
   * without standard, table or automatic value): there is nothing to go back to.
   */
  private returnTo(f: SettingField): string | null {
    // Choosing a supplier, country, region or grid area is a choice, not an own value.
    if (f.key.startsWith("tariff_") && f.kind === "select") return null;
    if (f.table?.value != null)
      return this.tr("settings.back_table", {
        value: formatNumber(f.table.value, f.step, this.locale),
      });
    if (f.auto_value != null)
      return this.tr("settings.back_auto", {
        value: this.display(f, f.auto_value),
      });
    if (f.default != null && !(Array.isArray(f.default) && !f.default.length))
      return this.tr("settings.back_default", {
        value: this.display(f, f.default),
      });
    return null;
  }

  /** An own value: changed, not equal to what ZEPHYR would use itself, and something to go back to. */
  private isOwn(f: SettingField): boolean {
    if (!this.isModified(f) || this.returnTo(f) === null) return false;
    const v = this.shown(f);
    if (f.table?.value != null && sameValue(Number(v), f.table.value))
      return false;
    if (f.auto_value != null && sameValue(Number(v), f.auto_value))
      return false;
    return true;
  }

  private display(f: SettingField, value: unknown): string {
    if (
      value === null ||
      value === undefined ||
      value === "" ||
      (Array.isArray(value) && !value.length)
    )
      return this.tr("settings.none");
    if (f.kind === "bool")
      return this.tr(value ? "settings.yes" : "settings.no");
    if (f.kind === "number")
      return `${formatNumber(Number(value), f.step, this.locale)}${f.unit ? ` ${f.unit}` : ""}`;
    if (f.kind === "select") {
      if (f.key === "tariff_supplier")
        return (
          f.choices?.find((c) => c.value === value)?.label ??
          this.tr("settings.own")
        );
      if (Array.isArray(value))
        return (value as string[])
          .map((v) => this.tr(`settings.options.${v}`))
          .join(", ");
      return this.optionText(f, String(value));
    }
    const ids = Array.isArray(value) ? (value as string[]) : [String(value)];
    return ids.map((e) => this.friendlyName(e) ?? e).join(", ");
  }

  /** Text of one option of a list; the preferred set by its number and product (OPDRACHT-ui-voorkeursset). */
  private optionText(f: SettingField, value: string): string {
    if (f.key === "preferred_set") {
      if (!value) return this.tr("settings.preferred_none");
      const set = this.sets?.sets.find((x) => String(x.number) === value);
      const label = this.tr("sets.set", { n: value });
      const own = (set?.name ?? "").trim();
      return set ? `${own || label} · ${set.model}` : label;
    }
    return this.tr(`settings.options.${value}`);
  }

  /**
   * Under "equal power" and "all sets active": when on with a preferred set, that option wins
   * (OPDRACHT-ui-voorkeursset §2).
   */
  private preferredOverruled(f: SettingField): TemplateResult | typeof nothing {
    const pref = this.fieldByKey("preferred_set");
    if (
      !overrulesPreferred(f.key, pref ? this.shown(pref) : null, this.shown(f))
    )
      return nothing;
    return html`<span class="meta warnline"
      >${this.tr("settings.preferred_overruled")}</span
    >`;
  }

  private meta(f: SettingField): TemplateResult | typeof nothing {
    const parts: string[] = [];
    const own = this.isOwn(f);
    const st = f.status;
    if (st) {
      if (st.state === "error")
        parts.push(this.tr(`settings.status.${st.reason ?? "unavailable"}`));
      else if (st.state === "unset")
        parts.push(this.tr("settings.status.unset"));
      else if (st.state === "missing")
        parts.push(
          this.tr("settings.status.missing", {
            entities: (st.entities ?? []).join(", "),
          }),
        );
      else if (st.state === "unavailable")
        parts.push(this.tr("settings.status.unavailable"));
      else if (st.mode !== undefined)
        parts.push(
          st.action
            ? this.tr("settings.status.climate", {
                mode: this.tr(`settings.options.${st.mode}`),
                action: this.tr(`settings.actions.${st.action}`),
              })
            : this.tr(`settings.options.${st.mode}`),
        );
      else if (st.no_step) parts.push(this.tr("settings.status.no_step"));
      else if (st.step_interval_s != null && st.step_kwh != null)
        parts.push(
          this.tr("settings.status.steps", {
            every: stepInterval(st.step_interval_s, this.locale),
            kwh: formatNumber(st.step_kwh, 0.01, this.locale),
          }),
        );
      else if (st.interval_s != null)
        parts.push(
          this.tr("settings.status.interval", {
            s: formatNumber(st.interval_s, 0.1, this.locale),
          }),
        );
      else if (st.price_slots != null)
        parts.push(this.tr("settings.status.slots", { n: st.price_slots }));
      else parts.push(this.tr("settings.status.ok"));
    }
    const canReset =
      own &&
      this.editable &&
      !(f.key in this.draft && this.draft[f.key] === RESET);
    if (!parts.length && !own) return nothing;
    const cls =
      st?.state === "error"
        ? "meta bad"
        : st && st.state !== "ok" && st.state !== "unset"
          ? "meta warn"
          : "meta";
    // 6-12: no dot and no "standard: empty"; an own value says where "back" goes.
    return html`${
      own
        ? html`<span class="meta own"
            >${this.tr("settings.own_value")}${
              canReset
                ? html` ·
                    <button
                      type="button"
                      class="link"
                      ?disabled=${this.busy}
                      @click=${() => this.reset(f)}
                    >
                      ${this.returnTo(f)}
                    </button>`
                : nothing
            }</span
          >`
        : nothing
    }${parts.length ? html`<span class=${cls}>${parts.join(" · ")}</span>` : nothing}`;
  }

  private control(f: SettingField, id: string): TemplateResult {
    const disabled =
      !this.editable || this.busy || (f.active === false && f.tariff);
    const value = controlValue(f, this.shownTariff(f));
    switch (f.kind) {
      case "bool":
        return html`<button
          id=${id}
          type="button"
          role="switch"
          class="switch"
          aria-checked=${value ? "true" : "false"}
          ?disabled=${disabled}
          @click=${() => this.change(f, !value)}
        >
          <span></span>
        </button>`;
      case "number":
        return html`<span class="num">
          <input
            id=${id}
            type="text"
            inputmode="decimal"
            placeholder=${f.auto_value != null ? this.tr("settings.auto") : ""}
            .value=${value === null || value === undefined ? "" : formatNumber(Number(value), f.step, this.locale)}
            ?disabled=${disabled}
            aria-invalid=${this.errors[f.key] ? "true" : "false"}
            @change=${(e: Event) => this.numberChanged(f, e.target as HTMLInputElement)}
            @keydown=${(e: KeyboardEvent) => e.key === "Enter" && (e.target as HTMLInputElement).blur()}
          />${f.unit ? html`<span class="unit">${f.unit}</span>` : nothing}
        </span>`;
      case "select":
        // OPDRACHT-tarieven-land-netgebied: country and region as buttons, the grid area of the
        // region only, the supplier as a search list of the country.
        if (f.key === "tariff_country" || f.key === "tariff_region")
          return this.single(f, id, (value as string | null) ?? null, disabled);
        if (f.key === "tariff_grid_area")
          return this.gridArea(
            f,
            id,
            (value as string | null) ?? null,
            disabled,
          );
        if (f.key === "tariff_supplier")
          return this.supplierPick(
            f,
            id,
            (value as string | null) ?? null,
            disabled,
          );
        if (f.multiple)
          return this.multi(f, id, (value as string[] | null) ?? [], disabled);
        // .value as well as ?selected: once the user picked an option, the browser no longer follows
        // the selected attribute, so a choice the panel makes itself (switching to Eigen tarieven by
        // typing an amount) stayed on the old supplier on screen (03-12).
        return html`<select
          id=${id}
          .value=${live(String(value ?? ""))}
          ?disabled=${disabled}
          @change=${(e: Event) => this.change(f, (e.target as HTMLSelectElement).value)}
        >
          ${(
            f.choices ?? f.options.map((o) => ({ value: o, label: null }))
          ).map(
            (c) =>
              html`<option value=${c.value} ?selected=${c.value === value}>
                ${c.label ?? (f.key === "tariff_supplier" ? this.tr("settings.own") : this.optionText(f, c.value))}
              </option>`,
          )}
        </select>`;
      case "entities":
        return this.entities(f, id, (value as string[] | null) ?? [], disabled);
      default:
        return this.entity(f, id, (value as string | null) ?? null, disabled);
    }
  }

  private numberChanged(f: SettingField, input: HTMLInputElement): void {
    const n = parseNumber(input.value, this.locale);
    if (n === null) {
      if (!input.value.trim() && f.optional) this.change(f, null);
      else this.localError(f, input.value.trim() ? "not_a_number" : "required");
      return;
    }
    this.change(f, n);
  }

  /** One choice as buttons (country, region). */
  private single(
    f: SettingField,
    id: string,
    value: string | null,
    disabled: boolean,
  ): TemplateResult {
    return html`<div
      id=${id}
      class="chips"
      role="radiogroup"
      aria-label=${this.label(f.key)}
    >
      ${f.options.map(
        (o) =>
          html`<button
            type="button"
            class="chip"
            role="radio"
            aria-checked=${o === value ? "true" : "false"}
            aria-pressed=${o === value ? "true" : "false"}
            ?disabled=${disabled || this.busy}
            @click=${() => (o === value ? undefined : this.changeTariffPlace(f, o))}
          >
            ${this.tr(`settings.options.${o}`)}
          </button>`,
      )}
    </div>`;
  }

  /**
   * Country or region changed: save it together with what no longer fits, so the backend does not
   * refuse it (a Dutch supplier in Belgium → own tariffs; a grid area of another region → empty).
   */
  private changeTariffPlace(f: SettingField, value: string): void {
    const supplier = this.fieldByKey("tariff_supplier");
    const area = this.fieldByKey("tariff_grid_area");
    const changes: Record<string, unknown> = { [f.key]: value };
    const reset: string[] = [];
    if (f.key === "tariff_country") {
      const country = supplier?.choices?.find(
        (c) => c.value === supplier.value,
      )?.country;
      if (country && country !== value) changes.tariff_supplier = "own";
      if (value !== "BE")
        for (const k of ["tariff_region", "tariff_grid_area"])
          if (this.fieldByKey(k)?.value != null) reset.push(k);
    } else if (area?.value) {
      const inRegion = (area.grid_areas?.[value] ?? []).some(
        (a) => a.value === area.value,
      );
      if (!inRegion) reset.push("tariff_grid_area");
    }
    const { [f.key]: _old, tariff_supplier: _s, ...errors } = this.errors;
    this.errors = errors;
    void this.send(changes, reset, f.key);
  }

  /** Core 0.12: Belgian prices need the grid area. */
  private gridAreaNeeded(): TemplateResult | typeof nothing {
    return this.view?.tariffs_missing?.includes("grid_area")
      ? html`<span class="warnline" role="note"
          >${this.tr("settings.grid_area_needed")}</span
        >`
      : nothing;
  }

  /** The grid areas of the chosen region only. */
  private gridArea(
    f: SettingField,
    id: string,
    value: string | null,
    disabled: boolean,
  ): TemplateResult {
    const rf = this.fieldByKey("tariff_region");
    // shown(): the region in the draft, else the stored one, else that of the chosen grid area.
    const region = rf ? ((this.shown(rf) as string | null) ?? null) : null;
    const areas = region ? (f.grid_areas?.[region] ?? []) : [];
    if (!region)
      return html`<span class="muted small"
          >${this.tr("settings.grid_area_region_first")}</span
        >${this.gridAreaNeeded()}`;
    return html`<div class="areapick">
      <select
        id=${id}
        .value=${live(value ?? "")}
        ?disabled=${disabled}
        @change=${(e: Event) => this.change(f, (e.target as HTMLSelectElement).value || null)}
      >
        <option value="" ?selected=${!value}>
          ${this.tr("settings.grid_area_pick")}
        </option>
        ${areas.map(
          (a) =>
            html`<option value=${a.value} ?selected=${a.value === value}>
              ${a.label}
            </option>`,
        )}
      </select>
      ${value ? nothing : this.gridAreaNeeded()}
      ${
        this.view?.capacity_tariff && value
          ? html`<div class="muted small">
              ${this.tr(
                this.view.capacity_tariff.incl_vat === false
                  ? "settings.capacity_tariff_excl"
                  : "settings.capacity_tariff",
                {
                  eur: formatNumber(
                    this.view.capacity_tariff.eur_per_kw_year,
                    0.01,
                    this.locale,
                  ),
                  min: formatNumber(
                    this.view.capacity_tariff.min_kw ?? 2.5,
                    0.1,
                    this.locale,
                  ),
                },
              )}
            </div>`
          : nothing
      }
    </div>`;
  }

  /** The supplier: a search list with only the suppliers of the chosen country. */
  private supplierPick(
    f: SettingField,
    id: string,
    value: string | null,
    disabled: boolean,
  ): TemplateResult {
    const cf = this.fieldByKey("tariff_country");
    const country =
      (cf ? (this.shown(cf) as string | null) : null) ??
      this.view?.tariff_country ??
      null;
    const options: PickOption[] = (f.choices ?? [])
      .filter(
        (c) =>
          !c.country || !country || c.country === country || c.value === value,
      )
      .map((c) => ({
        value: c.value,
        label: c.label ?? this.tr("settings.own"),
        popular: c.popular,
        meta: c.kind ? this.tr(`settings.contract_kind.${c.kind}`) : undefined,
      }));
    const pinned = (f.choices ?? [])
      .filter((c) => !c.country)
      .map((c) => c.value);
    const all = options.filter((o) => !pinned.includes(o.value)).length;
    // A fixed contract in Belgium: no rules yet; a note.
    const unsupported = this.view?.supplier_unsupported === true;
    // Core 0.13: no fixed fee in the table (Belgium) and no own Vast per maand.
    const noFee =
      this.view?.tariffs_missing?.includes("fixed_per_day") === true &&
      !this.fieldByKey("tariff_fixed_month")?.value;
    const supplierName =
      (f.choices ?? []).find((c) => c.value === value)?.label ?? value ?? "";
    // One column, right-aligned like every other field: the notes go under the field, so the
    // field does not jump to the left when there is a note (6-12).
    return html`<div class="areapick supplier">
      ${this.supplierPickInner(f, id, value, disabled, options, pinned, all)}${
        unsupported
          ? html`<span class="warnline" role="note"
              >${this.tr("settings.supplier_unsupported")}</span
            >`
          : nothing
      }${
        this.view?.tariffs_missing?.includes("supplier_values")
          ? html`<span class="warnline" role="note"
              >${this.tr("settings.supplier_values_missing")}</span
            >`
          : nothing
      }${
        noFee
          ? html`<span class="warnline" role="note"
              >${this.tr("settings.table_missing_fee", { supplier: supplierName })}</span
            >`
          : nothing
      }
    </div>`;
  }

  private supplierPickInner(
    f: SettingField,
    id: string,
    value: string | null,
    disabled: boolean,
    options: PickOption[],
    pinned: string[],
    all: number,
  ): TemplateResult {
    return html`<zephyr-pick
      id=${id}
      .options=${options}
      .pinned=${pinned}
      .value=${value}
      .label=${this.label(f.key)}
      .placeholder=${this.tr("settings.supplier_search")}
      .titles=${{
        popular: this.tr("settings.supplier_popular"),
        all: this.tr("settings.supplier_all", { n: all }),
        none: this.tr("settings.supplier_none"),
      }}
      ?disabled=${disabled}
      @pick=${(e: CustomEvent<string>) => this.change(f, e.detail)}
    ></zephyr-pick>`;
  }

  private multi(
    f: SettingField,
    id: string,
    value: string[],
    disabled: boolean,
  ): TemplateResult {
    return html`<div
      id=${id}
      class="chips"
      role="group"
      aria-label=${this.label(f.key)}
    >
      ${f.options.map(
        (o) =>
          html`<button
            type="button"
            class="chip"
            aria-pressed=${value.includes(o) ? "true" : "false"}
            ?disabled=${disabled}
            @click=${() => {
              const next = toggleChoice(value, o, f.options);
              if (next.length) this.change(f, next);
              else this.localError(f, "choose_one");
            }}
          >
            ${this.tr(`settings.options.${o}`)}
          </button>`,
      )}
    </div>`;
  }

  private choices(f: SettingField): EntityChoice[] {
    if (f.key.startsWith("airco.")) {
      const i = Number(f.key.split(".")[1]);
      const sug = this.view?.aircos?.find(
        (a) => a.id === this.aircoList()[i]?.id,
      )?.suggestions;
      if (f.device_class === "power|current")
        return suggestedFirst(
          [
            ...entityChoices(this.states, "sensor", "power"),
            ...entityChoices(this.states, "sensor", "current"),
          ],
          sug?.meter,
        );
      if (f.device_class === "voltage")
        return suggestedFirst(
          entityChoices(this.states, "sensor", "voltage"),
          sug?.voltage,
        );
    }
    if (f.key === "price_forecast_entity") return this.forecastChoices(f);
    return entityChoices(this.states, f.domain, f.device_class);
  }

  /** Price forecast: sensors of jeroen.nl and DynTarNL first, with the source in the name. */
  private forecastChoices(f: SettingField): EntityChoice[] {
    const sourceOf = (id: string): string | null => {
      const p = (this.platforms?.[id] ?? "").toLowerCase();
      if (p === "dyntarnl" || id.startsWith("sensor.dyntarnl"))
        return "DynTarNL";
      if (p.includes("jeroen") || id.includes("jeroen")) return "jeroen.nl";
      return null;
    };
    const all = entityChoices(this.states, f.domain, f.device_class);
    const found = all
      .filter((c) => sourceOf(c.id))
      .map((c) => {
        const src = sourceOf(c.id)!;
        const has = c.name
          .toLowerCase()
          .includes(src.split(".")[0].toLowerCase());
        return has ? c : { ...c, name: `${c.name} · ${src}` };
      });
    return [...found, ...all.filter((c) => !sourceOf(c.id))];
  }

  @state() private pickFor: string | null = null;
  @state() private pickQuery = "";
  @state() private pickIndex = 0;

  /** Entity picker with its own list: filters on any part of the name and the id (works in the apps too). */
  private picker(
    f: SettingField,
    id: string,
    text: string,
    disabled: boolean,
    pick: (entityId: string | null, raw: string) => void,
  ): TemplateResult {
    const choices = this.choices(f);
    const open = this.pickFor === id;
    const hits = open ? searchChoices(choices, this.pickQuery) : [];
    const commit = (raw: string) => {
      this.pickFor = null;
      const other = wrongDomain(raw, f.domain);
      const resolved = resolveEntity(raw, choices);
      if (!resolved && other) {
        this.domainErrors = { ...this.domainErrors, [f.key]: f.domain };
        this.localError(f, "entity_domain");
        return;
      }
      pick(resolved, raw);
    };
    const choose = (c: EntityChoice) => {
      this.pickFor = null;
      pick(c.id, c.id);
    };
    return html`<span class="pickwrap">
      <input
        id=${id}
        class="pick"
        type="text"
        role="combobox"
        aria-expanded=${open && hits.length ? "true" : "false"}
        aria-controls=${`${id}-list`}
        aria-autocomplete="list"
        placeholder=${this.tr("settings.choose_entity")}
        autocomplete="off"
        .value=${open ? this.pickQuery : text}
        ?disabled=${disabled}
        aria-invalid=${this.errors[f.key] ? "true" : "false"}
        @focus=${(e: Event) => {
          this.pickFor = id;
          this.pickQuery = "";
          this.pickIndex = 0;
          (e.target as HTMLInputElement).select();
        }}
        @input=${(e: Event) => {
          this.pickQuery = (e.target as HTMLInputElement).value;
          this.pickIndex = 0;
        }}
        @keydown=${(e: KeyboardEvent) => {
          if (!open) return;
          if (e.key === "ArrowDown")
            this.pickIndex = Math.min(hits.length - 1, this.pickIndex + 1);
          else if (e.key === "ArrowUp")
            this.pickIndex = Math.max(0, this.pickIndex - 1);
          else if (e.key === "Enter") {
            if (hits[this.pickIndex] && this.pickQuery.trim())
              choose(hits[this.pickIndex]);
            else commit(this.pickQuery);
          } else if (e.key === "Escape") this.pickFor = null;
          else return;
          e.preventDefault();
        }}
        @blur=${() => {
          if (this.pickFor !== id) return;
          const raw = this.pickQuery;
          this.pickFor = null;
          if (raw.trim()) commit(raw);
        }}
      />
      ${
        open && hits.length
          ? html`<ul class="picklist" id=${`${id}-list`} role="listbox">
              ${hits.map(
                (c, i) =>
                  html`<li
                    role="option"
                    aria-selected=${i === this.pickIndex ? "true" : "false"}
                    class=${i === this.pickIndex ? "on" : ""}
                    @mousedown=${(e: Event) => {
                      e.preventDefault(); // keep the focus until the choice is made
                      choose(c);
                    }}
                  >
                    <span>${c.name}</span><small>${c.id}</small>
                  </li>`,
              )}
            </ul>`
          : nothing
      }
    </span>`;
  }

  private entity(
    f: SettingField,
    id: string,
    value: string | null,
    disabled: boolean,
  ): TemplateResult {
    const current = value
      ? (this.choices(f).find((c) => c.id === value) ?? {
          id: value,
          name: this.friendlyName(value) ?? value,
        })
      : null;
    // OPDRACHT-ui-netbewaking-velden-en-sensorveld §2: the name in the field, the full id below it.
    const named = current && current.name !== current.id;
    return html`<span
      class="entitycol"
      title=${current ? choiceLabel(current) : ""}
      ><span class="entityrow">
        ${this.picker(
          f,
          id,
          current ? (named ? current.name : current.id) : "",
          disabled,
          (entityId, raw) => {
            if (entityId) this.change(f, entityId);
            else if (!raw.trim()) {
              if (f.optional) this.change(f, null);
              else this.localError(f, "required");
            } else this.localError(f, "entity_missing");
          },
        )}
        ${
          value && f.optional
            ? html`<button
                type="button"
                class="clear"
                ?disabled=${disabled}
                aria-label=${this.tr("settings.clear")}
                @click=${() => this.change(f, null)}
              >
                ×
              </button>`
            : nothing
        }
      </span>
      ${named && this.pickFor !== id ? html`<small class="eid">${current.id}</small>` : nothing}</span
    >`;
  }

  /** Where an inverter lies: in the list ``solar_shed_entities`` = shed, else roof (house picture). */
  private solarSpot(entity: string): "roof" | "shed" {
    const shed = this.fieldByKey("solar_shed_entities");
    const list = (shed ? this.shown(shed) : null) as string[] | null;
    return list?.includes(entity) ? "shed" : "roof";
  }

  private setSolarSpot(entity: string, spot: "roof" | "shed"): void {
    const shed = this.fieldByKey("solar_shed_entities");
    if (!shed) return;
    const list = ((this.shown(shed) as string[] | null) ?? []).filter(
      (e) => e !== entity,
    );
    this.change(shed, spot === "shed" ? [...list, entity] : list);
  }

  private entities(
    f: SettingField,
    id: string,
    value: string[],
    disabled: boolean,
  ): TemplateResult {
    return html`<div class="multi">
      ${
        value.length
          ? html`<ul class="elist">
              ${value.map(
                (e) =>
                  html`<li>
                    <span class="ename"
                      >${this.friendlyName(e) ?? e}${
                        this.friendlyName(e)
                          ? html`<small>${e}</small>`
                          : nothing
                      }</span
                    >
                    ${
                      f.key === "solar_power_entities"
                        ? html`<span
                            class="seg"
                            role="group"
                            aria-label=${this.tr("settings.solar_where")}
                          >
                            ${(["roof", "shed"] as const).map(
                              (w) =>
                                html`<button
                                  type="button"
                                  class=${this.solarSpot(e) === w ? "on" : ""}
                                  ?disabled=${disabled}
                                  @click=${() => this.setSolarSpot(e, w)}
                                >
                                  ${this.tr(`settings.solar_where_${w}`)}
                                </button>`,
                            )}
                          </span>`
                        : nothing
                    }
                    <button
                      type="button"
                      class="x"
                      ?disabled=${disabled}
                      aria-label=${`${this.tr("settings.remove")}: ${this.friendlyName(e) ?? e}`}
                      @click=${() =>
                        this.change(
                          f,
                          value.filter((v) => v !== e),
                        )}
                    >
                      ×
                    </button>
                  </li>`,
              )}
            </ul>`
          : nothing
      }
      ${this.picker(f, id, "", disabled, (entityId, raw) => {
        if (entityId) {
          if (!value.includes(entityId)) this.change(f, [...value, entityId]);
        } else if (raw.trim()) this.localError(f, "entity_missing");
      })}
    </div>`;
  }

  static override styles = css`
    :host {
      display: block;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      min-width: 0;
    }
    .skeleton {
      min-height: 300px;
    }
    .layout {
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      align-items: flex-start;
    }
    .groups {
      flex: 1 1 240px;
      max-width: 300px;
      padding: 10px;
      display: flex;
      flex-direction: column;
      gap: 2px;
    }
    .groups button {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      width: 100%;
      min-height: 44px;
      padding: 10px 14px;
      border: 0;
      border-radius: 10px;
      background: transparent;
      color: var(--z-text);
      font: inherit;
      font-size: 14px;
      text-align: left;
      cursor: pointer;
    }
    .groups button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .groups button {
      flex-direction: column;
      align-items: flex-start;
      justify-content: center;
      gap: 1px;
      text-align: left;
    }
    .groups small {
      font-size: 12px;
      font-weight: 400;
      color: var(--z-muted);
    }
    .groups button.on small {
      color: inherit;
      opacity: 0.7;
    }
    .subtabs {
      display: flex;
      gap: 2px;
      padding: 4px;
      align-self: flex-start;
      max-width: 100%;
      overflow-x: auto;
      border: 1px solid var(--z-border);
      border-radius: 999px;
      background: var(--z-track);
    }
    .subtabs button {
      display: flex;
      align-items: center;
      gap: 6px;
      min-height: 36px;
      padding: 0 16px;
      border: 0;
      border-radius: 999px;
      background: transparent;
      color: var(--z-text);
      font: inherit;
      font-weight: 600;
      white-space: nowrap;
      cursor: pointer;
    }
    .subtabs button.on {
      background: var(--z-text);
      color: var(--z-on-text);
    }
    .subtabs button:focus-visible {
      outline: 2px solid var(--z-charge);
      outline-offset: 2px;
    }
    .subtabs .dot {
      display: inline-block;
      width: 7px;
      height: 7px;
    }
    .groups button:focus-visible,
    .info:focus-visible {
      outline: 2px solid var(--z-charge);
      outline-offset: 2px;
    }
    .fields {
      flex: 999 1 520px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    .note {
      margin: 0;
      padding: 10px 14px;
      border-radius: 10px;
      background: var(--z-info-bg);
      font-size: 14px;
      line-height: 1.5;
    }
    .note a {
      margin-left: 6px;
      color: var(--z-charge);
      font-weight: 600;
    }
    .muted {
      margin: 0;
      font-size: 13px;
      color: var(--z-muted);
      line-height: 1.5;
    }
    ul {
      list-style: none;
      margin: 0;
      padding: 0;
    }
    li {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px 24px;
      padding: 16px 0;
      border-top: 1px solid var(--z-border);
    }
    li.inactive .control {
      opacity: 0.5;
    }
    .text {
      flex: 1 1 300px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      min-width: 0;
    }
    .labelrow {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    label {
      font-weight: 600;
      font-size: 15px;
    }
    .info {
      width: 24px;
      height: 24px;
      padding: 0;
      border-radius: 50%;
      border: 1px solid var(--z-charge);
      background: var(--z-card);
      color: var(--z-charge);
      font: inherit;
      font-size: 13px;
      font-weight: 700;
      font-style: italic;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .info.on {
      background: var(--z-charge);
      color: #fff;
    }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--z-deliver);
    }
    .help {
      font-size: 13px;
      line-height: 1.5;
      color: var(--z-muted);
    }
    .more {
      margin-top: 6px;
      padding: 12px 14px;
      border-radius: 10px;
      background: var(--z-info-bg);
      font-size: 13px;
      line-height: 1.6;
      white-space: pre-line;
      max-width: 640px;
    }
    .meta.own {
      color: var(--z-warn-text, #d9b48a);
    }
    .meta {
      font-size: 12px;
      color: var(--z-muted);
    }
    .meta.warn {
      color: var(--z-warn-text);
    }
    .control {
      flex: 0 1 auto;
      display: flex;
      align-items: center;
      min-height: 44px;
    }
    .num {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    input,
    select {
      min-height: 40px;
      box-sizing: border-box;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 8px;
      background: var(--z-bg);
      color: var(--z-text);
      font: inherit;
      font-size: 14px;
    }
    input {
      width: 110px;
      text-align: right;
      font-variant-numeric: tabular-nums;
    }
    select {
      max-width: 280px;
    }
    .unit {
      font-size: 13px;
      color: var(--z-muted);
      min-width: 44px;
    }
    .entity {
      font-size: 14px;
      max-width: 320px;
      overflow-wrap: anywhere;
      text-align: right;
    }
    .vac {
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding: 14px 16px;
      border-radius: 12px;
      border: 1px solid var(--z-border);
      background: var(--z-bg);
      margin-bottom: 8px;
    }
    .vac.on {
      border-color: var(--z-charge);
      background: var(--z-info-bg);
    }
    .vachead {
      display: flex;
      gap: 12px;
      align-items: flex-start;
    }
    .vachead p {
      margin: 2px 0 0;
      font-size: 13px;
      color: var(--z-muted);
    }
    .vacdot {
      width: 12px;
      height: 12px;
      margin-top: 4px;
      border-radius: 50%;
      background: var(--z-muted);
      flex: none;
    }
    .vac.on .vacdot {
      background: var(--z-charge);
    }
    .vacrow {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px 12px;
      font-size: 14px;
    }
    .vacrow input {
      min-width: 220px;
      min-height: 40px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-card);
      color: var(--z-text);
      font: inherit;
    }
    .vacrow button {
      min-height: 40px;
      padding: 0 16px;
      border-radius: 10px;
      font: inherit;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
    .pending,
    .saved {
      font-size: 11px;
      padding: 1px 8px;
      border-radius: 999px;
      background: var(--z-info-bg);
      color: var(--z-muted);
    }
    .saved {
      color: var(--z-good-text, var(--z-text));
      background: var(--z-good-bg, var(--z-info-bg));
    }
    .error {
      margin: 0;
      font-size: 13px;
      color: var(--z-bad-text, #b3261e);
    }
    [aria-invalid="true"] {
      border-color: var(--z-bad-text, #b3261e);
    }
    .link {
      padding: 0;
      border: 0;
      background: none;
      color: var(--z-charge);
      font: inherit;
      font-weight: 600;
      cursor: pointer;
      text-align: left;
    }
    ul.house {
      list-style: none;
      margin: 0 0 8px;
      padding: 0;
    }
    ul.house li {
      display: grid;
      grid-template-columns: 200px 1fr;
      gap: 10px 20px;
      padding: 14px 0;
      border-bottom: 1px solid var(--z-border);
    }
    .hname {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      text-align: left;
      justify-self: stretch;
      justify-content: flex-start;
    }
    .applintro {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 16px;
    }
    .applintro p {
      margin: 0;
    }
    .applintro button {
      flex: none;
    }
    .hname .confirm {
      font-size: 12.5px;
      color: var(--z-warn-text);
    }
    .hname .link.small {
      font-size: 12px;
      padding: 0;
    }
    .link.danger {
      color: #ff8a8a;
    }
    .nameline {
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
    .hname .pen {
      flex: none;
      min-height: 0;
      padding: 0 2px;
      border: 0;
      border-radius: 4px;
      background: none;
      box-shadow: none;
      color: var(--z-muted);
      font: inherit;
      font-size: 13px;
      cursor: pointer;
    }
    .hname .pen:hover,
    .hname .pen:focus-visible {
      color: var(--z-text);
    }
    .hname .nameinput {
      width: 100%;
      max-width: 200px;
      font-weight: 600;
    }
    .hname small.warn {
      color: var(--z-warn-text);
    }
    .hname small.error {
      color: var(--z-error, #ff8a8a);
    }
    .hname small {
      color: var(--z-muted);
      font-size: 12px;
      font-weight: 400;
    }
    .parts {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
    }
    .part {
      font: inherit;
      font-size: 12px;
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid var(--z-line, var(--divider-color));
      background: transparent;
      color: var(--secondary-text-color);
      cursor: pointer;
    }
    .part.on {
      background: var(--z-accent-soft, rgba(3, 169, 244, 0.15));
      border-color: var(--z-accent, var(--primary-color));
      color: var(--primary-text-color);
    }
    .part:disabled {
      cursor: default;
      opacity: 0.6;
    }
    .hfields {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: 10px 14px;
      align-items: end;
    }
    .hfields label {
      font-weight: 400;
      text-align: left;
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 12.5px;
      color: var(--z-muted);
    }
    .hfields input[type="time"] {
      min-height: 40px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-card);
      color: var(--z-text);
      font: inherit;
    }
    .hfields label.check {
      flex-direction: row;
      align-items: center;
      gap: 8px;
      min-height: 40px;
      color: var(--z-text);
      font-size: 13.5px;
    }
    .hfields label.wide {
      grid-column: 1 / -1;
    }
    .hfields input[type="checkbox"] {
      width: 20px;
      height: 20px;
      min-width: 0;
      min-height: 0;
      margin: 0;
      accent-color: var(--z-charge);
    }
    @media (max-width: 700px) {
      ul.house li {
        grid-template-columns: 1fr;
      }
    }
    .hfields select {
      min-height: 40px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-card);
      color: var(--z-text);
      font: inherit;
    }
    .setsblk {
      margin: 0 0 14px;
      border: 1px solid var(--z-border);
      border-radius: 12px;
    }
    .sbh {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 4px 12px;
      padding: 12px 14px 6px;
    }
    .sbh span {
      color: var(--z-muted);
      font-size: 12.5px;
    }
    .setsblk ul li {
      flex-wrap: nowrap;
      align-items: center;
      gap: 12px;
      padding: 10px 14px;
    }
    .setsblk li.off {
      opacity: 0.6;
    }
    .sn {
      min-width: 140px;
      font-weight: 600;
    }
    .sm {
      flex: 1;
      min-width: 0;
      color: var(--z-muted);
      font-size: 13px;
    }
    .ph {
      padding: 1px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 600;
      white-space: nowrap;
    }
    .ph.L1 {
      background: color-mix(in srgb, #f2a900 22%, transparent);
    }
    .ph.L2 {
      background: color-mix(in srgb, #3d7be6 26%, transparent);
    }
    .ph.L3 {
      background: color-mix(in srgb, #16917a 28%, transparent);
    }
    .ph.unk {
      background: var(--z-track);
      color: var(--z-muted);
    }
    .pen {
      display: inline-grid;
      place-items: center;
      width: 30px;
      height: 30px;
      padding: 0;
      border: 1px solid var(--z-border);
      border-radius: 8px;
      background: none;
      color: var(--z-muted);
      font: inherit;
      cursor: pointer;
    }
    .setsblk .warnl {
      margin: 0;
      padding: 0 14px 12px;
      color: var(--z-warn-text);
      font-size: 12.5px;
    }
    @media (max-width: 600px) {
      .setsblk ul li {
        flex-wrap: wrap;
      }
      .sm {
        flex-basis: 100%;
        order: 3;
      }
    }
    li.pbox {
      display: block;
      margin: 8px 0 4px;
      padding: 12px 14px;
      border: 1px solid var(--z-border);
      border-radius: 12px;
      background: var(--z-track);
    }
    .pgrid {
      display: grid;
      grid-template-columns: 40px minmax(0, 1fr);
      gap: 8px 10px;
      align-items: center;
      margin-top: 10px;
    }
    .pgrid.pair {
      grid-template-columns: 40px minmax(0, 1fr) minmax(0, 1fr);
    }
    .pgrid .ph {
      color: var(--z-muted);
      font-size: 11.5px;
      font-weight: 600;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }
    .pcell {
      min-width: 0;
    }
    .pcell .entityrow,
    .pcell .pickwrap {
      display: flex;
      width: 100%;
      min-width: 0;
    }
    .pcell .pickwrap {
      flex: 1;
    }
    .pcell input.pick {
      width: 100%;
      max-width: none;
    }
    .sr {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0 0 0 0);
    }
    li.cbox {
      display: block;
      margin: 8px 0 4px;
      padding: 12px 14px 4px;
      border: 1px solid var(--z-border);
      border-radius: 12px;
      background: var(--z-track);
    }
    li.cbox > ul > li:first-child,
    li.cbox li.or + li {
      border-top: 0;
    }
    .cbh {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
    }
    .cbh b {
      font-size: 15px;
    }
    .cbh span,
    .cbd {
      color: var(--z-muted);
      font-size: 12.5px;
    }
    .cbd {
      margin: 4px 0 8px;
    }
    li.or {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 2px 0;
      border-top: 0;
      color: var(--z-muted);
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.06em;
    }
    li.or::before,
    li.or::after {
      content: "";
      flex: 1;
      height: 1px;
      background: var(--z-border);
    }
    li.subhead {
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding: 14px 0 0;
    }
    li.sbox > .warnline {
      margin: 0 0 10px;
    }
    li.tbox .cbh {
      justify-content: flex-start;
      align-items: center;
    }
    li.tbox > .warnline {
      margin: 0 0 10px;
    }
    li.tbox .more {
      white-space: normal;
    }
    ul.tmore {
      margin: 0;
      padding-left: 18px;
    }
    ul.tmore li {
      display: list-item;
      padding: 2px 0;
      border: 0;
    }
    .dir {
      margin-left: 10px;
      min-width: 9.5em;
      color: var(--z-muted);
      font-size: 12.5px;
      white-space: nowrap;
    }
    .tip {
      display: block;
      margin-top: 4px;
      color: var(--z-muted);
      font-size: 12.5px;
    }
    .tip.on {
      color: var(--z-accent, #4a8cff);
    }
    .src {
      color: var(--z-muted);
      font-size: 11.5px;
    }
    li.srcwide {
      display: block;
      padding-top: 0;
    }
    .srcwhy {
      margin: -2px 0 6px 34px;
    }
    .srchow summary {
      cursor: pointer;
      font-weight: 600;
      margin-top: 6px;
    }
    .srchow p {
      margin: 6px 0 0;
    }
    .meta.bad {
      color: var(--z-bad-text);
      font-weight: 600;
    }
    .srclist {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 4px;
    }
    .psrc {
      display: grid;
      grid-template-columns: 18px 1fr auto;
      align-items: center;
      gap: 10px;
      width: 100%;
      text-align: left;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid var(--z-border);
      background: transparent;
      color: var(--z-text);
      font: inherit;
      cursor: pointer;
    }
    .psrc.on {
      border-color: var(--z-accent, #6ea8ff);
      background: color-mix(in srgb, var(--z-accent, #6ea8ff) 10%, transparent);
    }
    .psrc.off {
      cursor: default;
      opacity: 0.55;
    }
    .psrc .radio {
      width: 14px;
      height: 14px;
      border-radius: 50%;
      border: 2px solid var(--z-muted);
      box-sizing: border-box;
    }
    .psrc.on .radio {
      border: 4px solid var(--z-accent, #6ea8ff);
    }
    .sname small {
      display: block;
      font-size: 11.5px;
      color: var(--z-muted);
    }
    .chips {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }
    .chips .kindsub {
      flex-basis: 100%;
    }
    .areapick.supplier .warnline {
      max-width: 420px;
      text-align: left;
    }
    .areapick {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 4px;
      text-align: right;
    }
    .chip {
      padding: 1px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      white-space: nowrap;
      background: var(--z-track);
      color: var(--z-muted);
    }
    .chip.good {
      background: color-mix(in srgb, #5fb37f 22%, transparent);
      color: #8fd3a8;
    }
    .chip.bad {
      background: color-mix(in srgb, #e06c6c 22%, transparent);
      color: #f0a0a0;
    }
    .chip.warn {
      background: color-mix(in srgb, #e8954a 22%, transparent);
      color: #f2b885;
    }
    .chip.rec {
      background: color-mix(in srgb, var(--z-accent, #6ea8ff) 25%, transparent);
      color: var(--z-text);
    }
    .srcchange {
      align-self: flex-start;
      padding: 2px 0 0;
    }
    .linkbtn {
      background: none;
      border: 0;
      padding: 0 0 0 6px;
      color: var(--z-accent, #6ea8ff);
      font: inherit;
      cursor: pointer;
      text-decoration: underline;
    }
    .warnline {
      color: var(--z-warn-text, #7a4a06);
      background: var(--z-warn-bg, #fdf0dc);
      border-radius: 8px;
      padding: 6px 10px;
      font-size: 12.5px;
    }
    .pickwrap {
      position: relative;
      display: inline-block;
      flex: 1 1 auto;
      min-width: 0;
    }
    .pickwrap .pick {
      width: 100%;
    }
    .picklist {
      position: absolute;
      z-index: 5;
      left: 0;
      right: 0;
      top: calc(100% + 4px);
      margin: 0;
      padding: 0;
      list-style: none;
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 10px;
      box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12);
      max-height: 300px;
      overflow: auto;
    }
    .picklist li {
      display: flex;
      flex-direction: column;
      padding: 8px 10px;
      border-top: 1px solid var(--z-border);
      cursor: pointer;
    }
    .picklist li:first-child {
      border-top: 0;
    }
    .picklist li.on,
    .picklist li:hover {
      background: color-mix(in srgb, var(--z-charge) 10%, var(--z-card));
    }
    .picklist small {
      color: var(--z-muted);
      font-size: 11.5px;
      word-break: break-all;
    }
    .entityrow {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    /* Wide enough for long sensor names (OPDRACHT-ui-netbewaking-velden-en-sensorveld §2). */
    input.pick {
      width: 280px;
      max-width: 70vw;
      text-align: left;
    }
    /* Every sensor field the same width at rest; wider while choosing (name and id fit). */
    .entityrow > .pickwrap,
    .multi .pickwrap {
      flex: 0 0 auto;
      width: 280px;
      max-width: 70vw;
      transition: width 0.15s ease;
    }
    .entityrow > .pickwrap:focus-within,
    .multi .pickwrap:focus-within {
      width: clamp(280px, 32vw, 520px);
    }
    .multi .pickwrap .pick {
      width: 100%;
    }
    /* A sensor field keeps its width; the help text next to it wraps instead. */
    .control:has(.entitycol) {
      flex-shrink: 0;
    }
    .entitycol {
      display: inline-flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 3px;
      min-width: 0;
    }
    .eid {
      max-width: 280px;
      font-size: 11.5px;
      color: var(--z-muted);
      word-break: break-all;
      padding-left: 2px;
    }
    .clear,
    .x {
      width: 32px;
      height: 32px;
      padding: 0;
      border: 0;
      border-radius: 50%;
      background: transparent;
      color: var(--z-muted);
      font-size: 18px;
      cursor: pointer;
    }
    .multi {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 8px;
    }
    /* Chosen sensors under each other, as wide as the field, name with the id below (07-12). */
    .elist {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 6px;
      width: 100%;
    }
    /* A field with chosen sensors: wider on a desktop, so a name fits on one line; the picker
       below just as wide. */
    .multi:has(.elist) {
      width: clamp(280px, 32vw, 440px);
      max-width: 70vw;
      align-items: stretch;
    }
    .multi:has(.elist) .pickwrap,
    .multi:has(.elist) .pickwrap:focus-within {
      width: 100%;
      max-width: none;
    }
    .elist li {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 7px 8px 7px 12px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: color-mix(in srgb, var(--z-charge) 10%, transparent);
    }
    .seg {
      display: inline-flex;
      border: 1px solid var(--z-border);
      border-radius: 999px;
      overflow: hidden;
      flex: none;
    }
    .seg button {
      border: 0;
      background: transparent;
      color: var(--z-muted);
      font: inherit;
      font-size: 12px;
      padding: 3px 10px;
      cursor: pointer;
    }
    .seg button.on {
      background: var(--z-text);
      color: var(--z-bg);
      font-weight: 600;
    }
    .ename {
      flex: 1;
      min-width: 0;
      font-size: 13px;
      font-weight: 600;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .ename small {
      display: block;
      font-weight: 400;
      font-size: 11.5px;
      color: var(--z-muted);
      word-break: break-all;
    }
    .aircos {
      display: flex;
      flex-direction: column;
      gap: 10px;
      margin-bottom: 14px;
    }
    .aircos h3 {
      margin: 0;
      font-size: 16px;
    }
    .aircos p {
      margin: 0;
    }
    /* OPDRACHT-afknijpen-meerdere-omvormers */
    .invs {
      margin: 4px 0 8px;
    }
    .inv {
      background: var(--z-card);
    }
    .inv.fixed {
      border: 1px dashed color-mix(in srgb, var(--z-muted) 55%, transparent);
      background: transparent;
    }
    .inv.fixed .hint {
      display: block;
      font-size: 12.5px;
    }
    .inv .aname {
      flex: 0 1 240px;
    }
    .inv.fixed .achead {
      justify-content: flex-start;
      margin-bottom: 4px;
    }
    .inv .achead .link {
      margin-left: auto;
    }
    .fixname {
      font-size: 15px;
    }
    .role {
      flex: none;
      padding: 2px 9px;
      border: 1px solid var(--z-border);
      border-radius: 99px;
      color: var(--z-muted);
      font-size: 12px;
      white-space: nowrap;
    }
    .role.regulator {
      color: var(--z-charge);
      border-color: color-mix(in srgb, var(--z-charge) 45%, transparent);
    }
    .role.unit {
      color: var(--z-warn-text);
      border-color: color-mix(in srgb, var(--z-warn-text) 45%, transparent);
    }
    .role.export_limit {
      color: var(--z-export);
      border-color: color-mix(in srgb, var(--z-export) 45%, transparent);
    }
    .ac {
      border: 1px solid var(--z-border);
      border-radius: 12px;
      padding: 12px 14px;
    }
    .achead {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 10px;
    }
    .aname {
      flex: 1;
      min-width: 0;
      max-width: 320px;
      padding: 6px 8px;
      border: 1px solid transparent;
      border-radius: 8px;
      background: transparent;
      color: var(--z-text);
      font: inherit;
      font-size: 15px;
      font-weight: 600;
      text-align: left;
    }
    .aname:hover,
    .aname:focus {
      border-color: var(--z-border);
    }
    .agrid {
      display: grid;
      grid-template-columns: minmax(120px, 190px) 1fr;
      gap: 8px 12px;
      align-items: start;
      font-size: 13px;
    }
    .agrid > label,
    .agrid > .alabel {
      padding-top: 8px;
      color: var(--z-muted);
      font-size: 13px;
      font-weight: 500;
    }
    .snote {
      margin: 0;
      padding: 8px 10px;
      border-radius: 8px;
      font-size: 13px;
      background: color-mix(in srgb, var(--z-charge) 12%, transparent);
    }
    .snote + .link {
      align-self: flex-start;
      padding: 4px 0 0;
    }
    .snote.warn {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .kindhead {
      margin: 8px 0 -4px;
      font-size: 12px;
      font-weight: 600;
      color: var(--z-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .addcounter {
      font-size: 13px;
      padding: 0;
      align-self: flex-start;
      text-align: left;
    }
    .tbox {
      grid-column: 1 / -1;
      margin-top: 4px;
      padding: 12px 14px;
      border-radius: 10px;
      background: color-mix(in srgb, var(--z-charge) 12%, transparent);
      border: 1px solid color-mix(in srgb, var(--z-charge) 35%, transparent);
      display: grid;
      gap: 10px;
    }
    .tlearn p {
      margin: 0;
      font-size: 13px;
    }
    .tlearn {
      display: grid;
      gap: 4px;
    }
    .agrid.weather {
      margin-top: 4px;
    }
    .agrid .chips {
      justify-content: flex-start;
      flex-wrap: wrap;
    }
    .achead .link {
      font-size: 13px;
      font-weight: 500;
      color: var(--z-muted);
    }
    .afield {
      display: flex;
      flex-direction: column;
      gap: 3px;
      min-width: 0;
    }
    .afield .hint {
      color: var(--z-muted);
      font-size: 12px;
    }
    .addac {
      padding: 10px;
      border: 1px dashed var(--z-border);
      border-radius: 12px;
      background: none;
      color: var(--z-muted);
      font: inherit;
      cursor: pointer;
    }
    @media (max-width: 600px) {
      .agrid {
        grid-template-columns: 1fr;
      }
      .agrid > label,
      .agrid > .alabel {
        padding-top: 0;
      }
    }
    .chips {
      display: flex;
      flex-wrap: wrap;
      justify-content: flex-end;
      gap: 6px;
      margin: 0;
      padding: 0;
      list-style: none;
    }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 2px;
      min-height: 36px;
      padding: 0 12px;
      border: 1px solid var(--z-border);
      border-radius: 999px;
      background: var(--z-bg);
      color: var(--z-text);
      font: inherit;
      font-size: 13px;
      cursor: pointer;
    }
    li.chip {
      padding: 0 2px 0 12px;
      border-top: 1px solid var(--z-border);
    }
    .chip[aria-pressed="true"],
    .chip.on {
      background: var(--z-info-bg);
      border-color: var(--z-charge);
      font-weight: 600;
    }
    .bar {
      position: sticky;
      bottom: 12px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 12px 14px;
      border-radius: 12px;
      background: var(--z-card);
      border: 1px solid var(--z-charge);
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
    }
    .barrow {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      font-size: 14px;
    }
    .buttons {
      display: flex;
      gap: 8px;
    }
    .buttons button {
      min-height: 40px;
      padding: 0 16px;
      border-radius: 10px;
      font: inherit;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
    .ghost {
      border: 1px solid var(--z-border);
      background: transparent;
      color: var(--z-text);
    }
    .primary {
      border: 0;
      background: var(--z-text);
      color: var(--z-on-text);
    }
    .switch {
      width: 48px;
      height: 28px;
      padding: 0;
      border-radius: 999px;
      border: 0;
      background: var(--z-track);
      position: relative;
      cursor: pointer;
    }
    .switch span {
      position: absolute;
      top: 3px;
      left: 3px;
      width: 22px;
      height: 22px;
      border-radius: 50%;
      background: var(--z-card);
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.2);
      transition: left 0.15s;
    }
    .switch[aria-checked="true"] {
      background: var(--z-charge);
    }
    .switch[aria-checked="true"] span {
      left: 23px;
    }
    :disabled {
      cursor: not-allowed;
    }
    @media (max-width: 700px) {
      .card {
        padding: 16px;
      }
      .groups {
        max-width: none;
        flex-direction: row;
        flex-wrap: wrap;
      }
      .groups small {
        display: none;
      }
      .groups button {
        width: auto;
      }
      .control {
        width: 100%;
      }
      .entitycol,
      .entityrow,
      .control .pickwrap {
        width: 100%;
      }
      .entityrow {
        display: flex;
      }
      .multi:has(.elist) {
        width: 100%;
        max-width: none;
      }
      .control .pickwrap,
      .entityrow > .pickwrap,
      .multi .pickwrap,
      .entityrow > .pickwrap:focus-within,
      .multi .pickwrap:focus-within {
        flex: 1;
        width: auto;
        max-width: none;
        min-width: 0;
      }
      input.pick {
        width: 100%;
        max-width: none;
      }
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "zephyr-settings": ZephyrSettings;
  }
}
