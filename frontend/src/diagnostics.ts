// Screen "Diagnose" (SPEC-ui §4.5, UI-8): download, cost export, counters, recent events.
import { kindText } from "./airco";
import { element } from "./define";
import {
  LitElement,
  css,
  html,
  nothing,
  type TemplateResult,
  type PropertyValues,
} from "lit";
import { property, state } from "lit/decorators.js";

import {
  allGaps,
  ENERGY_KEYS,
  estimatedShare,
  eventKind,
  eventText,
  setText,
  profileStats,
  relDiff,
  type CheckMetric,
  type EnergyView,
  type EventsView,
  type PlanCheckView,
  type ProfileView,
  peakStats,
  type PeakDay,
} from "./diag";
import type { AppliancesView, ApplianceItem } from "./appliances";
import type { PlanView } from "./plan";
import {
  CHECK_ACTIONS,
  RELAY_CAUSES,
  relayDayCells,
  relayProblem,
  RELAY_PROBLEM_PER_DAY,
  changeNames,
  dayAction,
  type DiagSet,
} from "./diag";
import { iconKey } from "./appliances";
import { clock, day, euro, kwh, number, percent, sameDay } from "./format";
import {
  QUALITY_ROWS,
  bestSource,
  daysAhead,
  shownSources,
  type ForecastPanelView,
} from "./forecast-quality";
import { t, type Lang } from "./i18n";
import {
  diverges,
  minutesLeft,
  perDayKwh,
  progress,
  setLabels,
  shownResult,
  stopKey,
  totalLeftS,
  type SelfUseResult,
  type SelfUseView,
} from "./self-use";
import {
  BAND_ORDER,
  mmss,
  runningNow,
  stepReached,
  type Direction,
  type SmallPowerAction,
  type SmallPowerRun,
  type SmallPowerView,
} from "./small-power";

export type SelfUseAction =
  { kind: "start"; minutes: number } | { kind: "stop" } | { kind: "standby" };

export type ExportResult = { path: string; rows: number };

/** Gaps shown before *Toon alle* (the energy counters). */
const GAPS_SHOWN = 5;

/** Days of the plan's execution shown before "Show all" (the newest first). */
const EXEC_SHOWN = 3;

@element("zephyr-diagnostics")
export class ZephyrDiagnostics extends LitElement {
  @property({ attribute: false }) view?: EventsView;
  @property({ attribute: false }) uiLang: Lang = "en";
  @property() locale = "en";
  @property() timeZone = "UTC";
  @property({ attribute: false }) appliances?: AppliancesView;
  /** OPDRACHT-prijsverwachting §2.6: the quality of the price forecast per source. */
  @property({ attribute: false }) forecast?: ForecastPanelView;
  /** The forecast the plan uses now: when it was made and the alignment (moved here from the plan). */
  @property({ attribute: false }) planForecast?: PlanView["price_forecast"];
  @state() private fqDay = "1";
  @state() private peakInfo = false;
  @state() private runsOpen = new Set<string>();
  @state() private kindTip: string | null = null;
  @state() private allGapsOpen = false;
  @state() private allExecOpen = false;
  @property({ type: Boolean }) admin = false;
  @property({ attribute: false }) download?: () => Promise<void>;
  @property({ attribute: false }) exportCosts?: () => Promise<ExportResult>;
  @property({ attribute: false }) refresh?: () => void;
  @property({ attribute: false }) planCheck?: PlanCheckView;
  /** The own-use measurement; the card shows only in shadow mode. */
  @property({ attribute: false }) selfUse?: SelfUseView;
  /** Set number per set id (from the sets view), for the result per set. */
  @property({ attribute: false }) setNumbers: Record<string, number> = {};
  /** Own names by set number (0.8.142), for the tables, gaps, events and the measurement. */
  @property({ attribute: false }) setNames: Record<number, string> = {};
  @property({ attribute: false }) selfUseAct?: (
    a: SelfUseAction,
  ) => Promise<void>;
  /** OPDRACHT-meting-klein-vermogen §C. */
  @property({ attribute: false }) smallPower?: SmallPowerView;
  @property({ attribute: false }) smallPowerAct?: (
    a: SmallPowerAction,
  ) => Promise<void>;
  @state() private spBusy = false;
  /** When ``smallPower`` was read, and a tick every second while it runs (the countdown). */
  private spReadAt = 0;
  private spTick: number | undefined;
  @state() private spNow = 0;
  @state() private selfBusy = false;
  @state() private selfError: string | null = null;

  @state() private busy: "download" | "export" | null = null;
  @state() private note: { text: string; error: boolean } | null = null;
  @state() private dayKind: "workday" | "weekend" = "workday";
  @state() private metric: CheckMetric = "load";

  private tr(
    key: string,
    params: Record<string, string | number> = {},
  ): string {
    return t(this.uiLang, key, params);
  }

  private async run(kind: "download" | "export"): Promise<void> {
    if (this.busy) return;
    this.busy = kind;
    this.note = null;
    try {
      if (kind === "download") await this.download?.();
      else {
        const r = await this.exportCosts?.();
        if (r)
          this.note = {
            text: this.tr("diag.exported", { path: r.path, rows: r.rows }),
            error: false,
          };
      }
    } catch (err) {
      this.note = {
        text: this.tr("diag.failed", {
          error: (err as { message?: string })?.message ?? String(err),
        }),
        error: true,
      };
    } finally {
      this.busy = null;
    }
  }

  protected override render(): TemplateResult {
    const view = this.view;
    const planner = this.planCheck || view?.profile || this.appliances;
    return html`<div class="layout">
      <section class="card tools">
        <div class="intro">
          <h2>${this.tr("diag.title")}</h2>
          <p class="muted">${this.tr("diag.intro")}</p>
        </div>
        <div class="buttons">
          <button
            type="button"
            class="primary"
            ?disabled=${!view || this.busy !== null}
            @click=${() => void this.run("download")}
          >
            ${this.tr(this.busy === "download" ? "diag.busy" : "diag.download")}
          </button>
          ${
            this.admin
              ? html`<button
                  type="button"
                  class="ghost"
                  ?disabled=${this.busy !== null}
                  @click=${() => void this.run("export")}
                >
                  ${this.tr(this.busy === "export" ? "diag.busy" : "diag.export")}
                </button>`
              : nothing
          }
        </div>
        ${this.note ? html`<p class=${this.note.error ? "note error" : "note"} role="status">${this.note.text}</p>` : nothing}
      </section>
      ${
        planner
          ? html`<h2 class="sec">${this.tr("diag.sec_planner")}</h2>
              ${
                this.planCheck || view?.profile
                  ? html`<div class="g2">
                      ${this.planCheck ? this.renderCheck(this.planCheck) : nothing}
                      <div class="col">
                        ${view?.profile ? this.renderProfile(view.profile) : nothing}
                        ${this.planCheck ? this.safe(() => this.renderConsumersCard(this.planCheck!)) : nothing}
                      </div>
                    </div>`
                  : nothing
              }
              ${this.appliances ? this.renderAppliances(this.appliances) : nothing}`
          : nothing
      }
      <h2 class="sec">${this.tr("diag.sec_measure")}</h2>
      <div class="g2">
        <div class="col">
          ${view?.energy ? this.renderEnergy(view.energy) : nothing}
          <section class="card" aria-labelledby="wr-title">
            ${view ? this.renderCounters(view) : html`<div class="skeleton"></div>`}
          </section>
          ${view?.peaks ? this.renderPeaks(view.peaks) : nothing}
        </div>
        <div class="col">
          ${this.selfUse?.shadow || this.selfUse?.source ? this.safe(() => this.renderSelfUse(this.selfUse!)) : nothing}
          ${this.smallPower ? this.safe(() => this.renderSmallPower(this.smallPower!)) : nothing}
          ${this.forecast && shownSources(this.forecast).length ? this.safe(() => this.renderForecast(this.forecast!)) : nothing}
        </div>
      </div>
      <h2 class="sec">${this.tr("diag.sec_log")}</h2>
      <section class="card events" aria-labelledby="events-title">
        <div class="head">
          <h2 id="events-title">${this.tr("diag.events")}</h2>
          <button
            type="button"
            class="ghost small"
            @click=${() => this.refresh?.()}
          >
            ${this.tr("diag.refresh")}
          </button>
        </div>
        ${view ? this.renderEvents(view) : html`<div class="skeleton"></div>`}
      </section>
    </div>`;
  }

  protected override willUpdate(changed: PropertyValues<this>): void {
    super.willUpdate(changed);
    if (changed.has("smallPower")) {
      this.spReadAt = Date.now();
      this.spNow = this.spReadAt;
      window.clearInterval(this.spTick);
      if (this.smallPower?.running)
        this.spTick = window.setInterval(() => (this.spNow = Date.now()), 1000);
    }
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearInterval(this.spTick);
  }

  /** One card that fails must not leave the whole tab empty (bug 04-12: Diagnose went black). */
  /** Card *Prijsvoorspelling*: the measures per source and day ahead, the choice, an offset. */
  /** The run the plan uses and how much it was moved to the last known prices. */
  private forecastNow(): TemplateResult | typeof nothing {
    const f = this.planForecast;
    if (!f?.made) return nothing;
    return html`<p class="muted small">
      ${this.tr("plan.fc_old", {
        when: `${day(f.made, this.locale, this.timeZone)} ${clock(f.made, this.locale, this.timeZone)}`,
        h: Math.round(f.run_age_h ?? 0),
      })}
      ${
        f.anchor && Math.abs(f.anchor.d) >= 0.005
          ? this.tr("plan.fc_anchor", {
              d: `${f.anchor.d > 0 ? "+" : "−"}${euro(Math.abs(f.anchor.d), this.locale)}`,
            })
          : nothing
      }
    </p>`;
  }

