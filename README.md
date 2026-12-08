<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.png">
    <img src="docs/logo.png" alt="ZEPHYR" width="280">
  </picture>
</p>

# ZEPHYR

*Zendure Energy Planning, Home Yield & Regulation*  
**Forecasting Tomorrow. Planning Today.**

[Nederlands](README.nl.md)

**ZEPHYR** is a Home Assistant integration (HACS) for Zendure home batteries. It talks to your Zendure set directly on your own network (the local zenSDK API, no cloud), keeps your grid meter at zero, and plans per quarter hour when the battery should charge, hold or deliver, based on dynamic energy prices, the solar forecast and what your house usually uses.

![The Plan screen: prices and the battery plan for today and tomorrow](docs/plan-en.webp)

*The Plan screen (example data): what the battery does now, the prices for today and tomorrow, the planned charge level, and in plain language why this is the plan. Here ZEPHYR delivers to the house through the expensive evening, charges from the grid in the cheapest quarters of the night, and covers the morning and evening peaks of the next day.*

> **Status: in development.** ZEPHYR works and is being tested on real installations, but is not finished. Expect changes. See the [CHANGELOG](CHANGELOG.md) for what changed.

## What it does

**Controls the battery**
- **Zero on the meter:** follows your P1 meter and lets the battery charge with surplus solar and deliver what the house uses, so as little as possible goes to or comes from the grid.
- **Dynamic Forecasting:** the same control, steered by a plan. ZEPHYR decides per quarter hour whether to charge (from solar or from the grid), hold the charge for later, or deliver.
- Also **Standby**, **Fast charge** and **Fast discharge**.
- **Shadow mode:** ZEPHYR can first run alongside your current system and only calculate what it would do, without controlling the battery. Live control is one switch.
- **Safety first:** when in doubt (no meter data, set offline, another system controlling the set) ZEPHYR goes to 0 W. When Home Assistant stops, the battery goes to 0 W first.

**Plans ahead**
- Uses the day-ahead prices (Nord Pool) for today and, once known, tomorrow; optionally a price forecast for the days after.
- Uses your solar forecast (Solcast or the forecast of the Energy dashboard).
- Learns your household consumption per quarter hour, for workdays, weekends and holidays.
- Charges from the grid only when that is cheaper than waiting, including round-trip losses and battery wear.
- Takes into account loads you don't want to run on the battery (such as heating with an air conditioner), appliances you plan (washing machine, dryer, dishwasher), a vacation mode, and negative export prices (it can limit your solar inverter then).
- Can start a planned appliance at the advised time: ZEPHYR turns on *Start now* (`binary_sensor.zephyr_<appliance>_start_now`) and the [start-appliance blueprint](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fcardinal808%2FZEPHYR%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fzephyr%2Fstart_appliance.yaml) starts it via Home Connect, Miele or a smart plug.

**Shows and explains**
- Its own panel in the Home Assistant sidebar: **Plan**, **Power** (live power flows through your house), **Battery** (state of charge, cells, what the battery did per day), **Savings**, **Settings** and **Diagnostics**. Dutch and English, light and dark.
- Keeps a cost log per quarter hour: what you paid, and what you would have paid without battery or without solar.
- Keeps its own energy counters for the battery, with gaps detected and filled.

## Installation
1. In HACS: *Custom repositories* → add `https://github.com/cardinal808/ZEPHYR` as type *Integration*, then install **ZEPHYR**.
2. Restart Home Assistant.
3. Your set is usually found automatically (*Settings → Devices & services*). Otherwise add **ZEPHYR** and enter the IP address of the set.
4. Open the **ZEPHYR** panel in the sidebar → *Settings* and choose your P1 meter, price source and solar forecast (suggestions are shown). ZEPHYR starts in shadow mode.

Requirements: HEMS turned off in the Zendure app; Home Assistant 2026.1 or newer.

