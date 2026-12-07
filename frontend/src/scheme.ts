// Stroom → Nu without a picture: sun, grid, battery and charger around the house, as plain
// cards with lines (OPDRACHT-ui-nu-zonder-huis). The same values as the house picture.
import { element } from "./define";
import { LitElement, css, html, nothing, type TemplateResult } from "lit";
import { property } from "lit/decorators.js";
import { unsafeSVG } from "lit/directives/unsafe-svg.js";

import { aircoPending } from "./airco";
import { percent, watts } from "./format";
import { COLORS, ICON } from "./house";
import { hasTwoScenarios, nowFlows } from "./now";
import { t, type Lang } from "./i18n";
import { deviceName, hvacState, splitMeters } from "./stroom";
import type { HouseDevice, StroomView } from "./stroom";
import type { Now } from "./types";

/** Below this a line counts as still (as in the house picture). */
const STILL_W = 10;

/** Direction of a line towards the house: in (to the house), out (from it) or still. */
export type LinkDir = "in" | "out" | "still";

export function linkDir(towardsHouseW: number): LinkDir {
  if (towardsHouseW >= STILL_W) return "in";
  if (towardsHouseW <= -STILL_W) return "out";
  return "still";
}

/** What the scheme shows, from the same numbers as the house picture. */
export interface SchemeValues {
  solar: number;
  roof: number;
  shed: number;
  /** + charging, − delivering. */
  battery: number;
  /** + import, − export. */
  grid: number;
  house: number;
  /** House power not on a measured consumer. */
  rest: number;
  ev: HouseDevice | null;
  devices: HouseDevice[];
}

export function schemeValues(
  now: Now,
  view: StroomView | undefined,
  tr: (k: string) => string,
): SchemeValues {
  const devices = splitMeters(view?.devices ?? [], tr);
  const airco = now.excluded?.active ? (now.excluded.power_w ?? 0) : 0;
  const f = nowFlows(now, "measured", airco);
  const shown = devices.filter((d) => d.shown && d.kind !== "ev");
  const known = shown.reduce((s, d) => s + (d.power_w ?? 0), 0);
  return {
    solar: f.solar,
    roof: Math.max(
      0,
      (now.solar_external_w ?? 0) - (now.solar_external_shed_w ?? 0),
    ),
    shed: (now.solar_sets_w ?? 0) + (now.solar_external_shed_w ?? 0),
    battery: f.battery,
    grid: f.grid,
    house: f.house,
    rest: Math.max(0, f.house - known),
    ev: devices.find((d) => d.kind === "ev") ?? null,
    devices: shown,
  };
}

@element("zephyr-scheme")
export class ZephyrScheme extends LitElement {
  @property({ attribute: false }) now?: Now;
  @property({ attribute: false }) view?: StroomView;
  @property({ attribute: false }) uiLang: Lang = "en";
  @property() locale = "en";

  private tr(k: string, p: Record<string, string | number> = {}): string {
    return t(this.uiLang, k, p);
  }

  private w(v: number | null | undefined): string {
    return watts(v ?? 0, this.locale);
  }

