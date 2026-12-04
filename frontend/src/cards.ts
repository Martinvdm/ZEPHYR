// Dashboard cards (mock 04-12): prices and plan, and the sets. Loaded on demand by
// zephyr-cards.js (the small loader that HA loads on every page); this module is the real work.
import { LitElement, css, html, nothing, type TemplateResult } from "lit";
import { property, state } from "lit/decorators.js";
import { element } from "./define";
import { clock } from "./format";
import { language, t, type Lang } from "./i18n";
import "./prices-plan";
import type { Period, PlanView } from "./plan";
import { setNames, socFill, type SetInfo, type SetsView } from "./sets";
import { theme } from "./theme";
import type { HomeAssistant } from "./types";

export interface PricesCardConfig {
  type: string;
  title?: string;
  period?: Period;
  tabs?: boolean;
  stats?: boolean;
  lane?: boolean;
  legend?: boolean;
  height?: number;
  compact?: boolean;
}

export interface SetsCardConfig {
  type: string;
  title?: string;
  total?: boolean;
  packs?: boolean;
  footer?: boolean;
  columns?: number;
  compact?: boolean;
}

const REFRESH_MS = 60_000;
const SETS_REFRESH_MS = 10_000;

/** Language, number locale and time zone of the user, as in the panel. */
abstract class ZephyrCardBase extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @state() protected error: string | null = null;
  private timer: number | undefined;
  private loadedOnce = false;

  protected get uiLang(): Lang {
    return language(this.hass?.locale?.language ?? this.hass?.language);
  }
  protected get locale(): string {
    return this.hass?.locale?.language ?? this.hass?.language ?? "en";
  }
  protected get timeZone(): string {
    return (
      this.hass?.config.time_zone ??
      Intl.DateTimeFormat().resolvedOptions().timeZone
    );
  }
  protected tr(
    key: string,
    params: Record<string, string | number> = {},
  ): string {
    return t(this.uiLang, key, params);
  }

  protected abstract load(): Promise<void>;
  protected abstract get every(): number;

  override connectedCallback(): void {
    super.connectedCallback();
    this.timer = window.setInterval(() => void this.safeLoad(), this.every);
    if (this.hass) void this.safeLoad();
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearInterval(this.timer);
  }

  protected override updated(): void {
    this.toggleAttribute("dark", Boolean(this.hass?.themes?.darkMode));
    if (this.hass && !this.loadedOnce) {
      this.loadedOnce = true;
      void this.safeLoad();
    }
  }

  private async safeLoad(): Promise<void> {
    if (!this.hass || document.hidden) return;
    try {
      await this.load();
      this.error = null;
    } catch {
      this.error = this.tr("card.not_loaded");
    }
  }

  static override styles = [
    theme,
    css`
      :host {
        display: block;
        container-type: inline-size;
      }
      ha-card {
        display: block;
        padding: 16px 18px;
        color: var(--z-text);
        font-family: var(--z-font);
        background: var(
          --ha-card-background,
          var(--card-background-color, var(--z-card))
        );
      }
      h2 {
        margin: 0;
        font-family: var(--z-font-head);
        font-size: 18px;
      }
      .muted {
        color: var(--z-muted);
      }
      .err {
        margin: 0;
        font-size: 13px;
        color: var(--z-muted);
      }
    `,
  ];
}

@element("zephyr-prices-card-body")
export class ZephyrPricesCardBody extends ZephyrCardBase {
  @property({ attribute: false }) config: PricesCardConfig = { type: "" };
  @state() private view?: PlanView;
  @state() private period?: Period;

  protected get every(): number {
    return REFRESH_MS;
  }

  protected async load(): Promise<void> {
    this.view = await this.hass!.callWS<PlanView>({ type: "zephyr/plan" });
  }

  protected override render(): TemplateResult {
    const c = this.config;
    const height = Math.min(
      480,
      Math.max(
        c.compact ? 60 : 120,
        Number(c.height) || (c.compact ? 96 : 220),
      ),
    );
    return html`<ha-card>
      ${this.error && !this.view ? html`<p class="err">${this.error}</p>` : nothing}
      <zephyr-prices-plan
        embedded
        style=${`--z-plot-h:${height}px`}
        .view=${this.view}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        .period=${this.period ?? c.period ?? "today"}
        .opts=${{
          title: c.title,
          tabs: c.tabs,
          stats: c.stats,
          lane: c.lane,
          legend: c.legend,
          compact: c.compact,
        }}
        @zephyr-period=${(e: CustomEvent<Period>) => {
          e.stopPropagation();
          this.period = e.detail;
        }}
      ></zephyr-prices-plan>
    </ha-card>`;
  }
}

