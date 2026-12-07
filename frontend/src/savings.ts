// Screen "Besparing" (SPEC-ui §1, M6 part 2): what the battery saved, from the cost log (B38).
import { element } from "./define";
import { LitElement, css, html, nothing, type TemplateResult } from "lit";
import { property, state } from "lit/decorators.js";

import {
  batteryWorth,
  belowAdvance,
  billShares,
  billState,
  roundEuro,
  type Bill,
} from "./bill";
import { euro, kwh, number } from "./format";
import { t, type Lang } from "./i18n";
import {
  choiceLabel,
  entityChoices,
  resolveEntity,
  type EntityChoice,
} from "./settings-edit";

export type SavingsPeriod = "today" | "yesterday" | "week" | "month" | "year";

export interface SavingsSummary {
  /** What was paid (energy incl. VAT, without fixed costs). */
  cost: number | null;
  /** What it would have been without the battery, same house and solar. */
  cost_no_battery: number | null;
  savings_battery: number | null;
  /** Part of the battery's savings from storing solar and using it later. */
  savings_solar_via_battery: number | null;
  /** Part from charging cheap and delivering dear. */
  savings_trade: number | null;
  charge_kwh: number;
  discharge_kwh: number;
  days: number;
  quarters: number;
  /** Quarters that could not be filled or have no price: only then the amounts are too low. */
  incomplete_quarters: number;
  missing_quarters?: number;
  /** Filled quarters (HA was off, the set or P1 was away, the price was guessed). */
  estimated_quarters?: number;
  price_interpolated_quarters?: number;
  // OPDRACHT-besparing-zon: null without a solar counter.
  includes_solar?: boolean;
  /** Priced quarters without a solar value; the solar savings are over the others. */
  solar_quarters_missing?: number;
  cost_no_solar?: number | null;
  savings_solar?: number | null;
  savings_total?: number | null;
  solar_direct_value?: number | null;
  solar_export_value?: number | null;
  solar_bonus_value?: number | null;
  solar_kwh?: number | null;
  solar_direct_kwh?: number | null;
  export_kwh?: number | null;
  self_consumption?: number | null;
}

export interface SavingsDay {
  day: string;
  savings_battery: number | null;
  savings_solar?: number | null;
  /** Some quarters were filled (estimated). */
  estimated?: boolean;
  /** Quarters missing or without a price: the day is not complete. */
  incomplete: boolean;
  /** Worked out afterwards from hourly statistics (before the cost log). */
  hourly?: boolean;
}

export interface BackfillRequest {
  first: string;
  charge_entity: string;
  discharge_entity: string;
  solar_entity: string | null;
  price_entity: string | null;
  /** Battery SOC statistic: caps the pools on the battery's content (optional). */
  soc_entity?: string | null;
}

export interface BackfillResult {
  ok: boolean;
  error?: string;
  entities?: string[];
  days?: number;
  hours?: number;
  skipped?: number;
  priced_hours?: number;
  /** Days EnergyZero gave no prices for. */
  price_failed_days?: number;
  first?: string | null;
  last?: string | null;
  removed?: number;
  /** ``pv_in_battery_counters``: the counters belong to another Zendure integration. */
  warnings?: string[];
  capped_by_soc?: boolean;
}

export interface SavingsView {
  /** ``yesterday`` is null before the first full day (OPDRACHT-besparing-gisteren). */
  periods: Record<Exclude<SavingsPeriod, "yesterday">, SavingsSummary> & {
    yesterday?: (SavingsSummary & { short?: boolean }) | null;
  };
  days: SavingsDay[];
  saldering_until: string | null;
  /** First day with data (worked-out days included). */
  since: string | null;
  /** First day the cost log measured itself. */
  measured_since?: string | null;
  /** Interpolated prices stay: EnergyZero did not answer (OPDRACHT-voorlopige-prijzen). */
  prices_final?: boolean;
  backfilled_days?: number;
  /** Grid counters are set: days before the cost log can be worked out. */
  can_backfill?: boolean;
  defaults?: { solar_entity: string | null; price_entity: string | null };
  /** Expected bill of the month and the year so far (0.8.133). */
  bill?: Bill;
}

type States = Record<string, { attributes?: Record<string, unknown> }>;

const roundUp = (v: number) => (v <= 0 ? 0 : Math.ceil(v * 2) / 2);

/**
 * Euro axis for the day bars. One test day with a large loss (or a large gain) would flatten the rest:
 * a value above twice the typical day is cut at the axis and drawn with an arrow and its amount.
 */
export function dayScale(
  days: SavingsDay[],
  withSolar = false,
): { top: number; bottom: number } {
  // Stacked (with solar): solar and a positive battery part go up, a negative battery part down.
  const ups = days.map((d) =>
    withSolar
      ? Math.max(d.savings_solar ?? 0, 0) + Math.max(d.savings_battery ?? 0, 0)
      : (d.savings_battery ?? 0),
  );
  const downs = days.map((d) =>
    withSolar ? Math.min(d.savings_battery ?? 0, 0) : (d.savings_battery ?? 0),
  );
  const values = [...ups, ...downs];
  const sizes = values
    .map(Math.abs)
    .filter((v) => v > 0)
    .sort((a, b) => a - b);
  const typical = sizes.length ? sizes[Math.floor(sizes.length * 0.75)] : 0.5;
  const cap = Math.max(0.5, typical * 2);
  const max = Math.min(cap, Math.max(0, ...values));
  const min = Math.max(-cap, Math.min(0, ...values));
  return { top: Math.max(0.5, roundUp(max)), bottom: -roundUp(-min) };
}

@element("zephyr-savings")
export class ZephyrSavings extends LitElement {
  @property({ attribute: false }) view?: SavingsView;
  @property({ attribute: false }) uiLang: Lang = "en";
  @property() locale = "en";
  @property() timeZone = "UTC";
  @property({ type: Boolean }) admin = false;
  @property({ attribute: false }) states?: States;
  @property({ attribute: false }) backfill?: (
    req: BackfillRequest | null,
  ) => Promise<BackfillResult>;

