"""Constants for the ZEPHYR integration."""

from __future__ import annotations

import logging
from typing import Final

DOMAIN: Final = "zephyr"
LOGGER = logging.getLogger(__package__)

SUBENTRY_SET: Final = "set"
MAX_SETS: Final = 6
"""B27 (later 6), 1-12-2026 for a tester with 6 × SolarFlow 800. Control beyond the first set: M7b."""

CONF_HOST: Final = "host"
CONF_SERIAL: Final = "serial"
CONF_SET_NAME: Final = "name"
"""Own name of a set (panel and subentry title only; not in the diagnostics, B18)."""
CONF_SET_PHASE: Final = "phase"
"""Phase of a set: L1, L2, L3, or absent (unknown). SPEC-meerdere-sets §2.1."""
PHASES: Final = ("L1", "L2", "L3")
CONF_SET_CYCLES_BEFORE: Final = "cycles_before"
"""Cycles of a set before ZEPHYR (from the app or another integration), added to the own count."""
CONF_SET_USE: Final = "use"
"""*Set gebruiken*: off = read, but no power (maintenance, a fault). Absent = on (OPDRACHT-verdeler-opties §1)."""
CONF_SET_MAX_CHARGE: Final = "max_charge"
CONF_SET_MAX_DELIVER: Final = "max_deliver"
"""Own maximum per set (W), below the device's own; absent = the device's."""
CONF_SET_MIN_SOC: Final = "min_soc"
CONF_SET_GROUP: Final = "fuse_group"
"""OPDRACHT-groepszekering-per-fase §2: the circuit (A–D) of a set; sets in one group share its fuse."""
"""Own minimum SOC per set (%, B24): only above the general one; the set counts as empty there."""
SET_NAME_MAX: Final = 30
CONF_PRODUCT: Final = "product"
CONF_NUMBER: Final = "number"
CONF_CAPACITY_OVERRIDE: Final = "capacity_override"
CONF_P1_ENTITY: Final = "p1_entity"
CONF_P1_SOURCE: Final = "p1_source"
CONF_P1_IMPORT: Final = "p1_import_entity"
CONF_P1_EXPORT: Final = "p1_export_entity"
CONF_GRID_PHASES: Final = "grid_phases"
"""Grid connection: one phase or three; the per-phase sensors only count with three (1-12)."""
GRID_PHASES_ONE: Final = "1"
GRID_PHASES_THREE: Final = "3"
CONF_P1_PHASE: Final = ("p1_l1_entity", "p1_l2_entity", "p1_l3_entity")
CONF_P1_CURRENT: Final = ("p1_l1_current_entity", "p1_l2_current_entity", "p1_l3_current_entity")
"""Current per phase (A), optional: the grid guard (OPDRACHT-max-vermogen-en-netgrens B)."""
CONF_P1_VOLTAGE: Final = ("p1_l1_voltage_entity", "p1_l2_voltage_entity", "p1_l3_voltage_entity")
"""Voltage per phase (V), optional: current = power ÷ voltage when there is no current sensor."""
CONF_MAIN_FUSE: Final = "main_fuse"
CONF_FUSE_MARGIN: Final = "fuse_margin"
CONF_MAX_GRID_IMPORT: Final = "max_grid_import"
CONF_GROUP_FUSE: Final = "group_fuse"
CONF_SWAP_KWH: Final = "swap_kwh"
CONF_ALL_SETS_ACTIVE: Final = "all_sets_active"
CONF_EQUAL_POWER: Final = "equal_power"
CONF_PREFERRED_SET: Final = "preferred_set"
CONF_MIN_POWER_DELIVER: Final = "min_power_deliver"
CONF_MIN_POWER_CHARGE: Final = "min_power_charge"
"""MEET-W9 §7: the smallest power per direction (W); absent = the model's standard."""
CONF_MIN_POWER_RESTART_MARGIN: Final = "min_power_restart_margin"
DEFAULT_MIN_POWER_RESTART_MARGIN: Final = 50
"""Optional power per phase: signed (one P1 sensor) or the import part (two P1 sensors)."""
CONF_P1_PHASE_EXPORT: Final = ("p1_l1_export_entity", "p1_l2_export_entity", "p1_l3_export_entity")
"""Optional export power per phase, only with two P1 sensors (import and export)."""
P1_SOURCE_SINGLE: Final = "single"
P1_SOURCE_PAIR: Final = "import_export"
CONF_SOLAR_FORECAST: Final = "solar_forecast_entity"
CONF_SOLAR_ENERGY: Final = "solar_energy_entities"
"""kWh production counters of inverters, summed (OPDRACHT-zonteller-meerdere; before 1.6 one string)."""
OLD_SOLAR_ENERGY: Final = "solar_energy_entity"
CONF_SOLAR_POWER: Final = "solar_power_entities"
"""Power sensors (W) of inverters the sets do not see: solar now in the panel."""
CONF_SOLAR_SHED: Final = "solar_shed_entities"
"""Of those power sensors, the ones whose panels lie on the shed; the rest lie on the roof (house picture)."""
CONF_PRICE_ENTITY: Final = "price_entity"
CONF_EXCLUDED_ENERGY: Final = "excluded_energy_entity"
CONF_VACATION_AWAY: Final = "vacation_when_away"
CONF_WORKDAY_ENTITY: Final = "workday_entity"
"""Workday binary sensor: holidays count as weekend days in the consumption profile."""
"""B42: vacation on by itself when nobody is home (zone.home = 0) for 24 h."""
"""B41: energy counter of a load the battery may not feed (the air conditioner)."""
CONF_EXCLUDED_CLIMATE: Final = "excluded_climate_entity"
CONF_EXCLUDED_MODES: Final = "excluded_hvac_modes"
CONF_EXCLUDED_AIRCOS: Final = "excluded_aircos"
CONF_WEATHER_ENTITY: Final = "weather_entity"
"""OPDRACHT-verbruikers-temperatuur: the weather entity with an hourly forecast (None: the first one)."""
"""List of the air conditioners (OPDRACHT-meerdere-aircos); airco 1 also in the two options above."""
DEFAULT_EXCLUDED_MODES: Final = ["heat"]
HVAC_MODE_CHOICES: Final = ["heat", "cool", "dry", "fan_only", "heat_cool", "auto"]
CONF_TARGET_GRID_DELIVER: Final = "target_grid_deliver"
CONF_TARGET_GRID_CHARGE: Final = "target_grid_charge"
"""Target on the grid while delivering / charging, W (+ import); OPDRACHT-doel-net-instelbaar."""
REMOVED_PRICE_WINDOW_KEYS: Final = ("expensive_hours", "reserve_soc", "min_price")
"""Options of the price window of zero-meter control, removed in 0.8.152 (migration 1.5)."""
CONF_LIVE_OFF_AFTER_RESTART: Final = "live_off_after_restart"
"""Test phase (PLAN-M4b L5): live control stays off after a restart until the user switches it on."""

