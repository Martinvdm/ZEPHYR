### Dashboard cards: prices and plan, and the sets
- Two own cards for Home Assistant dashboards, in the card picker as *ZEPHYR prices and plan* and *ZEPHYR sets* (`custom:zephyr-prices-card`, `custom:zephyr-sets-card`). Nothing extra to install.
- Prices card: the panel's chart in a compact form (tabs today/tomorrow/48 h, one line of prices, chart with the action lane, short legend). Options: title, period, tabs, price line, lane, legend, height.
- Sets card: total power, state of charge and cycles; per set the power with a bar (charging to the left, delivering to the right), the charge per battery, cycles and temperature. A click opens the panel. Options: title, total line, batteries, cycles and temperature, columns.
- The cards load only on a dashboard that uses them; every page loads just a small loader.
- `zephyr/sets` now includes the running cycle count per set (`cycles`).