  @state() private period: SavingsPeriod = "month";
  /** The last choice is kept in this browser, so a second run needs no picking again. */
  @state() private form: Partial<BackfillRequest> = ZephyrSavings.storedForm();
  @state() private busy = false;
  @state() private result: BackfillResult | null = null;
  /** Day bars: solar + battery (default when solar is known) or the battery alone. */
  @state() private batteryOnly = false;
  /** Card Energierekening: month (expected) or year (so far). */
  @state() private billYear = false;

  private tr(
    key: string,
    params: Record<string, string | number> = {},
  ): string {
    return t(this.uiLang, key, params);
  }

  protected override render(): TemplateResult {
    const view = this.view;
    if (!view) return html`<div class="skeleton"></div>`;
    // Yesterday chosen but not there (yet): fall back to today.
    const s =
      (this.period === "yesterday"
        ? view.periods.yesterday
        : view.periods[this.period]) ?? view.periods.today;
    return html`<div class="layout">
      ${view.bill ? this.renderBill(view.bill) : nothing}
      <section class="card hero" aria-labelledby="sv-title">
        <div class="head">
          <h2 id="sv-title">
            ${this.tr(s.includes_solar ? "savings.title_solar" : "savings.title")}
          </h2>
          <div
            class="tabs"
            role="group"
            aria-label=${this.tr("savings.period")}
          >
            ${(["today", "yesterday", "week", "month", "year"] as const).map(
              (p) =>
                html`<button
                  type="button"
                  class=${p === this.period ? "on" : ""}
                  aria-pressed=${p === this.period ? "true" : "false"}
                  ?disabled=${p === "yesterday" && !view.periods.yesterday}
                  title=${p === "yesterday" && !view.periods.yesterday ? this.tr("savings.no_yesterday") : ""}
                  @click=${() => (this.period = p)}
                >
                  <span class="long">${this.tr(`savings.p_${p}`)}</span
                  ><span class="short">${this.tr(`savings.ps_${p}`)}</span>
                </button>`,
            )}
          </div>
        </div>
        ${this.renderHero(s)}
      </section>
      <section class="card split" aria-labelledby="sv-split">
        <h2 id="sv-split">
          ${this.tr("savings.split_title", { period: this.tr(`savings.p_${this.period}`).toLowerCase() })}
        </h2>
        ${this.renderSplit(s)}
      </section>
      <section class="card days" aria-labelledby="sv-days">
        <h2 id="sv-days">${this.tr("savings.days_title")}</h2>
        ${this.renderDays(view.days)}
      </section>
      <section class="card notes" aria-labelledby="sv-notes">
        <h2 id="sv-notes">${this.tr("savings.notes_title")}</h2>
        <ul>
          <li>${this.tr("savings.note_compare")}</li>
          <li>${this.tr("savings.note_fixed")}</li>
          ${s.includes_solar ? html`<li>${this.tr("savings.note_solar")}</li>` : nothing}
          ${view.saldering_until ? html`<li>${this.tr("savings.note_saldering", { date: this.date(view.saldering_until) })}</li>` : nothing}
          ${
            view.backfilled_days && view.measured_since
              ? html`<li>
                  ${this.tr("savings.note_hourly", { date: this.date(view.measured_since) })}
                </li>`
              : nothing
          }
          ${view.since ? html`<li>${this.tr("savings.note_since", { date: this.date(view.since) })}</li>` : nothing}
        </ul>
      </section>
      ${this.admin && view.can_backfill ? this.renderBackfill(view) : nothing}
    </div>`;
  }

  /** "≈ € 142" for estimates, "€ 56,90" for amounts so far. */
  private approx(v: number): string {
    return `≈ ${euro(roundEuro(v), this.locale).replace(/[,.]00(?=\D*$)/, "")}`;
  }

  private openTariffs(): void {
    this.dispatchEvent(
      new CustomEvent("zephyr-open-settings", {
        detail: "tariffs",
        bubbles: true,
        composed: true,
      }),
    );
  }

  /** Card *Energierekening* (OPDRACHT-energierekening, mock 30-11). */
  private renderBill(b: Bill): TemplateResult {
    const monthName = new Intl.DateTimeFormat(this.locale, {
      month: "long",
      timeZone: "UTC",
    }).format(new Date(`${b.month}-15T00:00:00Z`));
    const year = b.month.slice(0, 4);
    return html`<section class="card bill" aria-labelledby="sv-bill">
      <div class="head">
        <div>
          <h2 id="sv-bill">
            ${this.tr("bill.title", { period: this.billYear ? year : monthName })}
          </h2>
          <p class="muted">
            ${
              this.billYear
                ? this.tr("bill.sub_year", {
                    date: b.year.since ? this.date(b.year.since) : "–",
                  })
                : this.tr("bill.sub_month")
            }
          </p>
        </div>
        <div class="tabs" role="group" aria-label=${this.tr("bill.period")}>
          ${[false, true].map(
            (y) =>
              html`<button
                type="button"
                class=${this.billYear === y ? "on" : ""}
                aria-pressed=${this.billYear === y ? "true" : "false"}
                @click=${() => (this.billYear = y)}
              >
                ${this.tr(y ? "bill.year" : "bill.month")}
              </button>`,
          )}
        </div>
      </div>
      ${this.billYear ? this.renderBillYear(b) : this.renderBillMonth(b, monthName)}
    </section>`;
  }