SCAN_INTERVAL_IDLE: Final = 5.0
"""Seconds between reads while ZEPHYR is not actively controlling the set."""
SCAN_INTERVAL_ACTIVE: Final = 2.0
"""Seconds between reads while the controller runs."""

MANUFACTURER: Final = "Zendure"

CONF_MIN_SOC = "min_soc"
CONF_MAX_SOC = "max_soc"
CONF_MAX_CHARGE_POWER: Final = "max_charge_power"
"""W, total of all sets; empty = the sum of what the sets report (OPDRACHT-max-vermogen-en-netgrens A)."""
CONF_MAX_DELIVER_POWER: Final = "max_deliver_power"
CONF_SOLAR_START_POWER: Final = "solar_start_power"
CONF_SOLAR_START_WINDOW: Final = "solar_start_window"
CONF_SOLAR_STOP_DELAY: Final = "solar_stop_delay"
CONF_SOLAR_MIN_ON: Final = "solar_min_on"
"""Minutes in the options; seconds in ``Settings`` (OPDRACHT-zonneladen-instelbaar)."""
SOLAR_KEYS: Final = (CONF_SOLAR_START_POWER, CONF_SOLAR_START_WINDOW, CONF_SOLAR_STOP_DELAY, CONF_SOLAR_MIN_ON)

