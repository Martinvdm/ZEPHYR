# Moving to ZEPHYR: old entities and what replaces them

[Nederlands](migratie-nl.md)

For users of the Zendure packages by Gielz and/or the Forecasting fork. ZEPHYR reads the sets itself and has its own entities with new names (B3). Use this table to update dashboards and automations that use the old names.

- **Per set** the name has `set_1`, `set_2`, … (the numbering of the sets in ZEPHYR).
- **Sign:** battery power **+ = charging, − = delivering**, grid **+ = import**, as in the old packages.
- What is called a *setting* below is in the ZEPHYR panel (**Settings**) and in *Settings → Devices & services → ZEPHYR → Configure*; it has no entity.
- If a ZEPHYR setting still uses a Gielz entity, ZEPHYR says so in a repair issue and names the replacement.

## Mode and control
| Old | ZEPHYR |
|---|---|
| `input_select.zendure_2400_ac_modus_selecteren` | `select.zephyr_mode` (Standby, Zero on the meter, Dynamic Forecasting, Fast charge, Fast discharge) |
| `sensor.zendure_2400_ac_modus` (state of the set) | `sensor.zephyr_set_1_status` |
| `sensor.zendure_2400_ac_vermogen_aansturing` | `sensor.zephyr_power` (same sign) |
| `sensor.zendure_2400_ac_ingesteld_oplaadvermogen`, `…_ingesteld_ontlaadvermogen` | `sensor.zephyr_set_1_setpoint` (+ charge, − deliver); total `sensor.zephyr_setpoint` |
| `sensor.p1_aansturing_vermogen` | `sensor.zephyr_grid_power` (off by default; enable it) |
| — | `switch.zephyr_control`: live control on/off (off = shadow mode, only computes) |

## Battery
| Old | ZEPHYR |
|---|---|
| `sensor.zendure_2400_ac_laadpercentage` | `sensor.zephyr_state_of_charge`; per set `sensor.zephyr_set_1_state_of_charge` |
| `sensor.zendure_2400_ac_totale_capaciteit` | `sensor.zephyr_capacity`; per set `sensor.zephyr_set_1_capacity` |
| — | `sensor.zephyr_energy_stored` (kWh in the battery) |
| `sensor.zendure_2400_ac_minimale_laadpercentage`, `…_maximale_laadpercentage` | setting *Battery and limits*; what is on the set: `sensor.zephyr_set_1_device_min_soc`, `…_device_max_soc` (diagnostic) |
| `input_number.zendure_2400_ac_max_oplaadvermogen`, `…_max_ontlaadvermogen` | setting *Battery and limits* |
| `sensor.zendure_2400_ac_vermogen_naar_huis` | `sensor.zephyr_discharge_power`; per set `sensor.zephyr_set_1_discharge_power` |
| `sensor.zendure_2400_ac_vermogen_van_huis` | `sensor.zephyr_charge_power`; per set `sensor.zephyr_set_1_charge_power` |
| `sensor.zendure_2400_ac_vermogen_pv_totaal` | `sensor.zephyr_solar_power`; per set `sensor.zephyr_set_1_solar_power` |
| `sensor.zendure_2400_ac_vermogen_offgrid_stopcontact_1` | `sensor.zephyr_set_1_offgrid_power` |
| `sensor.zendure_2400_ac_resterende_ontlaad_tijd` | `sensor.zephyr_battery_empty_at` (a time instead of a duration) |
| `sensor.zendure_2400_ac_laatste_kalibratie_dagen` | panel *Battery* and the diagnostics; setting *Calibration after days* |
| `sensor.zendure_2400_ac_efficientie_*`, `…_rte_totaal` | panel *Battery* (round-trip efficiency) |
| — | `sensor.zephyr_set_1_temperature`, `binary_sensor.zephyr_set_1_online`, `binary_sensor.zephyr_set_1_fault` |