  private renderBillMonth(b: Bill, monthName: string): TemplateResult {
    const state = billState(b);
    const shares = billShares(b);
    const worth = batteryWorth(b);
    const below = belowAdvance(b);
    const e = (v: number | null) => (v === null ? "–" : euro(v, this.locale));
    const left = html`<div class="bleft">
      ${
        state === "no_fixed"
          ? html`<div class="bask" role="status">
              <p>${this.tr("bill.ask_fixed")}</p>
              ${
                this.admin
                  ? html`<button
                      type="button"
                      class="ghost"
                      @click=${() => this.openTariffs()}
                    >
                      ${this.tr("bill.to_tariffs")}
                    </button>`
                  : nothing
              }
            </div>`
          : html`<div class="bbig">
              ${state === "full" && b.expected !== null ? this.approx(b.expected) : "–"}
              <small
                >${
                  state === "full"
                    ? this.tr("bill.expected", { month: monthName })
                    : this.tr("bill.follows")
                }</small
              >
            </div>`
      }
      ${
        shares
          ? html`<div class="bbar" aria-hidden="true">
                <i
                  class="sofar"
                  style=${`width:${(shares.soFar * 100).toFixed(1)}%`}
                ></i
                ><i
                  class="rest"
                  style=${`width:${(shares.rest * 100).toFixed(1)}%`}
                ></i
                ><i
                  class="fixed"
                  style=${`width:${(shares.fixed * 100).toFixed(1)}%`}
                ></i>
              </div>
              <div class="blg">
                <span
                  ><b class="sofar"></b
                  >${this.tr("bill.leg_sofar", { v: e(b.cost_so_far) })}</span
                >
                <span
                  ><b class="rest"></b
                  >${this.tr("bill.leg_rest", { v: b.rest === null ? "–" : this.approx(b.rest) })}</span
                >
                <span
                  ><b class="fixed"></b
                  >${this.tr("bill.leg_fixed", { v: e(b.fixed_month) })}</span
                >
              </div>`
          : state === "no_fixed"
            ? html`<p class="bcmp">
                ${this.tr("bill.sofar_rest", {
                  sofar: e(b.cost_so_far),
                  rest: b.rest === null ? "–" : this.approx(b.rest),
                })}
              </p>`
            : nothing
      }
      ${
        state === "full"
          ? html`<p class="bcmp">
              ${
                b.expected_no_battery !== null
                  ? html`${this.tr("bill.without_battery")}
                      <b>${this.approx(b.expected_no_battery)}</b>`
                  : nothing
              }${
                b.expected_no_solar !== null
                  ? html` · ${this.tr("bill.without_both")}
                      <b>${this.approx(b.expected_no_solar)}</b>`
                  : nothing
              }
              ${
                worth !== null && Math.abs(worth) >= 0.5
                  ? html`<br />${this.tr(worth >= 0 ? "bill.worth" : "bill.worth_neg")}
                      <span class=${worth >= 0 ? "good" : ""}
                        >${this.approx(Math.abs(worth))}</span
                      >.`
                  : nothing
              }
            </p>`
          : nothing
      }
      ${
        b.advance_month === null
          ? html`<p class="bterm">
              ${this.tr("bill.ask_advance")}
              ${
                this.admin
                  ? html`<button
                      type="button"
                      class="linkb"
                      @click=${() => this.openTariffs()}
                    >
                      ${this.tr("bill.to_tariffs")}
                    </button>`
                  : nothing
              }
            </p>`
          : below !== null
            ? html`<p class="bterm">
                ${this.tr(
                  Math.round(below) >= 0
                    ? "bill.advance_lower"
                    : "bill.advance_higher",
                  {
                    advance: euro(b.advance_month, this.locale).replace(
                      /[,.]00(?=\D*$)/,
                      "",
                    ),
                    diff: euro(Math.abs(roundEuro(below)), this.locale).replace(
                      /[,.]00(?=\D*$)/,
                      "",
                    ),
                  },
                )}
              </p>`
            : html`<p class="bterm">
                ${this.tr("bill.advance_only", { advance: euro(b.advance_month, this.locale) })}
              </p>`
      }
    </div>`;
    const first = b.month + "-01";
    const until = new Intl.DateTimeFormat(this.locale, {
      day: "numeric",
      month: "short",
      timeZone: "UTC",
    });
    const lastDay = new Date(`${first}T00:00:00Z`);
    lastDay.setUTCDate(Math.max(b.days_passed, 1));
    const rows = html`<div class="brows">
      <div class="br">
        <span
          >${this.tr("bill.row_sofar")}<small
            >${
              b.days_passed
                ? this.tr("bill.row_sofar_sub", {
                    from: until.format(new Date(`${first}T00:00:00Z`)),
                    to: until.format(lastDay),
                  })
                : this.tr("bill.row_sofar_today")
            }</small
          ></span
        ><b>${e(b.cost_so_far)}</b>
      </div>
      <div class="br">
        <span
          >${this.tr("bill.row_rest")}<small
            >${
              b.mean_day_cost === null
                ? this.tr("bill.row_rest_none")
                : this.tr("bill.row_rest_sub", {
                    n: b.days_left,
                    mean: euro(b.mean_day_cost, this.locale),
                    days: b.mean_days,
                  })
            }</small
          ></span
        ><b>${b.rest === null ? "–" : this.approx(b.rest)}</b>
      </div>
      <div class="br">
        <span
          >${this.tr("bill.row_fixed")}<small
            >${this.tr("bill.row_fixed_sub")}</small
          ></span
        >
        ${
          b.fixed_month === null
            ? html`<b class="missing">${this.tr("bill.not_filled")}</b>`
            : html`<b>${e(b.fixed_month)}</b>`
        }
      </div>
      ${
        b.capacity_month != null
          ? html`<div class="br">
              <span
                >${this.tr("bill.row_capacity")}<small
                  >${this.tr("bill.row_capacity_sub", {
                    kw: number(b.capacity_avg_kw ?? 2.5, this.locale, 2),
                  })}</small
                ></span
              ><b>${e(b.capacity_month)}</b>
            </div>`
          : nothing
      }
      <div class="br tot">
        <span>${this.tr("bill.expected_cap", { month: monthName })}</span>
        <b>${b.expected === null ? "–" : this.approx(b.expected)}</b>
      </div>
      <div class="br">
        <span
          >${this.tr("bill.row_kwh")}<small
            >${this.tr("bill.row_kwh_sub")}</small
          ></span
        >
        <b class="plain"
          >${b.import_kwh === null ? "–" : `${number(b.import_kwh, this.locale, 0)} kWh`}
          /
          ${b.export_kwh === null ? "–" : `${number(b.export_kwh, this.locale, 0)} kWh`}</b
        >
      </div>
    </div>`;
    return html`<div class="bgrid">${left}${rows}</div>`;
  }

