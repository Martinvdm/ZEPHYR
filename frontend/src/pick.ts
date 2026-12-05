import { LitElement, css, html, nothing, type TemplateResult } from "lit";
import { property, state } from "lit/decorators.js";
import { element } from "./define";

/** One choice in a pick list. */
export interface PickOption {
  value: string;
  label: string;
  /** Grey text on the right (e.g. "dynamisch"). */
  meta?: string;
  /** Shown in the top group (the best-known suppliers). */
  popular?: boolean;
}

/** Filter by a query: every word must occur in the label (case and accents ignored). */
export function filterOptions(
  options: PickOption[],
  query: string,
): PickOption[] {
  const fold = (s: string) =>
    s
      .normalize("NFD")
      .replace(/\p{Diacritic}/gu, "")
      .toLowerCase();
  const words = fold(query).split(/\s+/).filter(Boolean);
  if (!words.length) return options;
  return options.filter((o) => words.every((w) => fold(o.label).includes(w)));
}

/**
 * The list as shown: without a query first the popular ones, then all A–Z; with a query only the
 * hits, A–Z. `pinned` (e.g. own tariffs) always stays on top.
 */
export function pickGroups(
  options: PickOption[],
  query: string,
  pinned: string[] = [],
): { title: "pinned" | "popular" | "all" | "hits"; options: PickOption[] }[] {
  const top = options.filter((o) => pinned.includes(o.value));
  const rest = options.filter((o) => !pinned.includes(o.value));
  if (query.trim()) {
    const hits = filterOptions([...top, ...rest], query);
    return hits.length ? [{ title: "hits", options: hits }] : [];
  }
  const popular = rest.filter((o) => o.popular);
  const out: ReturnType<typeof pickGroups> = [];
  if (top.length) out.push({ title: "pinned", options: top });
  if (popular.length) out.push({ title: "popular", options: popular });
  out.push({ title: "all", options: rest });
  return out;
}

/**
 * A search field with a list (OPDRACHT-tarieven-land-netgebied): click for the whole list, type to
 * filter, arrows and Enter to choose. Fires `pick` with the value.
 */
@element("zephyr-pick")
export class ZephyrPick extends LitElement {
  @property({ attribute: false }) options: PickOption[] = [];
  @property({ attribute: false }) pinned: string[] = [];
  @property() value: string | null = null;
  @property() placeholder = "";
  @property({ attribute: false }) titles: Record<string, string> = {};
  @property({ type: Boolean }) disabled = false;
  @property() label = "";
  @state() private open = false;
  @state() private query = "";
  @state() private active = 0;

  private flat(): PickOption[] {
    return pickGroups(this.options, this.query, this.pinned).flatMap(
      (g) => g.options,
    );
  }

  private choose(o: PickOption | undefined): void {
    if (!o) return;
    this.open = false;
    this.query = "";
    if (o.value !== this.value)
      this.dispatchEvent(new CustomEvent("pick", { detail: o.value }));
  }

  private onKey(e: KeyboardEvent): void {
    const list = this.flat();
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!this.open) {
        this.open = true;
        return;
      }
      const step = e.key === "ArrowDown" ? 1 : -1;
      this.active = Math.max(0, Math.min(list.length - 1, this.active + step));
      this.updateComplete.then(() =>
        this.renderRoot
          .querySelector(".o.hl")
          ?.scrollIntoView({ block: "nearest" }),
      );
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (this.open) this.choose(list[this.active]);
      else this.open = true;
    } else if (e.key === "Escape") {
      this.open = false;
      this.query = "";
    }
  }

  override render(): TemplateResult {
    const current = this.options.find((o) => o.value === this.value);
    const groups = this.open
      ? pickGroups(this.options, this.query, this.pinned)
      : [];
    let i = 0;
    return html`<div class="box">
        <input
          type="text"
          role="combobox"
          aria-expanded=${this.open ? "true" : "false"}
          aria-label=${this.label}
          .value=${this.open ? this.query : (current?.label ?? "")}
          placeholder=${this.open ? (current?.label ?? this.placeholder) : this.placeholder}
          ?disabled=${this.disabled}
          @focus=${() => {
            this.open = true;
            this.active = 0;
          }}
          @click=${() => (this.open = true)}
          @input=${(e: Event) => {
            this.query = (e.target as HTMLInputElement).value;
            this.open = true;
            this.active = 0;
          }}
          @keydown=${(e: KeyboardEvent) => this.onKey(e)}
          @blur=${() => setTimeout(() => (this.open = false), 150)}
        />
        <span class="arrow" aria-hidden="true">▾</span>
      </div>
      ${
        this.open
          ? html`<div class="dd" role="listbox">
              ${
                groups.length
                  ? groups.map(
                      (g) =>
                        html`${
                          this.titles[g.title]
                            ? html`<div class="g">
                                ${this.titles[g.title].replace("{n}", String(g.options.length))}
                              </div>`
                            : nothing
                        }
                        ${g.options.map((o) => {
                          const n = i++;
                          return html`<div
                            class=${n === this.active ? "o hl" : "o"}
                            role="option"
                            aria-selected=${o.value === this.value ? "true" : "false"}
                            @mousedown=${(e: Event) => {
                              e.preventDefault();
                              this.choose(o);
                            }}
                            @mouseenter=${() => (this.active = n)}
                          >
                            <span>${o.label}</span
                            >${o.meta ? html`<small>${o.meta}</small>` : nothing}
                          </div>`;
                        })}`,
                    )
                  : html`<div class="none">${this.titles.none ?? "–"}</div>`
              }
            </div>`
          : nothing
      }`;
  }

  static override styles = css`
    :host {
      display: block;
      position: relative;
      min-width: 260px;
      font-size: 14px;
    }
    .box {
      position: relative;
    }
    input {
      box-sizing: border-box;
      width: 100%;
      font: inherit;
      color: var(--z-text, inherit);
      background: var(--z-input-bg, rgba(0, 0, 0, 0.25));
      border: 1px solid var(--z-border, rgba(255, 255, 255, 0.12));
      border-radius: 8px;
      padding: 8px 30px 8px 10px;
    }
    input:focus {
      outline: none;
      border-color: var(--z-accent, #5b7fb3);
    }
    .arrow {
      position: absolute;
      right: 10px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--z-muted, #8b948f);
      pointer-events: none;
      font-size: 11px;
    }
    .dd {
      position: absolute;
      z-index: 20;
      left: 0;
      right: 0;
      margin-top: 4px;
      max-height: 320px;
      overflow-y: auto;
      background: var(--z-card, #1a1e1c);
      border: 1px solid var(--z-border, rgba(255, 255, 255, 0.12));
      border-radius: 8px;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    .g {
      padding: 8px 10px 2px;
      font-size: 10.5px;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--z-muted, #8b948f);
    }
    .o {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 5px 10px;
      font-size: 13.5px;
      cursor: pointer;
    }
    .o.hl {
      background: rgba(91, 127, 179, 0.22);
    }
    .o[aria-selected="true"] span {
      font-weight: 600;
    }
    .o small {
      color: var(--z-muted, #8b948f);
      white-space: nowrap;
    }
    .none {
      padding: 8px 10px;
      color: var(--z-muted, #8b948f);
    }
  `;
}