  private renderForecast(v: ForecastPanelView): TemplateResult {
    const names = shownSources(v);
    const days = daysAhead(v);
    const ahead = days.includes(this.fqDay) ? this.fqDay : (days[0] ?? "1");
    const q = (name: string) => v.sources[name].quality[ahead];
    const fmt = (key: string, value: number): string => {
      if (key === "rank_corr") return number(value, this.locale, 2);
      if (key === "cheap_hit" || key === "dear_hit")
        return percent(value * 100, this.locale);
      if (key === "level_bias")
        return `${value > 0 ? "+" : ""}${euro(value, this.locale)}`;
      return `€ ${number(value, this.locale, 3)}`;
    };
    const band = (name: string): string => {
      const r = q(name)?.inside_band_raw;
      const s = q(name)?.inside_band_scaled;
      if (r == null) return "–";
      return s == null
        ? percent(r * 100, this.locale)
        : `${percent(r * 100, this.locale)} → ${percent(s * 100, this.locale)}`;
    };
    const choice = v.compare?.choice;
    const offsets = names.filter((n) => v.sources[n].suspect_offset);
    return html`<section class="card fq" aria-labelledby="fq-title">
      <div class="head">
        <h2 id="fq-title">${this.tr("fq.title")}</h2>
        ${
          days.length > 1
            ? html`<div
                class="tabs"
                role="group"
                aria-label=${this.tr("fq.ahead")}
              >
                ${days.map(
                  (d) =>
                    html`<button
                      type="button"
                      class=${d === ahead ? "on" : ""}
                      aria-pressed=${d === ahead ? "true" : "false"}
                      @click=${() => (this.fqDay = d)}
                    >
                      ${this.tr("fq.day", { n: d })}
                    </button>`,
                )}
              </div>`
            : nothing
        }
      </div>
      <p class="muted">${this.tr("fq.sub", { n: ahead })}</p>
      <table class="fqt">
        <thead>
          <tr>
            <th></th>
            ${names.map((n) => html`<th>${v.sources[n].name}</th>`)}
          </tr>
        </thead>
        <tbody>
          ${QUALITY_ROWS.map((row) => {
            const values = Object.fromEntries(
              names.map((n) => [
                n,
                q(n)?.[row.key] as number | null | undefined,
              ]),
            );
            if (names.every((n) => values[n] == null)) return nothing;
            const best = bestSource(values, row.better);
            return html`<tr>
              <td>${this.tr(`fq.${row.key}`)}</td>
              ${names.map(
                (n) =>
                  html`<td class=${best === n ? "best" : ""}>
                    ${values[n] == null ? "–" : fmt(row.key, values[n] as number)}
                  </td>`,
              )}
            </tr>`;
          })}
          <tr>
            <td>${this.tr("fq.band")}</td>
            ${names.map((n) => html`<td>${band(n)}</td>`)}
          </tr>
        </tbody>
      </table>
      ${
        names.length > 1
          ? html`<p class="fqpick">
              <b>${this.tr("fq.choice")}</b>
              ${
                choice?.advice
                  ? this.tr("fq.advice", {
                      name: v.sources[choice.better]?.name ?? choice.better,
                      why: choice.reasons
                        .map((r) => this.tr(`fq.why.${r.split(":")[0]}`))
                        .join(", "),
                    })
                  : this.tr("fq.no_advice", { n: v.compare?.days ?? 0, of: 14 })
              }
            </p>`
          : nothing
      }
      ${this.forecastNow()}
      ${
        q(names[0])?.mean_error_anchored != null && !v.anchor_on
          ? html`<p class="muted small">${this.tr("fq.anchor_hint")}</p>`
          : nothing
      }
      ${offsets.map((n) => {
        const o = v.sources[n].suspect_offset!;
        return html`<p class="warnline" role="note">
          ${this.tr("fq.offset", {
            name: v.sources[n].name,
            amount: euro(Math.abs(o.amount), this.locale),
            dir: this.tr(o.amount > 0 ? "fq.too_high" : "fq.too_low"),
            part: this.tr(`fq.part.${o.part.replace(/^minus_/, "")}`),
          })}
        </p>`;
      })}
    </section>`;
  }

  private safe(
    render: () => TemplateResult | typeof nothing,
  ): TemplateResult | typeof nothing {
    try {
      return render();
    } catch (err) {
      console.error("ZEPHYR: a diagnostics card could not be shown", err);
      return nothing;
    }
  }

  private async smallPowerDo(a: SmallPowerAction): Promise<void> {
    if (this.spBusy || !this.smallPowerAct) return;
    this.spBusy = true;
    try {
      await this.smallPowerAct(a);
    } finally {
      this.spBusy = false;
    }
  }

  /** Card *Klein vermogen*: always shown (5-12); live the button is grey and says why. */
  private renderSmallPower(v: SmallPowerView): TemplateResult | typeof nothing {
    const last = v.runs[0];
    const passive =
      v.passive &&
      (["deliver", "charge"] as Direction[]).some((d) =>
        v.passive![d].some((b) => b.samples > 0),
      );
    const r = v.running;
    return html`<section class="card smallp" aria-labelledby="sp-title">
      <h2 id="sp-title">${this.tr("sp.title")}</h2>
      ${
        r
          ? (() => {
              const t = runningNow(r, (this.spNow - this.spReadAt) / 1000);
              return html`<div class="surow spread">
                  <span>
                    <b>${this.tr("sp.step", { n: r.step, of: r.of })}</b>
                    ·
                    ${r.pause ? this.tr("sp.pause_short") : this.spAsked(r.asked_w)}
                    ${t.stepLeft !== null ? html` · <b class="spclock">${this.tr("sp.left_step", { t: mmss(t.stepLeft) })}</b>` : nothing}
                    · ${this.tr("sp.left_total", { t: mmss(t.totalLeft) })}
                  </span>
                  ${
                    this.admin
                      ? html`<button
                          type="button"
                          class="ghost small"
                          ?disabled=${this.spBusy}
                          @click=${() => void this.smallPowerDo({ kind: "stop" })}
                        >
                          ${this.tr("sp.stop")}
                        </button>`
                      : nothing
                  }
                </div>
                <div
                  class="subar"
                  role="progressbar"
                  aria-valuemin="0"
                  aria-valuemax="100"
                  aria-valuenow=${Math.round(t.progress * 100)}
                >
                  <i style=${`width:${(t.progress * 100).toFixed(1)}%`}></i>
                </div>
                <p class="splive">
                  ${
                    r.pause
                      ? this.tr("sp.pause")
                      : this.tr("sp.live", {
                          asked: `${Math.abs(r.asked_w)} W`,
                          got:
                            r.got_w === null
                              ? "–"
                              : `${number(Math.abs(Math.round(r.got_w)), this.locale, 0)} W`,
                        })
                  }
                </p>`;
            })()
          : html`<p class="muted">${this.tr("sp.intro")}</p>
              ${
                (v.refused?.length ? v.refused : v.blocked)?.length
                  ? html`<div class="note">
                      <b>${this.tr("sp.refused")}</b>
                      <div class="sprefuse">
                        ${(v.refused?.length
                          ? v.refused
                          : (v.blocked ?? [])
                        ).map(
                          (x) =>
                            html`<p>
                              ${this.tr(`sp.why.${x.code}`, {
                                v:
                                  x.value === null || x.value === undefined
                                    ? ""
                                    : number(
                                        Math.round(x.value),
                                        this.locale,
                                        0,
                                      ),
                              })}
                            </p>`,
                        )}
                      </div>
                    </div>`
                  : nothing
              }
              ${
                this.admin
                  ? html`<div class="surow">
                      <button
                        type="button"
                        class=${last ? "ghost" : "primary"}
                        ?disabled=${this.spBusy || Boolean(v.blocked?.length)}
                        @click=${() => void this.smallPowerDo({ kind: "start" })}
                      >
                        ${this.tr(last ? "sp.again" : "sp.start")}
                      </button>
                      <span class="muted small">${this.tr("sp.cost")}</span>
                    </div>`
                  : nothing
              }`
      }
      ${last && !r ? this.renderSmallPowerRun(last) : nothing}
      ${passive ? this.renderSmallPowerPassive(v) : nothing}
    </section>`;
  }

  private spAsked(w: number): string {
    return this.tr(w < 0 ? "sp.deliver_w" : "sp.charge_w", {
      w: Math.abs(w),
    });
  }

  private renderSmallPowerRun(run: SmallPowerRun): TemplateResult {
    const w = (v: number | null) =>
      v === null ? "–" : `${number(Math.abs(Math.round(v)), this.locale, 0)} W`;
    const p = run.proposal;
    const proposal =
      p && (p.deliver !== null || p.charge !== null)
        ? [
            p.deliver !== null
              ? this.tr("sp.prop_deliver", { w: p.deliver })
              : this.tr("sp.prop_deliver_none"),
            p.charge !== null
              ? this.tr("sp.prop_charge", { w: p.charge })
              : this.tr("sp.prop_charge_none"),
          ].join(", ") + "."
        : null;
    return html`<h3>
        ${this.tr("sp.last", { when: this.when(run.end ?? run.start) })}
        ${
          run.status === "aborted"
            ? html`<span class="spbadge warn"
                >${this.tr(`sp.aborted.${run.reason ?? "stop"}`)}</span
              >`
            : html`<span class="spbadge">${this.tr("sp.done")}</span>`
        }
      </h3>
      ${
        run.steps.length
          ? html`<table class="sptable">
              <thead>
                <tr>
                  <th scope="col">${this.tr("sp.col_asked")}</th>
                  <th scope="col">${this.tr("sp.col_got")}</th>
                  <th scope="col">${this.tr("sp.col_ok")}</th>
                  <th scope="col">${this.tr("sp.col_eff")}</th>
                </tr>
              </thead>
              <tbody>
                ${run.steps.map((s) => {
                  const ok = stepReached(s);
                  return html`<tr>
                    <th scope="row">${this.spAsked(s.asked_w)}</th>
                    <td>${w(s.ac_w)}</td>
                    <td class=${ok === false ? "warnc" : ""}>
                      ${ok === null ? "–" : this.tr(ok ? "sp.yes" : "sp.no")}
                    </td>
                    <td>
                      ${s.efficiency === null ? "–" : percent(s.efficiency * 100, this.locale)}
                    </td>
                  </tr>`;
                })}
              </tbody>
            </table>`
          : nothing
      }
      ${
        proposal
          ? html`<p class="spprop">
              <b>${this.tr("sp.proposal")}</b> ${proposal}
            </p>`
          : run.status === "done"
            ? html`<p class="muted small">${this.tr("sp.no_proposal")}</p>`
            : nothing
      }`;
  }

