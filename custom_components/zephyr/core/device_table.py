"""Known Zendure models and battery packs.

Sources: product specifications of Zendure, the official Zendure integration
(Zendure/Zendure-HA, MIT licence; facts only) and our own measurements
(MEET-zensdk). Packs are recognised by their serial number; `packType` is
only needed to tell the 8 kWh pack of a SolarFlow 4000 from an AB1000S.
Unknown packs need a capacity from the user.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from .models import SetReport


@dataclass(frozen=True, slots=True)
class ModelInfo:
    """Limits of one model of set."""

    product: str
    name: str
    max_charge_power: int
    max_deliver_power: int
    charge_temperature: tuple[float, float]
    """Allowed charging temperature range in °C."""
    deliver_temperature: tuple[float, float]
    """Allowed discharging temperature range in °C."""
    startup_s: float | None = None
    """Measured time from a power command to power (s); None = not measured, the setting's value."""
    cold_startup_s: float | None = None
    """The same from 0 W (standby or idle); None = ``startup_s``."""
    min_power: tuple[int, int] | None = None
    """MEET-W9 §7/§8: the standard smallest power (deliver, charge) in W; None = not measured (100 W)."""
    min_floor: tuple[int, int] | None = None
    """Below this (deliver, charge) the set did not reach the power stably; None = 20 W."""


@dataclass(frozen=True, slots=True)
class PackInfo:
    """Capacity of one kind of pack."""

    name: str
    capacity_kwh: float


# Temperature limits: the LiFePO4 ranges of the SolarFlow 2400 Pro, assumed for
# the other models too until their own values are known.
_CHARGE_T: Final = (0.0, 55.0)
_DELIVER_T: Final = (-20.0, 55.0)


def _key(product: str) -> str:
    """Product name as a lookup key: lower case, without spaces, dashes and underscores.

    Firmware and apps spell names differently ("solarFlow800Plus", "SolarFlow800 Plus",
    "SolarFlow-800-Plus"); they are the same model.
    """
    return "".join(ch for ch in product.lower() if ch not in " -_")


def _model(
    product: str,
    name: str,
    charge: int,
    deliver: int,
    startup_s: float | None = None,
    cold_startup_s: float | None = None,
    min_power: tuple[int, int] | None = None,
    min_floor: tuple[int, int] | None = None,
) -> ModelInfo:
    return ModelInfo(product, name, charge, deliver, _CHARGE_T, _DELIVER_T, startup_s, cold_startup_s, min_power, min_floor)


# Models with the local zenSDK API. Keys are the `product` of the report in
# lower case. Power: product specifications and the official Zendure
# integration (Zendure/Zendure-HA, MIT); the set's own chargeMaxLimit and
# inverseMaxPower in the report always win when ZEPHYR controls it.
MODELS: Final[dict[str, ModelInfo]] = {
    _key(m.product): m
    for m in (
        _model("solarFlow800", "SolarFlow 800", 1000, 800),
        # Start times (REF-zendure-catalogus §1a): 800 Plus 2.5-6 s, median ~4.7 s (a tester, 30
        # starts, 2-12); 2400 Pro 9-11 s from 0 W with the relay open (M4b week).
        # Cold: 16.9-18.1 s measured live from 0 W (3 sets, 4-12-2026).
        _model("solarFlow800Plus", "SolarFlow 800 Plus", 1000, 800, startup_s=5.0, cold_startup_s=17.0),
        _model("solarFlow800Pro", "SolarFlow 800 Pro", 1000, 800),
        _model("solarFlow1600AC+", "SolarFlow 1600 AC+", 1600, 1600),
        _model("solarFlow2400AC", "SolarFlow 2400 AC", 2400, 2400),
        # MEET-W9 §8.3 (measured 4-12-2026): 30-150 W reached stably both ways; efficiency
        # delivering 84-89 % from 50 W (70.5 % at 30 W), charging 87 % at 100 W (63 % at 50 W).
        _model("solarFlow2400AC+", "SolarFlow 2400 AC+", 2400, 2400, min_power=(50, 100), min_floor=(30, 50)),
        # MEET-W9 §8.4 (5-12): deliver 86 % at 100 W, 75 % at 75 W; charge below 80 % at every step.
        _model(
            "solarFlow2400Pro", "SolarFlow 2400 Pro", 2400, 2400, startup_s=10.0, min_power=(100, 100), min_floor=(30, 50)
        ),  # start measured
        _model("solarFlow4000AC+", "SolarFlow 4000 AC+", 2400, 2400),
    )
}