/** The fill of the power bar: charging to the left (blue), delivering to the right (orange). */
export function powerBar(
  powerW: number | null,
  maxW: number,
): { left: number; width: number; dir: "charge" | "deliver" | null } {
  if (powerW === null || Math.abs(powerW) < 5 || maxW <= 0)
    return { left: 50, width: 0, dir: null };
  const w = Math.min(50, (Math.abs(powerW) / maxW) * 50);
  // In ZEPHYR's sets view, power_w is positive while charging and negative while delivering.
  return powerW < 0
    ? { left: 50, width: w, dir: "deliver" }
    : { left: 50 - w, width: w, dir: "charge" };
}

/** The header of the sets card: total power, capacity, batteries, SoC weighted by capacity, cycles per set. */
export function setsSummary(sets: SetInfo[]): {
  total: number;
  cap: number;
  packs: number;
  soc: number | null;
  cycles: number[];
} {
  const weighted = sets.filter(
    (s) => s.soc != null && (s.capacity_kwh ?? 0) > 0,
  );
  const wCap = weighted.reduce((a, s) => a + (s.capacity_kwh as number), 0);
  return {
    total: sets.reduce((a, s) => a + (s.power_w ?? 0), 0),
    cap: sets.reduce((a, s) => a + (s.capacity_kwh ?? 0), 0),
    packs: sets.reduce((a, s) => a + s.packs.length, 0),
    soc: wCap
      ? weighted.reduce(
          (a, s) => a + (s.soc as number) * (s.capacity_kwh as number),
          0,
        ) / wCap
      : null,
    cycles: sets.map((s) => s.cycles).filter((x): x is number => x != null),
  };
}

/** "Battery 1", "Battery 2", … in the order of the set (pack.number repeats for a built-in battery). */
export function packNumbers(count: number): number[] {
  return Array.from({ length: count }, (_, i) => i + 1);
}

function setMax(s: SetInfo): number {
  const p = s.power_limits;
  const c = p?.charge?.model ?? p?.charge?.reported ?? null;
  const d = p?.deliver?.model ?? p?.deliver?.reported ?? null;
  return Math.max(c ?? 0, d ?? 0) || 800;
}

@element("zephyr-sets-card-body")
export class ZephyrSetsCardBody extends ZephyrCardBase {
  @property({ attribute: false }) config: SetsCardConfig = { type: "" };
  @state() private view?: SetsView;

  protected get every(): number {
    return SETS_REFRESH_MS;
  }

  protected async load(): Promise<void> {
    this.view = await this.hass!.callWS<SetsView>({ type: "zephyr/sets" });
  }

  private w(v: number): string {
    return `${new Intl.NumberFormat(this.locale, { maximumFractionDigits: 0 }).format(Math.abs(Math.round(v)))} W`;
  }

  private n(v: number, d = 1): string {
    return new Intl.NumberFormat(this.locale, {
      minimumFractionDigits: d,
      maximumFractionDigits: d,
    }).format(v);
  }

  private openPanel(): void {
    history.pushState(null, "", "/zephyr");
    window.dispatchEvent(new CustomEvent("location-changed"));
  }