  protected override render(): TemplateResult {
    const now = this.now;
    if (!now) return html`<section class="card skeleton"></section>`;
    const v = schemeValues(now, this.view, (k) => this.tr(k));
    const bat = linkDir(-v.battery);
    const grid = linkDir(v.grid);
    const sun = linkDir(v.solar);
    const evW = v.ev?.power_w ?? 0;
    return html`<section class="card" aria-label=${this.tr("house.title")}>
      <h2>${this.tr("house.title")}</h2>
      ${
        hasTwoScenarios(now)
          ? html`<p class="scenario">${this.tr("house.measured_shadow")}</p>`
          : nothing
      }
      <div class="scheme">
        <div
          class="n sun ${sun === "still" ? "dim" : ""}"
          style="--c:${COLORS.sun}"
        >
          ${this.head("sun", this.tr("house.sun"))}
          <div class="vrow">
            <b class="v">${this.w(v.solar)}</b>
            ${
              v.roof && v.shed
                ? html`<span class="s"
                    >${this.tr("house.roof_short")} ${this.w(v.roof)} ·
                    ${this.tr("house.shed_short")} ${this.w(v.shed)}</span
                  >`
                : nothing
            }
          </div>
        </div>
        ${this.link("ls", sun, COLORS.sun, v.solar, true)}
        <div
          class="n grid ${grid === "still" ? "dim" : ""}"
          style="--c:${COLORS.grid}"
        >
          ${this.head("grid", this.tr("house.grid"))}
          <b class="v">${this.w(Math.abs(v.grid))}</b>
          <span class="s"
            >${this.tr(grid === "out" ? "house.export_t2" : grid === "in" ? "house.import_t" : "house.grid_zero")}</span
          >
        </div>
        ${this.link("lg", grid, v.grid < 0 ? COLORS.exp : COLORS.grid, Math.abs(v.grid), false)}
        <div class="n home" style="--c:${COLORS.house}">
          ${this.head("house", this.tr("house.home"))}
          <b class="v">${this.w(v.house)}</b>
          <ul>
            ${v.devices.map((d) => this.device(d))}
            <li>
              <span>${this.tr("house.rest")}</span><b>${this.w(v.rest)}</b>
            </li>
          </ul>
        </div>
        ${this.link("lb", bat, COLORS.batt, Math.abs(v.battery), false, true)}
        <div
          class="n batt ${bat === "still" ? "dim" : ""}"
          style="--c:${COLORS.batt}"
        >
          ${this.head("batt", this.tr("house.battery"))}
          <b class="v">${this.w(Math.abs(v.battery))}</b>
          <span class="s"
            >${this.tr(v.battery > STILL_W ? "house.charging" : v.battery < -STILL_W ? "house.delivering" : "house.idle")}${
              now.soc !== null ? ` · ${percent(now.soc, this.locale)}` : ""
            }</span
          >
          ${
            now.soc !== null
              ? html`<div class="soc">
                  <div
                    style=${`width:${Math.max(0, Math.min(100, now.soc))}%`}
                  ></div>
                </div>`
              : nothing
          }
          ${this.view?.battery_label ? html`<span class="s small">${this.view.battery_label}</span>` : nothing}
        </div>
        ${
          v.ev
            ? html`${this.link("le", linkDir(-evW), COLORS.ev, evW, true, true)}
                <div
                  class="n ev ${evW < STILL_W ? "dim" : ""}"
                  style="--c:${COLORS.ev}"
                >
                  ${this.head("ev", this.tr("house.ev"))}
                  <b class="v">${this.w(evW)}</b>
                </div>`
            : nothing
        }
      </div>
    </section>`;
  }

  private head(icon: string, title: string): TemplateResult {
    return html`<span class="k"
      ><svg viewBox="0 0 24 24" aria-hidden="true">${unsafeSVG(ICON[icon])}</svg
      >${title}</span
    >`;
  }

  /**
   * A line between a card and the house. `dir` is towards the house; `vertical` for sun and charger;
   * `flip` when the card sits after the house (battery, charger), so "in" points the other way.
   */
  private link(
    area: string,
    dir: LinkDir,
    color: string,
    w: number,
    vertical: boolean,
    flip = false,
  ): TemplateResult {
    const forward = (dir === "in") !== flip; // left→right or top→bottom
    return html`<div
      class="link ${area} ${vertical ? "vert" : ""} ${dir} ${forward ? "fwd" : "back"}"
      style="--c:${color}"
      aria-hidden="true"
    >
      <i></i>${dir === "still" ? nothing : html`<span>${this.w(w)}</span>`}
    </div>`;
  }

  private device(d: HouseDevice): TemplateResult {
    const tr = (k: string) => this.tr(k);
    const st = d.kind === "airco" ? hvacState(d.hvac) : null;
    const pending = aircoPending(this.now?.excluded, d.id);
    const value = pending
      ? html`<i>${this.tr("airco.on_pending")}</i>`
      : d.meter_note?.kind === "with"
        ? html`<i
            >${this.tr("house.shared_with", { name: d.meter_note.name })}</i
          >`
        : d.meter_note?.kind === "shared"
          ? html`<i>${this.tr("house.shared_meter")}</i>`
          : html`<b>${this.w(d.power_w)}</b>`;
    return html`<li class=${st === "off" ? "off" : ""}>
      <span
        >${deviceName(d, tr)}${
          (d.excluded_w ?? 0) > 0
            ? html` <i>${this.tr("house.not_from_battery")}</i>`
            : nothing
        }</span
      >${value}
    </li>`;
  }

