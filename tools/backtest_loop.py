"""Backtest in a closed loop: the planner's plans carried out by the real engine (OPDRACHT-backtest-gesloten-lus).

``tools/backtest.py`` computes the planner in its own energy model (``core/planner.step``), per
quarter. The controller's thresholds do not exist there:
- the 100 W minimum;
- the start threshold for solar;
- the dead zone and the grid targets;
- the value check under H;
- the pauses after grid charging;
- standby.

Here the same plans are carried out by ``ZephyrEngine`` on a simulated set, per second. The planner
replans every quarter, from the set's own SOC. Next to it the planner model runs on its own, as in
``backtest.py``, with the same strategy. The difference is the model gap.

Usage (data files stay private, B18):

    python tools/backtest_loop.py --prices prijzen.csv --p1 p1-uur.csv --solar zon.csv \\
        [--battery accu-uur.csv] [--start 2026-11-20] [--days 3] [--supplier zonneplan] \\
        [--history history.csv --p1-entity sensor.x [--solar-entity sensor.y] [--battery-entity sensor.z]] \\
        [--csv kwartieren.csv]

The hourly files give the planner its quarter values (perfect knowledge, as in ``backtest.py``).

The loop runs on second data from ``--history``:
- house = P1 + solar − battery;
- without ``--solar-entity``: P1 − battery as net use, solar 0 for the controller.

Without ``--history`` the loop runs on the quarter values as constant power. A stepped profile has
no cloud peaks, so the effect of the start threshold comes out too small; the output says so.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from backtest import TZ, Quarter, Result, build_quarters, planner_strategy, read_prices, simulate, tariff_rules  # noqa: E402

import sim  # noqa: E402,F401  (loads the core as zephyr_core)
from sim.device import SimSet  # noqa: E402
from sim.history import Series, at, load_series  # noqa: E402
from sim.runner import Simulation  # noqa: E402
from zephyr_core.battery_model import Thresholds  # noqa: E402
from zephyr_core.costs import Tariffs  # noqa: E402
from zephyr_core.engine import Mode, ReasonCode, StepResult  # noqa: E402
from zephyr_core.planner import Action, Battery, PlannerSettings  # noqa: E402
from zephyr_core.settings import Settings  # noqa: E402

QUARTER_S = 900.0
Profile = Callable[[float], float]


@dataclass(slots=True)
class LoopQuarter:
    """What happened in one quarter of the closed loop."""

    import_kwh: float = 0.0
    export_kwh: float = 0.0
    charged_kwh: float = 0.0
    delivered_kwh: float = 0.0
    solar_skipped_kwh: float = 0.0
    """Export while the engine said ``charging_solar_skipped`` (surplus below the start threshold, or worth more now)."""
    small_unserved_kwh: float = 0.0
    """Import while the engine said ``idle_small`` (demand below the minimum power)."""
    reasons: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    starts: int = 0
    soc_end: float = 0.0
    action: str = ""


@dataclass(slots=True)
class Day:
    model: float = 0.0
    loop: float = 0.0
    soc_gap: float = 0.0
    solar_skipped: float = 0.0
    small_unserved: float = 0.0
    charge_wait_s: float = 0.0
    skipped_s: float = 0.0
    starts: int = 0
    flash: int = 0


@dataclass(slots=True)
class LoopRun:
    model: Result
    loop: Result
    quarters: list[LoopQuarter]
    model_energy: list[float]
    loop_energy: list[float]
    days: dict[str, Day]
    stepped: bool


def _usable(settings: Settings) -> float:
    return (settings.max_soc - settings.min_soc) / 100


def run_loop(
    quarters: list[Quarter],
    tariffs: Tariffs,
    battery: Battery,
    cfg: PlannerSettings,
    settings: Settings,
    load_w: Profile | None = None,
    solar_w: Profile | None = None,
    sim_eta: float = 0.93,
    efficiency_curve: Callable[[float], float] | None = None,
    dt: float = 1.0,
    start_soc: float | None = None,
) -> LoopRun:
    """Model and closed loop over ``quarters`` (contiguous). ``load_w``/``solar_w``: W at seconds
    since the first quarter; None: the quarter values as constant power."""
    stepped = load_w is None
    if load_w is None:
        load_w = lambda t: quarters[min(int(t // QUARTER_S), len(quarters) - 1)].load * 4000  # noqa: E731
        solar_w = lambda t: quarters[min(int(t // QUARTER_S), len(quarters) - 1)].solar * 4000  # noqa: E731
    solar_fn: Profile = solar_w or (lambda t: 0.0)

    # The planner model on its own (as backtest.py), same strategy.
    model_energy: list[float] = []
    model_cost: list[float] = []

    def on_model(i: int, imp: float, exp: float, cost: float, energy: float) -> None:
        model_energy.append(energy)
        model_cost.append(cost)

    total_kwh = battery.capacity_kwh / _usable(settings)
    if start_soc is None:
        start_soc = settings.min_soc + 50 * _usable(settings)  # half full
    start_soc = min(max(start_soc, settings.min_soc), settings.max_soc)
    start_energy = (start_soc - settings.min_soc) / 100 * total_kwh
    model = simulate("model", quarters, tariffs, battery, planner_strategy(tariffs, battery, cfg), on_model, start_energy)

    # The closed loop: the same strategy, replanned from the set's SOC.
    simset = SimSet(capacity_kwh=total_kwh, soc=start_soc, efficiency=sim_eta, efficiency_curve=efficiency_curve)
    simset.min_soc, simset.max_soc = settings.min_soc, settings.max_soc
    choose = planner_strategy(tariffs, battery, cfg)
    state: dict[str, object] = {"i": -1, "action": Action.DELIVER}
    rows = [LoopQuarter() for _ in quarters]
    loop_energy: list[float] = []

    def energy_now() -> float:
        return max(0.0, (simset.soc - settings.min_soc) / 100 * total_kwh)

    def action_at(t: float) -> Action | None:
        i = min(int(t // QUARTER_S), len(quarters) - 1)
        if i != state["i"]:
            prev = state["action"]
            assert isinstance(prev, Action)
            action = choose(quarters, i, energy_now(), prev)
            state["i"], state["action"] = i, action
            rows[i].action = action.value
        action = state["action"]
        assert isinstance(action, Action)
        return action

    last: dict[str, object] = {"reason": "", "setpoint": 0}

    def tally(now: float, grid: float, bat: float, result: StepResult | None) -> None:
        i = min(int(now // QUARTER_S), len(quarters) - 1)
        row = rows[i]
        if result is not None:
            if int(last["setpoint"]) == 0 and result.setpoint != 0:  # type: ignore[call-overload]
                row.starts += 1
            last["reason"], last["setpoint"] = result.reason.code.value, result.setpoint
        kwh = dt / 3600 / 1000
        reason = str(last["reason"])
        row.reasons[reason] += dt
        if grid > 0:
            row.import_kwh += grid * kwh
            if reason == ReasonCode.IDLE_SMALL.value:
                row.small_unserved_kwh += grid * kwh
        else:
            row.export_kwh += -grid * kwh
            if reason in (ReasonCode.CHARGING_SOLAR_SKIPPED.value, ReasonCode.PLAN_HOLD_EXPORT.value):
                row.solar_skipped_kwh += -grid * kwh
        if bat > 0:
            row.charged_kwh += bat * kwh
        else:
            row.delivered_kwh += -bat * kwh
        row.soc_end = simset.soc

    simulation = Simulation(
        load=load_w,
        solar=solar_fn,
        sets=[simset],
        settings=settings,
        mode=Mode.FORECAST,
        dt=dt,
        p1_interval=1.0,
        plan_action=action_at,
        record=False,
        tally=tally,
    )
    simulation.run(len(quarters) * QUARTER_S)
    for row in rows:
        loop_energy.append(max(0.0, (row.soc_end - settings.min_soc) / 100 * total_kwh))

    loop = Result("loop")
    days: dict[str, Day] = defaultdict(Day)
    flash_times = [t for t, props in simset.writes if props.get("smartMode") == 0]
    for i, (q, row) in enumerate(zip(quarters, rows, strict=True)):
        daylight = q.solar > 0
        buy = tariffs.buy(q.market)
        sell, part = tariffs.sell(q.market, q.start, daylight)
        cost = row.import_kwh * buy - row.export_kwh * sell
        loop.cost += cost
        loop.grid_import += row.import_kwh
        loop.grid_export += row.export_kwh
        loop.saldering_part += row.export_kwh * part
        loop.battery_out += row.delivered_kwh
        day = q.start.astimezone(TZ).date().isoformat()
        d = days[day]
        d.loop += cost
        d.model += model_cost[i]
        d.soc_gap = max(d.soc_gap, abs(loop_energy[i] - model_energy[i]) / total_kwh * 100)
        d.solar_skipped += row.solar_skipped_kwh
        d.small_unserved += row.small_unserved_kwh
        d.charge_wait_s += row.reasons.get(ReasonCode.PLAN_CHARGE_WAIT.value, 0.0)
        d.skipped_s += row.reasons.get(ReasonCode.CHARGING_SOLAR_SKIPPED.value, 0.0)
        d.starts += row.starts
    for t in flash_times:
        i = min(int(t // QUARTER_S), len(quarters) - 1)
        days[quarters[i].start.astimezone(TZ).date().isoformat()].flash += 1
    return LoopRun(model, loop, rows, model_energy, loop_energy, dict(days), stepped)


def quarters_from_history(
    prices: dict[datetime, float], t0: datetime, t1: datetime, load_w: Profile, solar_w: Profile, step: float = 10.0
) -> list[Quarter]:
    """Quarters from second data: load and solar per quarter by integrating the step functions
    (every ``step`` s), from ``t0`` (a quarter start) up to ``t1``. Stops at the first quarter
    without a price."""
    out: list[Quarter] = []
    start = t0
    while start + timedelta(minutes=15) <= t1 and start in prices:
        base = (start - t0).total_seconds()
        n = int(QUARTER_S / step)
        load = sum(max(load_w(base + k * step), 0.0) for k in range(n)) * step / 3.6e6
        sun = sum(max(solar_w(base + k * step), 0.0) for k in range(n)) * step / 3.6e6
        out.append(Quarter(start, prices[start], load, sun))
        start += timedelta(minutes=15)
    return out


def _contiguous(quarters: list[Quarter], start: datetime | None, days: int | None) -> list[Quarter]:
    if start is not None:
        quarters = [q for q in quarters if q.start >= start]
    if days is not None and quarters:
        end = quarters[0].start + timedelta(days=days)
        quarters = [q for q in quarters if q.start < end]
    out: list[Quarter] = []
    for q in quarters:
        if out and q.start - out[-1].start != timedelta(minutes=15):
            break  # a gap: the loop needs one contiguous run
        out.append(q)
    return out


def report(run: LoopRun, label: str) -> str:
    lines = [
        f"### {label}",
        "",
        "| dag | kosten model | kosten lus | Δ € | SOC-afwijking max (%-punt) | kWh zon niet opgeslagen | "
        "kWh vraag niet geleverd (< min.) | s `plan_charge_wait` | s `charging_solar_skipped` | laadstarts | flash |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for day, d in sorted(run.days.items()):
        lines.append(
            f"| {day} | {d.model:.2f} | {d.loop:.2f} | {d.loop - d.model:+.2f} | {d.soc_gap:.1f} | {d.solar_skipped:.2f} | "
            f"{d.small_unserved:.2f} | {d.charge_wait_s:.0f} | {d.skipped_s:.0f} | {d.starts} | {d.flash} |"
        )
    lines += [
        "",
        f"Totaal (met salderingscorrectie): model € {run.model.total():.2f}, lus € {run.loop.total():.2f}, "
        f"Δ € {run.loop.total() - run.model.total():+.2f}. Afname model {run.model.grid_import:.1f} / lus {run.loop.grid_import:.1f} kWh, "
        f"teruglevering model {run.model.grid_export:.1f} / lus {run.loop.grid_export:.1f} kWh.",
    ]
    if run.stepped:
        lines.append(
            "*Let op: de lus liep op kwartierwaarden (geen `--history`). "
            "Zonder wolkenpieken valt het effect van de startdrempel te klein uit.*"
        )
    return "\n".join(lines)


def write_csv(path: Path, quarters: list[Quarter], run: LoopRun) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(
            ["start_utc", "action", "import_kwh", "export_kwh", "charged_kwh", "delivered_kwh", "energy_model", "energy_loop", "starts"]
        )
        for i, (q, row) in enumerate(zip(quarters, run.quarters, strict=True)):
            w.writerow(
                [
                    q.start.isoformat(),
                    row.action,
                    f"{row.import_kwh:.4f}",
                    f"{row.export_kwh:.4f}",
                    f"{row.charged_kwh:.4f}",
                    f"{row.delivered_kwh:.4f}",
                    f"{run.model_energy[i]:.3f}",
                    f"{run.loop_energy[i]:.3f}",
                    row.starts,
                ]
            )


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prices", type=Path, required=True)
    ap.add_argument("--p1", type=Path, help="hourly grid file (as backtest.py); not needed with --history and --solar-entity")
    ap.add_argument("--solar", type=Path, help="solar counter history (as backtest.py); idem")
    ap.add_argument("--battery", type=Path)
    ap.add_argument("--start", help="local date, e.g. 2026-11-20 (default: the first full quarter)")
    ap.add_argument("--days", type=int, default=1)
    ap.add_argument("--capacity", type=float, default=9.38, help="usable kWh between min and max SOC")
    ap.add_argument("--power", type=float, default=2.4, help="kW charge and deliver")
    ap.add_argument("--eta", type=float, default=0.93, help="planner efficiency per direction")
    ap.add_argument("--sim-eta", type=float, default=0.93, help="simulated set efficiency per direction")
    ap.add_argument("--buffer", type=float, default=0.0, help="planner buffer above min-SOC, %% of the capacity (B37)")
    ap.add_argument("--buffer-release", type=float, default=0.0, help="hours: deliver from the buffer when a cheap refill comes within")
    ap.add_argument(
        "--thresholds",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="the planner knows the engine's thresholds (scan #7, core/battery_model.py); default the ideal battery",
    )
    ap.add_argument("--min-soc", type=float, default=10.0)
    ap.add_argument("--max-soc", type=float, default=100.0)
    ap.add_argument("--supplier", default="zonneplan")
    ap.add_argument("--rules", choices=["both", "2026", "2027"], default="both")
    ap.add_argument("--history", type=Path, help="Home Assistant history CSV with second data")
    ap.add_argument("--p1-entity")
    ap.add_argument("--solar-entity", help="solar power in W")
    ap.add_argument("--battery-entity", help="battery AC power in W, + charging")
    ap.add_argument("--soc-entity", help="SOC in %%: the start of model and loop")
    ap.add_argument("--csv", type=Path, help="per quarter (private)")
    ap.add_argument("--dt", type=float, default=1.0)
    args = ap.parse_args(argv)
    if args.history and not args.p1_entity:
        ap.error("--history needs --p1-entity")
    from_history = bool(args.history and args.solar_entity)
    if not from_history and not (args.p1 and args.solar):
        ap.error("give --p1 and --solar, or --history with --p1-entity and --solar-entity")

    start = datetime.fromisoformat(args.start).replace(tzinfo=TZ) if args.start else None
    series = {}
    if args.history:
        wanted = {args.p1_entity} | {e for e in (args.solar_entity, args.battery_entity, args.soc_entity) if e}
        series = load_series(args.history, wanted)
    if from_history:
        first = series[args.p1_entity][0][0]
        t0 = start or datetime.fromtimestamp(first, TZ)
        t0 = t0.replace(minute=t0.minute - t0.minute % 15, second=0, microsecond=0)
        if t0.timestamp() < first:
            t0 += timedelta(minutes=15)
        t1 = t0 + timedelta(days=args.days)
        base = t0.timestamp()
        quarters = quarters_from_history(read_prices(args.prices), t0, t1, *_profiles(series, args, base))
    else:
        quarters = _contiguous(build_quarters(args.prices, args.p1, args.solar, args.battery), start, args.days)
    if not quarters:
        ap.error("no contiguous quarters with prices in that period")
    settings = Settings(min_soc=args.min_soc, max_soc=args.max_soc).validated()
    thresholds = Thresholds.of(settings) if args.thresholds else Thresholds()
    battery = Battery(
        args.capacity, args.power, args.power, args.eta, args.eta, reserve_kwh=args.capacity * args.buffer / 100, thresholds=thresholds
    )

    load_w: Profile | None = None
    solar_w: Profile | None = None
    if args.history:
        load_w, solar_w = _profiles(series, args, quarters[0].start.timestamp())
    start_soc = at(series[args.soc_entity], quarters[0].start.timestamp()) if args.soc_entity else None
    days = (quarters[-1].start - quarters[0].start).total_seconds() / 86400
    for label, tariffs in tariff_rules(args.supplier, quarters[0].start.date(), args.rules).items():
        run = run_loop(
            quarters,
            tariffs,
            battery,
            PlannerSettings(buffer_release_hours=args.buffer_release),
            settings,
            load_w,
            solar_w,
            args.sim_eta,
            dt=args.dt,
            start_soc=start_soc,
        )
        print(report(run, f"{label}, {quarters[0].start.astimezone(TZ):%Y-%m-%d %H:%M} + {days:.1f} d"))
        print()
        if args.csv:
            write_csv(args.csv.with_name(f"{args.csv.stem}-{label[:4]}{args.csv.suffix}"), quarters, run)


def _profiles(series: dict[str, Series], args: argparse.Namespace, t0: float) -> tuple[Profile, Profile]:
    """House and solar in W at seconds after ``t0``: house = P1 + solar − battery."""

    def solar_at(t: float) -> float:
        return max(at(series[args.solar_entity], t0 + t), 0.0) if args.solar_entity else 0.0

    def load_at(t: float) -> float:
        p1 = at(series[args.p1_entity], t0 + t)
        bat = at(series[args.battery_entity], t0 + t) if args.battery_entity else 0.0
        return p1 + solar_at(t) - bat

    return load_at, solar_at


if __name__ == "__main__":
    main()