  protected override render(): TemplateResult {
    const c = this.config;
    const v = this.view;
    if (!v)
      return html`<ha-card
        >${this.error ? html`<p class="err">${this.error}</p>` : html`<div class="skel"></div>`}</ha-card
      >`;
    const sets = v.sets;
    const own = setNames(v);
    const label = (s: SetInfo) =>
      own[s.number] ?? this.tr("sets.set", { n: s.number });
    const { total, cap, packs, soc, cycles } = setsSummary(sets);
    const cols = Math.min(
      4,
      Math.max(1, Number(c.columns) || Math.min(3, sets.length)),
    );
    const dirClass = (p: number | null) =>
      p === null || Math.abs(p) < 5 ? "idle" : p < 0 ? "del" : "chg";
    if (c.compact)
      return this.renderCompact(
        sets,
        label,
        total,
        soc,
        cap,
        packs,
        cycles,
        dirClass,
      );
    return html`<ha-card>
      <div class="head">
        <h2>${c.title ?? this.tr("card.sets_title")}</h2>
        <span class="muted small"
          >${this.tr(sets.length === 1 ? "card.sets_sub_1" : "card.sets_sub", { sets: sets.length, packs, kwh: this.n(cap) })}</span
        >
      </div>
      ${
        c.total !== false
          ? html`<div class="tot">
              <span
                >${this.tr("card.together")}
                <b class=${dirClass(total)}>${this.w(total)}</b>
                ${Math.abs(total) >= 5 ? this.tr(total < 0 ? "card.delivering" : "card.charging") : this.tr("card.idle")}</span
              >
              ${soc !== null ? html`<span>SoC <b>${this.n(soc)} %</b></span>` : nothing}
              ${cycles.length ? html`<span>${this.tr("card.cycles")} <b>${this.n(cycles.reduce((a, x) => a + x, 0))}</b></span>` : nothing}
            </div>`
          : nothing
      }
      <div
        class="sets"
        style=${`grid-template-columns:repeat(${cols},minmax(0,1fr))`}
      >
        ${sets.map((s) => {
          const max = setMax(s);
          const bar = powerBar(s.power_w, max);
          const dir = dirClass(s.power_w);
          const kmax = new Intl.NumberFormat(this.locale).format(max);
          return html`<button
            type="button"
            class="set"
            @click=${() => this.openPanel()}
          >
            <div class="sethead">
              <span class="setname">${label(s)}</span>
              <span class="state"
                >${s.online ? this.tr(`card.state_${dir}`) : this.tr("card.offline")}</span
              >
            </div>
            <div class="big ${dir}">
              ${s.power_w === null ? "–" : this.w(s.power_w)}
            </div>
            <div class="pbar" aria-hidden="true">
              <span class="mid"></span>
              ${bar.dir ? html`<span class="f ${bar.dir}" style=${`left:${bar.left}%;width:${bar.width}%`}></span>` : nothing}
            </div>
            <div class="scale">
              <span>${this.tr("card.charge_max", { w: kmax })}</span
              ><span>0</span
              ><span>${this.tr("card.deliver_max", { w: kmax })}</span>
            </div>
            ${
              c.packs !== false && s.packs.length
                ? html`<div class="packs">
                    ${s.packs.map(
                      (p) =>
                        html`<div class="pack">
                          <span class="muted"
                            >${this.tr("card.pack", { n: p.number })}</span
                          >
                          <span class="t"><i style=${socFill(p.soc)}></i></span>
                          <b>${Math.round(p.soc)} %</b>
                        </div>`,
                    )}
                  </div>`
                : nothing
            }
            ${
              c.footer !== false &&
              (s.cycles != null || s.enclosure_temp != null)
                ? html`<div class="foot">
                    <span
                      >${s.cycles != null ? this.tr("card.cycles_n", { n: this.n(s.cycles) }) : ""}</span
                    >
                    <span
                      >${s.enclosure_temp != null ? `${Math.round(s.enclosure_temp)} °C` : ""}</span
                    >
                  </div>`
                : nothing
            }
          </button>`;
        })}
      </div>
      <p class="upd muted">
        ${this.tr("card.updated", { time: clock(v.now, this.locale, this.timeZone) })}
      </p>
    </ha-card>`;
  }

  /** Compact (mock 04-12): header with SoC and power, per set one line, the batteries as chips. */
  private renderCompact(
    sets: SetInfo[],
    label: (s: SetInfo) => string,
    total: number,
    soc: number | null,
    cap: number,
    packs: number,
    cycles: number[],
    dirClass: (p: number | null) => string,
  ): TemplateResult {
    const c = this.config;
    const temps = sets
      .map((s) => s.enclosure_temp)
      .filter((x): x is number => x != null);
    const sub = [
      cycles.length
        ? this.tr("card.cycles_n", {
            n: this.n(cycles.reduce((a, x) => a + x, 0)),
          })
        : "",
      temps.length ? `${Math.round(Math.max(...temps))} °C` : "",
    ]
      .filter(Boolean)
      .join(" · ");
    const state = (p: number) =>
      Math.abs(p) >= 5
        ? this.tr(p < 0 ? "card.delivering" : "card.charging")
        : this.tr("card.idle");
    const socColor = (v: number) =>
      v < 20
        ? "var(--z-soc-low,#e06c6c)"
        : v < 50
          ? "var(--z-soc-mid,#e3c45a)"
          : "var(--z-soc-good,#5fb37f)";
    return html`<ha-card class="compact">
      <div class="crow">
        <b class="ctitle">${c.title ?? this.tr("card.sets_title")}</b>
        <span class="muted small"
          >${soc !== null ? html`SoC <b class="csoc">${this.n(soc, 0)} %</b> · ` : nothing}<b
            class=${dirClass(total)}
            >${this.w(total)}</b
          >
          ${state(total)}</span
        >
      </div>
      <div class="crow muted small">
        <span
          >${this.tr(sets.length === 1 ? "card.sets_sub_1" : "card.sets_sub", { sets: sets.length, packs, kwh: this.n(cap) })}</span
        >
        <span>${sub}</span>
      </div>
      ${sets.map((s) => {
        const bar = powerBar(s.power_w, setMax(s));
        const dir = dirClass(s.power_w);
        return html`<button
          type="button"
          class="cset"
          @click=${() => this.openPanel()}
        >
          <span class="cname"
            >${label(s)}
            <span class="muted small"
              >·
              ${s.online ? this.tr(`card.state_${dir}`).toLowerCase() : this.tr("card.offline")}</span
            ></span
          >
          <span class="cpw ${dir}"
            >${s.power_w === null ? "–" : this.w(s.power_w)}</span
          >
          <span class="pbar thin" aria-hidden="true">
            <span class="mid"></span>
            ${bar.dir ? html`<span class="f ${bar.dir}" style=${`left:${bar.left}%;width:${bar.width}%`}></span>` : nothing}
          </span>
          ${
            c.packs !== false && s.packs.length
              ? html`<span class="chips">
                  ${s.packs.map(
                    (p, i) =>
                      html`<span class="chip"
                        ><i style=${`background:${socColor(p.soc)}`}></i
                        >${this.tr("card.pack", { n: packNumbers(s.packs.length)[i] })}
                        <b>${Math.round(p.soc)} %</b></span
                      >`,
                  )}
                </span>`
              : nothing
          }
        </button>`;
      })}
    </ha-card>`;
  }