  static override styles = css`
    :host {
      display: block;
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: var(--z-radius, 14px);
      padding: 18px 20px 22px;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    h2 {
      font-family: var(--z-font-head);
      font-size: 18px;
      margin: 0 0 14px;
    }
    .scenario {
      margin: -8px 0 12px;
      font-size: 12px;
      color: var(--z-muted);
    }
    .scheme {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 72px minmax(0, 1.35fr) 72px minmax(
          0,
          1fr
        );
      grid-template-areas:
        ". . sun . ."
        ". . ls . ."
        "grid lg home lb batt"
        ". . le . ."
        ". . ev . .";
      align-items: center;
    }
    .sun {
      grid-area: sun;
    }
    .grid {
      grid-area: grid;
    }
    .home {
      grid-area: home;
    }
    .batt {
      grid-area: batt;
    }
    .ev {
      grid-area: ev;
    }
    .ls {
      grid-area: ls;
    }
    .lg {
      grid-area: lg;
    }
    .lb {
      grid-area: lb;
    }
    .le {
      grid-area: le;
    }
    .n {
      background: var(--z-track);
      background: color-mix(in srgb, var(--z-card) 82%, var(--z-text) 4%);
      border: 1px solid var(--z-border);
      border-left: 3px solid var(--c);
      border-radius: 12px;
      padding: 12px 14px;
      min-width: 0;
    }
    .n.home {
      border: 1px solid var(--c);
      border-left-width: 3px;
    }
    .n.dim {
      opacity: 0.6;
    }
    .k {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--z-muted);
    }
    .k svg {
      width: 15px;
      height: 15px;
      fill: none;
      stroke: var(--c);
      stroke-width: 1.8;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .v {
      display: block;
      font-family: var(--z-font-head);
      font-size: 24px;
      font-weight: 600;
      margin-top: 4px;
      font-variant-numeric: tabular-nums;
    }
    .vrow {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
    }
    .s {
      display: block;
      font-size: 12.5px;
      color: var(--z-muted);
    }
    .s.small {
      font-size: 11.5px;
      margin-top: 6px;
    }
    .soc {
      height: 6px;
      border-radius: 3px;
      background: var(--z-border);
      margin-top: 8px;
      overflow: hidden;
    }
    .soc > div {
      height: 100%;
      background: var(--c);
    }
    ul {
      list-style: none;
      margin: 10px 0 0;
      padding: 0;
    }
    li {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      font-size: 13px;
      padding: 5px 0;
      border-top: 1px solid var(--z-border);
    }
    li > span {
      min-width: 0;
    }
    li i {
      font-style: normal;
      font-size: 11.5px;
      color: var(--z-muted);
    }
    li b {
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    li.off {
      color: var(--z-muted);
    }
    /* Lines: a bar in the colour of the flow, moving towards where the power goes. */
    .link {
      position: relative;
      height: 26px;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .link.vert {
      height: 46px;
    }
    .link i {
      position: absolute;
      left: 0;
      right: 0;
      top: 50%;
      height: 3px;
      transform: translateY(-50%);
      background: repeating-linear-gradient(
        90deg,
        var(--c) 0 10px,
        transparent 10px 16px
      );
      background-size: 16px 100%;
      animation: flow 0.9s linear infinite;
    }
    .link.vert i {
      left: 50%;
      right: auto;
      top: 0;
      bottom: 0;
      width: 3px;
      height: auto;
      transform: translateX(-50%);
      background: repeating-linear-gradient(
        180deg,
        var(--c) 0 10px,
        transparent 10px 16px
      );
      background-size: 100% 16px;
      animation-name: flowv;
    }
    .link.back i {
      animation-direction: reverse;
    }
    .link.still i {
      animation: none;
      background: repeating-linear-gradient(
        90deg,
        var(--z-border) 0 4px,
        transparent 4px 9px
      );
    }
    .link.vert.still i {
      background: repeating-linear-gradient(
        180deg,
        var(--z-border) 0 4px,
        transparent 4px 9px
      );
    }
    .link span {
      position: relative;
      font-size: 11.5px;
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 10px;
      padding: 1px 7px;
      color: var(--c);
      white-space: nowrap;
    }
    @keyframes flow {
      to {
        background-position: 16px 0;
      }
    }
    @keyframes flowv {
      to {
        background-position: 0 16px;
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .link i {
        animation: none;
      }
    }
    /* Narrow: sun and grid above the house, battery and charger below; all lines vertical. */
    @media (max-width: 640px) {
      .scheme {
        grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        grid-template-areas:
          "sun grid"
          "ls lg"
          "home home"
          "lb le"
          "batt ev";
        align-items: stretch;
      }
      .link:not(.vert) {
        height: 40px;
      }
      .link:not(.vert) i {
        left: 50%;
        right: auto;
        top: 0;
        bottom: 0;
        width: 3px;
        height: auto;
        transform: translateX(-50%);
        background: repeating-linear-gradient(
          180deg,
          var(--c) 0 10px,
          transparent 10px 16px
        );
        background-size: 100% 16px;
        animation-name: flowv;
      }
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "zephyr-scheme": ZephyrScheme;
  }
}