  private renderSmallPowerPassive(v: SmallPowerView): TemplateResult {
    const cell = (d: Direction, band: string) => {
      const b = v.passive![d].find((x) => x.band === band);
      return b && b.samples > 0
        ? html`<td class=${b.within < 0.8 ? "warnc" : ""}>
            ${this.tr("sp.band_cell", { n: b.samples, pct: Math.round(b.within * 100) })}
          </td>`
        : html`<td class="muted">–</td>`;
    };
    const bands = BAND_ORDER.filter((band) =>
      (["deliver", "charge"] as Direction[]).some((d) =>
        v.passive![d].some((b) => b.band === band && b.samples > 0),
      ),
    );
    return html`<h3>${this.tr("sp.passive")}</h3>
      <p class="muted small">${this.tr("sp.passive_intro")}</p>
      <table class="sptable">
        <thead>
          <tr>
            <th scope="col">${this.tr("sp.col_band")}</th>
            <th scope="col">${this.tr("sp.dir.deliver")}</th>
            <th scope="col">${this.tr("sp.dir.charge")}</th>
          </tr>
        </thead>
        <tbody>
          ${bands.map(
            (band) =>
              html`<tr>
                <th scope="row">${band.replace("-", "–")} W</th>
                ${cell("deliver", band)} ${cell("charge", band)}
              </tr>`,
          )}
        </tbody>
      </table>`;
  }

  private async selfUseDo(a: SelfUseAction): Promise<void> {
    if (this.selfBusy || !this.selfUseAct) return;
    this.selfBusy = true;
    this.selfError = null;
    try {
      await this.selfUseAct(a);
    } catch (err) {
      this.selfError = (err as { message?: string })?.message ?? String(err);
    } finally {
      this.selfBusy = false;
    }
  }

  /** Card *Meting eigenverbruik*: what the planner uses and earlier results. Starting a measurement
   * is gone (5-12): with the counters it measures too little in ± 2 h to be of use. */
  private renderSelfUse(v: SelfUseView): TemplateResult {
    const run = v.running;
    const { result, attempt } = shownResult(v.last);
    return html`<section class="card selfuse" aria-labelledby="su-title">
      <h2 id="su-title">${this.tr("selfuse.title")}</h2>
      ${this.renderSelfUseUsed(v)}
      ${
        v.last?.reason === "no_data"
          ? html`<p class="note">${this.tr("selfuse.no_data")}</p>`
          : nothing
      }
      ${run ? this.renderSelfUseRunning(run) : nothing}
      ${result ? this.renderSelfUseResult(result) : nothing}
      ${
        attempt
          ? html`<p class="note">
              ${this.tr("selfuse.attempt", {
                reason: this.tr(stopKey(attempt.stopped)),
                when: this.when(attempt.finished ?? attempt.started),
              })}
              ${result ? this.tr("selfuse.attempt_kept") : ""}
            </p>`
          : nothing
      }
      ${this.selfError ? html`<p class="note error" role="status">${this.tr("diag.failed", { error: this.selfError })}</p>` : nothing}
    </section>`;
  }

  /** What the planner uses, and where it comes from (OPDRACHT-herstart-standby-eigenverbruik-runs §3). */
  private renderSelfUseUsed(v: SelfUseView): TemplateResult | typeof nothing {
    if (!v.source) return nothing;
    if (v.source === "none")
      return html`<p class="suused none">${this.tr("selfuse.used_none")}</p>`;
    const w = `${Math.round(v.used_w ?? 0)} W`;
    const both = v.method === "both";
    const how =
      v.source === "measured"
        ? this.tr("selfuse.how_measured")
        : both
          ? this.tr("selfuse.how_both", {
              p: v.periods?.length ?? 0,
              d: (v.estimate_days ?? []).filter((d) => d.used !== false).length,
              a: Math.round(v.anchors_w ?? 0),
              dw: Math.round(v.days_w ?? 0),
            })
          : v.method === "days"
            ? this.tr("selfuse.how_days", { n: v.estimate_days?.length ?? 0 })
            : this.tr("selfuse.how_anchors", { n: v.periods?.length ?? 0 });
    const dayRows = (v.estimate_days ?? []).map(
      (d) =>
        html`<li class=${d.used === false ? "unused" : ""}>
          ${day(`${d.day}T12:00:00Z`, this.locale, this.timeZone)} ·
          ${this.tr("selfuse.day_row", { kwh: d.drain_kwh.toLocaleString(this.locale, { maximumFractionDigits: 2 }), h: d.hours.toLocaleString(this.locale) })}${d.recalibrated ? html` <small>${this.tr("selfuse.recalibrated")}</small>` : nothing}${
            d.used === false
              ? html` <small
                  >${this.tr(d.why === "first_day" || d.why === "outlier" ? `selfuse.not_counted_${d.why}` : "selfuse.not_counted")}</small
                >`
              : nothing
          }
        </li>`,
    );
    const periodRows = (v.periods ?? []).map(
      (p) =>
        html`<li>
          ${this.when(p.start)} – ${this.when(p.end)} ·
          ${this.tr("selfuse.period_row", { h: Math.round(p.hours).toLocaleString(this.locale), w: Math.round(p.w) })}
          <small>${this.tr(`selfuse.period_${p.kind}`)}</small>
        </li>`,
    );
    const lists: [string, TemplateResult[]][] = both
      ? [
          ["selfuse.show_periods", periodRows],
          ["selfuse.show_days", dayRows],
        ]
      : v.method === "days"
        ? [["selfuse.show_days", dayRows]]
        : [["selfuse.show_periods", periodRows]];
    return html`<p class="suused">
        ${this.tr("selfuse.used", { w })} <span class="muted">(${how})</span>
      </p>
      ${
        v.source === "estimated"
          ? lists
              .filter(([, rows]) => rows.length)
              .map(
                ([label, rows]) =>
                  html`<details class="suparts">
                    <summary>${this.tr(label)}</summary>
                    <ul>
                      ${rows}
                    </ul>
                  </details>`,
              )
          : nothing
      }`;
  }

  private when(iso: string): string {
    return `${day(iso, this.locale, this.timeZone)}, ${clock(iso, this.locale, this.timeZone)}`;
  }

  /** "1 u 38 min" / "37 min". */
  private duration(s: number): string {
    const m = minutesLeft(s);
    const h = Math.floor(m / 60);
    return h
      ? this.tr("selfuse.hm", { h, m: m % 60 })
      : this.tr("selfuse.min", { n: m });
  }

  private renderSelfUseRunning(
    r: NonNullable<SelfUseView["running"]>,
  ): TemplateResult {
    return html`<div class="phases">
        ${(["standby", "awake"] as const).map(
          (p, i) =>
            html`<div class=${r.phase === p ? "ph on" : "ph"}>
              <span>${this.tr("selfuse.phase_n", { n: i + 1 })}</span>
              <b>${this.tr(`selfuse.phase.${p}`)}</b>
            </div>`,
        )}
      </div>
      <div class="surow spread">
        <span>
          ${this.tr("selfuse.left", {
            phase: this.duration(r.phase_left_s),
            total: this.duration(totalLeftS(r)),
          })}
        </span>
        ${
          this.admin
            ? html`<button
                type="button"
                class="ghost small"
                ?disabled=${this.selfBusy}
                @click=${() => void this.selfUseDo({ kind: "stop" })}
              >
                ${this.tr("selfuse.stop_btn")}
              </button>`
            : nothing
        }
      </div>
      <div
        class="subar"
        role="progressbar"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow=${Math.round(progress(r) * 100)}
      >
        <i style=${`width:${(progress(r) * 100).toFixed(1)}%`}></i>
      </div>
      <p class="muted small">
        ${this.tr("selfuse.started", { time: clock(r.started, this.locale, this.timeZone) })}
      </p>`;
  }

  private renderSelfUseResult(res: SelfUseResult): TemplateResult {
    const keys = Object.keys(res.sets);
    const labels = setLabels(
      keys,
      this.setNumbers,
      this.setNames,
      this.tr("sets.set", { n: "" }).trim(),
    );
    const w = (v: number | null) =>
      v === null ? "–" : `${number(Math.round(v), this.locale, 0)} W`;
    const w1 = (v: number | null) =>
      v === null ? "–" : `${number(v, this.locale, 1)} W`;
    const when = this.when(res.finished ?? res.started);
    return html`${keys.map((k) => {
      const s = res.sets[k];
      return html`<div class="suset">
        <h3>
          ${keys.length > 1 ? this.tr("selfuse.set", { n: labels[k], when }) : when}
        </h3>
        <p class="res">
          ${this.tr("selfuse.standby", { w: w(s.standby_w) })} ·
          ${this.tr("selfuse.awake", { w: w(s.awake_w) })}
          ${
            s.extra_awake_w !== null
              ? html` · ${this.tr("selfuse.extra_pre")}
                  <span class="x"
                    >${this.tr("selfuse.extra", { w: w(s.extra_awake_w) })}</span
                  >
                  ${this.tr("selfuse.per_day", {
                    kwh: number(perDayKwh(s.extra_awake_w), this.locale, 1),
                  })}`
              : nothing
          }
        </p>
        <p class="muted small">
          ${this.tr("selfuse.packs", { s: w1(s.standby_packs_w), a: w1(s.awake_packs_w) })}
        </p>
        ${diverges(s) ? html`<p class="warnl">${this.tr("selfuse.diverge")}</p>` : nothing}
      </div>`;
    })}`;
  }

