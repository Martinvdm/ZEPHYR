// The edit dialog of a set (OPDRACHT-ui-sets-naam-fase §2): name, phase and what helps to recognise it.
// Shared by Accu and Instellingen → Accu en grenzen.
import {
  LitElement,
  css,
  html,
  nothing,
  type PropertyValues,
  type TemplateResult,
} from "lit";
import { property, state } from "lit/decorators.js";

import { element } from "./define";
import { signedWatts } from "./format";
import { t, type Lang } from "./i18n";
import { setLabel, type FuseGroupName, type Phase, type SetInfo } from "./sets";

@element("zephyr-set-edit")
export class ZephyrSetEdit extends LitElement {
  @property({ attribute: false }) set?: SetInfo;
  @property({ attribute: false }) uiLang: Lang = "en";
  @property() locale = "en";
  @property({ attribute: false }) save?: (
    sets: {
      id: string;
      name: string | null;
      phase: Phase | null;
      group?: FuseGroupName | null;
      cycles_before?: number | null;
    }[],
  ) => Promise<void>;
  /** Reload the sets; every 3 s while open, for the live power. */
  @property({ attribute: false }) reload?: () => Promise<void>;
  @state() private draftName = "";
  @state() private draftPhase: Phase | null = null;
  /** OPDRACHT-groepszekering-per-fase §2: the circuit; null = by its phase. */
  @state() private draftGroup: FuseGroupName | null = null;
  @state() private draftCycles = "";
  @state() private busy = false;
  @state() private editError: string | null = null;
  @state() private copied = false;
  private forId: string | null = null;
  private liveTimer: number | undefined;

  override connectedCallback(): void {
    super.connectedCallback();
    window.clearInterval(this.liveTimer);
    this.liveTimer = window.setInterval(() => void this.reload?.(), 3000);
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearInterval(this.liveTimer);
  }

  protected override willUpdate(changed: PropertyValues<this>): void {
    // Fill the form once per set; a reload of the same set keeps what is typed.
    if (changed.has("set") && this.set && this.set.id !== this.forId) {
      this.forId = this.set.id;
      this.draftName = this.set.name ?? "";
      this.draftPhase = this.set.phase ?? null;
      this.draftGroup = this.set.group ?? null;
      this.draftCycles =
        this.set.cycles_before == null
          ? ""
          : String(this.set.cycles_before).replace(
              ".",
              this.locale.startsWith("nl") ? "," : ".",
            );
      this.editError = null;
      this.copied = false;
    }
  }

  protected override firstUpdated(): void {
    this.renderRoot.querySelector<HTMLInputElement>("#se-name")?.focus();
  }

  private tr(
    key: string,
    params: Record<string, string | number> = {},
  ): string {
    return t(this.uiLang, key, params);
  }

  private close(): void {
    this.dispatchEvent(new CustomEvent("close"));
  }

  /** The typed cycles as a number; null when empty, NaN when not a number in range. */
  private cyclesValue(): number | null {
    const raw = this.draftCycles.trim().replace(",", ".");
    if (!raw) return null;
    const v = Number(raw);
    return Number.isFinite(v) && v >= 0 && v <= 100_000 ? v : NaN;
  }

  private async saveEdit(): Promise<void> {
    if (!this.set || !this.save) return;
    const cycles = this.cyclesValue();
    if (Number.isNaN(cycles)) return;
    this.busy = true;
    this.editError = null;
    try {
      await this.save([
        {
          id: this.set.id,
          name: this.draftName.trim() || null,
          phase: this.draftPhase,
          group: this.draftGroup,
          ...("cycles_before" in this.set ? { cycles_before: cycles } : {}),
        },
      ]);
      await this.reload?.();
      this.close();
    } catch (err) {
      this.editError = (err as { message?: string })?.message ?? String(err);
    } finally {
      this.busy = false;
    }
  }

