"""Curtailing more than one inverter at a negative export price (OPDRACHT-afknijpen-meerdere-omvormers).

The largest inverter with a power limit (number, %) regulates finely on the grid meter, as one
inverter did before. When it is at 0 % and the house still exports, the smallest inverters are
switched off one by one (a switch, or a smaller limit set to 0 %), only when the user allows it
(``curtail_switch_off``). Each unit changes at most every ``MIN_SWITCH_S``. If the house then
imports for ``BACK_ON_S`` while the regulator is at 100 % (or there is none), the smallest one
that is off (and past its pause) goes on again (the safety net: the least overshoot). When the price is no longer negative all go back on.

An *export limit* switch (the single switch of before: on = the inverter does not export) is on
for the whole negative period, as before.

Pure Python.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

LIMIT: Final = "limit"
SWITCH: Final = "switch"
"""On = the inverter produces; off = curtailed."""
EXPORT_LIMIT: Final = "export_limit"
"""On = the inverter stops exporting (a template switch on its export limit): on at a negative price."""
KINDS: Final = (LIMIT, SWITCH, EXPORT_LIMIT)

MARGIN_W: Final = 50.0
ESCALATE_S: Final = 60.0
"""Export this long with the regulator at 0 % (or without one): the next one off."""
BACK_ON_W: Final = 200.0
BACK_ON_S: Final = 180.0
"""Import above ``BACK_ON_W`` this long with the regulator at 100 %: the last one on again."""
MIN_SWITCH_S: Final = 300.0
FLOOR_PERCENT: Final = 2
FULL_PERCENT: Final = 98


@dataclass(frozen=True, slots=True)
class Inverter:
    id: str
    name: str
    kind: str
    entity: str
    rated_w: float | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "kind": self.kind, "entity": self.entity, "rated_w": self.rated_w}


def inverters_from_options(options: Mapping[str, Any], list_key: str = "curtail_inverters") -> list[Inverter]:
    """The inverters from the list; invalid items are skipped."""
    raw = options.get(list_key)
    out: list[Inverter] = []
    seen: set[str] = set()
    for index, item in enumerate(raw if isinstance(raw, list) else []):
        if not isinstance(item, Mapping):
            continue
        entity = item.get("entity")
        kind = item.get("kind")
        if not isinstance(entity, str) or not entity or kind not in KINDS:
            continue
        ident = str(item.get("id") or f"inverter_{index + 1}")
        if ident in seen:
            continue
        seen.add(ident)
        try:
            rated = float(item["rated_w"]) if item.get("rated_w") else None
        except (TypeError, ValueError):
            rated = None
        out.append(Inverter(ident, str(item.get("name") or ""), str(kind), entity, rated if rated and rated > 0 else None))
    return out


def from_legacy(options: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The single switch / limit of before as list items (migration 1.7)."""
    out: list[dict[str, Any]] = []
    switch = options.get("curtail_switch")
    number = options.get("curtail_number")
    rated = options.get("curtail_inverter_w")
    if isinstance(number, str) and number:
        out.append({"id": "inverter_1", "name": "", "kind": LIMIT, "entity": number, "rated_w": float(rated) if rated else None})
    if isinstance(switch, str) and switch:
        out.append({"id": f"inverter_{len(out) + 1}", "name": "", "kind": EXPORT_LIMIT, "entity": switch, "rated_w": None})
    return out


def roles(inverters: Sequence[Inverter]) -> tuple[Inverter | None, list[Inverter], list[Inverter]]:
    """(regulator, units to switch off smallest first, export-limit switches).

    The regulator is the largest limit inverter with a rated power; the other limit inverters and
    the switches are units (without a rated power last, they are guessed large)."""
    limits = [i for i in inverters if i.kind == LIMIT and i.rated_w]
    regulator = max(limits, key=lambda i: i.rated_w or 0.0) if limits else None
    units = [i for i in inverters if i.kind in (LIMIT, SWITCH) and i is not regulator]
    units.sort(key=lambda i: (i.rated_w is None, i.rated_w or 0.0))
    return regulator, units, [i for i in inverters if i.kind == EXPORT_LIMIT]


def regulator_percent(own_w: float, grid_w: float, room_w: float, rated_w: float, margin_w: float = MARGIN_W) -> int:
    """The regulator's limit (%): what it gives now, plus the grid power (P1, + import), plus the room
    the batteries could still charge, minus a small import margin."""
    if rated_w <= 0:
        return 100
    target = max(own_w + grid_w + room_w - margin_w, 0.0)
    return max(0, min(100, round(target / rated_w * 100)))


@dataclass
class Shedder:
    """Which units are off, and when each changed (seconds, monotonic)."""

    off: list[str] = field(default_factory=list)
    """Switched off, in order."""
    changed_at: dict[str, float] = field(default_factory=dict)
    export_since: float | None = None
    import_since: float | None = None

    def step(
        self,
        now: float,
        negative: bool,
        grid_w: float | None,
        units: Sequence[Inverter],
        allowed: bool,
        regulator_percent_now: float | None,
        has_regulator: bool,
        estimate_w: Mapping[str, float],
    ) -> list[tuple[str, bool]]:
        """Changes (unit id, on) for now. ``grid_w``: P1, + import, − export."""
        if not negative or not allowed:
            self.export_since = self.import_since = None
            changes = [(u, True) for u in reversed(self.off)]
            self.off.clear()
            return changes
        if grid_w is None:
            return []
        at_floor = not has_regulator or (regulator_percent_now is not None and regulator_percent_now <= FLOOR_PERCENT)
        at_full = not has_regulator or regulator_percent_now is None or regulator_percent_now >= FULL_PERCENT
        export = -grid_w
        if export > MARGIN_W and at_floor:
            self.export_since = self.export_since if self.export_since is not None else now
        else:
            self.export_since = None
        if grid_w > BACK_ON_W and at_full and self.off:
            self.import_since = self.import_since if self.import_since is not None else now
        else:
            self.import_since = None
        if self.export_since is not None and now - self.export_since >= ESCALATE_S:
            for unit in units:
                if unit.id in self.off or now - self.changed_at.get(unit.id, -1e9) < MIN_SWITCH_S:
                    continue
                # Without a regulator to fill in, only when the export is larger than what it gives.
                if not has_regulator and estimate_w.get(unit.id, unit.rated_w or float("inf")) > export + MARGIN_W:
                    break
                self.off.append(unit.id)
                self.changed_at[unit.id] = now
                self.export_since = None
                return [(unit.id, False)]
        if self.import_since is not None and now - self.import_since >= BACK_ON_S:
            order = [u.id for u in units if u.id in self.off]  # smallest first
            for unit_id in order + [u for u in self.off if u not in order]:
                if now - self.changed_at.get(unit_id, -1e9) < MIN_SWITCH_S:
                    continue
                self.off.remove(unit_id)
                self.changed_at[unit_id] = now
                self.import_since = None
                return [(unit_id, True)]
        return []
