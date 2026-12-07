"""Calibration safety net (SPEC-planner §3.5, 28-11).

The Zendure set calibrates its state of charge itself when it is full (``socStatus`` 1 while it
does). The longer the battery goes without reaching 100 %, the further the packs drift apart.
ZEPHYR therefore:

1. remembers when the battery was last full (SOC ≥ ``FULL_SOC``, or a calibration of the set ended);
2. from half the interval on, plans with a growing incentive to reach 100 % (up to
   ``SOFT_PENALTY`` €), and from the interval on with a hard one (``HARD_PENALTY`` €), so the
   planner picks the cheapest moment (solar, a cheap night hour); meanwhile the set's upper SOC
   limit is 100 %;
3. once full, rests: no delivering from the battery until the set's own calibration ended
   (``socStatus`` 1 → 0), at most ``REST_MAX``; then the counter starts again and the user's
   upper limit returns.

Pure logic, no Home Assistant; the HA layer feeds it the battery state and stores ``as_dict``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Final

FULL_SOC: Final = 99.0
SOFT_PENALTY: Final = 0.30
HARD_PENALTY: Final = 2.0
REST_MAX: Final = timedelta(hours=2)
DEFAULT_INTERVAL_DAYS: Final = 21


def penalty(days: float, interval: float) -> float:
    """€ the planner pays when the horizon does not reach 100 % (§3.5)."""
    if interval <= 0 or days < interval / 2:
        return 0.0
    if days >= interval:
        return HARD_PENALTY
    return round(SOFT_PENALTY * (days - interval / 2) / (interval / 2), 4)


@dataclass(slots=True)
class Calibration:
    interval_days: float = DEFAULT_INTERVAL_DAYS
    last_full: datetime | None = None
    resting_since: datetime | None = None
    calibrating: bool = False
    """The set reported ``socStatus`` 1 at the last update."""
    last_event: str | None = None

    def days_since_full(self, now: datetime) -> float:
        if self.last_full is None:
            return 0.0
        return (now - self.last_full).total_seconds() / 86_400

    def penalty(self, now: datetime) -> float:
        return 0.0 if self.resting_since is not None else penalty(self.days_since_full(now), self.interval_days)

    def active(self, now: datetime) -> bool:
        """The upper limit is raised to 100 %: calibration due (soft or hard) or resting at 100 %."""
        return self.interval_days > 0 and (self.resting_since is not None or self.penalty(now) > 0)

    @property
    def resting(self) -> bool:
        return self.resting_since is not None

    def update(self, now: datetime, soc: float | None, calibrating: bool) -> str | None:
        """Feed the battery state; returns what happened (``full``, ``rest``, ``done``) or ``None``."""
        event: str | None = None
        if self.last_full is None:
            self.last_full = now  # a new installation: count from now, never force at once
        ended = self.calibrating and not calibrating
        self.calibrating = calibrating
        if self.resting_since is not None:
            if ended or now - self.resting_since >= REST_MAX:
                self.resting_since, self.last_full, event = None, now, "done"
        elif ended:
            self.last_full, event = now, "done"  # the set calibrated by itself
        elif soc is not None and soc >= FULL_SOC:
            if self.active(now):
                self.resting_since, event = now, "rest"  # full on purpose: let the set calibrate
            else:
                self.last_full, event = now, "full"
        if event is not None:
            self.last_event = event
        return event

    def as_dict(self) -> dict[str, Any]:
        return {
            "last_full": None if self.last_full is None else self.last_full.isoformat(),
            "resting_since": None if self.resting_since is None else self.resting_since.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None, interval_days: float = DEFAULT_INTERVAL_DAYS) -> Calibration:
        out = cls(interval_days=interval_days)
        if data:
            if data.get("last_full"):
                out.last_full = datetime.fromisoformat(data["last_full"])
            if data.get("resting_since"):
                out.resting_since = datetime.fromisoformat(data["resting_since"])
        return out

    def view(self, now: datetime) -> dict[str, Any]:
        return {
            "interval_days": self.interval_days,
            "last_full": None if self.last_full is None else self.last_full.isoformat(),
            "days_since_full": round(self.days_since_full(now), 1),
            "penalty": self.penalty(now),
            "active": self.active(now),
            "resting_since": None if self.resting_since is None else self.resting_since.isoformat(),
            "set_calibrating": self.calibrating,
            "last_event": self.last_event,
        }


SET_CALIBRATION_MAX: Final = REST_MAX
"""How long ZEPHYR holds delivering while a set calibrates by itself (``socStatus`` 1)."""


SET_CALIBRATION_KEEP: Final = 20
"""Finished calibration periods kept per set (OPDRACHT-kalibratie-duur-vastleggen §2)."""
SET_CALIBRATION_OFFLINE: Final = timedelta(minutes=10)
"""A calibrating set offline this long ends its period (``offline``, or ``timeout`` past the maximum)."""
SET_CALIBRATION_RESUME: Final = timedelta(hours=1)
"""A stored running period goes on after a restart of HA only when HA was away at most this long."""
_SAMPLE_GAP_S: Final = 60.0
"""A longer gap between two reports is not counted in the energy (no guess over a hole)."""
_IDLE_W: Final = 20.0


def _activity(power: float) -> str:
    if power > _IDLE_W:
        return "charging"
    if power < -_IDLE_W:
        return "delivering"
    return "standby"


def _snapshot(report: Any) -> dict[str, Any]:
    """What the set and its packs did at the start or end of a period. Packs by place, no serials."""
    power = float(report.battery_power_ac)
    return {
        "soc": report.soc,
        "max_soc": report.max_soc,
        "min_soc": report.min_soc,
        "activity": _activity(power),
        "ac_mode": None if report.ac_mode is None else getattr(report.ac_mode, "name", str(report.ac_mode)).lower(),
        "power": round(power),
        "packs": [
            {
                "soc": p.soc,
                "state": None if p.state is None else getattr(p.state, "value", str(p.state)),
                "power": round(p.power),
                "max_vol": p.cell_voltage_max,
                "min_vol": p.cell_voltage_min,
            }
            for p in report.packs
        ],
    }


@dataclass(slots=True)
class CalibrationPeriod:
    """One period in which a set calibrated by itself (``socStatus`` 1)."""

    start: datetime
    begin: dict[str, Any] | None = None
    """``_snapshot`` at the start; None when the period was resumed without a report of its start."""
    last_seen: datetime | None = None
    last: dict[str, Any] | None = None
    """``_snapshot`` of the newest report while calibrating: the end values when it ends."""
    charged_wh: float = 0.0
    delivered_wh: float = 0.0
    offline_since: datetime | None = None

    def add(self, report: Any, now: datetime) -> None:
        if self.last_seen is not None:
            dt = (now - self.last_seen).total_seconds()
            if 0 < dt <= _SAMPLE_GAP_S:
                power = float(report.battery_power_ac)
                if power > 0:
                    self.charged_wh += power * dt / 3600
                else:
                    self.delivered_wh -= power * dt / 3600
        self.last_seen = now
        self.offline_since = None
        snap = _snapshot(report)
        if self.begin is None:
            self.begin = snap
        self.last = snap

    def finish(self, end: datetime, ended: str) -> dict[str, Any]:
        duration = max((end - self.start).total_seconds() / 60, 0.0)
        begin, last = self.begin or {}, self.last or {}
        return {
            "start": self.start.isoformat(),
            "end": end.isoformat(),
            "duration_min": round(duration),
            "ended": ended,
            "waited_min": round(min(duration, SET_CALIBRATION_MAX.total_seconds() / 60)),
            "soc_start": begin.get("soc"),
            "soc_end": last.get("soc"),
            "max_soc": begin.get("max_soc"),
            "min_soc": begin.get("min_soc"),
            "activity_start": begin.get("activity"),
            "ac_mode_start": begin.get("ac_mode"),
            "power_start": begin.get("power"),
            "kwh_charged": round(self.charged_wh / 1000, 3),
            "kwh_delivered": round(self.delivered_wh / 1000, 3),
            "packs_start": begin.get("packs", []),
            "packs_end": last.get("packs", []),
        }

    def export(self) -> dict[str, Any]:
        return {
            "start": self.start.isoformat(),
            "begin": self.begin,
            "last_seen": None if self.last_seen is None else self.last_seen.isoformat(),
            "last": self.last,
            "charged_wh": round(self.charged_wh, 1),
            "delivered_wh": round(self.delivered_wh, 1),
        }

    @classmethod
    def restore(cls, data: Mapping[str, Any]) -> CalibrationPeriod:
        seen = data.get("last_seen")
        return cls(
            start=datetime.fromisoformat(str(data["start"])),
            begin=data.get("begin"),
            last_seen=datetime.fromisoformat(seen) if seen else None,
            last=data.get("last"),
            charged_wh=float(data.get("charged_wh") or 0.0),
            delivered_wh=float(data.get("delivered_wh") or 0.0),
        )


@dataclass(slots=True)
class SetCalibration:
    """A set that calibrates by itself (``socStatus`` 1), also without a due calibration.

    While it does, the set does not deliver: the battery management is busy at the top of the
    curve (seen 6-12: a start from standby at 97 % delivered a third of what was asked, one pack
    resting). At most ``SET_CALIBRATION_MAX`` per episode, so a set stuck on 1 does not block
    delivering for good.

    Every period is kept (OPDRACHT-kalibratie-duur-vastleggen): how long, the SoC and what the
    set and its packs did at the start and the end, the energy in between. The last
    ``SET_CALIBRATION_KEEP`` per set survive a restart of HA, a running one included.
    """

    open: dict[str, CalibrationPeriod] = field(default_factory=dict)
    periods: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    resumed: set[str] = field(default_factory=set)
    """Open periods from the store that no report has confirmed yet."""
    events: list[tuple[str, str, dict[str, Any]]] = field(default_factory=list)
    """``(event, key, details)`` for the log, taken by the caller with ``take_events``."""

    @property
    def since(self) -> dict[str, datetime]:
        return {key: p.start for key, p in self.open.items() if key not in self.resumed}

    def update(self, key: str, calibrating: bool, now: datetime, report: Any = None, online: bool = True) -> bool:
        """Feed one set; True while delivering waits for it."""
        period = self.open.get(key)
        if not online:
            # No report: keep a running period; after SET_CALIBRATION_OFFLINE it ends. A period from
            # the store waits for the set's first report.
            if period is not None and key not in self.resumed:
                period.offline_since = period.offline_since or now
                if now - period.offline_since >= SET_CALIBRATION_OFFLINE:
                    end = period.last_seen or period.offline_since
                    self._end(key, end, "timeout" if end - period.start >= SET_CALIBRATION_MAX else "offline")
            return False
        if period is not None and key in self.resumed and now - (period.last_seen or period.start) > SET_CALIBRATION_RESUME:
            self._end(key, period.last_seen or period.start, "restart")  # HA was away too long to call it one
            period = None
        if not calibrating:
            if period is not None:
                if key in self.resumed:  # ended while HA was away: at its last report before
                    self._end(key, period.last_seen or period.start, "restart")
                else:
                    if report is not None:
                        period.last = _snapshot(report)
                    self._end(key, now, "done")
            return False
        if period is None:
            period = self.open[key] = CalibrationPeriod(start=now)
            if report is not None:
                period.add(report, now)
            self._event("set_calibration_start", key, period, now)
        else:
            if key in self.resumed:
                self.resumed.discard(key)
                period.last_seen = None  # no energy over the time HA was away
                self._event("set_calibration_resume", key, period, now)
            if report is not None:
                period.add(report, now)
        return now - period.start < SET_CALIBRATION_MAX

    def _event(self, event: str, key: str, period: CalibrationPeriod, now: datetime) -> None:
        begin = period.begin or {}
        self.events.append(
            (
                event,
                key,
                {
                    "since": period.start.isoformat(),
                    "soc": begin.get("soc"),
                    "activity": begin.get("activity"),
                    "power": begin.get("power"),
                },
            )
        )

    def _end(self, key: str, end: datetime, ended: str) -> None:
        period = self.open.pop(key)
        self.resumed.discard(key)
        done = period.finish(end, ended)
        items = self.periods.setdefault(key, [])
        items.append(done)
        del items[:-SET_CALIBRATION_KEEP]
        self.events.append(
            (
                "set_calibration_end",
                key,
                {
                    "duration_min": done["duration_min"],
                    "ended": ended,
                    "waited_min": done["waited_min"],
                    "soc_start": done["soc_start"],
                    "soc_end": done["soc_end"],
                },
            )
        )

    def take_events(self) -> list[tuple[str, str, dict[str, Any]]]:
        events, self.events = self.events, []
        return events

    def view(self, key: str) -> dict[str, Any] | None:
        period = self.open.get(key)
        if period is None or key in self.resumed:
            return None
        return {"since": period.start.isoformat(), "until": (period.start + SET_CALIBRATION_MAX).isoformat()}

    def stats(self, key: str) -> dict[str, Any]:
        """For the panel: how often and how long (only periods the set finished itself)."""
        items = self.periods.get(key, [])
        done = sorted(p["duration_min"] for p in items if p.get("ended") == "done")
        n = len(done)
        median = None if not n else (done[n // 2] if n % 2 else round((done[n // 2 - 1] + done[n // 2]) / 2))
        last = items[-1] if items else None
        return {
            "count": len(items),
            "median_min": median,
            "max_min": done[-1] if done else None,
            "last": None if last is None else {k: last[k] for k in ("start", "duration_min", "ended")},
        }

    def export(self) -> dict[str, Any]:
        return {
            "periods": {k: list(v) for k, v in self.periods.items() if v},
            "open": {k: p.export() for k, p in self.open.items()},
        }

    def restore(self, data: Any) -> None:
        """From the store. A period that began before the store was read stays as it is."""
        if not isinstance(data, Mapping):
            return
        for key, items in (data.get("periods") or {}).items():
            if isinstance(items, list):
                merged = [i for i in items if isinstance(i, Mapping)] + self.periods.get(str(key), [])
                self.periods[str(key)] = [dict(i) for i in merged][-SET_CALIBRATION_KEEP:]
        for key, item in (data.get("open") or {}).items():
            if not isinstance(item, Mapping):
                continue
            try:
                stored = CalibrationPeriod.restore(item)
            except (KeyError, ValueError, TypeError):
                continue
            current = self.open.get(str(key))
            if current is None:
                self.open[str(key)] = stored
                self.resumed.add(str(key))
            elif stored.start < current.start and current.start - (stored.last_seen or stored.start) <= SET_CALIBRATION_RESUME:
                # The set reported socStatus 1 before the store was read: the same period goes on.
                current.start = stored.start
                current.begin = stored.begin or current.begin
                current.charged_wh += stored.charged_wh
                current.delivered_wh += stored.delivered_wh