  private renderCounters(view: EventsView): TemplateResult {
    if (!view.sets.length)
      return html`<h2 id="wr-title">${this.tr("diag.counters")}</h2>
        <p class="muted">${this.tr("diag.no_sets")}</p>`;
    const n = (v: number | null | undefined) =>
      v === null || v === undefined
        ? "–"
        : new Intl.NumberFormat(this.locale).format(v);
    return html`<h2 id="wr-title">
        ${this.tr(view.shadow ? "diag.counters_shadow" : "diag.counters")}
      </h2>
      ${view.shadow ? html`<p class="note">${this.tr("diag.shadow_counts")}</p>` : nothing}
      <table>
        <thead>
          <tr>
            <th scope="col">${this.tr("diag.set")}</th>
            <th scope="col">${this.tr("diag.ram")}</th>
            <th scope="col">${this.tr("diag.flash")}</th>
            <th scope="col">${this.tr("diag.relay")}</th>
            <th scope="col">${this.tr("diag.failed_col")}</th>
          </tr>
        </thead>
        <tbody>
          ${view.sets.map(
            (s) =>
              html`<tr>
                  <th scope="row">${this.setNames[s.number] ?? s.number}</th>
                  <td>${n(s.ram_24h)}</td>
                  <td>${n(s.flash_24h)}</td>
                  <td>${n(s.relay_commanded_24h)}</td>
                  <td class=${s.failed_24h ? "bad" : ""}>${n(s.failed_24h)}</td>
                </tr>
                ${
                  s.last_error
                    ? html`<tr>
                        <td colspan="5" class="lasterror">
                          ${this.tr("diag.last_error", { error: s.last_error })}
                        </td>
                      </tr>`
                    : nothing
                }`,
          )}
        </tbody>
      </table>
      <p class="muted small">${this.tr("diag.counters_note")}</p>
      ${view.sets.map((s) => this.renderRelayDays(s))}`;
  }

  /** Relay switches per day by cause (OPDRACHT-ui-zonneladen-apparaten §3). */
  private renderRelayDays(s: DiagSet): TemplateResult | typeof nothing {
    const days = (s.days ?? []).slice(-7);
    if (!days.length) return nothing;
    const n = (v: number | null | undefined) =>
      v === null || v === undefined ? "–" : String(v);
    const name =
      this.setNames[s.number] ?? `${this.tr("diag.set")} ${s.number}`;
    return html`<h3 class="rdh">
        ${this.tr("diag.relay_days", { set: name })}
      </h3>
      <table class="rdays">
        <thead>
          <tr>
            <th scope="col">${this.tr("diag.day")}</th>
            ${RELAY_CAUSES.map(
              (c) =>
                html`<th scope="col" title=${this.tr(`diag.cause_${c}_tip`)}>
                  ${this.tr(`diag.cause_${c}`)}
                </th>`,
            )}
            <th scope="col" title=${this.tr("diag.relay_total_tip")}>
              ${this.tr("diag.relay_total")}
            </th>
          </tr>
        </thead>
        <tbody>
          ${days
            .slice()
            .reverse()
            .map(
              (d) =>
                html`<tr>
                  <th scope="row">
                    ${day(d.day + "T12:00:00", this.locale, this.timeZone)}
                  </th>
                  ${relayDayCells(d)
                    .slice(0, -1)
                    .map((v) => html`<td>${n(v)}</td>`)}
                  <td class=${relayProblem(d) ? "bad" : ""}>
                    ${n(relayDayCells(d).at(-1))}${relayProblem(d) ? html` <span title=${this.tr("diag.relay_mismatch", { n: RELAY_PROBLEM_PER_DAY })}>!</span>` : nothing}
                  </td>
                </tr>`,
            )}
        </tbody>
      </table>
      ${
        days.some(relayProblem)
          ? html`<p class="warnl small">
              ${this.tr("diag.relay_mismatch", { n: RELAY_PROBLEM_PER_DAY })}
            </p>`
          : nothing
      }`;
  }

  private renderPeaks(days: PeakDay[]): TemplateResult {
    const today = new Intl.DateTimeFormat("en-CA", {
      timeZone: this.timeZone,
    }).format(new Date());
    const st = peakStats(days, today);
    const max = Math.max(0.05, ...days.map((d) => d.kwh));
    const k2 = (v: number) => kwh(v, this.locale, 2);
    return html`<section class="card" aria-labelledby="pk-title">
      <div class="head">
        <h2 id="pk-title">${this.tr("diag.peaks_title")}</h2>
        <button
          type="button"
          class="ghost small info"
          aria-expanded=${this.peakInfo ? "true" : "false"}
          @click=${() => (this.peakInfo = !this.peakInfo)}
        >
          i
        </button>
      </div>
      ${this.peakInfo ? html`<p class="note">${this.tr("diag.peaks_info")}</p>` : nothing}
      <p>
        ${this.tr("diag.peaks_line", {
          today: k2(st.today?.kwh ?? 0),
          n: st.today?.holds ?? 0,
          mean: st.mean === null ? "–" : k2(st.mean),
        })}
      </p>
      ${
        days.length
          ? html`<div
              class="pbars"
              role="img"
              aria-label=${this.tr("diag.peaks_bars")}
            >
              ${days.map(
                (d) =>
                  html`<div
                    class="pb"
                    title=${`${d.day}: ${k2(d.kwh)} (${d.holds}×)`}
                  >
                    <i
                      class=${d.day === today ? "today" : ""}
                      style="height:${Math.max(2, (d.kwh / max) * 100)}%"
                    ></i>
                    <span
                      >${new Intl.DateTimeFormat(this.locale, { day: "numeric", timeZone: "UTC" }).format(new Date(`${d.day}T12:00:00Z`))}</span
                    >
                  </div>`,
              )}
            </div>`
          : nothing
      }
      <p class="muted small">${this.tr("diag.peaks_note")}</p>
    </section>`;
  }

  private renderAppliances(v: AppliancesView): TemplateResult {
    return html`<section class="card" aria-labelledby="ap-title">
      <h2 id="ap-title">${this.tr("diag.appl_title")}</h2>
      ${
        v.appliances.length
          ? html`<ul class="appl">
              ${v.appliances.map((a) => this.applianceRow(a))}
            </ul>`
          : html`<p class="muted">${this.tr("diag.appl_empty")}</p>`
      }
    </section>`;
  }

  private applianceRow(a: ApplianceItem): TemplateResult {
    const h = Math.floor(a.minutes / 60);
    const m = a.minutes % 60;
    const dur = h
      ? `${h} ${this.uiLang === "nl" ? "u" : "h"}${m ? ` ${m} min` : ""}`
      : `${m} min`;
    const facts = [
      a.profile === "learned"
        ? this.tr("diag.appl_learned", { n: a.runs_seen })
        : this.tr("diag.appl_default"),
      this.tr("diag.appl_per_run", {
        kwh: kwh(a.kwh, this.locale, 2),
        time: dur,
      }),
      this.tr(a.plug ? "diag.appl_plug" : "diag.appl_noplug"),
    ];
    return html`<li>
      <div class="ahead">
        <b>${a.name}</b>
        <span class="muted small"
          >${this.tr(`diag.kind_${iconKey(a.kind)}`)}</span
        >
        ${
          [
            "dishwasher",
            "washer",
            "dryer_condenser",
            "dryer_heat_pump",
          ].includes(a.kind)
            ? html`<button
                type="button"
                class=${this.kindTip === a.id ? "info on" : "info"}
                aria-expanded=${this.kindTip === a.id ? "true" : "false"}
                aria-label=${this.tr("diag.appl_kind_more")}
                @click=${() => (this.kindTip = this.kindTip === a.id ? null : a.id)}
              >
                i
              </button>`
            : nothing
        }
        ${a.running ? html`<span class="chip on">${this.tr("diag.appl_running")}</span>` : nothing}
      </div>
      <p class="muted small">${facts.join(" · ")}</p>
      ${this.kindTip === a.id ? html`<p class="more small" role="note">${this.tr("diag.appl_kind_tip")}</p>` : nothing}
      ${a.base_load ? html`<p class="note small">${this.tr("diag.appl_base_load")}</p>` : nothing}
      ${a.profile_w && a.profile_w.length ? this.profileChart(a.profile_w) : nothing}
      ${this.applianceRuns(a)}
    </li>`;
  }