**Beta versions:** new versions may first come out as a pre-release. To get them, open ZEPHYR in HACS → ⋮ → *Redownload*, and turn on *Show beta versions*. Without that you get only the versions marked stable.

Moving from the Gielz packages or the Forecasting fork: [old entities and what replaces them](docs/migration-en.md).

## Supported sets and batteries
ZEPHYR recognises a set by the `product` field of its local zenSDK report and a battery by the start of its serial number.

| Set | Status |
|---|---|
| SolarFlow 2400 Pro | **Tested**, live |
| SolarFlow 2400 AC+ | **Tested**, live (also on firmware 2.1.0) |
| SolarFlow 2400 AC | **Tested**, live (one user, four AB3000X) |
| SolarFlow 800 Plus | **Tested**, live (three sets with an AB2000L each) |
| SolarFlow 1600 AC+ | **In use** in shadow mode (one user, two AB2000L, next to an 800 Plus) |
| SolarFlow 800, 800 Pro, 4000 (Mix) AC+ | In the tables, not tested yet |
| SolarFlow 800 AC+, 800 Pro 2, 3000 Mix AC+, 4000 Mix Pro | Local API expected, not in the tables yet: reading works, enter the capacity yourself |
| SolarFlow Hub 1200/2000, Hyper 2000, Ace 1500, AIO 2400, SuperBase | **Not supported** (no local zenSDK API) |

| Battery | Status |
|---|---|
| AB2000L, AB3000L, AB3000X, built-in batteries of the 2400 Pro, 2400 AC+ and 800 Plus | **Tested** |
| AB1000, AB1000S, AB2000, AB2000S, AB2000X; built-in batteries of the 800 Pro, 1600 AC+ and 4000 AC+; the AIO 2400 battery as a pack on a SolarFlow | In the tables, not tested yet |
| AB3000S, Satellite Battery B6400 | Not in the tables yet |

- **More than one set:** up to six sets in one installation, in shadow mode and live. ZEPHYR spreads the power over the sets (a preferred set first, if you choose one), within the group fuse per phase.
- **Your model or battery not in the list, or not tested?** A diagnostics download (Home Assistant → ZEPHYR → ⋮ → *Download diagnostics*) is all we need to add it; serial numbers are left out of it.
- Battery not recognised? Home Assistant shows a repair notice. Enter the capacity via ZEPHYR → the set → *Reconfigure*, and please open an issue with the line from the notice.

## Recorder

ZEPHYR keeps its own history (consumption profile, cost log, counters) in its own storage; it does not read its entities back from the recorder. What the recorder stores is only for your graphs.

- **Worth keeping:** the energy counters (`sensor.zephyr_energy_*`, `sensor.zephyr_set_*_energy_*`), costs and savings, state of charge, `sensor.zephyr_power` and the plan sensors.
- **Off by default:** `sensor.zephyr_grid_power` (a copy of your own P1 sensor), charge and discharge power (`power` has both: + charging, − delivering), Wi-Fi signal, and with one set the power and setpoint per set (the same as the totals).
- **Written sparingly:** power sensors write a new value on a change of at least 10 W and 2 %, a change of sign or 0, or after 10 s; the reason only when the decision changes (its text is an attribute that is not recorded); the 24-hour counters at most every 5 minutes.

Leave out what you do not need, for example:

```yaml
recorder:
  exclude:
    entities:
      - sensor.zephyr_reason
      - sensor.zephyr_setpoint
    entity_globs:
      - sensor.zephyr_set_*_write_count
      - sensor.zephyr_set_*_switch_count
      - sensor.zephyr_set_*_rssi
```

Do not exclude the energy counters: without the recorder their long-term statistics, and the Energy dashboard, stop.

## Origin
ZEPHYR is a new implementation. It contains no code or text from other Zendure integrations or packages. Where other projects were consulted, only their behaviour was compared, after our own specification was written.

## License
MIT, see [LICENSE](LICENSE).