  static override styles = [
    ...ZephyrCardBase.styles,
    css`
      ha-card.compact {
        padding: 12px 14px;
      }
      .crow {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 4px 12px;
        flex-wrap: wrap;
      }
      .ctitle {
        font-size: 14px;
      }
      .csoc {
        font-family: var(--z-font-head);
        font-size: 16px;
        color: var(--z-text);
      }
      .cset {
        all: unset;
        cursor: pointer;
        display: grid;
        grid-template-columns: 1fr auto;
        gap: 4px 10px;
        align-items: center;
        padding: 8px 0 2px;
        margin-top: 6px;
        border-top: 1px solid var(--z-border);
        width: 100%;
      }
      .cset:focus-visible {
        outline: 2px solid var(--z-charge);
      }
      .cname {
        font-weight: 600;
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .cname .muted {
        font-weight: 400;
      }
      .cpw {
        font-family: var(--z-font-head);
        font-size: 16px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
      }
      .pbar.thin {
        grid-column: 1 / -1;
        display: block;
        height: 5px;
        margin: 0;
      }
      .chips {
        grid-column: 1 / -1;
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 2px;
      }
      .chip {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        font-size: 12px;
        padding: 3px 8px;
        border-radius: 999px;
        background: var(--z-track);
      }
      .chip i {
        width: 8px;
        height: 8px;
        border-radius: 2px;
      }
      .head {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 12px;
        flex-wrap: wrap;
      }
      .small {
        font-size: 13px;
      }
      .tot {
        display: flex;
        flex-wrap: wrap;
        gap: 4px 22px;
        align-items: baseline;
        margin: 6px 0 12px;
        font-size: 13px;
        color: var(--z-muted);
      }
      .tot b {
        font-family: var(--z-font-head);
        font-size: 18px;
        color: var(--z-text);
        font-variant-numeric: tabular-nums;
      }
      .tot b.del {
        color: var(--z-deliver);
      }
      .tot b.chg {
        color: var(--z-charge);
      }
      .tot b.idle {
        color: var(--z-muted);
      }
      .sets {
        display: grid;
        gap: 10px;
      }
      /* On a phone or in a narrow column: the sets under each other. */
      @container (max-width: 560px) {
        .sets {
          grid-template-columns: minmax(0, 1fr) !important;
        }
      }
      .set {
        all: unset;
        cursor: pointer;
        display: block;
        border: 1px solid var(--z-border);
        border-radius: 12px;
        padding: 12px 14px;
        background: color-mix(in srgb, var(--z-track) 35%, transparent);
        min-width: 0;
      }
      .set:focus-visible {
        outline: 2px solid var(--z-charge);
      }
      .sethead {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 8px;
      }
      .setname {
        font-weight: 600;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .state {
        font-size: 12px;
        color: var(--z-muted);
        white-space: nowrap;
      }
      .big {
        font-family: var(--z-font-head);
        font-size: 26px;
        font-weight: 700;
        margin: 6px 0 4px;
        font-variant-numeric: tabular-nums;
      }
      .del {
        color: var(--z-deliver);
      }
      .chg {
        color: var(--z-charge);
      }
      .idle {
        color: var(--z-muted);
      }
      .pbar {
        position: relative;
        height: 8px;
        background: var(--z-track);
        border-radius: 999px;
        margin: 2px 0 4px;
      }
      .pbar .mid {
        position: absolute;
        left: 50%;
        top: -3px;
        bottom: -3px;
        width: 2px;
        background: var(--z-muted);
        opacity: 0.6;
      }
      .pbar .f {
        position: absolute;
        top: 0;
        bottom: 0;
        border-radius: 999px;
      }
      .pbar .f.deliver {
        background: var(--z-deliver);
      }
      .pbar .f.charge {
        background: var(--z-charge);
      }
      .scale {
        display: flex;
        justify-content: space-between;
        font-size: 11px;
        color: var(--z-muted);
      }
      .packs {
        display: grid;
        gap: 7px;
        margin-top: 12px;
      }
      .pack {
        display: grid;
        grid-template-columns: 64px 1fr 44px;
        align-items: center;
        gap: 8px;
        font-size: 13px;
      }
      .pack .t {
        height: 8px;
        background: var(--z-track);
        border-radius: 999px;
        overflow: hidden;
      }
      .pack .t i {
        display: block;
        height: 100%;
        border-radius: 999px;
      }
      .pack b {
        text-align: right;
        font-variant-numeric: tabular-nums;
      }
      .foot {
        display: flex;
        justify-content: space-between;
        margin-top: 10px;
        padding-top: 8px;
        border-top: 1px solid var(--z-border);
        font-size: 12px;
        color: var(--z-muted);
      }
      .upd {
        margin: 10px 0 0;
        font-size: 11px;
        text-align: right;
      }
      .skel {
        height: 180px;
        border-radius: 12px;
        background: var(--z-track);
      }
    `,
  ];
}