## Energy (for the Energy dashboard)
| Old | ZEPHYR |
|---|---|
| charge and discharge counters of the Gielz package | `sensor.zephyr_energy_charged`, `sensor.zephyr_energy_discharged` (kWh, increasing); per set `sensor.zephyr_set_1_energy_charged`, `…_energy_discharged` |
| PV counter of the set | `sensor.zephyr_solar_energy`; per set `sensor.zephyr_set_1_solar_energy` |
| — | diagnostic per set (off by default): `…_dc_energy_charged`, `…_dc_energy_discharged` (battery side), `…_grid_input_energy`, `…_output_home_energy`, `…_offgrid_energy` |

Note: ZEPHYR's counters start at 0 at installation. For the days before, *Savings → Recalculate earlier days* uses the old counters.

## Planner (Forecasting fork)
| Old | ZEPHYR |
|---|---|
| `sensor.zendure_forecast_plan` (state) | `sensor.zephyr_plan_action` and `sensor.zephyr_plan_reason`; state of the plan: `sensor.zephyr_plan_state` |
| `sensor.zendure_forecast_plan` (attributes, plan per quarter) | attribute `timeline` of `sensor.zephyr_plan_action`, or the action `zephyr.get_plan` |
| `input_boolean.dynamisch_laden_loopt` | `sensor.zephyr_plan_action` = `charge` |
| `binary_sensor.forecast_dal_ontladen_geblokkeerd` | `sensor.zephyr_plan_action` = `hold` |
| `binary_sensor.hvac_ontladen_geblokkeerd`, `sensor.hvac_ontlaad_correctie` | setting *Corrections → Air conditioners not from the battery* |
| `sensor.ev_ontlaad_correctie` | none; a consumer that may not use the battery is set under *Corrections* |
| `sensor.zendure_quooker_ontlaad_correctie` | no setting needed: short peaks come briefly from the grid (step filter) and are counted apart (diagnostics) |
| `input_boolean.forecast_nieuwe_planner_terugleveren` | setting *Planner → Export from the battery* |
| `input_number.forecast_laad_marge`, `input_number.zendure_2400_ac_oplaadmarge` | setting *Planner → Margin* |
| `input_number.dynamisch_minimale_spread` | gone: the planner weighs price difference, losses and wear itself (settings *Wear*, *Grid charge threshold*) |
| `input_number.forecast_kalibratie_dagen` | setting *Calibration after days* |
| `input_text.dynamisch_nordpool_sensor`, `input_boolean.dynamisch_15_minuten` | setting *Sources → Prices* (quarter or hour prices are recognised) |
| `input_text.afwijkende_p1_sensor` | setting *Sources → Meter* (one sensor, or import and export apart) |
| `input_boolean.zendure_2400_ac_pv_export_uitgeschakeld` | setting *Planner → Curtail* (solar surplus at a negative price), automatic |
| — | `sensor.zephyr_planned_grid_charge`, `sensor.zephyr_planned_export`, `sensor.zephyr_plan_calculated_at`, `binary_sensor.zephyr_expensive_hour` |
| actions of the fork (recalculate, reset profile) | `zephyr.recalculate`, `zephyr.reset_profile` |

## Savings and costs
| Old | ZEPHYR |
|---|---|
| savings sensors of the savings package | `sensor.zephyr_savings_today`, `…_savings_month`, `…_savings_year` |
| — | `sensor.zephyr_costs_today`, `…_costs_month`, `…_costs_year` |
| — | cost log per quarter: panel *Diagnostics* → *Export cost log*, or the action `zephyr.export_costs` |

## Diagnostics
| Old | ZEPHYR |
|---|---|
| `sensor.zendure_diagnose_*`, diagnostics export script | the diagnostics download of HA (*Devices & services → ZEPHYR → ⋮ → Download diagnostics*), without serial numbers and IP addresses |

Gielz entities not listed here (price statistics, cheapest period, switches of other modes) have no replacement: ZEPHYR does not need them.