  /** Edit dialog: name, phase and what helps to recognise the set (OPDRACHT-ui-sets-naam-fase §2). */
  protected override render(): TemplateResult {
    const s = this.set;
    if (!s) return html``;
    const label = setLabel(s, this.uiLang);
    return html`<div
      class="overlay"
      @click=${(e: Event) => {
        if (e.target === e.currentTarget && !this.busy) this.close();
      }}
      @keydown=${(e: KeyboardEvent) => {
        if (e.key === "Escape" && !this.busy) this.close();
      }}
    >
      <div
        class="dialog card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="se-title"
      >
        <div class="head">
          <h2 id="se-title">${this.tr("sets.edit_title", { name: label })}</h2>
          <button
            type="button"
            class="x"
            aria-label=${this.tr("sets.close")}
            @click=${() => this.close()}
          >
            ×
          </button>
        </div>
        <div class="form">
          <label for="se-name">${this.tr("sets.name")}</label>
          <div class="namebox">
            <input
              id="se-name"
              type="text"
              maxlength="30"
              placeholder=${this.tr("sets.set", { n: s.number })}
              .value=${this.draftName}
              ?disabled=${this.busy}
              @input=${(e: Event) => (this.draftName = (e.target as HTMLInputElement).value)}
            />
            <span class="count">${this.draftName.length}/30</span>
          </div>
          <span class="lab">${this.tr("sets.phase")}</span>
          <div class="seg" role="group" aria-label=${this.tr("sets.phase")}>
            ${(["L1", "L2", "L3", null] as (Phase | null)[]).map(
              (p) =>
                html`<button
                  type="button"
                  class=${this.draftPhase === p ? "on" : ""}
                  aria-pressed=${this.draftPhase === p ? "true" : "false"}
                  ?disabled=${this.busy}
                  @click=${() => (this.draftPhase = p)}
                >
                  ${p ?? this.tr("sets.phase_dont_know")}
                </button>`,
            )}
          </div>
          <span class="lab">${this.tr("sets.group")}</span>
          <div>
            <div class="seg" role="group" aria-label=${this.tr("sets.group")}>
              ${([null, "A", "B", "C", "D"] as (FuseGroupName | null)[]).map(
                (g) =>
                  html`<button
                    type="button"
                    class=${this.draftGroup === g ? "on" : ""}
                    aria-pressed=${this.draftGroup === g ? "true" : "false"}
                    ?disabled=${this.busy}
                    @click=${() => (this.draftGroup = g)}
                  >
                    ${g ?? this.tr("sets.group_by_phase")}
                  </button>`,
              )}
            </div>
            <p class="hint">
              ${this.tr(this.draftGroup ? "sets.group_hint_own" : "sets.group_hint_phase", { group: this.draftGroup ?? "" })}
            </p>
          </div>
          ${
            "cycles_before" in s
              ? html`<label for="se-cycles"
                    >${this.tr("sets.cycles_before")}</label
                  >
                  <div>
                    <div class="namebox cycles">
                      <input
                        id="se-cycles"
                        type="text"
                        inputmode="decimal"
                        placeholder="0"
                        .value=${this.draftCycles}
                        ?disabled=${this.busy}
                        aria-describedby="se-cycles-help"
                        @input=${(e: Event) =>
                          (this.draftCycles = (
                            e.target as HTMLInputElement
                          ).value)}
                      />
                    </div>
                    ${
                      Number.isNaN(this.cyclesValue())
                        ? html`<p class="cyhelp err" role="alert">
                            ${this.tr("sets.cycles_before_bad")}
                          </p>`
                        : html`<p class="cyhelp muted" id="se-cycles-help">
                            ${this.tr("sets.cycles_before_help")}
                          </p>`
                    }
                  </div>`
              : nothing
          }
        </div>
        <div class="ident">
          <h3>${this.tr("sets.recognise")}</h3>
          <dl>
            <dt>${this.tr("sets.model")}</dt>
            <dd>
              ${s.model}${s.packs.length ? ` · ${this.tr(s.packs.length === 1 ? "sets.packs_1" : "sets.packs_n", { n: s.packs.length })}` : ""}
            </dd>
            <dt>${this.tr("sets.serial")}</dt>
            <dd>
              <span class="mono">${s.serial ?? "–"}</span>
              ${
                s.serial
                  ? html`<button
                      type="button"
                      class="small ghost"
                      @click=${async () => {
                        try {
                          await navigator.clipboard.writeText(s.serial ?? "");
                          this.copied = true;
                        } catch {
                          this.copied = false;
                        }
                      }}
                    >
                      ${this.tr(this.copied ? "sets.copied" : "sets.copy")}
                    </button>`
                  : nothing
              }
            </dd>
            <dt>${this.tr("sets.ip")}</dt>
            <dd class="mono">${s.host ?? "–"}</dd>
            <dt>${this.tr("sets.power_now")}</dt>
            <dd>
              <b
                >${s.power_w === null ? "–" : signedWatts(s.power_w, this.locale)}</b
              >
              <span class="live"><i></i>${this.tr("sets.live")}</span>
            </dd>
          </dl>
          <p class="muted small">${this.tr("sets.recognise_help")}</p>
        </div>
        ${this.editError ? html`<p class="err" role="alert">${this.editError}</p>` : nothing}
        <div class="actions">
          <button
            type="button"
            class="ghost"
            ?disabled=${this.busy}
            @click=${() => this.close()}
          >
            ${this.tr("sets.cancel")}
          </button>
          <button
            type="button"
            class="primary"
            ?disabled=${this.busy || Number.isNaN(this.cyclesValue())}
            @click=${() => void this.saveEdit()}
          >
            ${this.tr("sets.save")}
          </button>
        </div>
      </div>
    </div>`;
  }