# Tariffs (B38, P4): energy tax and VAT come from the central table; the margins are the
# user's own values, €/kWh excl. VAT, empty = the table's value for the chosen supplier.
CONF_TARIFF_MARKUP_IMPORT: Final = "tariff_markup_import"
CONF_TARIFF_MARKUP_EXPORT: Final = "tariff_markup_export"
CONF_TARIFF_MARKUP_EXPORT_IN_SALDO: Final = "tariff_markup_export_in_saldo"
CONF_TARIFF_FIXED_MONTH: Final = "tariff_fixed_month"
CONF_TARIFF_ADVANCE_MONTH: Final = "tariff_advance_month"
"""Termijnbedrag (advance payment) per month, € incl. VAT; only for the bill card (OPDRACHT-energierekening)."""
CONF_TARIFF_CERTIFICATES: Final = "tariff_certificates_kwh"
"""Belgium (core 0.13): the supplier's contribution for green power and CHP certificates, €/kWh excl. VAT."""
CONF_TARIFF_SUPPLIER: Final = "tariff_supplier"
CONF_TARIFF_COUNTRY: Final = "tariff_country"
CONF_TARIFF_REGION: Final = "tariff_region"
CONF_TARIFF_GRID_AREA: Final = "tariff_grid_area"
CONF_PEAK_SHAVING: Final = "peak_shaving"
CONF_PEAK_TARGET: Final = "peak_target_kw"
CONF_PEAK_MONTH_ENTITY: Final = "peak_month_entity"
CONF_PEAK_RESERVE: Final = "peak_reserve_kwh"
"""kWh the planner keeps for peaks (empty = automatic: 2 kWh per set, at most 30 % of the usable energy)."""
"""OPDRACHT-capaciteitstarief: quarter peak shaving (Flanders), a fixed target (kW, empty = automatic)
and the meter's month peak (``1-0:1.6.0``)."""
TARIFF_COUNTRIES: Final = ("NL", "BE")
TARIFF_REGIONS: Final = ("VL", "WAL", "BRU")
TARIFF_OWN: Final = "own"
TARIFF_FIXED: Final = "fixed"
"""A fixed or variable contract with the user's own amounts (V18, core 0.9.0)."""
CONF_TARIFF_FIXED_SUPPLY: Final = "tariff_fixed_supply"
CONF_TARIFF_FIXED_SUPPLY_OFFPEAK: Final = "tariff_fixed_supply_offpeak"
CONF_TARIFF_FIXED_FEED_IN: Final = "tariff_fixed_feed_in"
CONF_TARIFF_FIXED_FEED_IN_COST: Final = "tariff_fixed_feed_in_cost"
CONF_TARIFF_OFFPEAK_FROM: Final = "tariff_offpeak_from"
"""Off-peak (dal) on weekdays from 23:00 (most) or 21:00 until 07:00; the weekend is off-peak."""
OFFPEAK_FROM: Final = ("23", "21")
"""Supplier choice: only the user's own margins (the core's ``custom``), with the table's tax and VAT."""
CONF_COST_IMPORT_COUNTERS: Final = "cost_import_counters"
CONF_COST_EXPORT_COUNTERS: Final = "cost_export_counters"

# Planner (M5, SPEC-planner §2.5)
CONF_PLAN_WEAR_COST: Final = "plan_wear_cost"
CONF_PLAN_ALLOW_EXPORT: Final = "plan_allow_export"
CONF_PLAN_LOAD_MARGIN: Final = "plan_load_margin"
CONF_PLAN_BUFFER: Final = "plan_buffer"
CONF_PLAN_BUFFER_RELEASE: Final = "plan_buffer_release"
"""Hours within which a cheap refill lets the plan deliver from the buffer (2-12); 0 = never."""
DEFAULT_PLAN_BUFFER_RELEASE: Final = 8
CONF_CALIBRATION_DAYS: Final = "calibration_days"
CONF_PRICE_FORECAST_ENTITY: Final = "price_forecast_entity"
"""Optional price forecast (the sensor of ha-jeroen-nl; OPDRACHT-prijsvoorspelling-jeroen)."""
CONF_PRICE_FORECAST_MODE: Final = "price_forecast_mode"
CONF_PRICE_FORECAST_DAYS: Final = "price_forecast_days"
CONF_PRICE_FORECAST_VALUE: Final = "price_forecast_value"
CONF_PRICE_FORECAST_ANCHOR: Final = "price_forecast_anchor"
CONF_PRICE_FORECAST_EPEX: Final = "price_forecast_epex"
CONF_PRICE_ALL_IN: Final = "price_all_in"
"""The price sensor is already all-in (VAT, energy tax, margin): ZEPHYR turns it back into the market price."""
"""Measure EpexPredictor as an extra price forecast (asks its public API every 6 h; off by default)."""
"""OPDRACHT-prijsverwachting §2.5: shift the forecast to the level of the last known prices (off: only measured)."""
CONF_PLAN_GRID_CHARGE_COST: Final = "plan_grid_charge_cost"
CONF_PLAN_CHARGE_START_COST: Final = "plan_charge_start_cost"
DEFAULT_PLAN_WEAR_COST: Final = 0.01
"""€ per kWh out of the battery (B39)."""
DEFAULT_PLAN_GRID_CHARGE_COST: Final = 0.01
DEFAULT_PLAN_CHARGE_START_COST: Final = 0.02
"""€ per start of a grid-charge block (L after no L): in the choice only (OPDRACHT-laadstart-kost).
Was fixed in the planner; the default follows the backtest."""
"""€ per kWh charged from the grid that grid charging must win (B40, BACKTEST-1 §grid charge)."""

