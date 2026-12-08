// ZEPHYR panel (M6, SPEC-ui). UI-1: header, menu and the three cards of *Now* on the Plan screen.
import type { ForecastPanelView } from "./forecast-quality";
import {
  type LinkEvent,
  type LinkStatus,
  linkStep,
  NOT_LOADED_RETRY_MS,
} from "./reload";
import { element } from "./define";
import {
  LitElement,
  css,
  html,
  nothing,
  svg,
  type PropertyValues,
  type TemplateResult,
} from "lit";
import { property, state } from "lit/decorators.js";

import {
  clock,
  day,
  euro,
  kwh,
  minutesUntil,
  percent,
  sameDay,
  watts,
  number,
} from "./format";
import { language, t, type Lang } from "./i18n";
import { aircoLine } from "./airco";
import {
  blocksFor,
  days,
  quartersOf,
  solarCharge,
  SOLAR_LINE_KWH,
  stats,
  type Period,
  type PlanBlock,
  type PlanView,
  type WhyNote,
} from "./plan";
import { storedPeriod } from "./prices-plan";
import "./prices-plan";
import "./sets";
import type { BatteryDaysView, SetsView } from "./sets";
import "./settings";
import { priceReplaced } from "./settings";
import type { PriceSourcesView, SettingsView } from "./settings";
import type { SetResult } from "./settings-edit";
import { blockerText, type EventsView } from "./diag";
import { setNames, socBand, socFill } from "./sets";
import "./diagnostics";
import "./savings";
import "./appliances";
import type { AppliancesView, PlanOptions } from "./appliances";
import "./stroom";
import type { StroomView } from "./stroom";
import type { PlanCheckView } from "./diag";
import type { BackfillRequest, BackfillResult, SavingsView } from "./savings";
import type { ExportResult, SelfUseAction } from "./diagnostics";
import { selfUseShown, type SelfUseView } from "./self-use";
import {
  normalizeSmallPower,
  type RawSmallPower,
  type SmallPowerAction,
  type SmallPowerView,
} from "./small-power";
import { actionFill, theme } from "./theme";
import {
  NOW_ROW_MIN_W,
  nowNote,
  batteryEta,
  nowBattery,
  nowFlows,
  nowRows,
  p1Display,
  versionState,
  zephyrUpdate,
  type NowRow,
  type NowSource,
  type UpdateState,
} from "./now";
import type {
  HomeAssistant,
  Now,
  PanelInfo,
  PlanNow,
  SubscribeEvent,
} from "./types";

type View = "plan" | "stroom" | "sets" | "savings" | "settings" | "diagnostics";
type Status = LinkStatus;

const DEFAULT_STATIC = "/zephyr_static";
const FONTS: [string, number, string][] = [
  ["Inter", 400, "inter-latin-400-normal.woff2"],
  ["Inter", 600, "inter-latin-600-normal.woff2"],
  ["Inter", 700, "inter-latin-700-normal.woff2"],
  ["Space Grotesk", 700, "space-grotesk-latin-700-normal.woff2"],
];

/** @font-face must live in the document, not in the shadow root. Once per page. */
function loadFonts(base: string): void {
  const id = "zephyr-fonts";
  if (document.getElementById(id)) return;
  const style = document.createElement("style");
  style.id = id;
  style.textContent = FONTS.map(
    ([family, weight, file]) =>
      `@font-face{font-family:"${family}";font-style:normal;font-weight:${weight};font-display:swap;src:url("${base}/fonts/${file}") format("woff2");}`,
  ).join("\n");
  document.head.appendChild(style);
}

/** Settings groups the panel does not show (the backend still has them). */
const HIDDEN_GROUPS = ["testing"];