  static override styles = css`
    .hint {
      margin: 4px 0 0;
      color: var(--z-muted);
      font-size: 12.5px;
    }
    :host {
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .card {
      padding: 20px 24px;
      border: 1px solid var(--z-border);
      border-radius: 16px;
      background: var(--z-card);
    }
    .head {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px 12px;
    }
    h2 {
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    .muted {
      color: var(--z-muted);
      font-size: 13px;
    }
    .small {
      font-size: 12px;
    }
    .overlay {
      position: fixed;
      inset: 0;
      z-index: 10;
      display: grid;
      place-items: center;
      padding: 16px;
      background: rgb(0 0 0 / 55%);
    }
    .dialog {
      width: min(560px, 100%);
      max-height: calc(100vh - 32px);
      overflow: auto;
    }
    .dialog h2 {
      margin: 0;
    }
    .dialog .x {
      border: 0;
      background: none;
      color: var(--z-muted);
      font-size: 22px;
      cursor: pointer;
    }
    .form,
    .ident dl {
      display: grid;
      grid-template-columns: 140px 1fr;
      gap: 12px 14px;
      align-items: center;
      margin: 16px 0 0;
      font-size: 13px;
    }
    .form label,
    .form .lab,
    .ident dt {
      color: var(--z-muted);
    }
    .ident dd {
      margin: 0;
    }
    .namebox {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-card);
    }
    .namebox input {
      flex: 1;
      min-width: 0;
      padding: 9px 0;
      border: 0;
      background: none;
      color: var(--z-text);
      font: inherit;
      outline: none;
    }
    .namebox:focus-within {
      border-color: var(--z-charge);
    }
    .toplab {
      align-self: start;
      padding-top: 9px;
    }
    .namebox.cycles {
      width: 120px;
    }
    .cyhelp {
      margin: 6px 0 0;
      font-size: 13px;
    }
    .cyhelp.err {
      color: var(--z-warn-text);
    }
    .count {
      color: var(--z-muted);
      font-size: 12px;
    }
    .seg {
      display: inline-flex;
      flex-wrap: wrap;
      width: fit-content;
      padding: 3px;
      border-radius: 999px;
      background: var(--z-track);
    }
    .seg button {
      min-height: 30px;
      padding: 0 14px;
      border: 0;
      border-radius: 999px;
      background: none;
      color: var(--z-text);
      font: inherit;
      cursor: pointer;
    }
    .seg button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .ident {
      margin-top: 16px;
      padding-top: 12px;
      border-top: 1px solid var(--z-border);
    }
    .ident h3 {
      margin: 0;
      color: var(--z-muted);
      font-size: 12px;
      letter-spacing: 0.05em;
      text-transform: uppercase;
    }
    .ident dl {
      gap: 8px 14px;
      margin-top: 8px;
    }
    .mono {
      font-family: ui-monospace, monospace;
    }
    .live {
      margin-left: 8px;
      color: var(--z-muted);
      font-size: 12px;
    }
    .live i {
      display: inline-block;
      width: 7px;
      height: 7px;
      margin-right: 5px;
      border-radius: 50%;
      background: var(--z-export);
    }
    .actions {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      margin-top: 16px;
    }
    .actions button,
    .ident button {
      min-height: 36px;
      padding: 0 14px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: none;
      color: var(--z-text);
      font: inherit;
      cursor: pointer;
    }
    .ident button.small {
      min-height: 26px;
      margin-left: 6px;
      padding: 0 8px;
      font-size: 12px;
    }
    .actions button.primary {
      border-color: var(--z-text);
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .err {
      color: var(--z-warn-text);
      font-size: 13px;
    }
    @media (max-width: 520px) {
      .form,
      .ident dl {
        grid-template-columns: 1fr;
        gap: 4px;
      }
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "zephyr-set-edit": ZephyrSetEdit;
  }
}