# Negative export price: what happens to surplus solar (PLANNING 1.1/1.2).
CONF_CURTAIL_MODE: Final = "curtail_negative"
CURTAIL_OFF: Final = "curtail_off"
"""Nothing is curtailed: surplus solar is exported and pays the negative price."""
CURTAIL_EXTERNAL: Final = "curtail_external"
"""Another system limits the inverter by itself; the planner counts surplus as curtailed."""
CURTAIL_ZEPHYR: Final = "curtail_zephyr"
"""ZEPHYR blocks export: ``gridReverse`` on the sets, and the chosen switch for the inverter."""
CURTAIL_MODES: Final = (CURTAIL_OFF, CURTAIL_EXTERNAL, CURTAIL_ZEPHYR)
OLD_CURTAIL_KEYS: Final = ("curtail_switch", "curtail_number", "curtail_inverter_w")
"""Before 1.7: one switch or one limit; they became the first items of ``curtail_inverters``."""
CONF_CURTAIL_INVERTERS: Final = "curtail_inverters"
"""OPDRACHT-afknijpen-meerdere-omvormers: the inverters ZEPHYR curtails (limit, switch, export limit)."""
CONF_CURTAIL_SWITCH_OFF: Final = "curtail_switch_off"
"""ZEPHYR may switch inverters off when the regulator alone cannot stop the export (one knob)."""
CONF_CURTAIL_IN_SHADOW: Final = "curtail_in_shadow"
"""Curtail the inverter also while ZEPHYR is in shadow mode (default off: shadow writes nothing)."""

# Planned appliances (B36, SPEC-geplande-verbruikers).
SUBENTRY_APPLIANCE: Final = "appliance"
CONF_APPLIANCE_NAME: Final = "name"
CONF_APPLIANCE_KIND: Final = "kind"
CONF_APPLIANCE_POWER: Final = "power_entity"
CONF_APPLIANCE_ENERGY: Final = "energy_entity"
CONF_APPLIANCE_FROM: Final = "window_from"
CONF_APPLIANCE_PARTS: Final = "parts"
"""Parts of the day a run may lie in: morning, afternoon, evening, night (replaces from/until)."""
"""Time of day the standard window opens (HH:MM); empty = from now."""
CONF_APPLIANCE_UNTIL: Final = "window_until"
"""Time of day the run must be done (HH:MM); before the opening time = the next day."""
CONF_APPLIANCE_AFTER_WASH: Final = "after_washer"
"""Dryer: plan one run after the washing whenever the washing machine is planned."""


INSTALLATION_MODEL: Final = {"nl": "Regeling en planner"}
"""Type of the installation device per language; HA translates device names, not models (0.8.73)."""


def installation_model(language: str) -> str:
    return INSTALLATION_MODEL.get(language.split("-")[0], "Control and planner")


EVENT_APPLIANCE_START: Final = "zephyr_appliance_start"
"""B36: the start of a planned run has come (appliance, appliance_id, kind, start, finish, done_before)."""
EVENT_APPLIANCE_PLAN_CHANGED: Final = "zephyr_appliance_plan_changed"
"""OPDRACHT-zephyr-api-appliance-plan §1c: the chosen start or cost of a planned run changed, or it went away."""