// --- editors: plain HA form (ha-form) so the card editor looks like any other card ---

type Schema = { name: string; selector: Record<string, unknown> }[];

abstract class ZephyrEditorBase<C extends { type: string }> extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @property({ attribute: false }) config?: C;
  protected abstract schema(): Schema;
  protected abstract label(name: string): string;

  protected get uiLang(): Lang {
    return language(this.hass?.locale?.language ?? this.hass?.language);
  }

  protected override render(): TemplateResult {
    if (!this.hass || !this.config) return html``;
    return html`<ha-form
      .hass=${this.hass}
      .data=${this.config}
      .schema=${this.schema()}
      .computeLabel=${(s: { name: string }) => this.label(s.name)}
      @value-changed=${(e: CustomEvent<{ value: C }>) =>
        this.dispatchEvent(
          new CustomEvent("config-changed", {
            detail: { config: e.detail.value },
            bubbles: true,
            composed: true,
          }),
        )}
    ></ha-form>`;
  }
}

@element("zephyr-prices-card-editor-body")
export class ZephyrPricesCardEditorBody extends ZephyrEditorBase<PricesCardConfig> {
  protected schema(): Schema {
    const L = (k: string) => t(this.uiLang, k);
    return [
      { name: "compact", selector: { boolean: {} } },
      { name: "title", selector: { text: {} } },
      {
        name: "period",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "today", label: L("plan.today") },
              { value: "tomorrow", label: L("plan.tomorrow") },
              { value: "both", label: L("plan.both") },
            ],
          },
        },
      },
      { name: "tabs", selector: { boolean: {} } },
      { name: "stats", selector: { boolean: {} } },
      { name: "lane", selector: { boolean: {} } },
      { name: "legend", selector: { boolean: {} } },
      {
        name: "height",
        selector: {
          number: { min: 120, max: 480, step: 10, unit_of_measurement: "px" },
        },
      },
    ];
  }
  protected label(name: string): string {
    return t(this.uiLang, `card.opt.${name}`);
  }
}

@element("zephyr-sets-card-editor-body")
export class ZephyrSetsCardEditorBody extends ZephyrEditorBase<SetsCardConfig> {
  protected schema(): Schema {
    return [
      { name: "compact", selector: { boolean: {} } },
      { name: "title", selector: { text: {} } },
      { name: "total", selector: { boolean: {} } },
      { name: "packs", selector: { boolean: {} } },
      { name: "footer", selector: { boolean: {} } },
      {
        name: "columns",
        selector: { number: { min: 1, max: 4, step: 1, mode: "box" } },
      },
    ];
  }
  protected label(name: string): string {
    return t(this.uiLang, `card.opt.${name}`);
  }
}
