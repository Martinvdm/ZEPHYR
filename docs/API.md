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
{"api_version": 1, "zephyr_version": "0.8.x", "features": ["get_plan", "plan_appliance", "clear_appliance", "appliance_start_event", "plan_flexible", "plan_changed_event", "grid_headroom", "register_load"]}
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
| `timeline` | per quarter: action, prices (import/export, all-in), solar, consumption, expected state of charge; `excluded` holds loads the batteries do not feed (also the flexible loads) |
| `flexible` | the flexible loads (feature `plan_flexible`): `{planned_at, loads: {<load>: {blocks, kwh, need_kwh, cost, reachable, request}}}` |
| `control` | the last `zephyr_control_state` per load (feature `register_load`): `{<load>: {state, power_w, by, at}}` |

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

### `zephyr.plan_flexible` (feature `plan_flexible`)
An amount of energy before a deadline — an EV charger, a heat-pump buffer, a boiler. ZEPHYR places
it in the cheapest quarters (solar left over counts at the export price it would not earn), within
the grid room the house leaves (main fuse, maximum import, peak target), and plans the batteries
with it: they do not feed it and do not charge above the grid limit at the same time. One request
per load; a new one replaces it. It is placed again with every plan (new prices, a new forecast)
until its deadline, and kept over a restart. A run that has started goes on to its end: a new plan
moves it only when that costs at least € 0.05 less and reaches as much, and never when
`interruptible` is false. Ask again with the kWh still needed as the load charges.

| Field | |
|---|---|
| `load` | an id of the load, chosen by the caller (required) |
| `energy_kwh` | kWh needed (required) |
| `deadline` | when it has to be there (datetime, required) |
| `max_w` | the most it may draw (W, required) |
| `min_w` | below this it does not run (W, default 0), e.g. 6 A × 230 V |
| `earliest` | not before (datetime) |
| `step_w` | power in steps of this many W above `min_w` (default 0: any power) |
| `interruptible` | default true; false: one run without a pause |
| `min_block_min` | the shortest run in minutes (default 15; fewer starts and stops) |
| `source` | `any` (default) or `solar_only` (only solar left over) |

Response:

```json
{"load": "ev", "blocks": [{"start": "2026-12-09T01:00:00+00:00", "end": "2026-12-09T02:30:00+00:00", "power_w": 7360}], "kwh": 11.0, "need_kwh": 11.0, "cost": 1.42, "reachable": true}
```

`reachable` false: not all of it fits before the deadline; the blocks hold what does. Errors:
`deadline_past`, `min_above_max`, `no_planner` (no price sensor, so no plan).

### `zephyr.clear_flexible` (feature `plan_flexible`)
`load`: removes its request.

### Event `zephyr_plan_changed` (feature `plan_changed_event`)
Fired when the blocks of a flexible load move (new prices, a new forecast, a new request), and
when it is cleared or its deadline passed. Not fired for a new plan that leaves them as they were.

```json
{"load": "ev", "blocks": [{"start": "…", "end": "…", "power_w": 7360}], "kwh": 11.0, "need_kwh": 11.0, "cost": 1.42, "reachable": true}
```

Cleared or expired: `{"load": "ev", "blocks": [], "reachable": false, "cleared": true, …}`.

### Entities per flexible load (feature `plan_changed_event`)
Created with the first request of a load; `<load>` as a slug in the entity id:

| Entity | |
|---|---|
| `sensor.zephyr_<load>_target_power` | W the plan has for it in this quarter (0: not now); attributes `blocks`, `kwh`, `need_kwh`, `reachable`, `deadline` |
| `binary_sensor.zephyr_<load>_run_now` | on while the plan has it run in this quarter |

They follow the plan at each quarter: an automation or ZEPHYR Control can switch on these alone.

### Live room on the grid (feature `grid_headroom`)
Updated with the control loop (every few seconds; a power sensor writes a new state when it changes
noticeably). **The grid comes first:** when `grid_headroom` drops to 0, a load driven by another
integration must go down within a few seconds; ZEPHYR itself lowers grid charging first.

| Entity | |
|---|---|
| `sensor.zephyr_grid_headroom` | W more that may come from the grid now, after the house and the batteries as they are: within the main fuse × margin (per phase; the busiest phase times the number of phases), the maximum import and what the peak target (capacity tariff) leaves for this quarter. Attributes: `phases_w` (per phase), `grid_w`, `battery_w`, `limits` |
| `sensor.zephyr_solar_surplus` | W of solar the house does not use now: what goes to the grid plus what the batteries charge from it (battery − grid, not below 0) |
| `binary_sensor.zephyr_negative_price` | on while the export price of this quarter is below zero; attribute `sell_price` |

### `zephyr.register_load` (feature `register_load`)
A device another integration drives becomes a **large consumer** of ZEPHYR: the house profile, the
controller (*not from the battery*) and the cost log count it, like a consumer the user adds in the
panel (Instellingen → Correcties). The user sets the device up in one place: in that integration.

| Field | |
|---|---|
| `load` | id (1–64 characters; the same id for `plan_flexible`); not `airco` |
| `kind` | `airco`, `heat_pump`, `ev`, `quooker` or `other` |
| `energy_entity` | kWh counter of the device (needed) |
| `power_entity` | optional: its power (W, kW or A) |
| `not_from_battery` | optional: the battery does not feed it; default on for `airco` and `ev`, off for the others |
| `name` | optional: name in the panel (default the id) |

Response: `{"load": "ev", "known": false, "changed": true, "reload": true}`.

- **Already known:** when the user already has a consumer with the same `energy_entity`, nothing is
  added and `known` is true: `load` in the response is **that** consumer's id; use it from then on.
- **The same again** (each start of the other integration): `changed` false, nothing happens.
- **A change** (`changed` true) reloads ZEPHYR once (a few seconds without control, the entities
  come back). Register at start-up, not on every state change.
- Fields the user sets on this consumer in the panel (floor, outdoor temperature) stay over a new
  registration. When the user removes it in the panel, the next registration adds it again.
- Errors (`ServiceValidationError`): `entity_not_found`, `bad_kind`, `load_taken` (the id is a
  consumer of the user with another counter), `meter_taken` (another registered load has the counter).

### `zephyr.unregister_load` (feature `register_load`)
`load`: removes a consumer that was registered; one the user added in the panel stays. Response
`{"load", "changed", "reload"}`.

### Event `zephyr_control_state` (feature `register_load`)
**Fired by the other integration**, when a load it drives changes state:

```json
{"load": "ev", "state": "running", "power_w": 7200, "by": "control"}
```

| Field | |
|---|---|
| `state` | `running`, `paused`, `off` or `blocked` (it may not start: door open, remote start off, car not connected) |
| `power_w` | optional, W now |
| `by` | `control` (by plan), `user` (by hand: in the integration, the app or on the device) or `other` (another integration); default `control` |

ZEPHYR keeps the last state per load: in `zephyr.get_plan` → `control`, in the diagnostics, and as
the attributes `control_state` and `control_by` on the entities of a flexible load. A start by the
user is not a fault: ZEPHYR does not fight it (the battery follows the meters as always). An event
with an unknown `state` is ignored.