  /** The last runs: counted or not and why (OPDRACHT-ui-zonneladen-apparaten §2). */
  private applianceRuns(a: ApplianceItem): TemplateResult | typeof nothing {
    const runs = (a.runs ?? []).slice().reverse();
    if (!runs.length && !a.base_w) return nothing;
    const all = this.runsOpen.has(a.id);
    const shown = all ? runs : runs.slice(0, 5);
    const w = (v: number) =>
      `${new Intl.NumberFormat(this.locale).format(Math.round(v))} W`;
    return html`${
      runs.length
        ? html`<table class="aruns">
            <thead>
              <tr>
                <th scope="col">${this.tr("diag.run_start")}</th>
                <th scope="col">${this.tr("diag.run_minutes")}</th>
                <th scope="col">kWh</th>
                <th scope="col">${this.tr("diag.run_peak")}</th>
                <th scope="col">${this.tr("diag.run_counts")}</th>
              </tr>
            </thead>
            <tbody>
              ${shown.map(
                (r) =>
                  html`<tr class=${r.counted ? "" : "off"}>
                    <td>
                      ${day(r.start, this.locale, this.timeZone)}
                      ${clock(r.start, this.locale, this.timeZone)}
                    </td>
                    <td>
                      ${r.minutes}
                      min${
                        r.merged
                          ? html` <span class="tag"
                              >${this.tr("diag.run_merged", { n: r.merged })}</span
                            >`
                          : nothing
                      }
                    </td>
                    <td>${kwh(r.kwh, this.locale, 2)}</td>
                    <td>${w(r.peak_w)}</td>
                    <td>
                      ${
                        r.counted
                          ? this.tr("diag.run_counted")
                          : html`${this.tr("diag.run_not_counted")}<br /><span
                                class="muted small"
                                >${this.tr(`diag.run_reason_${r.reason ?? "other"}`)}</span
                              >`
                      }
                    </td>
                  </tr>`,
              )}
            </tbody>
          </table>`
        : nothing
    }
    ${
      runs.length > 5
        ? html`<button
            type="button"
            class="link small"
            @click=${() => {
              const next = new Set(this.runsOpen);
              if (all) next.delete(a.id);
              else next.add(a.id);
              this.runsOpen = next;
            }}
          >
            ${this.tr(all ? "diag.runs_less" : "diag.runs_all", { n: runs.length })}
          </button>`
        : nothing
    }
    ${
      a.base_w && a.base_w > 0
        ? html`<p class="muted small">
            ${this.tr("diag.appl_base_w", { w: w(a.base_w) })}
          </p>`
        : nothing
    }`;
  }

  private profileChart(w: number[]): TemplateResult {
    const max = Math.max(100, ...w);
    const n = w.length;
    const pts = w
      .map(
        (v, i) =>
          `${((i / Math.max(1, n - 1)) * 300).toFixed(1)},${(60 - (v / max) * 56).toFixed(1)}`,
      )
      .join(" ");
    return html`<svg
        class="aprof"
        viewBox="0 0 300 64"
        preserveAspectRatio="none"
        role="img"
        aria-label=${this.tr("diag.appl_chart", { max: Math.round(max) })}
      >
        <polygon points=${`0,60 ${pts} 300,60`} class="area"></polygon>
        <polyline points=${pts} class="line"></polyline>
      </svg>
      <div class="aaxis muted small">
        <span>0</span
        ><span>${this.tr("diag.appl_max", { w: Math.round(max) })}</span
        ><span>${Math.round(n)} min</span>
      </div>`;
  }