  private renderBillYear(b: Bill): TemplateResult {
    const y = b.year;
    const e = (v: number | null) => (v === null ? "–" : euro(v, this.locale));
    const whole = (v: number) =>
      euro(Math.round(v), this.locale).replace(/[,.]00(?=\D*$)/, "");
    return html`<div class="bgrid">
      <div class="bleft">
        ${
          y.total === null
            ? html`<div class="bask" role="status">
                <p>${this.tr("bill.ask_fixed")}</p>
                ${
                  this.admin
                    ? html`<button
                        type="button"
                        class="ghost"
                        @click=${() => this.openTariffs()}
                      >
                        ${this.tr("bill.to_tariffs")}
                      </button>`
                    : nothing
                }
              </div>`
            : html`<div class="bbig">
                  ${whole(y.total)}<small>${this.tr("bill.year_incl")}</small>
                </div>
                <p class="bcmp">
                  ${
                    y.total_no_battery !== null
                      ? html`${this.tr("bill.without_battery")}
                          <b>${this.approx(y.total_no_battery)}</b>`
                      : nothing
                  }${
                    y.total_no_solar !== null
                      ? html` · ${this.tr("bill.without_both")}
                          <b>${this.approx(y.total_no_solar)}</b>`
                      : nothing
                  }
                </p>`
        }
        <p class="muted small">${this.tr("bill.no_year_expect")}</p>
      </div>
      <div class="brows">
        <div class="br">
          <span>${this.tr("bill.row_energy")}</span><b>${e(y.cost)}</b>
        </div>
        <div class="br">
          <span
            >${this.tr("bill.row_fixed")}<small
              >${this.tr("bill.row_fixed_year")}</small
            ></span
          ><b>${e(y.fixed)}</b>
        </div>
        <div class="br tot">
          <span>${this.tr("bill.total")}</span><b>${e(y.total)}</b>
        </div>
      </div>
    </div>`;
  }

  private choices(
    deviceClass: string | null,
    domain = "sensor",
  ): EntityChoice[] {
    return entityChoices(this.states, domain, deviceClass);
  }

  private picker(
    key: keyof BackfillRequest,
    label: string,
    choices: EntityChoice[],
    value: string | null | undefined,
    optional: boolean,
  ): TemplateResult {
    const id = `bf-${key}`;
    const current = value
      ? (choices.find((c) => c.id === value) ?? { id: value, name: value })
      : null;
    return html`<label class="field" for=${id}>
      <span
        >${label}${optional ? html` <em>(${this.tr("savings.optional")})</em>` : nothing}</span
      >
      <input
        id=${id}
        type="text"
        list=${`${id}-list`}
        autocomplete="off"
        placeholder=${this.tr("savings.choose_entity")}
        .value=${current ? choiceLabel(current) : ""}
        @change=${(e: Event) => {
          const raw = (e.target as HTMLInputElement).value;
          this.form = {
            ...this.form,
            [key]:
              resolveEntity(raw, choices) ?? (raw.trim() ? raw.trim() : null),
          };
        }}
      />
      <datalist id=${`${id}-list`}>
        ${choices.map((c) => html`<option value=${choiceLabel(c)}></option>`)}
      </datalist>
    </label>`;
  }

  private defaultFirst(view: SavingsView): string {
    const end = view.measured_since ?? new Date().toISOString().slice(0, 10);
    const d = new Date(`${end}T12:00:00Z`);
    d.setUTCDate(d.getUTCDate() - 30);
    return d.toISOString().slice(0, 10);
  }

  private static storedForm(): Partial<BackfillRequest> {
    try {
      const raw = window.localStorage.getItem("zephyr.backfill");
      const data = raw ? (JSON.parse(raw) as Partial<BackfillRequest>) : {};
      return {
        charge_entity: data.charge_entity,
        discharge_entity: data.discharge_entity,
        price_entity: data.price_entity,
        soc_entity: data.soc_entity,
      };
    } catch {
      return {};
    }
  }

  private async run(req: BackfillRequest | null): Promise<void> {
    if (!this.backfill || this.busy) return;
    if (req) {
      try {
        window.localStorage.setItem("zephyr.backfill", JSON.stringify(req));
      } catch {
        // Storage not available: nothing to keep.
      }
    }
    this.busy = true;
    this.result = null;
    try {
      this.result = await this.backfill(req);
    } catch (err) {
      this.result = {
        ok: false,
        error: (err as { message?: string })?.message ?? String(err),
      };
    } finally {
      this.busy = false;
    }
  }

