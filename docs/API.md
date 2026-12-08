# ZEPHYR API — the contract with other integrations

ZEPHYR plans: it knows the prices, the solar forecast, the batteries and the grid limits, and
plans the batteries and the appliances in one calculation. Other integrations — first of all
**ZEPHYR Control**, which starts appliances and drives an EV charger — use this contract to ask
for a plan and to follow it. The contract consists only of Home Assistant actions (services with
a response), events and entities. There is no Python API: both sides can be released on their
own, and a user's own automation can use the same contract.

## Versions

```yaml
action: zephyr.get_api
response_variable: api
```

```json
{"api_version": 1, "zephyr_version": "0.8.x", "features": ["get_plan", "plan_appliance", "clear_appliance", "appliance_start_event"]}
```

- `api_version` changes only when something is **removed** or its **meaning changes**. ZEPHYR
  then still serves the old version for a while, announced in the CHANGELOG.
- A **new field** in a response or event is not a new version: read what you know, ignore the rest.
- A new part of the contract adds a **feature**. Check `features` before using it; an older
  ZEPHYR simply does not list it.
- Without `zephyr.get_api` the ZEPHYR is older than this contract (see the CHANGELOG for the version that added it).

## Version 1

### `zephyr.get_plan` (feature `get_plan`)
The current plan. Response:

| Field | Meaning |
|---|---|
| `state` | the plan's state (`ok`, or why there is none), `null` before the first plan |
| `calculated_at` | when it was calculated (ISO 8601, UTC) |
| `summary` | the plan's figures (costs, savings, energy per direction) |
| `blocks` | the plan in blocks of the same action: `start`, `end`, `action`, power and reason |
| `timeline` | per quarter: action, prices (import/export, all-in), solar, consumption, expected state of charge |

### `zephyr.plan_appliance` (feature `plan_appliance`)
Announce runs of a planned appliance (a washer, dryer or dishwasher set up in ZEPHYR). ZEPHYR picks
the best start(s) together with the batteries.

| Field | |
|---|---|
| `appliance` | the appliance's name in ZEPHYR (required) |
| `runs` | 1–5, default 1 |
| `start_after` | not before (datetime, optional) |
| `done_before` | finished by (datetime, optional; otherwise its standard window) |
| `fixed_start` | start exactly then (datetime, optional): ZEPHYR does not choose, but counts it |

Response: `{"planned": [{"appliance", "window_start", "window_end", "fixed_start", "after", "parts", "signalled_at"}]}`.
An unknown appliance gives the error `no_appliance`.

### `zephyr.clear_appliance` (feature `clear_appliance`)
`appliance`: removes its announced runs.

### Event `zephyr_appliance_start` (feature `appliance_start_event`)
Fired at the planned start of a run — the moment to start the appliance:

```json
{"appliance": "Vaatwasser", "appliance_id": "…", "kind": "dishwasher", "start": "2026-12-08T13:15:00+00:00", "finish": "2026-12-08T15:10:00+00:00", "done_before": "2026-12-08T17:00:00+00:00"}
```

The same moment turns `binary_sensor.<appliance>_start_now` on (for the blueprint
*ZEPHYR – start an appliance at the planned time*, which stays for users without ZEPHYR Control).

## Planned (not yet in version 1)
These become new features of version 1 when they are built (SPEC-zephyr-control §4):

| Feature | What |
|---|---|
| `plan_flexible` | `zephyr.plan_flexible` / `clear_flexible`: an amount of energy before a deadline, with min/max power (EV charger, heat-pump buffer, boiler), planned with the batteries |
| `plan_changed_event` | event `zephyr_plan_changed` when the blocks of a flexible load move |
| `grid_headroom` | `sensor.zephyr_grid_headroom` and `sensor.zephyr_solar_surplus`, live |
| `register_load` | `zephyr.register_load` and the event `zephyr_control_state` |