  private renderEnergy(e: EnergyView): TemplateResult {
    const k = (v: number | undefined) =>
      v === undefined
        ? "–"
        : new Intl.NumberFormat(this.locale, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
          }).format(v);
    const time = (iso: string) =>
      new Date(iso).toLocaleString(this.locale, {
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        timeZone: this.timeZone,
      });
    const dur = (s: number) =>
      s < 120
        ? `${Math.round(s)} s`
        : s < 7200
          ? `${Math.round(s / 60)} min`
          : `${(s / 3600).toLocaleString(this.locale, { maximumFractionDigits: 1 })} h`;
    const every = allGaps(e);
    const gaps = this.allGapsOpen ? every : every.slice(0, GAPS_SHOWN);
    const multi = e.sets.length > 1;
    return html`<section class="card" aria-labelledby="en-title">
      <div>
        <h2 id="en-title">${this.tr("diag.energy_title")}</h2>
        <p class="muted">${this.tr("diag.energy_sub")}</p>
      </div>
      <table>
        <thead>
          <tr>
            <th scope="col">${this.tr("diag.set")}</th>
            ${ENERGY_KEYS.map((key) => html`<th scope="col">${this.tr(`diag.energy_${key}`)}</th>`)}
            <th scope="col">${this.tr("diag.energy_estimated")}</th>
            <th scope="col">${this.tr("diag.energy_failed")}</th>
          </tr>
        </thead>
        <tbody>
          ${e.sets.map((s, i) => {
            const est = estimatedShare(s);
            return html`<tr>
                <th scope="row">
                  ${this.setNames[s.set ?? i + 1] ?? s.set ?? i + 1}
                </th>
                ${ENERGY_KEYS.map((key) => html`<td>${k(s.kwh[key])}</td>`)}
                <td>
                  ${k(est.kwh)}${est.share !== null && est.kwh > 0 ? html` <span class="muted">(${percent(est.share * 100, this.locale)})</span>` : nothing}
                </td>
                <td class=${s.failed_reads ? "bad" : ""}>${s.failed_reads}</td>
              </tr>
              ${
                s.open_gap
                  ? html`<tr>
                      <td colspan="6" class="lasterror">
                        ${this.tr(s.open_gap.restart ? "diag.energy_open_restart" : "diag.energy_open", { since: time(s.open_gap.start) })}
                      </td>
                    </tr>`
                  : nothing
              }`;
          })}
          ${
            multi
              ? html`<tr class="total">
                  <th scope="row">${this.tr("diag.energy_total")}</th>
                  ${ENERGY_KEYS.map((key) => html`<td>${k(e.totals[key])}</td>`)}
                  <td></td>
                  <td></td>
                </tr>`
              : nothing
          }
        </tbody>
      </table>
      <h3>${this.tr("diag.energy_gaps")}</h3>
      ${
        gaps.length
          ? html`<ul class="gaps">
                ${gaps.map(
                  (g) =>
                    html`<li>
                      <span class="when"
                        >${time(g.start)} ·
                        ${dur(g.seconds)}${multi ? html` · ${setText(g.set, this.uiLang, this.setNames)}` : nothing}</span
                      >
                      <span
                        >${this.tr(`diag.energy_m_${["none", "interpolate", "soc"].includes(g.method) ? g.method : "none"}`)}${g.restart ? ` · ${this.tr("diag.energy_restart")}` : ""}</span
                      >
                      <span class="muted"
                        >${
                          Object.entries(g.kwh)
                            .filter(([key]) =>
                              (ENERGY_KEYS as readonly string[]).includes(key),
                            )
                            .map(
                              ([key, v]) =>
                                `${this.tr(`diag.energy_${key}`).toLowerCase()} ${k(v)} kWh`,
                            )
                            .join(" · ") || this.tr("diag.energy_nothing")
                        }</span
                      >
                    </li>`,
                )}
              </ul>
              ${
                every.length > GAPS_SHOWN
                  ? html`<button
                      type="button"
                      class="linkish"
                      aria-expanded=${this.allGapsOpen ? "true" : "false"}
                      @click=${() => (this.allGapsOpen = !this.allGapsOpen)}
                    >
                      ${this.allGapsOpen ? this.tr("diag.energy_gaps_less") : this.tr("diag.energy_gaps_all", { n: every.length })}
                    </button>`
                  : nothing
              }`
          : html`<p class="muted">${this.tr("diag.energy_no_gaps")}</p>`
      }
      <p class="muted small">${this.tr("diag.energy_note")}</p>
    </section>`;
  }

  private renderCheck(pc: PlanCheckView): TemplateResult {
    const metrics: CheckMetric[] = [
      "load",
      "solar",
      "import",
      "export",
      "cost",
    ];
    const fmt = (m: CheckMetric, v: number, sign = false) => {
      const s = sign && v > 0 ? "+" : v < 0 ? "−" : "";
      const a = Math.abs(v);
      return m === "cost"
        ? `${s}€ ${new Intl.NumberFormat(this.locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(a)}`
        : `${s}${new Intl.NumberFormat(this.locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(a)} kWh`;
    };
    const days = pc.days.filter((d) => d[this.metric]);
    const top = Math.max(
      0.1,
      ...days.flatMap((d) =>
        [d[this.metric]?.expected ?? 0, d[this.metric]?.actual ?? 0].map(
          Math.abs,
        ),
      ),
    );
    const dayLabel = (iso: string) => this.checkDay(iso);
    return html`<section class="card check" aria-labelledby="pc-title">
      <h2 id="pc-title">${this.tr("diag.check_title")}</h2>
      <p class="muted">
        ${this.tr("diag.check_intro", { n: pc.summary.days })}
      </p>
      ${
        pc.summary.days === 0
          ? html`<p class="note">${this.tr("diag.check_none")}</p>`
          : html`<table class="ctable">
                <thead>
                  <tr>
                    <th scope="col"></th>
                    <th scope="col">${this.tr("diag.check_expected")}</th>
                    <th scope="col">${this.tr("diag.check_actual")}</th>
                    <th scope="col">${this.tr("diag.check_diff")}</th>
                    <th scope="col">${this.tr("diag.check_daily")}</th>
                  </tr>
                </thead>
                <tbody>
                  ${metrics.map((m) => {
                    const r = pc.summary[m];
                    if (!r) return nothing;
                    const rel = relDiff(r);
                    return html`<tr
                      class=${m === this.metric ? "on" : ""}
                      @click=${() => (this.metric = m)}
                    >
                      <th scope="row">
                        <button
                          type="button"
                          class="linkish"
                          aria-pressed=${m === this.metric ? "true" : "false"}
                        >
                          ${this.tr(`diag.m_${m}`)}
                        </button>
                      </th>
                      <td>${fmt(m, r.expected)}</td>
                      <td>${fmt(m, r.actual)}</td>
                      <td
                        class=${rel !== null && Math.abs(rel) > 0.15 ? "warnc" : ""}
                      >
                        ${fmt(m, r.diff, true)}${rel !== null ? html` <small>(${rel > 0 ? "+" : "−"}${Math.round(Math.abs(rel) * 100)} %)</small>` : nothing}
                      </td>
                      <td>
                        ${r.mean_abs_day !== undefined ? fmt(m, r.mean_abs_day) : "–"}
                      </td>
                    </tr>`;
                  })}
                </tbody>
              </table>
              <h3>
                ${this.tr("diag.check_per_day", { metric: this.tr(`diag.m_${this.metric}`).toLowerCase() })}
              </h3>
              <div
                class="cbars"
                role="img"
                aria-label=${this.tr("diag.check_per_day", { metric: this.tr(`diag.m_${this.metric}`) })}
              >
                ${days.map((d) => {
                  const r = d[this.metric] as {
                    expected: number;
                    actual: number;
                    diff: number;
                  };
                  const partial = d.quarters < d.of - 4;
                  return html`<div
                    class="cday"
                    title=${`${dayLabel(d.date)}: ${this.tr("diag.check_expected").toLowerCase()} ${fmt(this.metric, r.expected)}, ${this.tr("diag.check_actual").toLowerCase()} ${fmt(this.metric, r.actual)}${partial ? ` (${this.tr("diag.check_partial", { n: d.quarters, of: d.of })})` : ""}`}
                  >
                    <div class="cpair">
                      <i
                        class="exp"
                        style=${`height:${(Math.abs(r.expected) / top) * 100}%`}
                      ></i>
                      <i
                        class=${partial ? "act part" : "act"}
                        style=${`height:${(Math.abs(r.actual) / top) * 100}%`}
                      ></i>
                    </div>
                    <span>${dayLabel(d.date)}</span>
                  </div>`;
                })}
              </div>
              <div class="plegend">
                <span
                  ><i class="sw exp"></i>${this.tr("diag.check_expected")}</span
                >
                <span
                  ><i class="sw act"></i>${this.tr("diag.check_actual")}</span
                >
              </div>
              ${this.safe(() => this.renderExecution(pc, dayLabel))}`
      }
    </section>`;
  }

  private checkDay(iso: string): string {
    return new Intl.DateTimeFormat(this.locale, {
      weekday: "short",
      day: "numeric",
      timeZone: "UTC",
    }).format(new Date(`${iso}T12:00:00Z`));
  }

  /** The large consumers as their own card next to the plan check (beside the usage profile). */
  private renderConsumersCard(
    pc: PlanCheckView,
  ): TemplateResult | typeof nothing {
    if (pc.summary.days === 0) return nothing;
    const body = this.renderConsumers(pc, (iso) => this.checkDay(iso));
    if (body === nothing) return nothing;
    return html`<section class="card cons" aria-labelledby="cons-title">
      ${body}
    </section>`;
  }

  /** Consumers on the outdoor temperature: forecast against measured (OPDRACHT-verbruikers-temperatuur 5). */
  private renderConsumers(
    pc: PlanCheckView,
    dayLabel: (iso: string) => string,
  ): TemplateResult | typeof nothing {
    const sum = pc.summary.consumers ?? {};
    const ids = [
      ...new Set([
        ...Object.keys(sum),
        ...pc.days.flatMap((d) => (d.consumers ?? []).map((c) => c.id)),
      ]),
    ];
    if (!ids.length) return nothing;
    const kwh = (v: number | null | undefined, sign = false) =>
      v === null || v === undefined
        ? "–"
        : `${sign && v > 0 ? "+" : v < 0 ? "−" : ""}${new Intl.NumberFormat(
            this.locale,
            { minimumFractionDigits: 1, maximumFractionDigits: 1 },
          ).format(Math.abs(v))} kWh`;
    const kindOf = (id: string) =>
      pc.days.flatMap((d) => d.consumers ?? []).find((c) => c.id === id)
        ?.kind ?? "airco";
    const name = (id: string) =>
      pc.summary.consumer_names?.[id] || kindText(kindOf(id), this.uiLang);
    const days = pc.days
      .filter((d) => d.consumers?.length)
      .slice(-7)
      .reverse();
    return html`<h2 id="cons-title">${this.tr("diag.cons_title")}</h2>
      <p class="muted small">${this.tr("diag.cons_intro")}</p>
      <table class="ctable">
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">${this.tr("diag.check_expected")}</th>
            <th scope="col">${this.tr("diag.check_actual")}</th>
            <th scope="col">${this.tr("diag.check_diff")}</th>
            <th scope="col">${this.tr("diag.check_daily")}</th>
          </tr>
        </thead>
        <tbody>
          ${ids.map((id) => {
            const t = sum[id];
            const rel =
              t && Math.abs(t.expected) >= 0.05 ? t.diff / t.expected : null;
            return html`<tr>
              <th scope="row">
                ${name(id)}${
                  t
                    ? html` <small class="muted"
                        >${this.tr("diag.cons_days", { n: t.days })}</small
                      >`
                    : nothing
                }
              </th>
              <td>${kwh(t?.expected)}</td>
              <td>${kwh(t?.actual)}</td>
              <td class=${rel !== null && Math.abs(rel) > 0.15 ? "warnc" : ""}>
                ${t ? kwh(t.diff, true) : "–"}${
                  rel !== null
                    ? html` <small
                        >(${rel > 0 ? "+" : "−"}${Math.round(Math.abs(rel) * 100)}
                        %)</small
                      >`
                    : nothing
                }
              </td>
              <td>${t ? kwh(t.mean_abs_day) : "–"}</td>
            </tr>`;
          })}
        </tbody>
      </table>
      ${
        days.length
          ? html`<details class="suparts">
              <summary>${this.tr("diag.cons_per_day")}</summary>
              <ul>
                ${days.flatMap((d) =>
                  (d.consumers ?? []).map(
                    (c) =>
                      html`<li>
                        <b>${dayLabel(d.date)}</b> ·
                        ${ids.length > 1 ? html`${name(c.id)} · ` : nothing}
                        ${this.tr("diag.cons_row", {
                          exp: kwh(c.expected),
                          act: kwh(c.actual),
                        })}${
                          c.degree_days !== undefined
                            ? html` <small
                                >${this.tr("diag.cons_dd", {
                                  n: new Intl.NumberFormat(this.locale, {
                                    maximumFractionDigits: 1,
                                  }).format(c.degree_days),
                                })}</small
                              >`
                            : nothing
                        }
                      </li>`,
                  ),
                )}
              </ul>
            </details>`
          : nothing
      }`;
  }

  /** Per day: the plan's actions, how many quarters were not carried out and why (scan #10, 0.8.195). */
  private renderExecution(
    pc: PlanCheckView,
    dayLabel: (iso: string) => string,
  ): TemplateResult | typeof nothing {
    const every = pc.days
      .filter((d) => d.actions || d.plan_changed)
      .slice(-7)
      .reverse();
    if (!every.length) return nothing;
    const days = this.allExecOpen ? every : every.slice(0, EXEC_SHOWN);
    const dur = (s: number) =>
      s >= 90
        ? this.tr("diag.exec_min", { n: Math.round(s / 60) })
        : `${Math.round(s)} s`;
    const reason = (code: string) => {
      const k = `diag.exec_why.${code}`;
      const t = this.tr(k);
      return t === k ? code : t;
    };
    return html`<h3>${this.tr("diag.exec_title")}</h3>
      <ul class="exec" role="list">
        ${days.map(
          (d) =>
            html`<li>
              <b>${dayLabel(d.date)}</b>${
                d.against_twin
                  ? html` <span
                      class="tag"
                      title=${this.tr("diag.exec_twin_tip")}
                      >${this.tr("diag.exec_twin")}</span
                    >`
                  : nothing
              }
              ${CHECK_ACTIONS.map((a) => {
                const x = dayAction(d, a);
                if (!x) return nothing;
                const why = Object.entries(x.why)
                  .slice(0, 3)
                  .map(([r, s]) => `${reason(r)} ${dur(s)}`)
                  .join(", ");
                return html`<span class="erow"
                  >${this.tr(`action.${a}`)}:
                  ${this.tr("diag.exec_quarters", { n: x.quarters })}${
                    x.not_executed
                      ? html`,
                          <span class="warnc"
                            >${this.tr("diag.exec_missed", { n: x.not_executed })}</span
                          >${why ? ` (${why})` : ""}`
                      : ""
                  }</span
                >`;
              })}
              ${
                d.plan_changed
                  ? html`<span class="erow muted"
                      >${this.tr("diag.exec_changed", { n: d.plan_changed.quarters })}${(() => {
                        const how = Object.entries(d.plan_changed.how)
                          .slice(0, 3)
                          .map(([k, n]) => {
                            const [a, b] = changeNames(k);
                            const name = (x: string) => {
                              const key = `action.${x}`;
                              const t = this.tr(key);
                              return t === key ? x : t;
                            };
                            return `${name(a)} → ${name(b)} ${n}`;
                          })
                          .join(", ");
                        return how ? ` (${how})` : "";
                      })()}${(() => {
                        const why = Object.entries(d.plan_changed.why ?? {})
                          .filter(([k]) => k !== "unknown")
                          .slice(0, 3)
                          .map(([k, n]) => {
                            const key = `diag.changed_why.${k}`;
                            const t = this.tr(key);
                            return `${t === key ? k : t} ${n}`;
                          })
                          .join(", ");
                        return why
                          ? ` · ${this.tr("diag.changed_by", { why })}`
                          : "";
                      })()}</span
                    >`
                  : nothing
              }
            </li>`,
        )}
      </ul>
      ${
        every.length > EXEC_SHOWN
          ? html`<button
              type="button"
              class="linkish"
              aria-expanded=${this.allExecOpen ? "true" : "false"}
              @click=${() => (this.allExecOpen = !this.allExecOpen)}
            >
              ${this.allExecOpen ? this.tr("diag.energy_gaps_less") : this.tr("diag.exec_all", { n: every.length })}
            </button>`
          : nothing
      }`;
  }

  private renderProfile(p: ProfileView): TemplateResult {
    const d = p[this.dayKind];
    const st = profileStats(d);
    const nf = (v: number, digits = 1) =>
      new Intl.NumberFormat(this.locale, {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      }).format(v);
    const hasAirco =
      d.airco.some((v) => v > 0) || p.workday.airco.some((v) => v > 0);
    return html`<section class="card profile" aria-labelledby="profile-title">
      <div class="head">
        <h2 id="profile-title">${this.tr("diag.profile")}</h2>
        <div class="tabs" role="group">
          ${(["workday", "weekend"] as const).map(
            (k) =>
              html`<button
                type="button"
                class=${this.dayKind === k ? "on" : ""}
                aria-pressed=${this.dayKind === k ? "true" : "false"}
                @click=${() => (this.dayKind = k)}
              >
                ${this.tr(`diag.${k}`)}
              </button>`,
          )}
        </div>
      </div>
      <p class="muted">
        ${this.tr("diag.profile_source", { source: p.source, hours: p.hours })}
      </p>
      ${
        st.learned === 0
          ? html`<p class="note">
              ${this.tr(`diag.profile_empty_${this.dayKind}`, { mean: nf(p.mean, 2) })}
            </p>`
          : html`<p class="sum">
                ${this.tr("diag.profile_total", { kwh: nf(st.total) })}${hasAirco ? html` · ${this.tr("diag.profile_airco", { kwh: nf(st.aircoTotal) })}` : nothing}
              </p>
              <div
                class="pchart"
                role="img"
                aria-label=${this.tr("diag.profile_total", { kwh: nf(st.total) })}
              >
                <div class="paxis">
                  <span>${nf(st.top)}</span><span>0</span>
                </div>
                <div class="pbars">
                  ${d.house.map((h, i) => {
                    const a = d.airco[i] ?? 0;
                    return html`<div
                      class=${d.counts[i] >= d.min_count ? "pcol" : "pcol none"}
                      title=${this.tr("diag.profile_hour", { hour: i, house: nf(h, 2), airco: nf(a, 2), n: d.counts[i] })}
                    >
                      ${a > 0 ? html`<i class="air" style="height:${(a / st.top) * 100}%"></i>` : nothing}
                      <i
                        class="house"
                        style="height:${(h / st.top) * 100}%"
                      ></i>
                    </div>`;
                  })}
                </div>
                <div class="pticks">
                  ${[0, 6, 12, 18, 23].map((h) => html`<span style="left:${((h + 0.5) / 24) * 100}%">${String(h).padStart(2, "0")}</span>`)}
                </div>
              </div>
              <div class="plegend">
                <span
                  ><i class="sw house"></i
                  >${this.tr("diag.profile_house")}</span
                >
                ${hasAirco ? html`<span><i class="sw air"></i>${this.tr("diag.profile_airco_legend")}</span>` : nothing}
                <span
                  ><i class="sw house faint"></i
                  >${this.tr("diag.profile_learned", { n: st.learned, mean: nf(p.mean, 2) })}</span
                >
              </div>`
      }
    </section>`;
  }

  private renderEvents(view: EventsView): TemplateResult {
    if (!view.events.length)
      return html`<p class="muted">${this.tr("diag.no_events")}</p>`;
    const nowIso = new Date().toISOString();
    return html`<ol>
      ${view.events.map((e) => {
        const kind = eventKind(e);
        const when = sameDay(e.time, nowIso, this.timeZone)
          ? clock(e.time, this.locale, this.timeZone)
          : `${day(e.time, this.locale, this.timeZone)} ${clock(e.time, this.locale, this.timeZone)}`;
        return html`<li>
          <time datetime=${e.time}>${when}</time>
          <span class="kind k-${kind}">${this.tr(`diag.kind.${kind}`)}</span>
          <span class="text"
            >${eventText(e, this.uiLang, this.locale, this.setNames)}</span
          >
        </li>`;
      })}
    </ol>`;
  }

  static override styles = css`
    :host {
      display: block;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .layout {
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .g2 {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 16px;
      /* Each card as high as its content: no stretched empty space next to a long neighbour. */
      align-items: start;
    }
    .col {
      display: flex;
      flex-direction: column;
      gap: 16px;
      min-width: 0;
    }
    h2.sec {
      margin: 10px 0 -6px;
      font-family: var(--z-font);
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--z-muted);
    }
    .linkish {
      align-self: flex-start;
      background: none;
      border: 0;
      padding: 6px 0;
      min-height: 0;
      color: var(--z-text);
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      text-decoration: underline;
      cursor: pointer;
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      min-width: 0;
      box-sizing: border-box;
    }
    .tools {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px 24px;
    }
    .tools .intro {
      flex: 1 1 360px;
    }
    .tools .note {
      flex-basis: 100%;
    }
    .check {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .ctable td,
    .ctable th {
      padding: 8px 6px;
    }
    .ctable tbody tr {
      cursor: pointer;
    }
    .ctable tr.on {
      background: var(--z-info-bg);
    }
    .ctable small {
      color: var(--z-muted);
      font-weight: 400;
    }
    .warnc {
      color: var(--z-warn-text);
      font-weight: 700;
    }
    .linkish {
      min-height: 0;
      padding: 0;
      border: 0;
      background: none;
      color: inherit;
      font: inherit;
      font-weight: 600;
      cursor: pointer;
    }
    .cbars {
      display: flex;
      gap: 6px;
      height: 130px;
      align-items: stretch;
    }
    .cday {
      flex: 1 1 0;
      display: flex;
      flex-direction: column;
      gap: 4px;
      min-width: 0;
    }
    .cday span {
      font-size: 10px;
      color: var(--z-muted);
      text-align: center;
      white-space: nowrap;
      overflow: hidden;
    }
    .cpair {
      flex: 1;
      display: flex;
      align-items: flex-end;
      gap: 2px;
      border-bottom: 1px solid var(--z-border);
    }
    .cpair i {
      flex: 1;
      border-radius: 2px 2px 0 0;
    }
    i.exp,
    .sw.exp {
      background: transparent;
      border: 2px dashed var(--z-muted);
      border-bottom: 0;
      box-sizing: border-box;
    }
    i.act,
    .sw.act {
      background: var(--z-charge);
    }
    i.act.part {
      opacity: 0.45;
    }
    .selfuse {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .selfuse p {
      margin: 0;
    }
    .surow {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 14px;
    }
    .surow.spread {
      justify-content: space-between;
    }
    .lab {
      font-size: 12px;
      color: var(--z-muted);
    }
    .suused {
      margin: 0 0 8px;
      font-weight: 600;
    }
    .suused.none {
      font-weight: 400;
    }
    .suused .muted {
      font-weight: 400;
    }
    .suparts {
      margin: 0 0 10px;
      font-size: 13px;
      color: var(--z-muted);
    }
    .suparts summary {
      cursor: pointer;
    }
    .suparts ul {
      margin: 6px 0 0;
      padding-left: 18px;
    }
    .suparts li.unused {
      opacity: 0.6;
    }
    .phases {
      display: flex;
      gap: 8px;
    }
    .ph {
      flex: 1;
      padding: 8px 10px;
      border: 1px solid transparent;
      border-radius: 8px;
      background: var(--z-track);
      color: var(--z-muted);
      font-size: 13px;
    }
    .ph b {
      display: block;
      color: var(--z-text);
      font-size: 15px;
    }
    .ph.on {
      background: var(--z-info-bg);
      border-color: var(--z-charge);
      color: var(--z-text);
    }
    .smallp h3 {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .spbadge {
      font-size: 12px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--z-track);
    }
    .spbadge.warn {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .sptable {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }
    .sptable th,
    .sptable td {
      padding: 5px 6px;
      text-align: right;
      border-bottom: 1px solid var(--z-border);
    }
    .sptable th:first-child {
      text-align: left;
      font-weight: 500;
    }
    .sptable thead th {
      color: var(--z-muted);
      font-weight: 500;
    }
    .spprop {
      margin: 10px 0 0;
    }
    .spclock {
      font-variant-numeric: tabular-nums;
    }
    .subar i {
      transition: width 1s linear;
    }
    .splive {
      margin: 8px 0 0;
      font-variant-numeric: tabular-nums;
    }
    .sprefuse p {
      margin: 4px 0 0;
    }
    .sprefuse p::before {
      content: "· ";
    }
    .smallp h3 {
      margin-top: 16px;
    }
    .sppass {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 8px 16px;
      font-size: 13px;
    }
    .sppass ul {
      margin: 4px 0 0;
      padding-left: 18px;
    }
    .subar {
      height: 6px;
      border-radius: 3px;
      background: var(--z-track);
      overflow: hidden;
    }
    .subar i {
      display: block;
      height: 100%;
      background: var(--z-charge);
    }
    .suset + .suset {
      border-top: 1px solid var(--z-border);
      padding-top: 8px;
    }
    .suset h3 {
      margin: 0 0 2px;
      font-size: 13px;
      font-weight: 600;
      color: var(--z-muted);
    }
    .selfuse .res {
      font-size: 15px;
      font-weight: 600;
    }
    .res .x {
      color: var(--z-warn-text);
    }
    table.rdays,
    table.aruns {
      margin-top: 6px;
      font-size: 12.5px;
    }
    table.aruns td:first-child,
    table.aruns th:first-child,
    table.aruns td:last-child,
    table.aruns th:last-child {
      text-align: left;
    }
    .ahead button.info {
      width: 22px;
      min-width: 22px;
      height: 22px;
      font-size: 11px;
    }
    button.link {
      background: none;
      border: 0;
      padding: 4px 0;
      color: var(--z-accent);
      cursor: pointer;
      font: inherit;
    }
    table.aruns tr.off td {
      color: var(--z-muted);
    }
    h3.rdh {
      margin: 16px 0 2px;
      font-size: 13px;
    }
    p.more {
      margin: 4px 0;
      padding: 8px 12px;
      border-radius: 10px;
      background: var(--z-info-bg);
    }
    .warnl {
      font-size: 12px;
      color: var(--z-warn-text);
    }
    .profile {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .fqt {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }
    .fqt th,
    .fqt td {
      padding: 5px 8px;
      text-align: right;
      border-top: 1px solid var(--z-border);
    }
    .fqt th {
      color: var(--z-muted);
      font-weight: 500;
    }
    .fqt td:first-child,
    .fqt th:first-child {
      text-align: left;
      color: var(--z-muted);
    }
    .fqt td.best {
      color: var(--z-good-text, #8fd19e);
      font-weight: 600;
    }
    .fqpick {
      margin: 10px 0 0;
      font-size: 13px;
    }
    .fq .warnline {
      margin: 10px 0 0;
      padding: 7px 10px;
      border-left: 3px solid var(--z-warn, #e3a86b);
      border-radius: 4px;
      background: rgba(227, 168, 107, 0.12);
      font-size: 12.5px;
    }
    .tabs {
      display: inline-flex;
      padding: 3px;
      border-radius: 999px;
      background: var(--z-track);
    }
    .tabs button {
      min-height: 32px;
      padding: 0 12px;
      border: 0;
      border-radius: 999px;
      background: transparent;
      color: var(--z-text);
      font-weight: 500;
    }
    .tabs button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .sum {
      margin: 0;
      font-size: 14px;
      font-weight: 600;
    }
    .pchart {
      position: relative;
      height: 150px;
      margin: 6px 0 28px 40px;
    }
    .paxis {
      position: absolute;
      left: -40px;
      top: -6px;
      bottom: -6px;
      width: 34px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      align-items: flex-end;
      font-size: 11px;
      color: var(--z-muted);
    }
    .pbars {
      display: flex;
      align-items: flex-end;
      gap: 3px;
      height: 100%;
      border-bottom: 1px solid var(--z-border);
    }
    .pcol {
      flex: 1 1 0;
      height: 100%;
      display: flex;
      flex-direction: column;
      justify-content: flex-end;
    }
    .pcol i {
      display: block;
      width: 100%;
    }
    .pcol .house {
      background: var(--z-charge);
      border-radius: 0 0 2px 2px;
    }
    .pcol .air {
      background: repeating-linear-gradient(
        45deg,
        var(--z-deliver) 0 2px,
        transparent 2px 5px
      );
      border: 1px solid var(--z-deliver);
      border-bottom: 0;
      box-sizing: border-box;
      border-radius: 2px 2px 0 0;
    }
    .pcol.none i {
      opacity: 0.35;
    }
    .pticks {
      position: absolute;
      left: 0;
      right: 0;
      bottom: -18px;
      font-size: 11px;
      color: var(--z-muted);
    }
    .pticks span {
      position: absolute;
      transform: translateX(-50%);
    }
    .plegend {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 14px;
      font-size: 12px;
      color: var(--z-muted);
    }
    .plegend span {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .sw {
      width: 12px;
      height: 12px;
      border-radius: 3px;
      display: inline-block;
    }
    .sw.house {
      background: var(--z-charge);
    }
    .sw.faint {
      opacity: 0.35;
    }
    .sw.air {
      background: repeating-linear-gradient(
        45deg,
        var(--z-deliver) 0 2px,
        transparent 2px 4px
      );
      border: 1px solid var(--z-deliver);
      box-sizing: border-box;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    h3 {
      margin: 8px 0 0;
      font-size: 14px;
    }
    .head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 8px;
    }
    .muted {
      margin: 0;
      font-size: 13px;
      color: var(--z-muted);
      line-height: 1.5;
    }
    .small {
      font-size: 12px;
    }
    .buttons {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    button {
      min-height: 44px;
      padding: 0 16px;
      border-radius: 10px;
      font: inherit;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
    button.small {
      min-height: 36px;
      padding: 0 12px;
      font-size: 13px;
    }
    .primary {
      border: 0;
      background: var(--z-text);
      color: var(--z-on-text);
    }
    .ghost {
      border: 1px solid var(--z-border);
      background: transparent;
      color: var(--z-text);
    }
    button:focus-visible {
      outline: 2px solid var(--z-charge);
      outline-offset: 2px;
    }
    :disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }
    .note {
      margin: 0;
      padding: 10px 14px;
      border-radius: 10px;
      background: var(--z-info-bg);
      font-size: 13px;
      overflow-wrap: anywhere;
    }
    .note.error {
      color: var(--z-bad-text, #b3261e);
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }
    th,
    td {
      padding: 6px 4px;
      text-align: right;
      border-bottom: 1px solid var(--z-border);
    }
    thead th {
      color: var(--z-muted);
      font-weight: 500;
      font-size: 12px;
    }
    th:first-child {
      text-align: left;
    }
    td.bad {
      color: var(--z-bad-text, #b3261e);
      font-weight: 700;
    }
    .pbars {
      display: flex;
      align-items: flex-end;
      gap: 4px;
      height: 80px;
      margin: 6px 0;
    }
    .pb {
      flex: 1 1 0;
      height: 100%;
      display: flex;
      flex-direction: column;
      justify-content: flex-end;
      align-items: center;
      gap: 2px;
    }
    .pb i {
      width: 100%;
      max-width: 22px;
      border-radius: 3px 3px 0 0;
      background: var(--z-bar);
    }
    .pb i.today {
      background: var(--z-deliver);
    }
    .pb span {
      font-size: 10px;
      color: var(--z-muted);
    }
    button.info {
      width: 28px;
      min-width: 28px;
      padding: 0;
      border-radius: 50%;
      font-style: italic;
      font-weight: 700;
    }
    ul.appl {
      list-style: none;
      margin: 0;
      padding: 0;
    }
    ul.appl li {
      display: block;
      padding: 12px 0;
      border-top: 1px solid var(--z-border);
    }
    ul.appl li:first-child {
      border-top: 0;
    }
    .ahead {
      display: flex;
      gap: 10px;
      align-items: baseline;
      flex-wrap: wrap;
    }
    ul.appl p {
      margin: 2px 0 6px;
    }
    .chip.on {
      font-size: 11.5px;
      font-weight: 600;
      color: var(--z-charge);
      background: color-mix(in srgb, var(--z-charge) 12%, transparent);
      border-radius: 99px;
      padding: 1px 8px;
    }
    .aprof {
      width: 100%;
      max-width: 420px;
      height: 64px;
      display: block;
    }
    .aprof .area {
      fill: color-mix(in srgb, var(--z-charge) 18%, transparent);
    }
    .aprof .line {
      fill: none;
      stroke: var(--z-charge);
      stroke-width: 1.5;
      vector-effect: non-scaling-stroke;
    }
    .aaxis {
      display: flex;
      justify-content: space-between;
      max-width: 420px;
    }
    .gaps {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 8px;
      font-size: 13px;
    }
    .gaps li {
      display: flex;
      flex-wrap: wrap;
      gap: 2px 12px;
      border-bottom: 1px solid var(--z-border);
      padding-bottom: 6px;
    }
    .gaps .when {
      font-variant-numeric: tabular-nums;
      font-weight: 600;
    }
    tr.total th,
    tr.total td {
      border-top: 2px solid var(--z-border);
      font-weight: 600;
    }
    .lasterror {
      text-align: left;
      color: var(--z-muted);
      font-size: 12px;
      overflow-wrap: anywhere;
    }
    ol {
      list-style: none;
      margin: 0;
      padding: 0;
    }
    li {
      display: grid;
      grid-template-columns: auto auto 1fr;
      gap: 4px 12px;
      align-items: baseline;
      padding: 10px 0;
      border-top: 1px solid var(--z-border);
      font-size: 14px;
      line-height: 1.45;
    }
    ul.exec {
      margin: 6px 0 0;
      padding: 0;
      list-style: none;
    }
    ul.exec > li {
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding: 8px 0;
      font-size: 13px;
    }
    ul.exec .erow {
      color: var(--z-muted);
    }
    ul.exec .tag {
      display: inline-block;
      margin-left: 6px;
      padding: 0 6px;
      border-radius: 999px;
      background: var(--z-track);
      color: var(--z-muted);
      font-size: 11px;
    }
    time {
      color: var(--z-muted);
      font-variant-numeric: tabular-nums;
      font-size: 13px;
      white-space: nowrap;
    }
    .kind {
      font-size: 11px;
      padding: 1px 8px;
      border-radius: 999px;
      background: var(--z-info-bg);
      white-space: nowrap;
    }
    .k-warning {
      background: var(--z-warn-bg, var(--z-info-bg));
      color: var(--z-warn-text, var(--z-text));
    }
    .k-airco {
      background: var(--z-deliver-bg, var(--z-info-bg));
    }
    .skeleton {
      min-height: 120px;
      border-radius: 10px;
      background: var(--z-info-bg);
    }
    @media (max-width: 900px) {
      .g2 {
        grid-template-columns: minmax(0, 1fr);
      }
    }
    @media (max-width: 700px) {
      .card {
        padding: 16px;
      }
      li {
        grid-template-columns: auto 1fr;
      }
      li .text {
        grid-column: 1 / -1;
      }
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "zephyr-diagnostics": ZephyrDiagnostics;
  }
}