  private renderBackfill(view: SavingsView): TemplateResult {
    const energy = this.choices("energy");
    const f = {
      first: this.form.first ?? this.defaultFirst(view),
      charge_entity: this.form.charge_entity ?? "",
      discharge_entity: this.form.discharge_entity ?? "",
      solar_entity:
        this.form.solar_entity === undefined
          ? (view.defaults?.solar_entity ?? null)
          : this.form.solar_entity,
      price_entity:
        this.form.price_entity === undefined
          ? (view.defaults?.price_entity ?? null)
          : this.form.price_entity,
      soc_entity: this.form.soc_entity ?? null,
    };
    const ready = Boolean(f.first && f.charge_entity && f.discharge_entity);
    const r = this.result;
    return html`<section class="card backfill" aria-labelledby="sv-bf">
      <h2 id="sv-bf">${this.tr("savings.bf_title")}</h2>
      <p class="muted">
        ${this.tr("savings.bf_intro", { date: view.measured_since ? this.date(view.measured_since) : "–" })}
      </p>
      <div class="form">
        <label class="field" for="bf-first">
          <span>${this.tr("savings.bf_first")}</span>
          <input
            id="bf-first"
            type="date"
            .value=${f.first}
            max=${view.measured_since ?? ""}
            @change=${(e: Event) => (this.form = { ...this.form, first: (e.target as HTMLInputElement).value })}
          />
        </label>
        ${this.picker("charge_entity", this.tr("savings.bf_charge"), energy, f.charge_entity, false)}
        ${this.picker("discharge_entity", this.tr("savings.bf_discharge"), energy, f.discharge_entity, false)}
        ${this.picker("solar_entity", this.tr("savings.bf_solar"), energy, f.solar_entity, true)}
        ${this.picker("soc_entity", this.tr("savings.bf_soc"), this.choices("battery"), f.soc_entity, true)}
        <fieldset class="field price">
          <legend>${this.tr("savings.bf_price")}</legend>
          <label class="radio">
            <input
              type="radio"
              name="bf-price"
              .checked=${f.price_entity === "energyzero"}
              @change=${() => (this.form = { ...this.form, price_entity: "energyzero" })}
            />
            ${this.tr("savings.bf_price_ez")}
          </label>
          <label class="radio">
            <input
              type="radio"
              name="bf-price"
              .checked=${f.price_entity !== "energyzero"}
              @change=${() => (this.form = { ...this.form, price_entity: view.defaults?.price_entity !== "energyzero" ? (view.defaults?.price_entity ?? null) : null })}
            />
            ${this.tr("savings.bf_price_sensor")}
          </label>
          ${f.price_entity !== "energyzero" ? this.picker("price_entity", this.tr("savings.bf_price_pick"), this.choices(null), f.price_entity, false) : nothing}
        </fieldset>
      </div>
      <p class="muted small">${this.tr("savings.bf_help")}</p>
      <div class="buttons">
        <button
          type="button"
          class="primary"
          ?disabled=${!ready || this.busy}
          @click=${() => void this.run(f as BackfillRequest)}
        >
          ${this.tr(this.busy ? "savings.bf_busy" : "savings.bf_run")}
        </button>
        ${
          view.backfilled_days
            ? html`<button
                type="button"
                class="ghost"
                ?disabled=${this.busy}
                @click=${() => void this.run(null)}
              >
                ${this.tr("savings.bf_clear", { n: view.backfilled_days })}
              </button>`
            : nothing
        }
      </div>
      ${
        r
          ? html`<p class=${r.ok ? "result" : "result bad"} role="status">
              ${
                r.ok
                  ? r.removed !== undefined
                    ? this.tr("savings.bf_removed", { n: r.removed })
                    : r.days
                      ? this.tr("savings.bf_done", {
                          n: r.days,
                          first: this.date(r.first as string),
                          last: this.date(r.last as string),
                          skipped: r.skipped ?? 0,
                          unpriced: (r.hours ?? 0) - (r.priced_hours ?? 0),
                        }) +
                        (r.price_failed_days
                          ? ` ${this.tr("savings.bf_ez_failed", { n: r.price_failed_days })}`
                          : "") +
                        (r.warnings?.includes("pv_in_battery_counters")
                          ? ` ${this.tr("savings.bf_warn_pv")}`
                          : "")
                      : this.tr("savings.bf_nothing")
                  : this.tr(`savings.bf_err_${r.error}`, {
                      entities: (r.entities ?? []).join(", "),
                    })
              }
            </p>`
          : nothing
      }
    </section>`;
  }

  private date(iso: string): string {
    return new Intl.DateTimeFormat(this.locale, {
      day: "numeric",
      month: "long",
      year: "numeric",
      timeZone: this.timeZone,
    }).format(new Date(iso));
  }

  private renderHero(s: SavingsSummary): TemplateResult {
    if (
      s.cost === null ||
      s.cost_no_battery === null ||
      s.savings_battery === null
    )
      return html`<p class="muted">${this.tr("savings.no_data")}</p>`;
    const solar =
      s.includes_solar && s.savings_total != null && s.cost_no_solar != null;
    const saved = solar ? (s.savings_total as number) : s.savings_battery;
    const loss = saved < 0;
    const max = Math.max(
      s.cost,
      s.cost_no_battery,
      solar ? (s.cost_no_solar as number) : 0,
      0.01,
    );
    return html`<div class="big ${loss ? "loss" : "win"}">
        <span class="amount"
          >${loss ? "−" : ""}${euro(Math.abs(saved), this.locale)}</span
        >
        <span class="label"
          >${this.tr(loss ? "savings.lost" : "savings.saved")}</span
        >
      </div>
      <div class="compare">
        ${
          solar
            ? html`<div class="row">
                <span class="name">${this.tr("savings.without_both")}</span>
                <span class="bar"
                  ><i
                    class="ns"
                    style="width:${(Math.max(0, s.cost_no_solar as number) / max) * 100}%"
                  ></i
                ></span>
                <span class="val"
                  >${euro(s.cost_no_solar as number, this.locale)}</span
                >
              </div>`
            : nothing
        }
        <div class="row">
          <span class="name">${this.tr("savings.without")}</span>
          <span class="bar"
            ><i
              class="nb"
              style="width:${(Math.max(0, s.cost_no_battery) / max) * 100}%"
            ></i
          ></span>
          <span class="val">${euro(s.cost_no_battery, this.locale)}</span>
        </div>
        <div class="row">
          <span class="name">${this.tr(`savings.cost_${this.period}`)}</span>
          <span class="bar"
            ><i
              class="paid"
              style="width:${(Math.max(0, s.cost) / max) * 100}%"
            ></i
          ></span>
          <span class="val">${euro(s.cost, this.locale)}</span>
        </div>
      </div>
      ${
        s.estimated_quarters
          ? html`<p class="info">
              ${this.tr("savings.estimated", { n: s.estimated_quarters, total: s.quarters })}${
                s.price_interpolated_quarters
                  ? ` ${this.tr(
                      this.view?.prices_final
                        ? "savings.estimated_price_final"
                        : "savings.estimated_price",
                      {
                        n: s.price_interpolated_quarters,
                      },
                    )}`
                  : ""
              }
            </p>`
          : nothing
      }
      ${
        s.incomplete_quarters
          ? html`<p class="warn">
              ${this.tr("savings.incomplete", { n: s.incomplete_quarters, total: s.quarters })}
            </p>`
          : (s as { short?: boolean }).short
            ? html`<p class="warn">
                ${this.tr("savings.yesterday_short", { n: s.quarters })}
              </p>`
            : nothing
      }
      ${
        s.includes_solar && s.solar_quarters_missing
          ? html`<p class="info">
              ${this.tr("savings.solar_partial", {
                n: s.quarters - s.solar_quarters_missing,
                total: s.quarters,
              })}
            </p>`
          : nothing
      }`;
  }