@element("zephyr-panel")
export class ZephyrPanel extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @property({ type: Boolean }) narrow = false;
  @property({ attribute: false }) panel?: PanelInfo;

  @state() private now?: Now;
  @state() private status: Status = "loading";
  @state() private view: View = "plan";
  @state() private clockMs = Date.now();
  @state() private planView?: PlanView;
  @state() private setsView?: SetsView;
  @state() private selfUse?: SelfUseView;
  @state() private smallPower?: SmallPowerView;
  /** OPDRACHT-prijsverwachting §2.6: the forecast quality per source (Diagnose). */
  @state() private forecastQuality?: ForecastPanelView;
  @state() private batteryDays?: BatteryDaysView;
  private batteryDaysAt = 0;
  @state() private settingsView?: SettingsView;
  @state() private period: Period = storedPeriod();
  @state() private eventsView?: EventsView;
  @state() private savingsView?: SavingsView;
  @state() private stroomView?: StroomView;
  @state() private appliancesView?: AppliancesView;
  /** Group to open in Instellingen (a link from elsewhere, e.g. the negative-price notice). */
  @state() private openGroup: string | null = null;
  private appliancesFor: number | null = null;
  @state() private planCheck?: PlanCheckView;
  @state() private confirmLive = false;
  @state() private confirmUpdate = false;
  @state() private controlBusy = false;
  @state() private controlError: string | null = null;
  @state() private pendingMode: string | null = null;
  private pendingTimer?: number;

  private setsTimer?: number;

  private planFor = "";
  private planBusy = false;
  private planTimer?: number;

  private unsubscribe?: () => Promise<void>;
  private subscribing = false;
  private retryTimer?: number;
  /** Start of a reload (or of the first subscribe), for the 60 s grace; null once data came. */
  private reloadSince: number | null = null;
  private clockTimer?: number;
  private watchedConnection?: HomeAssistant["connection"];

  private get base(): string {
    return this.panel?.config?.static ?? DEFAULT_STATIC;
  }

  private get uiLang(): Lang {
    return language(this.hass?.locale?.language ?? this.hass?.language);
  }

  private get locale(): string {
    return this.hass?.locale?.language ?? this.hass?.language ?? "en";
  }

  private get timeZone(): string {
    return (
      this.hass?.config.time_zone ??
      Intl.DateTimeFormat().resolvedOptions().timeZone
    );
  }

  private tr(
    key: string,
    params: Record<string, string | number> = {},
  ): string {
    return t(this.uiLang, key, params);
  }

  override connectedCallback(): void {
    super.connectedCallback();
    loadFonts(this.base);
    this.clockTimer = window.setInterval(
      () => (this.clockMs = Date.now()),
      30_000,
    );
    // The running quarter moves on even without a new plan.
    this.planTimer = window.setInterval(
      () => void this.loadPlan(true),
      300_000,
    );
    if (this.hass) void this.subscribe();
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearInterval(this.clockTimer);
    window.clearInterval(this.planTimer);
    window.clearInterval(this.setsTimer);
    window.clearTimeout(this.retryTimer);
    this.watch(undefined);
    void this.stop();
  }

  protected override updated(changed: PropertyValues<this>): void {
    if (!changed.has("hass") || !this.hass) return;
    this.toggleAttribute("dark", Boolean(this.hass.themes?.darkMode));
    if (this.hass.connection !== this.watchedConnection)
      this.watch(this.hass.connection);
    if (
      !this.unsubscribe &&
      !this.subscribing &&
      this.status !== "disconnected"
    )
      void this.subscribe();
  }

  // --- connection ------------------------------------------------------------

  private readonly onReady = (): void => {
    this.status = "loading";
    void this.subscribe();
  };

  private readonly onDisconnected = (): void => {
    this.unsubscribe = undefined;
    this.status = "disconnected";
  };

  private watch(connection: HomeAssistant["connection"] | undefined): void {
    this.watchedConnection?.removeEventListener("ready", this.onReady);
    this.watchedConnection?.removeEventListener(
      "disconnected",
      this.onDisconnected,
    );
    this.watchedConnection = connection;
    connection?.addEventListener("ready", this.onReady);
    connection?.addEventListener("disconnected", this.onDisconnected);
  }

  private async subscribe(): Promise<void> {
    if (!this.hass || this.subscribing || this.unsubscribe) return;
    this.subscribing = true;
    window.clearTimeout(this.retryTimer);
    try {
      this.unsubscribe =
        await this.hass.connection.subscribeMessage<SubscribeEvent>(
          (event) => this.onEvent(event),
          {
            type: "zephyr/subscribe",
          },
        );
    } catch (err) {
      if ((err as { code?: string }).code === "not_loaded") {
        this.link({ type: "not_loaded", at: Date.now() });
      } else this.retry(NOT_LOADED_RETRY_MS);
    } finally {
      this.subscribing = false;
    }
  }

  private async stop(): Promise<void> {
    const unsubscribe = this.unsubscribe;
    this.unsubscribe = undefined;
    try {
      await unsubscribe?.();
    } catch {
      // Already closed by Home Assistant.
    }
  }

  /** Fetch prices and plan when there is a new plan (or when ``force``). */
  /** For the RTE on the card Accu; changes slowly, so at most every 15 minutes. */
  private async loadBatteryDays(): Promise<void> {
    if (!this.hass || Date.now() - this.batteryDaysAt < 15 * 60_000) return;
    this.batteryDaysAt = Date.now();
    try {
      this.batteryDays = await this.hass.callWS<BatteryDaysView>({
        type: "zephyr/battery_days",
      });
      this.batteryDaysAt = Date.now();
    } catch {
      // Older backend or not loaded yet: no RTE.
    }
  }

  private async loadPlan(force = false): Promise<void> {
    const now = this.now;
    if (!this.hass || !now?.price_entity || this.planBusy) {
      if (now && !now.price_entity) this.planView = undefined;
      return;
    }
    const key = now.plan?.calculated_at ?? "none";
    if (!force && key === this.planFor) return;
    this.planBusy = true;
    try {
      this.planView = await this.hass.callWS<PlanView>({ type: "zephyr/plan" });
      this.planFor = key;
    } catch {
      // Not loaded or no price source: the cards above already say so.
    } finally {
      this.planBusy = false;
    }
  }

  /** Appliances and their planned runs, fetched again when the revision changes. */
  private async loadAppliances(): Promise<void> {
    const rev = this.now?.appliances_revision;
    if (
      !this.hass ||
      rev === null ||
      rev === undefined ||
      rev === this.appliancesFor
    )
      return;
    this.appliancesFor = rev;
    try {
      this.appliancesView = await this.hass.callWS<AppliancesView>({
        type: "zephyr/appliances",
      });
    } catch {
      this.appliancesFor = null;
    }
  }

  private planAppliance = async (
    id: string,
    options: PlanOptions,
  ): Promise<void> => {
    if (!this.hass) return;
    try {
      this.appliancesView = await this.hass.callWS<AppliancesView>({
        type: "zephyr/appliances/plan",
        appliance: id,
        ...options,
      });
    } catch (err) {
      this.controlError = (err as { message?: string })?.message ?? String(err);
    }
  };

  private clearAppliance = async (id: string): Promise<void> => {
    if (!this.hass) return;
    try {
      this.appliancesView = await this.hass.callWS<AppliancesView>({
        type: "zephyr/appliances/clear",
        appliance: id,
      });
    } catch (err) {
      this.controlError = (err as { message?: string })?.message ?? String(err);
    }
  };

  /** Planned runs for the chart: name, start (fixed or advised) and duration. */
  private runInputs(): {
    name: string;
    start: string;
    minutes: number;
    fixed: boolean;
  }[] {
    const v = this.appliancesView;
    if (!v) return [];
    const names = new Map(v.appliances.map((a) => [a.id, a]));
    return v.planned.flatMap((p) => {
      const start = p.fixed_start ?? p.best_start;
      const a = names.get(p.appliance);
      return start && a
        ? [
            {
              name: a.name,
              start,
              minutes: p.minutes ?? a.minutes,
              fixed: p.fixed_start !== null,
            },
          ]
        : [];
    });
  }

  /** Own name and phase per set (OPDRACHT-ui-sets-naam-fase); shown only, no restart. */
  /** Integration of each entity (from HA's entity registry), for suggestions in the settings. */
  private entityPlatforms(): Record<string, string> {
    const reg = (
      this.hass as unknown as {
        entities?: Record<string, { platform?: string }>;
      }
    )?.entities;
    if (!reg) return {};
    const out: Record<string, string> = {};
    for (const [id, e] of Object.entries(reg))
      if (e.platform && id.startsWith("sensor.")) out[id] = e.platform;
    return out;
  }

  private saveSets = async (
    sets: {
      id: string;
      name: string | null;
      phase: string | null;
      cycles_before?: number | null;
    }[],
  ): Promise<void> => {
    if (!this.hass) return;
    await this.hass.callWS({ type: "zephyr/sets/update", sets });
  };

  private setOffgrid = async (
    id: string,
    mode: "on" | "off",
  ): Promise<void> => {
    if (!this.hass) return;
    // "set_id", not "id": callWS uses "id" for the message number.
    await this.hass.callWS({ type: "zephyr/sets/offgrid", set_id: id, mode });
    await this.refreshSets();
  };

  /** With more sets, their own names are needed outside Accu too (Plan, Diagnose): load them once. */
  private namesLoading = false;
  private async loadSetNames(): Promise<void> {
    if (!this.hass || this.setsView || this.namesLoading) return;
    this.namesLoading = true;
    try {
      this.setsView = await this.hass.callWS<SetsView>({ type: "zephyr/sets" });
    } catch {
      // Without names "Set n" stays.
    } finally {
      this.namesLoading = false;
    }
  }

  /** The sets, whatever screen is open (Instellingen, the edit dialog). */
  private async refreshSets(): Promise<void> {
    if (!this.hass) return;
    try {
      this.setsView = await this.hass.callWS<SetsView>({ type: "zephyr/sets" });
    } catch {
      // Keep what there is.
    }
  }

  private async loadSets(): Promise<void> {
    if (!this.hass || this.view !== "sets") return;
    try {
      this.setsView = await this.hass.callWS<SetsView>({ type: "zephyr/sets" });
      this.batteryDays = await this.hass.callWS<BatteryDaysView>({
        type: "zephyr/battery_days",
      });
    } catch {
      // Not loaded: the banner says so.
    }
  }

  private async loadStroom(): Promise<void> {
    if (!this.hass || this.view !== "stroom") return;
    try {
      this.stroomView = await this.hass.callWS<StroomView>({
        type: "zephyr/stroom",
      });
    } catch {
      // keep the last view; the header shows when the connection is gone
    }
  }

  private async loadSavings(): Promise<void> {
    if (!this.hass || this.view !== "savings") return;
    try {
      this.savingsView = await this.hass.callWS<SavingsView>({
        type: "zephyr/savings",
      });
    } catch {
      // Not loaded: the banner says so.
    }
  }

  private backfillSavings = async (
    req: BackfillRequest | null,
  ): Promise<BackfillResult> => {
    if (!this.hass) return { ok: false, error: "no_connection" };
    const result = await this.hass.callWS<BackfillResult>(
      req
        ? { type: "zephyr/savings/backfill", ...req }
        : { type: "zephyr/savings/backfill", clear: true },
    );
    if (result.ok) await this.loadSavings();
    return result;
  };

  private settingsAsked = false;

  private async loadSettings(): Promise<void> {
    if (!this.hass) return;
    try {
      const view = await this.hass.callWS<SettingsView>({
        type: "zephyr/settings/get",
      });
      // *Testfase* is not shown in the panel; its switch stays in the HA options.
      this.settingsView = {
        ...view,
        groups: view.groups.filter((g) => !HIDDEN_GROUPS.includes(g.key)),
      };
    } catch {
      // Not loaded: the banner says so.
    }
  }

  private async loadEvents(): Promise<void> {
    if (!this.hass || this.view !== "diagnostics") return;
    try {
      this.eventsView = await this.hass.callWS<EventsView>({
        type: "zephyr/events",
      });
      this.planCheck = await this.hass.callWS<PlanCheckView>({
        type: "zephyr/plan_check",
        days: 14,
      });
    } catch {
      // Not loaded: the banner says so.
    }
    await this.loadSelfUse();
    await this.loadSmallPower();
    try {
      this.forecastQuality = await this.hass.callWS<ForecastPanelView>({
        type: "zephyr/price_forecast",
      });
    } catch {
      this.forecastQuality = undefined; // an older backend or no planner: no card
    }
  }

  /** Small power (OPDRACHT-meting-klein-vermogen): no card with an older backend. */
  private async loadSmallPower(): Promise<void> {
    if (!this.hass) return;
    try {
      this.smallPower = normalizeSmallPower(
        await this.hass.callWS<RawSmallPower>({ type: "zephyr/small_power" }),
      );
    } catch {
      this.smallPower = undefined;
    }
    // While it runs: the live power and the step every 3 s.
    window.clearTimeout(this.smallPowerTimer);
    if (this.smallPower?.running && this.isConnected)
      this.smallPowerTimer = window.setTimeout(
        () => void this.loadSmallPower(),
        3000,
      );
  }
  private smallPowerTimer: number | undefined;

  private smallPowerAct = async (a: SmallPowerAction): Promise<void> => {
    if (!this.hass) return;
    this.smallPower = normalizeSmallPower(
      await this.hass.callWS<RawSmallPower>({
        type: `zephyr/measure_small_power/${a.kind}`,
      }),
    );
    if (this.smallPower?.running) await this.loadSmallPower();
  };

  /** The own-use measurement (card on Diagnose, shadow mode only); set numbers for its result. */
  private async loadSelfUse(): Promise<void> {
    if (!this.hass) return;
    try {
      this.selfUse = await this.hass.callWS<SelfUseView>({
        type: "zephyr/self_use",
      });
      const many = Object.keys(this.selfUse.last?.sets ?? {}).length > 1;
      if (this.selfUse.shadow && many && !this.setsView)
        this.setsView = await this.hass.callWS<SetsView>({
          type: "zephyr/sets",
        });
    } catch {
      // Older backend without the measurement: no card.
      this.selfUse = undefined;
    }
  }

  private selfUseAct = async (a: SelfUseAction): Promise<void> => {
    if (!this.hass) return;
    if (a.kind === "standby") {
      const entity = this.now?.entities.mode;
      if (!entity) return;
      await this.hass.callWS({
        type: "call_service",
        domain: "select",
        service: "select_option",
        service_data: { entity_id: entity, option: "standby" },
      });
    } else if (a.kind === "start") {
      this.selfUse = await this.hass.callWS<SelfUseView>({
        type: "zephyr/self_use/start",
        minutes: a.minutes,
      });
      return;
    } else {
      this.selfUse = await this.hass.callWS<SelfUseView>({
        type: "zephyr/self_use/stop",
      });
      return;
    }
    // The mode shows in the select within a few seconds; read again.
    await new Promise((r) => window.setTimeout(r, 1500));
    await this.loadSelfUse();
  };

  private get admin(): boolean {
    return Boolean(this.hass?.user?.is_admin);
  }

  /** Control through ZEPHYR's own entities (mode select, live switch), the same path as automations (SPEC-ui §3). */
  private async callService(
    domain: string,
    service: string,
    data: Record<string, unknown>,
  ): Promise<void> {
    if (!this.hass || this.controlBusy) return;
    this.controlBusy = true;
    this.controlError = null;
    try {
      await this.hass.callWS({
        type: "call_service",
        domain,
        service,
        service_data: data,
      });
    } catch (err) {
      this.controlError = (err as { message?: string })?.message ?? String(err);
    } finally {
      this.controlBusy = false;
    }
  }

  private setMode(mode: string): void {
    const entity = this.now?.entities.mode;
    if (!entity || mode === this.now?.mode) return;
    // Until the new mode shows (updates come every 2 s), the fast buttons wait: no double taps.
    this.pendingMode = mode;
    window.clearTimeout(this.pendingTimer);
    this.pendingTimer = window.setTimeout(
      () => (this.pendingMode = null),
      5000,
    );
    void this.callService("select", "select_option", {
      entity_id: entity,
      option: mode,
    });
  }

  private async setLive(on: boolean): Promise<void> {
    const entity = this.now?.entities.live;
    this.confirmLive = false;
    if (entity)
      await this.callService("switch", on ? "turn_on" : "turn_off", {
        entity_id: entity,
      });
  }

  private downloadDiagnostics = async (): Promise<void> => {
    if (!this.hass || !this.eventsView) return;
    const signed = await this.hass.callWS<{ path: string }>({
      type: "auth/sign_path",
      path: `/api/diagnostics/config_entry/${this.eventsView.entry_id}`,
    });
    const a = document.createElement("a");
    a.href = signed.path;
    a.download = "";
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  /** The cost log of this month as a CSV download in the browser (not a file on the HA server). */
  private exportCosts = async (): Promise<ExportResult> => {
    if (!this.hass) throw new Error("no connection");
    const result = await this.hass.callWS<{
      filename: string;
      rows: number;
      csv: string;
    }>({ type: "zephyr/costs/csv" });
    const url = URL.createObjectURL(
      new Blob([result.csv], { type: "text/csv;charset=utf-8" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = result.filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
    return { path: result.filename, rows: result.rows };
  };

  /** Vacation through ZEPHYR's own entities (switch and end time), like an automation would (B42). */
  private saveAppliances = async (
    updates: Record<string, unknown>[],
  ): Promise<void> => {
    if (!this.hass) return;
    try {
      await this.hass.callWS({
        type: "zephyr/appliances/update",
        appliances: updates,
      });
      this.appliancesFor = null; // ZEPHYR reloads; fetch again after
    } catch (err) {
      this.controlError = (err as { message?: string })?.message ?? String(err);
    }
  };

  /** Removes an appliance (its subentry); ZEPHYR reloads (OPDRACHT-naam-apparaten-wijzigen §5). */
  private removeAppliance = async (id: string): Promise<void> => {
    if (!this.hass) return;
    try {
      await this.hass.callWS({
        type: "zephyr/appliances/remove",
        appliance_id: id,
      });
      this.appliancesFor = null;
    } catch (err) {
      this.controlError = (err as { message?: string })?.message ?? String(err);
    }
  };

  /** A signed URL for an <img> of the HA API (the own house picture needs a login). */
  private signPath = async (path: string): Promise<string> => {
    if (!this.hass) throw new Error("no hass");
    const r = await this.hass.callWS<{ path: string }>({
      type: "auth/sign_path",
      path,
      expires: 86400,
    });
    return r.path;
  };

  private houseCall = async (
    msg: Record<string, unknown>,
  ): Promise<unknown> => {
    if (!this.hass) throw new Error("no hass");
    return this.hass.callWS(msg as { type: string });
  };

  private saveHouse = async (
    floors: Record<string, string>,
    hidden: string[],
  ): Promise<void> => {
    if (!this.hass) return;
    try {
      await this.hass.callWS({ type: "zephyr/house/layout", floors, hidden });
    } catch (err) {
      this.controlError = (err as { message?: string })?.message ?? String(err);
    }
    await this.loadSettings();
  };

  private setVacation = async (
    on: boolean,
    until: string | null,
  ): Promise<void> => {
    const ent = this.settingsView?.vacation?.entities;
    if (!this.hass || !ent?.switch) return;
    this.controlError = null;
    try {
      if (on && until && ent.until)
        await this.hass.callWS({
          type: "call_service",
          domain: "datetime",
          service: "set_value",
          service_data: {
            entity_id: ent.until,
            datetime: `${until.replace("T", " ")}:00`,
          },
        });
      await this.hass.callWS({
        type: "call_service",
        domain: "switch",
        service: on ? "turn_on" : "turn_off",
        service_data: { entity_id: ent.switch },
      });
    } catch (err) {
      this.controlError = (err as { message?: string })?.message ?? String(err);
    }
    await this.loadSettings();
  };

  private saveSettings = async (
    changes: Record<string, unknown>,
    reset: string[],
  ): Promise<SetResult> => {
    if (!this.hass) return { ok: false, errors: { base: "failed" } };
    const result = await this.hass.callWS<SetResult>({
      type: "zephyr/settings/set",
      changes,
      reset,
    });
    if (result.ok) {
      if (result.reload) {
        // ZEPHYR restarts: the first "now" after the reload fetches the settings again
        // (refreshView); these two only as an extra for a quick restart.
        window.setTimeout(() => void this.loadSettings(), 3000);
        window.setTimeout(() => void this.loadSettings(), 8000);
      } else void this.loadSettings();
    }
    return result;
  };

  /** Load the open screen again, without touching its timers. */
  private refreshView(): void {
    if (this.view === "sets") void this.loadSets();
    else if (this.view === "settings") {
      void this.loadSettings();
      void this.refreshSets();
    } else if (this.view === "savings") void this.loadSavings();
    else if (this.view === "stroom") void this.loadStroom();
    else if (this.view === "diagnostics") void this.loadEvents();
    // Plan: the settings once, for the notice about a replaced price source.
    else if (this.view === "plan" && !this.settingsView)
      void this.loadSettings();
  }

  private show(view: View): void {
    this.view = view;
    window.clearInterval(this.setsTimer);
    if (view === "sets") {
      void this.loadSets();
      this.setsTimer = window.setInterval(() => void this.loadSets(), 10_000);
    } else if (view === "settings") {
      void this.loadSettings();
      void this.refreshSets();
    } else if (view === "plan" && !this.settingsView) {
      void this.loadSettings();
    } else if (view === "savings") {
      void this.loadSavings();
    } else if (view === "stroom") {
      void this.loadStroom();
      this.setsTimer = window.setInterval(() => void this.loadStroom(), 5_000);
    } else if (view === "diagnostics") {
      void this.loadEvents();
      this.setsTimer = window.setInterval(() => void this.loadEvents(), 15_000);
    }
  }

  /** Apply a connection event (reload.ts); true when the open screen should be fetched again. */
  private link(e: LinkEvent): boolean {
    const r = linkStep({ status: this.status, since: this.reloadSince }, e);
    this.status = r.state.status;
    this.reloadSince = r.state.since;
    if (r.retryMs !== undefined) this.retry(r.retryMs);
    return Boolean(r.refresh);
  }

  private retry(ms: number): void {
    window.clearTimeout(this.retryTimer);
    this.retryTimer = window.setTimeout(() => void this.subscribe(), ms);
  }

  private onEvent(event: SubscribeEvent): void {
    if (event.type === "now") {
      // Back after a reload: fetch the open screen again (settings, sets, …), so it shows what
      // was saved rather than the values from before the restart.
      this.now = event.data;
      if (this.pendingMode === event.data.mode) this.pendingMode = null;
      const back = this.link({ type: "now" });
      this.clockMs = Date.now();
      void this.loadPlan();
      void this.loadAppliances();
      void this.loadBatteryDays();
      if (event.data.sets_total > 1) void this.loadSetNames();
      // Plan: the settings once, for the notice about a replaced price source.
      if (this.view === "plan" && !this.settingsView && !this.settingsAsked) {
        this.settingsAsked = true;
        void this.loadSettings();
      }
      if (back) this.refreshView();
    } else if (event.type === "unloaded") {
      // The installation reloads; the server already closed this subscription.
      this.unsubscribe = undefined;
      this.link({ type: "unloaded", at: Date.now() });
    }
  }

  // --- render ----------------------------------------------------------------

  protected override render(): TemplateResult {
    return html`
      <div class="page">
        ${this.renderHeader()}
        <main>${this.renderBanner()} ${this.renderView()}</main>
      </div>
    `;
  }

  private renderHeader(): TemplateResult {
    const now = this.now;
    const oneSet = (now?.sets_total ?? 1) <= 1;
    const items: [View, string][] = [
      ["plan", "menu.plan"],
      ["stroom", "menu.stroom"],
      ["sets", oneSet ? "menu.battery" : "menu.sets"],
      ["savings", "menu.savings"],
      ["settings", "menu.settings"],
      ["diagnostics", "menu.diagnostics"],
    ];
    return html`
      <header>
        <div class="brand">
          <img src="${this.base}/logo.png" alt="" width="32" height="32" />
          <span>ZEPHYR</span>
        </div>
        <nav aria-label=${this.tr("menu.label")}>
          ${items.map(
            ([view, key]) =>
              html`<button
                type="button"
                class=${this.view === view ? "tab active" : "tab"}
                aria-current=${this.view === view ? "page" : "false"}
                @click=${() => this.show(view)}
              >
                ${this.tr(key)}
              </button>`,
          )}
        </nav>
        <div class="meta">
          ${now ? this.renderControls(now) : nothing} ${this.renderVersion()}
        </div>
      </header>
    `;
  }

  private renderControls(now: Now): TemplateResult {
    const canMode = this.admin && Boolean(now.entities?.mode);
    const canLive = this.admin && Boolean(now.entities?.live);
    const liveText = this.tr(now.live ? "header.live" : "header.shadow");
    const liveTitle = this.tr(
      now.live ? "header.live_title" : "header.shadow_title",
    );
    return html`${
      canMode
        ? html`<label class="chipselect">
            <span class="sr">${this.tr("control.mode")}</span>
            <select
              class="chip"
              ?disabled=${this.controlBusy}
              @change=${(e: Event) => this.setMode((e.target as HTMLSelectElement).value)}
            >
              ${now.modes.map((m) => html`<option value=${m} ?selected=${m === now.mode}>${this.tr(`mode.${m}`)}</option>`)}
            </select>
          </label>`
        : html`<span class="chip">${this.tr(`mode.${now.mode}`)}</span>`
    }
    ${
      canLive
        ? html`<span class="livewrap">
            <button
              type="button"
              class=${now.live ? "chip live" : "chip"}
              title=${liveTitle}
              aria-pressed=${now.live ? "true" : "false"}
              aria-expanded=${this.confirmLive ? "true" : "false"}
              ?disabled=${this.controlBusy}
              @click=${() => (now.live ? void this.setLive(false) : (this.confirmLive = !this.confirmLive))}
            >
              ${liveText}
            </button>
            ${this.confirmLive && !now.live ? this.renderConfirmLive(now) : nothing}
          </span>`
        : html`<span class=${now.live ? "chip live" : "chip"} title=${liveTitle}
            >${liveText}</span
          >`
    }`;
  }

  /** Running version, an update (admins can install it) or *Herstart nodig* (SPEC-ui §4.1). */
  private renderVersion(): TemplateResult | typeof nothing {
    const running = this.panel?.config?.version;
    if (!running) return nothing;
    const v = versionState(
      running,
      zephyrUpdate(
        this.hass?.states as Record<string, UpdateState> | undefined,
      ),
    );
    if (v.kind === "version")
      return html`<span class="version">v${v.running}</span>`;
    if (v.kind === "restart")
      return this.admin
        ? html`<span class="livewrap verwrap">
            <button
              type="button"
              class="chip warn"
              aria-expanded=${this.confirmUpdate ? "true" : "false"}
              @click=${() => (this.confirmUpdate = !this.confirmUpdate)}
            >
              ${this.tr("version.restart")}
            </button>
            ${
              this.confirmUpdate
                ? this.renderConfirm(
                    this.tr("version.restart_title"),
                    this.tr("version.restart_text", {
                      running: v.running,
                      installed: v.installed,
                    }),
                    this.tr("version.restart_do"),
                    () => this.callService("homeassistant", "restart", {}),
                  )
                : nothing
            }
          </span>`
        : html`<span class="version"
            >${this.tr("version.restart_other", { running: v.running })}</span
          >`;
    if (!this.admin)
      return html`<span class="version"
        >${this.tr("version.update_other", { running: v.running, latest: v.latest })}</span
      >`;
    return html`<span class="livewrap verwrap">
      <button
        type="button"
        class="chip update"
        aria-expanded=${this.confirmUpdate ? "true" : "false"}
        ?disabled=${v.busy}
        @click=${() => (this.confirmUpdate = !this.confirmUpdate)}
      >
        ${v.busy ? this.tr("version.busy") : this.tr("version.update", { latest: v.latest })}
      </button>
      ${
        this.confirmUpdate && !v.busy
          ? this.renderConfirm(
              this.tr("version.update_title", { latest: v.latest }),
              this.tr("version.update_text", { running: v.running }),
              this.tr("version.update_do"),
              () =>
                this.callService("update", "install", { entity_id: v.entity }),
              v.url,
            )
          : nothing
      }
    </span>`;
  }

  private renderConfirm(
    title: string,
    text: string,
    action: string,
    run: () => Promise<void>,
    url: string | null = null,
  ): TemplateResult {
    return html`<div class="popover" role="dialog" aria-label=${title}>
      <strong>${title}</strong>
      <p>${text}</p>
      ${
        url
          ? html`<p>
              <a href=${url} target="_blank" rel="noreferrer"
                >${this.tr("version.notes")}</a
              >
            </p>`
          : nothing
      }
      <div class="row">
        <button
          type="button"
          class="ghost"
          @click=${() => (this.confirmUpdate = false)}
        >
          ${this.tr("control.cancel")}
        </button>
        <button
          type="button"
          class="primary"
          ?disabled=${this.controlBusy}
          @click=${async () => {
            await run();
            this.confirmUpdate = false;
          }}
        >
          ${action}
        </button>
      </div>
    </div>`;
  }

  private renderConfirmLive(now: Now): TemplateResult {
    const blocked = now.blockers.length > 0;
    return html`<div
      class="popover"
      role="dialog"
      aria-label=${this.tr("control.live_title")}
    >
      <strong>${this.tr("control.live_title")}</strong>
      <p>${this.tr(blocked ? "control.live_blocked" : "control.live_text")}</p>
      ${
        blocked
          ? html`<ul>
              ${now.blockers.map((b) => html`<li>${blockerText(b, this.uiLang, setNames(this.setsView))}</li>`)}
            </ul>`
          : nothing
      }
      <div class="row">
        <button
          type="button"
          class="ghost"
          @click=${() => (this.confirmLive = false)}
        >
          ${this.tr("control.cancel")}
        </button>
        <button
          type="button"
          class="primary"
          ?disabled=${blocked || this.controlBusy}
          @click=${() => void this.setLive(true)}
        >
          ${this.tr("control.live_start")}
        </button>
      </div>
    </div>`;
  }

  private renderBanner(): TemplateResult | typeof nothing {
    if (this.controlError && this.status === "ok")
      return html`<div class="banner" role="alert">
        ${this.tr("control.failed", { error: this.controlError })}
        <button
          type="button"
          class="link"
          @click=${() => (this.controlError = null)}
        >
          ${this.tr("control.close")}
        </button>
      </div>`;
    switch (this.status) {
      case "not_loaded":
        return html`<div class="banner" role="status">
          ${this.tr("status.not_loaded")}
        </div>`;
      case "reloading":
        return html`<div class="banner info" role="status">
          ${this.tr("status.reloading")}
        </div>`;
      case "disconnected":
        return html`<div class="banner" role="status">
          ${this.tr("status.disconnected", { time: this.now ? clock(this.now.updated_at, this.locale, this.timeZone) : "–" })}
        </div>`;
      default:
        return nothing;
    }
  }

  private renderView(): TemplateResult {
    if (this.view === "plan") return this.renderPlan();
    if (this.view === "sets") {
      return html`<zephyr-sets
        class=${this.status === "ok" ? "" : "stale"}
        .view=${this.setsView}
        .fuseGroups=${this.now?.fuse_groups ?? null}
        .days=${this.batteryDays}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        ?admin=${this.admin}
        .save=${this.saveSets}
        .setOffgrid=${this.setOffgrid}
        .reload=${() => this.refreshSets()}
      ></zephyr-sets>`;
    }
    if (this.view === "settings") {
      return html`<zephyr-settings
        class=${this.status === "ok" ? "" : "stale"}
        ?reloading=${this.status === "reloading"}
        .view=${this.settingsView}
        .sets=${this.setsView}
        .loadPriceSources=${
          this.hass
            ? () =>
                this.hass!.callWS<PriceSourcesView>({
                  type: "zephyr/price_sources",
                })
            : undefined
        }
        .saveSets=${this.saveSets}
        .reloadSets=${() => this.refreshSets()}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .friendlyName=${(id: string) => this.hass?.states?.[id]?.attributes?.friendly_name as string | undefined}
        .states=${this.hass?.states}
        .platforms=${this.entityPlatforms()}
        .save=${this.saveSettings}
        .setVacation=${this.setVacation}
        .saveHouse=${this.saveHouse}
        .houseCall=${this.houseCall}
        .sign=${this.signPath}
        .base=${this.base}
        .reload=${() => this.loadSettings()}
        .openGroup=${this.openGroup}
        .appliances=${this.appliancesView}
        .saveAppliances=${this.saveAppliances}
        .removeAppliance=${this.removeAppliance}
      ></zephyr-settings>`;
    }
    if (this.view === "stroom") {
      return html`<zephyr-stroom
        class=${this.status === "ok" ? "" : "stale"}
        .now=${this.now}
        .view=${this.stroomView}
        .base=${this.base}
        .sign=${this.signPath}
        .states=${this.hass?.states}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        @zephyr-open-settings=${(e: CustomEvent<string>) => {
          this.openGroup = e.detail;
          this.show("settings");
        }}
      ></zephyr-stroom>`;
    }
    if (this.view === "savings") {
      return html`<zephyr-savings
        class=${this.status === "ok" ? "" : "stale"}
        .view=${this.savingsView}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        ?admin=${this.admin}
        .states=${this.hass?.states}
        .backfill=${this.backfillSavings}
        @zephyr-open-settings=${(e: CustomEvent<string>) => {
          this.openGroup = e.detail;
          this.show("settings");
        }}
      ></zephyr-savings>`;
    }
    if (this.view === "diagnostics") {
      return html`<zephyr-diagnostics
        class=${this.status === "ok" ? "" : "stale"}
        .view=${this.eventsView}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        ?admin=${this.admin}
        .download=${this.downloadDiagnostics}
        .exportCosts=${this.exportCosts}
        .refresh=${() => void this.loadEvents()}
        .planCheck=${this.planCheck}
        .planForecast=${this.planView?.price_forecast}
        .appliances=${this.appliancesView}
        .selfUse=${selfUseShown(this.selfUse, this.now?.live) ? this.selfUse : undefined}
        .setNumbers=${Object.fromEntries((this.setsView?.sets ?? []).map((s) => [s.id, s.number]))}
        .setNames=${setNames(this.setsView)}
        .selfUseAct=${this.selfUseAct}
        .smallPower=${this.smallPower}
        .forecast=${this.forecastQuality}
        .smallPowerAct=${this.smallPowerAct}
      ></zephyr-diagnostics>`;
    }
    return this.renderComing();
  }

  private renderComing(): TemplateResult {
    return html`<section class="card coming">
      ${this.tr("status.coming")}
    </section>`;
  }

  private renderPlan(): TemplateResult {
    const now = this.now;
    if (!now) {
      // Really not loaded: only the message, no cards that look like loading.
      if (this.status === "not_loaded") return html``;
      return html`<section class="cards" aria-busy="true">
        ${[0, 1, 2].map(() => html`<div class="card skeleton" aria-hidden="true"></div>`)}
      </section>`;
    }
    const stale = this.status === "ok" ? "" : "stale";
    const replaced = priceReplaced(this.settingsView);
    return html`${
        replaced
          ? html`<div class="banner" role="alert">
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
              <button
                type="button"
                class="link"
                @click=${() => this.show("settings")}
              >
                ${this.tr("settings.src_choose_other")}
              </button>
            </div>`
          : nothing
      }
      <section class="cards ${stale}" aria-label=${this.tr("now.title")}>
        ${this.renderNow(now)} ${this.renderBattery(now)}
        ${this.renderNext(now)}
      </section>
      ${now.price_entity ? this.renderPlanParts(now, stale) : nothing}`;
  }

  private renderPlanParts(now: Now, stale: string): TemplateResult {
    let note: string | null = null;
    if (now.mode !== "dynamic_forecasting")
      note = this.tr("plan.mode_note", { mode: this.tr(`mode.${now.mode}`) });
    else if (!now.live) note = this.tr("plan.shadow_note");
    return html`${note ? html`<div class="banner info" role="note">${note}</div>` : nothing}
      <zephyr-prices-plan
        class=${stale}
        .view=${this.planView}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        ?narrow=${this.narrow}
        .period=${this.period}
        .runs=${this.runInputs()}
        @zephyr-period=${(e: CustomEvent<Period>) => (this.period = e.detail)}
        @zephyr-open-settings=${(e: CustomEvent<string>) => {
          this.openGroup = e.detail;
          this.show("settings");
        }}
        ><zephyr-appliances
          .view=${this.appliancesView}
          .quarters=${this.planView?.quarters ?? []}
          .uiLang=${this.uiLang}
          .locale=${this.locale}
          .timeZone=${this.timeZone}
          .clockMs=${this.clockMs}
          .plan=${this.planAppliance}
          .clear=${this.clearAppliance}
        ></zephyr-appliances
      ></zephyr-prices-plan>
      ${this.planView ? html`<section class="duo ${stale}">${this.renderBlocks(this.planView)} ${this.renderWhy(this.planView)}</section>` : nothing}`;
  }

  private range(b: PlanBlock): string {
    const from = clock(b.start, this.locale, this.timeZone);
    const to = clock(b.end, this.locale, this.timeZone);
    const tomorrow = `${this.tr("blocks.tomorrow")} `;
    const startToday = sameDay(b.start, this.clockMs, this.timeZone);
    // The end of a block is exclusive: a block that ends at 00:00 tomorrow ends today.
    const endToday = sameDay(
      new Date(b.end).getTime() - 1,
      this.clockMs,
      this.timeZone,
    );
    return `${startToday ? "" : tomorrow}${from}–${startToday && !endToday ? tomorrow : ""}${to}`;
  }

  private shownBlocks(view: PlanView): PlanBlock[] {
    const tomorrow = days(view.quarters, this.timeZone)[1] ?? null;
    return blocksFor(
      view.blocks,
      this.period,
      new Date(this.clockMs).toISOString(),
      tomorrow,
      this.timeZone,
    );
  }

  private renderBlocks(view: PlanView): TemplateResult {
    const blocks = this.shownBlocks(view).slice(0, 12);
    return html`<article class="card">
      <h2>${this.tr(`blocks.title_${this.period}`)}</h2>
      ${
        blocks.length
          ? html`<ul class="blocks">
              ${blocks.map(
                (b) =>
                  html`<li>
                    <span class="when">${this.range(b)}</span>
                    <span
                      class="swatch"
                      style="background:${actionFill(b.action)}"
                    ></span>
                    <span class="what"
                      >${this.tr(`blocks.what_${b.action}`)}${b.indicative ? html` <em>(${this.tr("blocks.indicative")})</em>` : nothing}</span
                    >
                    <span class="detail"
                      >${this.tr(`blocks.${b.action}`, { kwh: kwh(b.kwh, this.locale), price: euro(b.price, this.locale) })}${
                        (b.solar_kwh ?? 0) >= SOLAR_LINE_KWH
                          ? html`<span class="sun"
                              >${this.tr("blocks.solar", { kwh: kwh(b.solar_kwh ?? 0, this.locale) })}</span
                            >`
                          : nothing
                      }</span
                    >
                  </li>`,
              )}
            </ul>`
          : html`<p class="text">
              ${this.tr(this.period === "tomorrow" ? "blocks.none_tomorrow" : "blocks.none")}
            </p>`
      }
    </article>`;
  }

  /** A time with "morgen" in front when it is not today. */
  private when(iso: string): string {
    const time = clock(iso, this.locale, this.timeZone);
    return sameDay(iso, this.clockMs, this.timeZone)
      ? time
      : `${this.tr("blocks.tomorrow")} ${time}`;
  }

  /** The reason of a block in words, from its ``why`` (OPDRACHT-waarom-dit-plan). */
  private whyText(b: PlanBlock, notes: WhyNote[]): string {
    const w = b.why!;
    const e = (v: number | undefined) => euro(v ?? 0, this.locale);
    const pct = (v: number | undefined) =>
      percent(v ?? 0, this.locale).replace(" ", "\u00a0");
    const out: string[] = [];
    const limit = () => {
      if (w.limit === "full")
        out.push(
          this.tr("why.b.limit_full", {
            time: this.when(b.end),
            soc: pct(w.soc_end),
          }),
        );
      else if (w.limit === "solar")
        out.push(
          this.tr("why.b.limit_solar", {
            kwh: kwh(w.solar_kwh_later ?? 0, this.locale, 1),
          }),
        );
      else if (w.limit === "enough" && w.soc_end !== undefined)
        out.push(this.tr("why.b.limit_enough", { soc: pct(w.soc_end) }));
    };
    switch (w.code) {
      case "charge_grid": {
        out.push(this.tr("why.b.cost", { cost: e(w.cost_in_battery) }));
        if (w.value_later !== undefined)
          out.push(
            this.tr(
              w.gain !== undefined && w.gain >= 0.05
                ? "why.b.later_gain"
                : "why.b.later",
              { later: e(w.value_later), gain: e(w.gain) },
            ),
          );
        limit();
        const dearer = notes.find(
          (n) => n.code === "earlier_dearer" && n.before === b.start,
        );
        if (dearer && dearer.code === "earlier_dearer")
          out.push(
            this.tr("why.b.earlier_dearer", {
              time: this.when(dearer.before),
              price: e(dearer.price),
            }),
          );
        break;
      }
      case "charge_solar":
        out.push(this.tr("why.b.charge_solar"));
        limit();
        break;
      case "hold_for_later":
        out.push(
          this.tr(
            w.peak ? "why.b.hold_for_later_peak" : "why.b.hold_for_later",
            {
              from: this.when(w.later_from ?? b.end),
              later: e(w.value_later),
              peak: e(w.peak?.price),
              at: w.peak ? this.when(w.peak.start) : "",
            },
          ),
        );
        break;
      case "hold_wait_cheaper":
        out.push(
          this.tr("why.b.hold_wait_cheaper", {
            time: this.when(w.wait_for?.start ?? b.end),
            price: e(w.wait_for?.price),
          }),
        );
        break;
      case "hold_empty": {
        const buffer = notes.find((n) => n.code === "buffer");
        out.push(
          buffer && buffer.code === "buffer"
            ? this.tr("why.b.buffer", {
                buffer: pct(buffer.buffer_pct),
                min: pct(buffer.min_soc),
              })
            : this.tr("why.b.hold_empty"),
        );
        break;
      }
      case "deliver":
        out.push(
          this.tr(
            w.cost_in_battery !== undefined
              ? "why.b.deliver"
              : "why.b.deliver_start",
            { later: e(w.value_later), cost: e(w.cost_in_battery) },
          ),
        );
        break;
      case "export":
        out.push(
          this.tr(
            w.value_later !== undefined ? "why.b.export" : "why.b.export_plain",
            { price: e(b.price), later: e(w.value_later) },
          ),
        );
        break;
      case "hold_export":
        out.push(this.tr("why.b.hold_export", { price: e(w.value_later) }));
        break;
      case "deliver_room_solar":
      case "export_room_solar":
        out.push(
          this.tr("why.b.room_solar", {
            time: this.when(w.full_at ?? w.solar_from ?? b.end),
            kwh: kwh(w.surplus_kwh ?? w.room_kwh ?? 0, this.locale, 1),
            price: e(w.sell_then),
          }),
        );
        if (w.code === "export_room_solar")
          out.push(
            this.tr("why.b.room_export_solar", {
              now: e(w.sell_now ?? b.price),
              then: e(w.sell_then),
            }),
          );
        if (w.code === "export_room_solar" && (w.gain ?? 0) >= 0.05)
          out.push(this.tr("why.b.room_gain", { gain: e(w.gain) }));
        break;
      case "deliver_room_negative":
      case "export_room_negative":
        out.push(
          this.tr(
            w.code === "deliver_room_negative"
              ? "why.b.room_negative"
              : "why.b.room_negative_short",
            {
              from: this.when(w.neg_from ?? b.end),
              to: clock(w.neg_to ?? b.end, this.locale, this.timeZone),
              price: e(w.buy_min),
              kwh: kwh(w.room_kwh ?? 0, this.locale, 1),
            },
          ),
        );
        if (w.code === "export_room_negative" && (w.gain ?? 0) >= 0.05)
          out.push(this.tr("why.b.room_gain", { gain: e(w.gain) }));
        break;
      default:
        out.push(this.tr(`why.b.${w.code}`));
    }
    return out.join(" ");
  }

  /** Per block: what, then why (02-12). Null when the backend gives no reasons. */
  private renderWhyBlocks(view: PlanView): TemplateResult | null {
    const blocks = this.shownBlocks(view).filter((b) => b.why);
    if (!blocks.length) return null;
    const notes = view.why_notes ?? [];
    const shown = quartersOf(view.quarters, this.period, this.timeZone);
    const dayOf = (iso: string) =>
      new Intl.DateTimeFormat("en-CA", { timeZone: this.timeZone }).format(
        new Date(iso),
      );
    const shownDays = new Set(shown.map((q) => dayOf(q.start)));
    const today = dayOf(new Date(this.clockMs).toISOString());
    const items = blocks.map((b) => {
      const empty = b.why!.code === "hold_empty";
      const title = empty
        ? this.tr("why.b.empty_from", { time: this.when(b.start) })
        : `${this.tr(`blocks.what_${b.action === "hold_export" ? "hold" : b.action}`)} ${this.range(b)}`;
      const price =
        empty || b.action === "hold_export"
          ? ""
          : ` · ${b.action === "deliver" ? this.tr("why.b.avg", { price: euro(b.price, this.locale) }) : euro(b.price, this.locale)}`;
      return html`<li class="wb">
        <span
          class="wbar"
          style="background:${empty ? "var(--z-empty)" : actionFill(b.action)}"
        ></span>
        <div>
          <b>${title}</b><span class="muted">${price}</span><br />
          <span class="muted">${this.whyText(b, notes)}</span>
        </div>
      </li>`;
    });
    // Where the sun of each shown day goes (OPDRACHT-waarom-zon).
    for (const n of notes) {
      if (n.code !== "solar_day" || !shownDays.has(n.day) || n.kwh < 0.05)
        continue;
      const k = (v: number) => kwh(v, this.locale, 1);
      const parts = [
        n.to_battery_kwh >= 0.05
          ? this.tr("why.b.sun_to_battery", { kwh: k(n.to_battery_kwh) })
          : null,
        n.to_house_kwh >= 0.05
          ? this.tr("why.b.sun_to_house", { kwh: k(n.to_house_kwh) })
          : null,
        n.to_grid_kwh >= 0.05
          ? this.tr("why.b.sun_to_grid", { kwh: k(n.to_grid_kwh) })
          : null,
      ].filter((x): x is string => x !== null);
      const text =
        n.to_battery_kwh < 0.05
          ? this.tr("why.b.sun_no_battery", { parts: parts.join(", ") })
          : `${parts.join(", ")}.`;
      items.push(
        html`<li class="wb">
          <span class="wbar" style="background:var(--z-solar)"></span>
          <div>
            <b
              >${this.tr(
                n.day === today ? "why.b.sun_today" : "why.b.sun_day",
                {
                  day: day(`${n.day}T12:00:00Z`, this.locale, this.timeZone),
                  kwh: k(n.kwh),
                },
              )}</b
            ><br />
            <span class="muted">${text}</span>
          </div>
        </li>`,
      );
    }
    const noCharge = notes.find((n) => n.code === "no_grid_charge");
    if (noCharge && !blocks.some((b) => b.action === "charge"))
      items.push(
        html`<li class="wb">
          <span
            class="bar"
            style="background:${actionFill("charge")};opacity:.35"
          ></span>
          <div>
            <b>${this.tr("why.b.no_grid_charge_title")}</b><br />
            <span class="muted">${this.tr("why.b.no_grid_charge")}</span>
          </div>
        </li>`,
      );
    // The buffer is used on a dear stretch and refilled cheaply afterwards (0.8.210).
    const used = notes.find(
      (n): n is Extract<WhyNote, { code: "buffer_used" }> =>
        n.code === "buffer_used",
    );
    if (used && shownDays.has(dayOf(used.from)))
      items.push(
        html`<li class="wb">
          <span
            class="wbar"
            style="background:${actionFill("deliver")};opacity:.6"
          ></span>
          <div>
            <b
              >${this.tr("why.b.buffer_used_title", { time: this.when(used.from) })}</b
            ><br />
            <span class="muted"
              >${this.tr(used.refill_at ? "why.b.buffer_used" : "why.b.buffer_used_no_refill", { kwh: kwh(used.kwh, this.locale, 1), buffer: percent(used.buffer_pct, this.locale), time: used.refill_at ? this.when(used.refill_at) : "" })}</span
            >
          </div>
        </li>`,
      );
    // Making room (OPDRACHT-waarom-ruimte-maken): one line per reason for the shown days.
    // Per reason and per day (review #315): a line for today and one for tomorrow.
    const room = new Map<
      string,
      { reason: string; kwh: number; by: string | null }
    >();
    for (const n of notes) {
      if (n.code !== "make_room" || !n.kwh) continue;
      if (n.by && !shownDays.has(dayOf(n.by))) continue;
      const key = `${n.reason}|${n.by ? dayOf(n.by) : ""}`;
      const r = room.get(key) ?? { reason: n.reason, kwh: 0, by: null };
      r.kwh += n.kwh;
      if (n.by && (!r.by || n.by < r.by)) r.by = n.by;
      room.set(key, r);
    }
    const roomLines = [...room.values()]
      .filter((r) => r.kwh >= 0.1)
      .sort((a, b) => (a.by ?? "").localeCompare(b.by ?? ""))
      .map(
        ({ reason, ...r }) =>
          html`<p class="why-foot">
            ${this.tr(`why.b.room_foot_${reason}`, {
              kwh: kwh(r.kwh, this.locale, 1),
              time: r.by ? this.when(r.by) : "",
            })}
          </p>`,
      );
    const savings = notes.filter(
      (n): n is Extract<WhyNote, { code: "day_saving" }> =>
        n.code === "day_saving" && shownDays.has(n.day),
    );
    return html`<article class="card">
      <h2>${this.tr(`why.title_${this.period}`)}</h2>
      ${
        view.reason && this.period !== "tomorrow"
          ? html`<p class="text why-now">${view.reason[this.uiLang]}</p>`
          : nothing
      }
      <ul class="why wbs">
        ${items}
      </ul>
      ${roomLines}
      ${savings.map(
        (n) =>
          html`<p class="why-foot">
            ${this.tr(
              n.day === today ? "why.b.saving_today" : "why.b.saving_day",
              {
                day: day(`${n.day}T12:00:00Z`, this.locale, this.timeZone),
                cost: euro(n.cost, this.locale),
                without: euro(n.cost_no_battery, this.locale),
                saving: euro(n.cost_no_battery - n.cost, this.locale),
              },
            )}
          </p>`,
      )}
    </article>`;
  }

  private renderWhy(view: PlanView): TemplateResult {
    const reasons = this.renderWhyBlocks(view);
    if (reasons) return reasons;
    const lines: string[] = [];
    // The plan's reason is about now: not for tomorrow.
    if (view.reason && this.period !== "tomorrow")
      lines.push(view.reason[this.uiLang]);
    const blocks = this.shownBlocks(view).filter((b) => !b.indicative);
    const charge = blocks
      .filter((b) => b.action === "charge")
      .sort((a, b) => a.price - b.price)[0];
    if (charge)
      lines.push(
        this.tr("why.cheapest", {
          time: this.range(charge),
          price: euro(charge.price, this.locale),
        }),
      );
    else if (blocks.length) lines.push(this.tr("why.no_charge"));
    const future = quartersOf(view.quarters, this.period, this.timeZone).filter(
      (q) => !q.past,
    );
    // The sun charging the battery, per day (48 hours: today and tomorrow apart).
    for (const today of [true, false]) {
      const sun = solarCharge(
        blocks.filter(
          (b) => sameDay(b.start, this.clockMs, this.timeZone) === today,
        ),
        future,
      );
      if (sun)
        lines.push(
          this.tr("why.solar", {
            day: today ? "" : `${this.tr("blocks.tomorrow")} `,
            from: clock(sun.start, this.locale, this.timeZone),
            to: clock(sun.end, this.locale, this.timeZone),
            kwh: kwh(sun.kwh, this.locale),
          }),
        );
    }
    const peak = stats(future)?.max;
    if (peak && peak.action === "deliver") {
      const time = `${sameDay(peak.start, this.clockMs, this.timeZone) ? "" : `${this.tr("blocks.tomorrow")} `}${clock(peak.start, this.locale, this.timeZone)}`;
      lines.push(
        this.tr("why.peak", {
          time,
          price: euro(peak.buy as number, this.locale),
        }),
      );
    }
    if (future.some((q) => q.indicative)) lines.push(this.tr("why.indicative"));
    return html`<article class="card">
      <h2>${this.tr(`why.title_${this.period}`)}</h2>
      <ul class="why">
        ${lines.map((line) => html`<li>${line}</li>`)}
      </ul>
    </article>`;
  }

  private renderNow(now: Now): TemplateResult {
    const action = now.action ?? "standby";
    // Shadow mode: every row from the computed scenario, like the title and the P1 (6-12).
    const battery = nowBattery(now);
    const power =
      battery !== null && Math.abs(battery) >= 10
        ? ` · ${watts(battery, this.locale).replace(" ", "\u00a0")}`
        : "";
    // One measurement for all flows; five fixed rows so the card does not jump (0.8.90).
    const rows =
      now.grid_w !== null ? nowRows(nowFlows(now, "computed").paths) : [];
    const note = nowNote(now.reason_code);
    return html`<article class="card">
      <div class="label">
        <span class="dot" style="background:${actionFill(action)}"></span
        >${this.tr("now.title")}
      </div>
      <div class="now-top">
        <div class="big">
          ${now.action ? this.tr(`action.${action}`) + power : this.tr("now.waiting")}
        </div>
        ${now.grid_w !== null ? this.renderP1(now.grid_w, now.live ? null : (now.grid_measured_w ?? null), now.battery_w) : nothing}
      </div>
      ${rows.length ? this.renderNowRows(rows) : nothing}
      ${this.renderAirco(now)} ${this.renderCurtail(now)}
      ${
        now.curtail?.writing === false &&
        now.curtail.wanted !== null &&
        now.curtail.wanted !== undefined
          ? html`<p class="nownote">
              ${this.tr("now.curtail_shadow", { pct: Math.round(now.curtail.wanted) })}
            </p>`
          : nothing
      }
      ${
        note !== "hide" && now.reason
          ? html`<p class=${note === "warn" ? "nownote warn" : "nownote"}>
              ${now.reason[this.uiLang]}
            </p>`
          : nothing
      }
      ${now.live ? nothing : html`<div class="foot"><span>${this.tr("now.shadow_note")}</span></div>`}
    </article>`;
  }

  /** Curtailing now: the sets' own panels and each inverter that ZEPHYR holds back. */
  private renderCurtail(now: Now): TemplateResult | typeof nothing {
    const c = now.curtail;
    if (!c?.active || c.writing === false) return nothing;
    const rows: [string, string][] = [];
    if (c.export_blocked)
      rows.push([
        this.tr("now.curtail_sets"),
        this.tr("now.curtail_no_export"),
      ]);
    (c.inverters ?? []).forEach((inv, i) => {
      if (!inv.curtailed && !inv.off) return;
      const name =
        inv.name || this.tr("settings.inverters.name_n", { n: i + 1 });
      rows.push([
        name,
        inv.off
          ? this.tr("now.curtail_off")
          : inv.percent !== null
            ? this.tr("now.curtail_pct", { pct: Math.round(inv.percent) })
            : inv.kind === "export_limit"
              ? this.tr("now.curtail_no_export")
              : this.tr("now.curtail_off"),
      ]);
    });
    if (!rows.length) return nothing;
    return html`<div class="curtailed">
      <div class="ct">${this.tr("now.curtail_title")}</div>
      ${rows.map(
        ([name, how]) =>
          html`<div class="crow"><span>${name}</span><b>${how}</b></div>`,
      )}
    </div>`;
  }

  private renderAirco(now: Now): TemplateResult | typeof nothing {
    const line = aircoLine(now.excluded, this.uiLang, this.locale);
    if (!line) return nothing;
    const icon =
      line.icon === "heat"
        ? svg`<path d="M12 3c1 3 4 4.5 4 8.5a4 4 0 0 1-8 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3-1-5 0-7.5Z"/>`
        : line.icon === "cool"
          ? svg`<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9M9.5 4.5 12 7l2.5-2.5M9.5 19.5 12 17l2.5 2.5"/>`
          : nothing;
    return html`<p class=${line.allowed ? "airco allowed" : "airco"}>
      ${line.icon ? html`<svg viewBox="0 0 24 24" aria-hidden="true">${icon}</svg>` : nothing}
      <span
        >${line.text}${
          line.estimate
            ? html` <span
                class="estimate"
                tabindex="0"
                title=${line.estimate}
                aria-label=${`${this.tr("airco.estimate")}: ${line.estimate}`}
                >${this.tr("airco.estimate")}</span
              >`
            : nothing
        }${
          line.pending
            ? html` <span
                class="estimate"
                tabindex="0"
                title=${this.tr("airco.pending_more")}
                aria-label=${`${this.tr("airco.pending")}: ${this.tr("airco.pending_more")}`}
                >${this.tr("airco.pending")}</span
              >`
            : nothing
        }${line.detail ? html`<span class="adetail">${line.detail}</span>` : nothing}</span
      >
    </p>`;
  }

  private renderNowRows(rows: NowRow[]): TemplateResult {
    const colour: Record<NowRow["key"], string> = {
      solar_house: "var(--z-solar)",
      battery_house: "var(--z-deliver)",
      grid_house: "var(--z-import)",
      to_battery: "var(--z-charge)",
      to_grid: "var(--z-export)",
    };
    const from = (s: NowSource): string =>
      s === "sun_grid"
        ? `${this.tr("house.src_sun")} + ${this.tr("house.src_grid").toLowerCase()}`
        : s === "sun_batt"
          ? `${this.tr("house.src_sun")} + ${this.tr("house.src_batt").toLowerCase()}`
          : this.tr(`house.src_${s}`);
    const row = (r: NowRow) =>
      html`<tr class=${r.w >= NOW_ROW_MIN_W ? "" : "zero"}>
        <th scope="row">
          <span class="sw" style="background:${colour[r.key]}"></span
          >${from(r.from)} → ${this.tr(`house.dst_${r.to}`)}
        </th>
        <td>${number(r.w, this.locale, 0)} W</td>
      </tr>`;
    return html`<table class="nowrows">
      <tbody>
        ${rows.slice(0, 3).map(row)}
      </tbody>
      <tbody class="out">
        ${rows.slice(3).map(row)}
      </tbody>
    </table>`;
  }

  private renderP1(
    gridW: number,
    measuredW: number | null,
    batteryW: number | null = null,
  ): TemplateResult {
    const p = p1Display(gridW, this.locale);
    // Shadow mode: the value is computed (OPDRACHT-p1-profiel §7.3); the real meter next to it.
    const measured =
      measuredW === null ? null : p1Display(measuredW, this.locale).text;
    const hint =
      measured === null
        ? ""
        : this.tr("now.p1_computed_hint").replace("{measured}", measured);
    return html`<div class="p1 ${p.kind}">
      <strong>${p.text}</strong>
      <span>${this.tr(`now.p1_${p.kind}`)}</span>
      ${
        measured === null
          ? nothing
          : html`<span
              class="measured"
              tabindex="0"
              title=${hint}
              aria-label=${hint}
              >${this.tr("now.p1_computed")} ·
              ${
                batteryW === null
                  ? `${this.tr("now.p1_measured")} ${measured}`
                  : this.tr("now.p1_measured_both", {
                      grid: measured,
                      battery: p1Display(batteryW, this.locale).text,
                    })
              }</span
            >`
      }
    </div>`;
  }

  private renderBattery(now: Now): TemplateResult {
    if (now.soc === null) {
      return html`<article class="card">
        <div class="label">${this.tr("battery.title")}</div>
        <p class="text">${this.tr("battery.unknown")}</p>
      </article>`;
    }
    const soc = Math.max(0, Math.min(100, now.soc));
    const buffer = Math.max(0, now.buffer_pct);
    const sets =
      now.sets_total <= 1
        ? now.sets_online >= 1
          ? this.tr("battery.set")
          : this.tr("battery.set_offline")
        : this.tr("battery.sets", {
            online: now.sets_online,
            total: now.sets_total,
          });
    return html`<article class="card">
      <div class="label">${this.tr("battery.title")}</div>
      <div class="big-row">
        <span class="big t-${socBand(soc)}">${percent(soc, this.locale)}</span>
        ${
          now.energy_kwh !== null && now.capacity_kwh !== null
            ? html`<span class="muted"
                >${this.tr("battery.of", { energy: kwh(now.energy_kwh, this.locale), capacity: kwh(now.capacity_kwh, this.locale) })}</span
              >`
            : nothing
        }
      </div>
      <div
        class="bar"
        role="meter"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow=${Math.round(soc)}
        aria-label=${this.tr("battery.title")}
      >
        <div class="fill" style=${socFill(soc)}></div>
        ${
          buffer > 0
            ? html`<div
                class="buffer"
                style="left:${now.min_soc}%;width:${Math.min(buffer, 100 - now.min_soc)}%"
              ></div>`
            : nothing
        }
        <div class="mark" style="left:${now.min_soc}%"></div>
        <div class="mark" style="left:${now.max_soc}%"></div>
      </div>
      ${this.renderEta(now)}
      <div class="foot">
        <span
          >${this.tr("battery.limits", { min: Math.round(now.min_soc), max: Math.round(now.max_soc) })}${
            buffer > 0
              ? ` · ${this.tr("battery.buffer", { value: Math.round(buffer) })}`
              : ""
          }</span
        >
        ${this.renderRte()}
        <span>${sets}</span>
      </div>
    </article>`;
  }

  /**
   * "Leeg over ±1 u 50 min · rond 19:26" while delivering, "Vol over …" while charging, nothing
   * when the battery stands still. At the power of now, so an estimate.
   */
  private renderEta(now: Now): TemplateResult | typeof nothing {
    const eta = batteryEta(now);
    if (!eta) return nothing;
    const h = Math.floor(eta.minutes / 60);
    const m = eta.minutes % 60;
    const span =
      eta.minutes >= 48 * 60
        ? this.tr("battery.eta_days", { d: Math.round(eta.minutes / 1440) })
        : h > 0
          ? this.tr("battery.eta_hm", { h, m })
          : this.tr("battery.eta_m", { m: Math.max(1, m) });
    const at = new Date(Date.now() + eta.minutes * 60000);
    const clockAt = new Intl.DateTimeFormat(this.locale, {
      hour: "2-digit",
      minute: "2-digit",
      timeZone: this.timeZone,
      ...(eta.minutes >= 12 * 60 ? { weekday: "short" } : {}),
    }).format(at);
    return html`<p class="eta" title=${this.tr("battery.eta_title")}>
      <span class="eta-k">${this.tr(`battery.eta_${eta.kind}`)}</span>
      ${span}<span class="muted">
        · ${this.tr("battery.eta_at", { time: clockAt })}</span
      >
    </p>`;
  }

  /** Round-trip efficiency over 7 days, the same figure as on the screen Accu. */
  private renderRte(): TemplateResult | typeof nothing {
    const week = this.batteryDays?.week;
    if (!week) return nothing;
    const value =
      week.efficiency === null
        ? "–"
        : percent(week.efficiency * 100, this.locale);
    return html`<span class="rte" title=${this.tr("battery.rte_title")}
      >${this.tr("battery.rte", { value })}
      <span class="muted"
        >· ${this.tr("sets.days_n", { n: week.efficiency_days ?? 7 })}</span
      ></span
    >`;
  }

  private renderNext(now: Now): TemplateResult {
    const plan = now.plan;
    const label = (extra = ""): TemplateResult =>
      html`<div class="label">
        <span
          class="dot"
          style="background:${actionFill(plan?.next?.action)}"
        ></span
        >${this.tr("next.title")}${extra}
      </div>`;
    if (!now.price_entity) {
      return html`<article class="card">
        ${label()}
        <p class="text">${this.tr("next.no_price_source")}</p>
      </article>`;
    }
    if (!plan) {
      return html`<article class="card">
        ${label()}
        <p class="text">${this.tr("status.loading")}</p>
      </article>`;
    }
    if (plan.state === "no_prices") {
      const since = plan.no_prices_since ?? plan.calculated_at;
      return html`<article class="card">
        ${label()}
        <p class="text warn">
          ${this.tr("next.no_prices", { time: since ? clock(since, this.locale, this.timeZone) : "–" })}
        </p>
      </article>`;
    }
    const next = plan.next;
    const priceNow = plan.price_now
      ? html`<div class="foot">
          <span
            >${this.tr("next.price_now", { price: euro(plan.price_now.import, this.locale) })}</span
          >
        </div>`
      : nothing;
    if (!next) {
      return html`<article class="card">
        ${label()}
        <p class="text">${this.tr("next.none")}</p>
        ${priceNow}
      </article>`;
    }
    const minutes = minutesUntil(next.start, this.clockMs);
    const until =
      minutes <= 0
        ? this.tr("next.now")
        : this.tr("next.in", {
            time:
              minutes >= 60
                ? this.tr("next.hours", {
                    h: Math.floor(minutes / 60),
                    m: minutes % 60,
                  })
                : this.tr("next.minutes", { m: minutes }),
          });
    const time = clock(next.start, this.locale, this.timeZone);
    const action = this.tr(`action.${next.action}`);
    const headline = sameDay(next.start, this.clockMs, this.timeZone)
      ? this.tr("next.at", { time, action })
      : this.tr("next.tomorrow", { time, action });
    return html`<article class="card">
      ${label(` · ${until}`)}
      <div class="big">${headline}</div>
      <p class="text">${this.detail(plan)}</p>
      ${next.indicative ? html`<p class="text muted">${this.tr("next.indicative")}</p>` : nothing}
      ${priceNow}
    </article>`;
  }

  private detail(plan: PlanNow): string {
    const next = plan.next;
    if (!next) return "";
    const params = {
      kwh: kwh(next.kwh, this.locale),
      price: euro(next.price, this.locale),
    };
    return this.tr(`next.${next.action}`, params);
  }

  static override styles = [
    theme,
    css`
      :host {
        display: block;
        min-height: 100%;
        background: var(--z-bg);
        color: var(--z-text);
        font-family: var(--z-font);
        -webkit-font-smoothing: antialiased;
      }
      .page {
        min-height: 100vh;
        display: flex;
        flex-direction: column;
      }
      header {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 12px 28px;
        padding: 12px 32px;
        background: var(--z-card);
        border-bottom: 1px solid var(--z-border);
      }
      .brand {
        display: flex;
        align-items: center;
        gap: 10px;
        font-family: var(--z-font-head);
        font-weight: 700;
        font-size: 22px;
        letter-spacing: 0.12em;
      }
      .brand img {
        display: block;
        width: 32px;
        height: 32px;
      }
      nav {
        display: flex;
        flex-wrap: wrap;
        gap: 4px;
        flex: 1 1 auto;
      }
      .tab {
        min-height: 44px;
        padding: 0 16px;
        border: 0;
        border-radius: 999px;
        background: transparent;
        color: var(--z-text);
        font: inherit;
        font-size: 14px;
        cursor: pointer;
      }
      .tab:hover {
        background: var(--z-track);
      }
      .tab.active {
        background: var(--z-text);
        color: var(--z-on-text);
        font-weight: 600;
      }
      .tab:focus-visible {
        outline: 2px solid var(--z-charge);
        outline-offset: 2px;
      }
      .meta {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px 12px;
        font-size: 14px;
        color: var(--z-muted);
      }
      .chip {
        padding: 6px 12px;
        border-radius: 999px;
        border: 1px solid var(--z-border);
        color: var(--z-text);
      }
      .chip.live {
        background: var(--z-text);
        color: var(--z-on-text);
        border-color: var(--z-text);
      }
      button.chip,
      select.chip {
        font: inherit;
        font-size: inherit;
        background: var(--z-card);
        min-height: 36px;
        cursor: pointer;
      }
      button.chip.live {
        background: var(--z-text);
      }
      select.chip {
        padding-right: 28px;
      }
      .sr {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip: rect(0 0 0 0);
      }
      .livewrap {
        position: relative;
      }
      .popover {
        position: absolute;
        right: 0;
        top: calc(100% + 8px);
        z-index: 5;
        width: min(320px, 85vw);
        box-sizing: border-box;
        padding: 14px 16px;
        border-radius: 12px;
        background: var(--z-card);
        border: 1px solid var(--z-border);
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.18);
        font-size: 14px;
        line-height: 1.5;
        text-align: left;
      }
      .popover p {
        margin: 6px 0;
        color: var(--z-muted);
      }
      .popover ul {
        margin: 0 0 6px;
        padding-left: 18px;
        color: var(--z-warn-text);
      }
      .popover .row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        align-items: center;
      }
      .popover .row {
        justify-content: flex-end;
        margin-top: 8px;
      }
      .popover button {
        min-height: 44px;
        padding: 0 16px;
        border-radius: 10px;
        font: inherit;
        font-size: 14px;
        font-weight: 600;
        cursor: pointer;
      }
      .ghost {
        border: 1px solid var(--z-border);
        background: var(--z-card);
        color: var(--z-text);
      }
      .primary {
        border: 0;
        background: var(--z-text);
        color: var(--z-on-text);
      }
      .banner .link {
        margin-left: 8px;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        font-weight: 600;
        text-decoration: underline;
        cursor: pointer;
      }
      :disabled {
        opacity: 0.6;
        cursor: not-allowed;
      }
      .version {
        color: var(--z-muted);
        font-size: 13px;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }
      .chip.update {
        background: var(--z-charge);
        border-color: var(--z-charge);
        color: #fff;
      }
      .chip.warn {
        background: var(--z-warn-bg);
        border-color: var(--z-warn-bg);
        color: var(--z-warn-text);
      }
      .popover a {
        color: inherit;
      }
      @media (max-width: 900px) {
        /* The header wraps: the version button can be at the left edge. */
        .verwrap .popover {
          right: auto;
          left: 0;
        }
      }
      .nowrows {
        width: 100%;
        border-collapse: collapse;
        font-variant-numeric: tabular-nums;
        font-size: 14px;
      }
      .nowrows th {
        text-align: left;
        font-weight: 400;
        padding: 2px 0;
        white-space: nowrap;
      }
      .nowrows td {
        text-align: right;
        padding: 2px 0;
        white-space: nowrap;
      }
      .nowrows tbody.out tr:first-child th,
      .nowrows tbody.out tr:first-child td {
        border-top: 1px solid var(--z-border);
        padding-top: 6px;
      }
      .nowrows tbody:not(.out) tr:last-child th,
      .nowrows tbody:not(.out) tr:last-child td {
        padding-bottom: 6px;
      }
      .nowrows tr.zero {
        color: var(--z-muted);
        opacity: 0.75;
      }
      .nowrows .sw {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 2px;
        margin-right: 8px;
      }
      .flows {
        margin: 0;
        display: flex;
        flex-direction: column;
        gap: 2px;
        line-height: 1.5;
      }
      .nownote {
        margin: 10px 0 0;
        font-size: 13px;
        color: var(--z-muted);
      }
      .nownote.warn {
        color: var(--z-warn-text);
      }
      .curtailed {
        margin-top: 10px;
        padding-top: 8px;
        border-top: 1px solid var(--z-border);
        font-size: 14px;
      }
      .curtailed .ct {
        color: #ff8a8a;
        font-weight: 600;
        margin-bottom: 2px;
      }
      .curtailed .crow {
        display: flex;
        justify-content: space-between;
        gap: 12px;
      }
      .curtailed .crow b {
        color: #ff8a8a;
        font-weight: 600;
      }
      main {
        flex: 1;
        width: 100%;
        max-width: 1376px;
        margin: 0 auto;
        box-sizing: border-box;
        padding: 24px 32px 40px;
        display: flex;
        flex-direction: column;
        gap: 20px;
      }
      .banner {
        padding: 12px 16px;
        border-radius: 12px;
        background: var(--z-warn-bg);
        color: var(--z-warn-text);
        font-size: 14px;
        line-height: 1.5;
      }
      .banner.info {
        background: var(--z-info-bg);
        color: var(--z-text);
      }
      .cards {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
        gap: 16px;
      }
      .cards.stale,
      .duo.stale,
      zephyr-prices-plan.stale,
      zephyr-sets.stale,
      zephyr-settings.stale {
        opacity: 0.6;
        pointer-events: none;
      }
      .duo {
        display: flex;
        flex-wrap: wrap;
        gap: 16px;
      }
      .duo > .card {
        flex: 1 1 420px;
      }
      h2 {
        margin: 0;
        font-family: var(--z-font-head);
        font-size: 20px;
      }
      .blocks,
      .why {
        margin: 0;
        padding: 0;
        list-style: none;
        font-size: 14px;
        line-height: 1.5;
      }
      .blocks li {
        display: grid;
        grid-template-columns: minmax(110px, auto) 4px 1fr auto;
        align-items: center;
        gap: 12px;
        padding: 10px 0;
        border-top: 1px solid var(--z-border);
      }
      .blocks .when {
        font-weight: 600;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }
      .blocks .swatch {
        width: 4px;
        height: 24px;
        border-radius: 2px;
      }
      @media (max-width: 700px) {
        .blocks li {
          grid-template-columns: 4px 1fr auto;
          grid-template-areas: "sw when when" "sw what detail";
          gap: 2px 12px;
        }
        .blocks .when {
          grid-area: when;
        }
        .blocks .swatch {
          grid-area: sw;
          height: 100%;
        }
        .blocks .what {
          grid-area: what;
        }
        .blocks .detail {
          grid-area: detail;
        }
      }
      .blocks .detail {
        color: var(--z-muted);
        font-variant-numeric: tabular-nums;
        text-align: right;
      }
      .blocks .sun {
        display: block;
        color: var(--z-solar-text, var(--z-muted));
        font-size: 12px;
      }
      .blocks .sun::before {
        content: "";
        display: inline-block;
        width: 7px;
        height: 7px;
        margin-right: 5px;
        border-radius: 50%;
        background: var(--z-solar);
        vertical-align: 1px;
      }
      .blocks em {
        color: var(--z-muted);
        font-style: normal;
      }
      .why {
        display: flex;
        flex-direction: column;
        gap: 10px;
      }
      .why.wbs {
        gap: 14px;
      }
      .why li.wb {
        display: grid;
        grid-template-columns: 6px 1fr;
        gap: 12px;
        padding-left: 0;
      }
      .why li.wb::before {
        display: none;
      }
      .why li.wb .wbar {
        display: block;
        border-radius: 3px;
      }
      .why li.wb .muted {
        color: var(--z-muted);
      }
      .why-now {
        margin: 0 0 14px;
      }
      .why-foot {
        margin: 16px 0 0;
        padding-top: 12px;
        border-top: 1px solid var(--z-line, rgba(127, 127, 127, 0.2));
        font-size: 13px;
        color: var(--z-muted);
      }
      .why li {
        padding-left: 18px;
        position: relative;
      }
      .why li::before {
        content: "";
        position: absolute;
        left: 4px;
        top: 0.6em;
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: var(--z-muted);
      }
      .card {
        background: var(--z-card);
        border: 1px solid var(--z-border);
        border-radius: 16px;
        padding: 20px;
        display: flex;
        flex-direction: column;
        gap: 10px;
        min-width: 0;
      }
      .skeleton {
        min-height: 150px;
        background: linear-gradient(
          90deg,
          var(--z-card),
          var(--z-track),
          var(--z-card)
        );
        background-size: 200% 100%;
        animation: shimmer 1.4s linear infinite;
      }
      @keyframes shimmer {
        to {
          background-position: -200% 0;
        }
      }
      @media (prefers-reduced-motion: reduce) {
        .skeleton {
          animation: none;
        }
      }
      .coming {
        color: var(--z-muted);
        font-size: 15px;
      }
      .label {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--z-muted);
      }
      .dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        flex: none;
      }
      .big {
        font-family: var(--z-font-head);
        font-size: 26px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
      }
      .now-top {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 12px;
      }
      /* The title may break over two lines; the P1 block stays on the right (04-12). */
      .now-top .big {
        flex: 1 1 auto;
        min-width: 0;
      }
      .now-top .p1 {
        flex: 0 0 auto;
      }
      .p1 {
        text-align: right;
        line-height: 1.15;
        white-space: nowrap;
      }
      .p1 strong {
        display: block;
        font-family: var(--z-font-head);
        font-size: 20px;
        font-variant-numeric: tabular-nums;
      }
      .p1 .measured {
        display: block;
        font-size: 11px;
        color: var(--z-muted);
        cursor: help;
      }
      .p1 span {
        font-size: 12px;
        color: var(--z-muted);
      }
      .p1.import strong {
        color: var(--z-import);
      }
      .p1.export strong {
        color: var(--z-export);
      }
      .rte {
        color: var(--z-text);
      }
      .big-row {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 4px 10px;
      }
      .text {
        margin: 0;
        font-size: 14px;
        line-height: 1.5;
        color: var(--z-muted);
      }
      .airco {
        margin: 0;
        display: flex;
        align-items: flex-start;
        gap: 8px;
        line-height: 1.5;
        font-size: 14px;
        font-weight: 600;
        color: var(--z-text);
      }
      .airco .adetail {
        display: block;
        font-size: 13px;
        font-weight: 400;
        color: var(--z-muted);
      }
      .airco.allowed {
        font-weight: 400;
        color: var(--z-muted);
      }
      .airco svg {
        width: 18px;
        height: 18px;
        fill: none;
        stroke: currentColor;
        stroke-width: 1.8;
        stroke-linecap: round;
        stroke-linejoin: round;
        flex: none;
        margin-top: 1px;
      }
      .estimate {
        white-space: nowrap;
        padding: 2px 8px;
        border-radius: 999px;
        background: var(--z-info-bg);
        font-size: 11px;
        font-weight: 600;
        cursor: help;
      }
      .text.warn {
        color: var(--z-warn-text);
        background: var(--z-warn-bg);
        padding: 10px 12px;
        border-radius: 10px;
      }
      .muted {
        font-size: 14px;
        color: var(--z-muted);
      }
      .eta {
        margin: 10px 0 0;
        font-size: 14px;
      }
      .eta-k {
        color: var(--z-muted);
        margin-right: 4px;
      }
      .foot {
        margin-top: auto;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 4px 12px;
        font-size: 13px;
        color: var(--z-muted);
        font-variant-numeric: tabular-nums;
      }
      .bar {
        position: relative;
        height: 12px;
        background: var(--z-track);
        border-radius: 6px;
        overflow: hidden;
      }
      .fill {
        height: 100%;
        background: var(--z-text);
        border-radius: 6px;
      }
      .t-low {
        color: var(--z-soc-low, #e06c6c);
      }
      .t-mid {
        color: var(--z-soc-mid, #e3c45a);
      }
      .t-good {
        color: var(--z-soc-good, #5fb37f);
      }
      .buffer {
        position: absolute;
        top: 0;
        bottom: 0;
        background: repeating-linear-gradient(
          45deg,
          var(--z-hold-a) 0 3px,
          transparent 3px 6px
        );
        opacity: 0.8;
      }
      .mark {
        position: absolute;
        top: 0;
        bottom: 0;
        border-left: 2px solid var(--z-card);
      }
      @media (max-width: 700px) {
        header {
          padding: 10px 16px;
        }
        main {
          padding: 16px;
        }
      }
    `,
  ];
}

declare global {
  interface HTMLElementTagNameMap {
    "zephyr-panel": ZephyrPanel;
  }
}