# Packs are recognised by their serial number (packType is not unique and
# is "reserved" in the zenSDK documentation). Facts taken from the official
# Zendure integration (Zendure/Zendure-HA, MIT) and our own measurements.
_AB1000 = PackInfo("AB1000", 0.96)
_AB1000S = PackInfo("AB1000S", 0.96)
_AIO2400 = PackInfo("Built-in battery (AIO 2400)", 2.40)
_AB3000 = PackInfo("AB3000X", 2.88)
_AB3000L = PackInfo("AB3000L", 2.88)
_BUILT_IN_2400 = PackInfo("Built-in battery (2.4 kWh)", 2.40)  # 2400 Pro (JO2A…), 2400 AC+ (JO4A…)
_BUILT_IN_8000 = PackInfo("Built-in battery (SolarFlow 4000 AC+)", 8.00)

TEMPERATURE_MARGIN: Final = 2.0
"""ZEPHYR stays this many °C inside the model's limits (SPEC-basis §10)."""


def model_info(product: str) -> ModelInfo | None:
    """Limits of a known model, or None."""
    return MODELS.get(_key(product))


DEFAULT_MIN_POWER: Final = 100
MIN_POWER_FLOOR: Final = 20


def min_power_of(product: str) -> tuple[int, int, str]:
    """(deliver, charge, source) the model's standard smallest power: ``model`` when measured, else 100 W ``default``."""
    info = model_info(product)
    if info is None or info.min_power is None:
        return DEFAULT_MIN_POWER, DEFAULT_MIN_POWER, "default"
    return info.min_power[0], info.min_power[1], "model"


def min_power_floor(product: str) -> tuple[int, int]:
    """(deliver, charge): below this the model did not reach the power stably (at least 20 W)."""
    info = model_info(product)
    if info is None or info.min_floor is None:
        return MIN_POWER_FLOOR, MIN_POWER_FLOOR
    return max(info.min_floor[0], MIN_POWER_FLOOR), max(info.min_floor[1], MIN_POWER_FLOOR)


def startup_time(product: str) -> float | None:
    """Measured start time of the model (s), or None when not measured."""
    info = model_info(product)
    return None if info is None else info.startup_s


def cold_startup_time(product: str) -> float | None:
    """Measured start time of the model from 0 W (s); its ``startup_time`` when not measured apart."""
    info = model_info(product)
    if info is None:
        return None
    return info.cold_startup_s if info.cold_startup_s is not None else info.startup_s


def pack_info(product: str, pack_type: int, serial: str) -> PackInfo | None:
    """Recognise a pack by its serial number; None when unknown."""
    sn = serial.upper()
    if len(sn) < 4:
        return None
    first, fourth = sn[0], sn[3]
    match first:
        case "A":
            return _AIO2400 if fourth == "3" else _AB1000
        case "B":
            # packType 70 is the 8 kWh built-in battery only on a SolarFlow 4000;
            # other sets report 70 for an AB1000S as well.
            if pack_type == 70 and _key(product).startswith("solarflow4000"):
                return _BUILT_IN_8000
            return _AB1000S
        case "C":
            suffix = {"F": "S", "E": "X"}.get(fourth, "")
            return PackInfo(f"AB2000{suffix}", 1.92)  # also built into the 800 Plus/Pro and 1600 AC+
        case "F":
            return _AB3000
        case "G":
            return _AB3000L
        case "J":
            return _BUILT_IN_2400
    return None


@dataclass(frozen=True, slots=True)
class CapacityResult:
    """Capacity of a set and the packs that could not be identified."""

    capacity_kwh: float
    unknown_packs: tuple[str, ...]
    """Serial numbers of packs not in the table."""

    @property
    def complete(self) -> bool:
        return not self.unknown_packs


def set_capacity(report: SetReport, override_kwh: float | None = None) -> CapacityResult:
    """Usable nominal capacity of a set in kWh.

    A user override wins. Otherwise the sum of the known packs; unknown
    packs are listed so the UI can ask for the capacity.
    """
    if override_kwh is not None and override_kwh > 0:
        return CapacityResult(round(override_kwh, 3), ())
    total = 0.0
    unknown: list[str] = []
    for pack in report.packs:
        info = pack_info(report.product, pack.pack_type, pack.serial)
        if info is None:
            unknown.append(pack.serial)
        else:
            total += info.capacity_kwh
    return CapacityResult(round(total, 3), tuple(unknown))


def charging_allowed_by_temperature(product: str, temperature: float | None) -> bool:
    """False when the highest pack temperature is outside the safe range."""
    info = model_info(product)
    if info is None or temperature is None:
        return True
    lo, hi = info.charge_temperature
    return lo + TEMPERATURE_MARGIN <= temperature <= hi - TEMPERATURE_MARGIN


def delivering_allowed_by_temperature(product: str, temperature: float | None) -> bool:
    """False when the highest pack temperature is too high (or too low) to deliver."""
    info = model_info(product)
    if info is None or temperature is None:
        return True
    lo, hi = info.deliver_temperature
    return lo + TEMPERATURE_MARGIN <= temperature <= hi - TEMPERATURE_MARGIN