  private renderDays(days: SavingsDay[]): TemplateResult {
    if (!days.length)
      return html`<p class="muted">${this.tr("savings.no_data")}</p>`;
    const withSolar =
      !this.batteryOnly && days.some((d) => d.savings_solar != null);
    const { top, bottom } = dayScale(days, withSolar);
    const span = top - bottom;
    const zero = (top / span) * 100;
    const fmtDay = (d: string) =>
      new Intl.DateTimeFormat(this.locale, {
        weekday: "short",
        day: "numeric",
        month: "short",
        timeZone: "UTC",
      }).format(new Date(`${d}T12:00:00Z`));
    const total = days.reduce(
      (a, d) =>
        a + (d.savings_battery ?? 0) + (withSolar ? (d.savings_solar ?? 0) : 0),
      0,
    );
    const toggle = days.some((d) => d.savings_solar != null)
      ? html`<label class="only">
          <input
            type="checkbox"
            .checked=${this.batteryOnly}
            @change=${(e: Event) => (this.batteryOnly = (e.target as HTMLInputElement).checked)}
          />
          ${this.tr("savings.battery_only")}
        </label>`
      : nothing;
    return html`${toggle}
      <p class="muted">
        ${this.tr("savings.days_total", { n: days.length, amount: euro(total, this.locale) })}
      </p>
      <div class="dchart">
        <div class="daxis" aria-hidden="true">
          <span style="top:0">${euro(top, this.locale)}</span>
          <span style="top:${zero}%">€ 0</span>
          ${bottom < 0 ? html`<span style="top:100%">−${euro(-bottom, this.locale)}</span>` : nothing}
        </div>
        <div class="dbars">
          <div class="zero" style="top:${zero}%"></div>
          ${days.map((d) => {
            const bat = d.savings_battery ?? 0;
            const sun = withSolar ? Math.max(d.savings_solar ?? 0, 0) : 0;
            const v = bat + sun;
            const shown = Math.max(bottom, Math.min(top, v));
            const cut = shown !== v;
            const h = (Math.abs(shown) / span) * 100;
            const style =
              v >= 0
                ? `top:${zero - h}%;height:${h}%`
                : `top:${zero}%;height:${h}%`;
            const notes = [
              withSolar && d.savings_solar != null
                ? this.tr("savings.day_split", {
                    sun: euro(d.savings_solar, this.locale),
                    bat: euro(bat, this.locale),
                  })
                : "",
              d.estimated ? this.tr("savings.day_estimated") : "",
              d.incomplete ? this.tr("savings.day_incomplete") : "",
              d.hourly ? this.tr("savings.day_hourly") : "",
            ].filter(Boolean);
            const label = `${fmtDay(d.day)}: ${d.savings_battery === null ? this.tr("savings.unknown") : euro(v, this.locale)}${notes.length ? ` (${notes.join(", ")})` : ""}`;
            // Stacked: the solar part from zero, the battery on top of it (or below zero when negative).
            const sunH =
              withSolar && sun > 0 ? (Math.min(sun, top) / span) * 100 : 0;
            const batShown =
              bat >= 0
                ? Math.min(bat, Math.max(top - sun, 0))
                : Math.max(bat, bottom);
            const batH = (Math.abs(batShown) / span) * 100;
            const batStyle =
              bat >= 0
                ? `top:${zero - sunH - batH}%;height:${batH}%`
                : `top:${zero}%;height:${batH}%`;
            const flags = `${d.incomplete ? " part" : ""}${d.hourly || d.estimated ? " hourly" : ""}`;
            return html`<div class="dcol" title=${label} aria-label=${label}>
              ${
                withSolar
                  ? html`${sunH > 0 ? html`<i class=${`sun${flags}`} style="top:${zero - sunH}%;height:${sunH}%"></i>` : nothing}
                      <i
                        class=${`${bat >= 0 ? "win" : "loss"}${flags}${cut ? " cut" : ""}`}
                        style=${batStyle}
                      ></i>`
                  : html`<i
                      class=${`${v >= 0 ? "win" : "loss"}${flags}${cut ? " cut" : ""}`}
                      style=${style}
                    ></i>`
              }
              ${cut ? html`<span class=${v >= 0 ? "cutlabel up" : "cutlabel down"}>${v >= 0 ? "▲" : "▼"} ${euro(v, this.locale)}</span>` : nothing}
            </div>`;
          })}
        </div>
        <div class="dticks" aria-hidden="true">
          ${days.map((d, i) =>
            i % 7 === 0 && days.length - i > 3
              ? html`<span style="left:${((i + 0.5) / days.length) * 100}%"
                  >${new Intl.DateTimeFormat(this.locale, { day: "numeric", month: "short", timeZone: "UTC" }).format(new Date(`${d.day}T12:00:00Z`))}</span
                >`
              : nothing,
          )}
        </div>
      </div>
      <div class="legend">
        ${withSolar ? html`<span><i class="sw sun"></i>${this.tr("savings.leg_sun")}</span>` : nothing}
        <span><i class="sw win"></i>${this.tr("savings.leg_win")}</span>
        <span><i class="sw loss"></i>${this.tr("savings.leg_loss")}</span>
        <span><i class="sw part"></i>${this.tr("savings.leg_part")}</span>
        ${days.some((d) => d.hourly) ? html`<span><i class="sw hourly"></i>${this.tr("savings.leg_hourly")}</span>` : nothing}
        ${days.some((d) => d.estimated) ? html`<span><i class="sw hourly"></i>${this.tr("savings.leg_estimated")}</span>` : nothing}
      </div>`;
  }

