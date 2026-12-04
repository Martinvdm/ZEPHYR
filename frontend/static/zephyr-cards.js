// ZEPHYR dashboard cards: zephyr-prices-card and zephyr-sets-card.
// HA loads this small file on every page. The cards themselves (zephyr-cards-impl.js)
// load only when a dashboard uses one, so other pages stay light.
(() => {
  const IMPL = new URL("./zephyr-cards-impl.js" + new URL(import.meta.url).search, import.meta.url).href;
  let loading;
  const load = () => (loading ??= import(IMPL));

  const nl = (navigator.language || "").toLowerCase().startsWith("nl");
  const CARDS = [
    {
      type: "zephyr-prices-card",
      name: nl ? "ZEPHYR prijzen en plan" : "ZEPHYR prices and plan",
      description: nl
        ? "Prijzen, plan en accu-lading, zoals in het ZEPHYR-paneel."
        : "Prices, plan and battery charge, as in the ZEPHYR panel.",
      stub: { period: "today" },
      size: 6,
    },
    {
      type: "zephyr-sets-card",
      name: nl ? "ZEPHYR sets" : "ZEPHYR sets",
      description: nl
        ? "Vermogen, lading per accu en cycli per set."
        : "Power, charge per battery and cycles per set.",
      stub: {},
      size: 5,
    },
  ];

  /** A light element that HA can create right away; the real body comes from the impl module. */
  const shell = (body, size) =>
    class extends HTMLElement {
      setConfig(config) {
        if (!config) throw new Error("Invalid configuration");
        this._config = config;
        if (this._body) this._body.config = config;
      }
      set hass(hass) {
        this._hass = hass;
        if (this._body) this._body.hass = hass;
      }
      getCardSize() {
        return size;
      }
      getGridOptions() {
        return { columns: 12, min_columns: 6 };
      }
      connectedCallback() {
        if (this._body) return;
        load().then(() => {
          if (this._body) return;
          this._body = document.createElement(body);
          this._body.config = this._config;
          this._body.hass = this._hass;
          this.appendChild(this._body);
        });
      }
    };

  const editorShell = (body) =>
    class extends HTMLElement {
      setConfig(config) {
        this._config = config;
        if (this._body) this._body.config = config;
      }
      set hass(hass) {
        this._hass = hass;
        if (this._body) this._body.hass = hass;
      }
      connectedCallback() {
        if (this._body) return;
        load().then(() => {
          if (this._body) return;
          this._body = document.createElement(body);
          this._body.config = this._config;
          this._body.hass = this._hass;
          this.appendChild(this._body);
        });
      }
    };

  window.customCards = window.customCards || [];
  for (const c of CARDS) {
    if (customElements.get(c.type)) continue;
    const Card = shell(`${c.type}-body`, c.size);
    Card.getConfigElement = () => document.createElement(`${c.type}-editor`);
    Card.getStubConfig = () => ({ ...c.stub });
    customElements.define(c.type, Card);
    customElements.define(`${c.type}-editor`, editorShell(`${c.type}-editor-body`));
    window.customCards.push({
      type: c.type,
      name: c.name,
      description: c.description,
      preview: true,
      documentationURL: "https://github.com/cardinal808/ZEPHYR",
    });
  }
})();