  private renderSplit(s: SavingsSummary): TemplateResult {
    const solar = s.savings_solar_via_battery;
    const trade = s.savings_trade;
    const avg =
      s.discharge_kwh > 0 && s.savings_battery !== null
        ? s.savings_battery / s.discharge_kwh
        : null;
    const sun = s.includes_solar && s.savings_solar != null;
    return html`${
        sun
          ? html`<dl class="group">
                <div class="grouphead">
                  <dt><i class="sw sun"></i>${this.tr("savings.sun_group")}</dt>
                  <dd>${euro(s.savings_solar as number, this.locale)}</dd>
                </div>
                <div>
                  <dt>${this.tr("savings.sun_direct")}</dt>
                  <dd>${euro(s.solar_direct_value ?? 0, this.locale)}</dd>
                  <p>
                    ${kwh(s.solar_direct_kwh ?? 0, this.locale)} ·
                    ${this.tr("savings.sun_direct_help")}
                  </p>
                </div>
                <div>
                  <dt>${this.tr("savings.sun_export")}</dt>
                  <dd>${euro(s.solar_export_value ?? 0, this.locale)}</dd>
                  <p>
                    ${this.tr("savings.sun_export_help")}${
                      s.solar_bonus_value
                        ? ` ${this.tr("savings.sun_bonus", { euro: euro(s.solar_bonus_value, this.locale) })}`
                        : ""
                    }${
                      this.view?.saldering_until &&
                      new Date() >= new Date(this.view.saldering_until)
                        ? ` ${this.tr("savings.sun_after_saldering")}`
                        : ""
                    }
                  </p>
                </div>
              </dl>
              <dl class="group">
                <div class="grouphead">
                  <dt>
                    <i class="sw win"></i>${this.tr("savings.battery_group")}
                  </dt>
                  <dd>
                    ${s.savings_battery === null ? "–" : euro(s.savings_battery, this.locale)}
                  </dd>
                </div>
              </dl>`
          : nothing
      }
      <dl>
        <div>
          <dt><i class="sw solar"></i>${this.tr("savings.solar_part")}</dt>
          <dd>${solar === null ? "–" : euro(solar, this.locale)}</dd>
          <p>${this.tr("savings.solar_part_help")}</p>
        </div>
        <div>
          <dt><i class="sw trade"></i>${this.tr("savings.trade_part")}</dt>
          <dd>${trade === null ? "–" : euro(trade, this.locale)}</dd>
          <p>${this.tr("savings.trade_part_help")}</p>
        </div>
      </dl>
      <div class="facts">
        <span
          ><b>${kwh(s.charge_kwh, this.locale)}</b>
          ${this.tr("savings.charged")}</span
        >
        <span
          ><b>${kwh(s.discharge_kwh, this.locale)}</b>
          ${this.tr("savings.delivered")}</span
        >
        ${avg !== null ? html`<span><b>${euro(avg, this.locale)}</b> ${this.tr("savings.per_kwh")}</span>` : nothing}
        ${sun && s.solar_kwh != null ? html`<span><b>${kwh(s.solar_kwh, this.locale)}</b> ${this.tr("savings.sun_total")}</span>` : nothing}
        ${sun && s.self_consumption != null ? html`<span><b>${Math.round(s.self_consumption * 100)} %</b> ${this.tr("savings.self_consumption")}</span>` : nothing}
      </div>`;
  }

  static override styles = css`
    :host {
      display: block;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .layout {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 16px;
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    .head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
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
      font: inherit;
      font-size: 13px;
      cursor: pointer;
    }
    .tabs button:disabled {
      opacity: 0.4;
      cursor: default;
    }
    .tabs button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .muted {
      margin: 0;
      color: var(--z-muted);
      font-size: 13px;
    }
    .big {
      display: flex;
      align-items: baseline;
      gap: 10px;
    }
    .amount {
      font-family: var(--z-font-head);
      font-size: 44px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    .big.win .amount {
      color: var(--z-export);
    }
    .big.loss .amount {
      color: var(--z-deliver);
    }
    .label {
      color: var(--z-muted);
      font-size: 15px;
    }
    .compare {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .row {
      display: grid;
      grid-template-columns: 110px 1fr auto;
      align-items: center;
      gap: 10px;
      font-size: 14px;
    }
    .bar {
      height: 12px;
      border-radius: 6px;
      background: var(--z-track);
      overflow: hidden;
    }
    .bar i {
      display: block;
      height: 100%;
      border-radius: 6px;
    }
    .bar .nb {
      background: var(--z-hold-a);
    }
    .bar .ns {
      background: var(--z-solar);
    }
    .info {
      margin: 0;
      padding: 8px 12px;
      border-radius: 10px;
      background: var(--z-track);
      color: var(--z-muted);
      font-size: 13px;
    }
    i.sun,
    .sw.sun {
      background: var(--z-solar);
    }
    .only {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      color: var(--z-muted);
      align-self: flex-end;
    }
    .subhead {
      margin: 4px 0 0;
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 14px;
      justify-content: space-between;
    }
    .subhead span {
      font-variant-numeric: tabular-nums;
    }
    .grouphead dt,
    .grouphead dd {
      font-size: 15px;
    }
    .bar .paid {
      background: var(--z-text);
    }
    .val {
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }
    .warn {
      margin: 0;
      padding: 8px 12px;
      border-radius: 10px;
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
      font-size: 13px;
    }
    .bill {
      grid-column: 1 / -1;
    }
    .bill .head {
      align-items: flex-start;
    }
    .bill h2 + .muted {
      margin-top: 4px;
    }
    .bgrid {
      display: grid;
      grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
      gap: 28px;
      margin-top: 14px;
      align-items: start;
    }
    .bleft {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .bleft p {
      margin: 0;
    }
    .bbig {
      font-family: var(--z-font-head);
      font-size: 40px;
      font-weight: 700;
      line-height: 1.1;
    }
    .bbig small {
      margin-left: 8px;
      color: var(--z-muted);
      font-family: inherit;
      font-size: 15px;
      font-weight: 400;
    }
    .bbar {
      display: flex;
      height: 12px;
      overflow: hidden;
      border-radius: 6px;
      background: var(--z-track);
    }
    .bbar i {
      display: block;
      height: 100%;
    }
    .sofar {
      background: var(--z-charge);
    }
    .rest {
      background: var(--z-charge);
      opacity: 0.35;
    }
    .fixed {
      background: var(--z-hold-a);
    }
    .blg {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 14px;
      color: var(--z-muted);
      font-size: 12px;
    }
    .blg b {
      display: inline-block;
      width: 9px;
      height: 9px;
      margin-right: 5px;
      border-radius: 2px;
      vertical-align: -1px;
    }
    .bcmp {
      color: var(--z-muted);
      font-size: 13px;
      line-height: 1.6;
    }
    .bcmp b {
      color: var(--z-text);
    }
    .bcmp .good {
      color: var(--z-export);
      font-weight: 600;
      white-space: nowrap;
    }
    .bterm {
      padding: 10px 12px;
      border: 1px dashed var(--z-border);
      border-radius: 10px;
      color: var(--z-muted);
      font-size: 13px;
    }
    .bask {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 8px;
      padding: 12px 14px;
      border: 1px solid var(--z-warn-text);
      border-radius: 10px;
      font-size: 13px;
    }
    .linkb {
      padding: 0;
      border: 0;
      background: none;
      color: inherit;
      font: inherit;
      text-decoration: underline;
      cursor: pointer;
    }
    .brows {
      font-size: 14px;
    }
    .br {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 6px 0;
      border-bottom: 1px solid var(--z-border);
    }
    .br:last-child {
      border-bottom: 0;
    }
    .br small {
      display: block;
      color: var(--z-muted);
      font-size: 12px;
    }
    .br b {
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    .br b.plain {
      font-weight: 500;
    }
    .br b.missing {
      color: var(--z-warn-text);
    }
    .br.tot {
      margin-top: 4px;
      padding-top: 9px;
      border-top: 1px solid var(--z-border);
      font-weight: 700;
    }
    .days,
    .notes {
      grid-column: 1 / -1;
    }
    .dchart {
      position: relative;
      height: 200px;
      margin: 6px 0 26px 56px;
    }
    .daxis span {
      position: absolute;
      left: -56px;
      width: 50px;
      transform: translateY(-50%);
      text-align: right;
      font-size: 11px;
      color: var(--z-muted);
    }
    .dbars {
      position: absolute;
      inset: 0;
      display: flex;
      gap: 3px;
    }
    .zero {
      position: absolute;
      left: 0;
      right: 0;
      border-top: 1px solid var(--z-border);
    }
    .dcol {
      position: relative;
      flex: 1 1 0;
    }
    .dcol i {
      position: absolute;
      left: 0;
      right: 0;
      border-radius: 2px;
    }
    i.win,
    .sw.win {
      background: var(--z-export);
    }
    i.loss,
    .sw.loss {
      background: var(--z-deliver);
    }
    i.part {
      opacity: 0.45;
    }
    i.loss.cut {
      border-bottom: 3px dashed var(--z-card);
    }
    i.win.cut {
      border-top: 3px dashed var(--z-card);
    }
    .cutlabel {
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
      white-space: nowrap;
      font-size: 11px;
      font-weight: 700;
      color: var(--z-text);
      background: var(--z-card);
      padding: 0 4px;
      border-radius: 4px;
    }
    .cutlabel.down {
      top: calc(100% + 2px);
    }
    .cutlabel.up {
      bottom: calc(100% + 2px);
    }
    .dcol:last-child .cutlabel {
      left: auto;
      right: 0;
      transform: none;
    }
    .short {
      display: none;
    }
    i.hourly {
      background-image: repeating-linear-gradient(
        135deg,
        rgba(255, 255, 255, 0.45) 0 2px,
        transparent 2px 5px
      );
    }
    .sw.hourly {
      background: var(--z-export)
        repeating-linear-gradient(
          135deg,
          rgba(255, 255, 255, 0.55) 0 2px,
          transparent 2px 4px
        );
    }
    .backfill {
      grid-column: 1 / -1;
    }
    .form {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px 16px;
    }
    .field {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 13px;
      font-weight: 600;
    }
    .field em {
      font-weight: 400;
      color: var(--z-muted);
    }
    fieldset.field {
      margin: 0;
      padding: 0;
      border: 0;
      min-width: 0;
    }
    fieldset.field legend {
      padding: 0;
      margin-bottom: 4px;
    }
    .radio {
      display: flex;
      align-items: center;
      gap: 8px;
      min-height: 32px;
      font-weight: 400;
    }
    .radio input {
      min-height: 0;
      width: 18px;
      height: 18px;
      margin: 0;
    }
    .field input {
      min-height: 40px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-bg);
      color: var(--z-text);
      font: inherit;
      font-weight: 400;
    }
    .small {
      font-size: 12px;
    }
    .buttons {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .buttons button {
      min-height: 44px;
      padding: 0 16px;
      border-radius: 10px;
      font: inherit;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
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
    button:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
    .result {
      margin: 0;
      padding: 10px 14px;
      border-radius: 10px;
      background: var(--z-good-bg);
      color: var(--z-good-text);
      font-size: 13px;
    }
    .result.bad {
      background: var(--z-bad-bg);
      color: var(--z-bad-text);
    }
    .sw.part {
      background: repeating-linear-gradient(
        45deg,
        var(--z-export) 0 2px,
        transparent 2px 4px
      );
      border: 1px solid var(--z-export);
      box-sizing: border-box;
    }
    .dticks {
      position: absolute;
      left: 0;
      right: 0;
      bottom: -20px;
      font-size: 11px;
      color: var(--z-muted);
    }
    .dticks span {
      position: absolute;
      transform: translateX(-50%);
      white-space: nowrap;
    }
    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 14px;
      font-size: 12px;
      color: var(--z-muted);
    }
    .legend span,
    dt {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .sw {
      width: 12px;
      height: 12px;
      border-radius: 3px;
      display: inline-block;
      flex: none;
    }
    .sw.solar {
      background: var(--z-solar);
    }
    .sw.trade {
      background: var(--z-charge);
    }
    dl {
      margin: 0;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    dl div {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 2px 12px;
    }
    dt {
      font-weight: 600;
      font-size: 14px;
    }
    dd {
      margin: 0;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    dl p {
      grid-column: 1 / -1;
      margin: 0;
      font-size: 13px;
      color: var(--z-muted);
      line-height: 1.45;
    }
    .facts {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 16px;
      padding-top: 10px;
      border-top: 1px solid var(--z-border);
      font-size: 13px;
      color: var(--z-muted);
    }
    .facts b {
      color: var(--z-text);
    }
    .notes ul {
      margin: 0;
      padding-left: 18px;
      font-size: 13px;
      color: var(--z-muted);
      line-height: 1.5;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .skeleton {
      height: 320px;
      border-radius: 16px;
      background: var(--z-track);
    }
    @media (max-width: 900px) {
      .layout {
        grid-template-columns: 1fr;
      }
      .bgrid {
        grid-template-columns: 1fr;
        gap: 16px;
      }
      .bbig {
        font-size: 32px;
      }

      .card {
        padding: 16px;
      }
      .amount {
        font-size: 36px;
      }
      .long {
        display: none;
      }
      .short {
        display: inline;
      }
      .row {
        grid-template-columns: 90px 1fr auto;
      }
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "zephyr-savings": ZephyrSavings;
  }
}
