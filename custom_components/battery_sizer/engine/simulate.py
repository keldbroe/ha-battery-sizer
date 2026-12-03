"""Hour-by-hour battery simulation with day-ahead planning.

Danish day-ahead prices for tomorrow are published around 13:00. The
simulation therefore plans once a day at 13:00 (local time), looking ahead to
the end of the next day, and carries out the first 24 hours of that plan
before planning again. The battery's charge at that moment carries over to
the next plan.

A plan moves energy from a *source* to a later *sink*:

- sources: solar surplus (worth its sell price, since it could have been
  sold), the grid (at the full buy price), and what is already in the battery
  (already paid for);
- sinks: the home's own purchases (worth the buy price) and sale to the grid
  (worth the sell price).

Every (source, sink) pair with a positive gain is ranked, and energy is moved
along the best pairs first, as far as power, capacity and the hour's energy
allow. That is why the most expensive hours are covered first, and why cheap
hours are simply left to the grid when there is not enough stored energy.
"""

from __future__ import annotations

from array import array
from collections.abc import Sequence
from datetime import datetime, timedelta
from operator import itemgetter
from zoneinfo import ZoneInfo

from .models import Battery, Hour, HourResult, SimulationResult, Strategy, Totals

PLAN_HOUR = 13
_EPS = 1e-9

_INIT = 0
_SOLAR = 1
_GRID = 2
_HOME = 0
_SELL = 1

# A candidate (source, sink) pair is packed into one int, so a whole year of
# ranked pairs fits in compact arrays: sink kind (1 bit), sink index (8 bits),
# source kind (2 bits), source index + 1 (the rest). A window is at most 36
# hours long, so the indexes fit.
_INDEX_BITS = 8
_INDEX_MASK = (1 << _INDEX_BITS) - 1


def simulate(
    hours: Sequence[Hour],
    battery: Battery,
    strategy: Strategy,
    *,
    tz: ZoneInfo,
    keep_hourly: bool = False,
) -> SimulationResult:
    """Run one battery over ``hours`` (one entry per hour, any order).

    With ``keep_hourly`` the result also lists every hour's charging,
    discharging and stored energy, for charts and checks. To run many
    batteries over the same hours, make one ``Timeline`` and call its
    ``simulate``: the work that does not depend on the battery is then done
    once.
    """
    return Timeline(hours, tz).simulate(battery, strategy, keep_hourly=keep_hourly)


class _Actions:
    """What the battery did in each hour, all in kWh on the AC side."""

    __slots__ = ("charge_grid", "charge_solar", "to_grid", "to_home")

    def __init__(self, count: int) -> None:
        self.charge_solar = [0.0] * count
        self.charge_grid = [0.0] * count
        self.to_home = [0.0] * count
        self.to_grid = [0.0] * count


class Timeline:
    """The hours in order, with what every battery shares worked out once.

    That is the planning windows, each hour's month and cost without a
    battery, and per strategy the ranked (source, sink) pairs of every
    window. A run in which the capacity never limited the plan is also
    kept: a larger battery would do exactly the same, so its actions are
    reused rather than planned again.
    """

    def __init__(self, hours: Sequence[Hour], tz: ZoneInfo) -> None:
        """Sort the hours and find the planning windows."""
        self.tz = tz
        self.hours = sorted(hours, key=lambda hour: hour.start)
        self.windows = _windows(self.hours, tz)
        local = [hour.start.astimezone(tz) for hour in self.hours]
        self.months = [(moment.year, moment.month) for moment in local]
        self.baseline = [
            hour.import_kwh * hour.buy_price - hour.export_kwh * hour.sell_price
            for hour in self.hours
        ]
        self._orders: dict[tuple, list[array]] = {}
        self._unlimited: dict[tuple, tuple[float, _Actions]] = {}

    def simulate(
        self, battery: Battery, strategy: Strategy, *, keep_hourly: bool = False
    ) -> SimulationResult:
        """Run one battery; see ``simulate``."""
        count = len(self.hours)
        usable = battery.usable_kwh
        if usable <= _EPS or not count:
            actions = _Actions(count)
        else:
            key = (
                strategy,
                battery.power_kw,
                battery.round_trip_efficiency,
                battery.wear_cost_per_kwh,
                battery.grid_limit_kw,
            )
            known = self._unlimited.get(key)
            if known is not None and known[0] <= usable:
                actions = known[1]
            else:
                actions, limited = self._run_plans(battery, strategy)
                if not limited and (known is None or usable < known[0]):
                    self._unlimited[key] = (usable, actions)
        return _summarize(self, actions, battery, strategy, keep_hourly)

    def _ranked(self, strategy: Strategy, eta: float, wear: float) -> list[array]:
        key = (strategy, eta, wear)
        orders = self._orders.get(key)
        if orders is None:
            orders = [
                _rank(self.hours[start:end], strategy, eta, wear)
                for start, _executed, end in self.windows
            ]
            self._orders[key] = orders
        return orders

    def _run_plans(self, battery: Battery, strategy: Strategy) -> tuple[_Actions, bool]:
        """Plan window by window; return the actions and if capacity limited."""
        hours = self.hours
        actions = _Actions(len(hours))
        orders = self._ranked(
            strategy, battery.round_trip_efficiency, battery.wear_cost_per_kwh
        )
        soc = 0.0
        limited = False
        for (start, executed, end), order in zip(self.windows, orders, strict=True):
            plan, soc_path, window_limited = _plan(
                hours[start:end], order, soc, battery
            )
            limited = limited or window_limited
            done = executed - start
            actions.charge_solar[start:executed] = plan.charge_solar[:done]
            actions.charge_grid[start:executed] = plan.charge_grid[:done]
            actions.to_home[start:executed] = plan.to_home[:done]
            actions.to_grid[start:executed] = plan.to_grid[:done]
            soc = soc_path[done - 1]
        return actions, limited


def _windows(hours: Sequence[Hour], tz: ZoneInfo) -> list[tuple[int, int, int]]:
    """Return (start, executed, end) for every plan.

    A plan made at ``hours[start]`` sees the hours up to ``end`` and is
    carried out up to ``executed``, where the next plan starts.
    """
    windows: list[tuple[int, int, int]] = []
    start = 0
    count = len(hours)
    while start < count:
        plan_time = hours[start].start
        execute_until = _next_plan_time(plan_time, tz)
        horizon_end = _horizon_end(plan_time, tz)
        end = start
        while end < count and hours[end].start < horizon_end:
            end += 1
        executed = start
        while executed < end and hours[executed].start < execute_until:
            executed += 1
        executed = max(executed, start + 1)
        windows.append((start, executed, end))
        start = executed
    return windows


def _next_plan_time(moment: datetime, tz: ZoneInfo) -> datetime:
    """Return the first 13:00 (local) strictly after ``moment``."""
    local = moment.astimezone(tz)
    candidate = local.replace(hour=PLAN_HOUR, minute=0, second=0, microsecond=0)
    if candidate <= local:
        candidate = _local_midnight(local.date() + timedelta(days=1), tz).replace(
            hour=PLAN_HOUR
        )
    return candidate


def _horizon_end(moment: datetime, tz: ZoneInfo) -> datetime:
    """Return the end of the last day whose prices are known at ``moment``.

    Before 13:00 only today's prices are known; from 13:00 also tomorrow's.
    """
    local = moment.astimezone(tz)
    days = 2 if local.hour >= PLAN_HOUR else 1
    return _local_midnight(local.date() + timedelta(days=days), tz)


def _local_midnight(day, tz: ZoneInfo) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=tz)


def _rank(window: Sequence[Hour], strategy: Strategy, eta: float, wear: float) -> array:
    """Return the window's (source, sink) pairs with a gain, best first.

    The battery's charge at the start of the window is a source too. It is
    always listed; the plan skips it when the battery starts empty.
    """
    if len(window) > _INDEX_MASK:
        raise ValueError("a planning window is longer than the engine supports")
    sources: list[tuple[int, int, float]] = [(_INIT, -1, 0.0)]
    sinks: list[tuple[int, int, float]] = []
    for index, hour in enumerate(window):
        if hour.export_kwh > _EPS:
            sources.append((_SOLAR, index, hour.sell_price))
        if strategy is Strategy.GRID_TRADING:
            sources.append((_GRID, index, hour.buy_price))
        if hour.import_kwh > _EPS:
            sinks.append((_HOME, index, hour.buy_price))
        if strategy is not Strategy.SELF_CONSUMPTION:
            sinks.append((_SELL, index, hour.sell_price))

    candidates: list[tuple[float, int]] = []
    append = candidates.append
    for source_kind, source_index, cost in sources:
        source_code = ((source_index + 1) << 2 | source_kind) << _INDEX_BITS
        for sink_kind, sink_index, value in sinks:
            if sink_index <= source_index:
                continue
            gain = eta * (value - wear) - cost
            if gain > _EPS:
                append((gain, (source_code | sink_index) << 1 | sink_kind))
    # A stable sort: pairs with the same gain keep the order they were listed.
    candidates.sort(key=itemgetter(0), reverse=True)
    return array("I", [code for _gain, code in candidates])


def _plan(
    window: Sequence[Hour],
    order: array,
    initial_soc: float,
    battery: Battery,
) -> tuple[_Actions, list[float], bool]:
    """Plan one window greedily along the ranked pairs.

    Return per-hour actions, the end-of-hour charge, and whether the
    battery's capacity limited the plan anywhere.
    """
    count = len(window)
    eta = battery.round_trip_efficiency
    power = battery.power_kw
    usable = battery.usable_kwh
    grid_limit = battery.grid_limit_kw
    imports = [hour.import_kwh for hour in window]
    exports = [hour.export_kwh for hour in window]
    plan = _Actions(count)
    charge_solar = plan.charge_solar
    charge_grid = plan.charge_grid
    to_home = plan.to_home
    to_grid = plan.to_grid
    soc = [initial_soc] * count
    init_left = initial_soc
    limited = False

    for code in order:
        sink_kind = code & 1
        code >>= 1
        j = code & _INDEX_MASK
        code >>= _INDEX_BITS
        source_kind = code & 3
        i = (code >> 2) - 1
        if source_kind == _INIT and init_left <= _EPS:
            continue
        if charge_solar[j] + charge_grid[j] > _EPS:
            continue
        discharging = to_home[j] + to_grid[j]
        if sink_kind == _HOME:
            deliverable = min(imports[j] - to_home[j], power - discharging)
        else:
            deliverable = power - discharging
            if grid_limit is not None:
                deliverable = min(deliverable, grid_limit - exports[j] - to_grid[j])
        if deliverable <= _EPS:
            continue
        stored = deliverable / eta
        if source_kind == _INIT:
            stored = min(stored, init_left)
        else:
            if to_home[i] + to_grid[i] > _EPS:
                continue
            room = power - (charge_solar[i] + charge_grid[i])
            if source_kind == _SOLAR:
                room = min(room, exports[i] - charge_solar[i])
            elif grid_limit is not None:
                room = min(room, grid_limit - imports[i] - charge_grid[i])
            stored = min(stored, room)
            space = usable - max(soc[i:j])
            if space < stored:
                stored = space
                limited = True
        if stored <= _EPS:
            continue
        if source_kind == _INIT:
            init_left -= stored
            soc[j:] = [value - stored for value in soc[j:]]
        else:
            if source_kind == _SOLAR:
                charge_solar[i] += stored
            else:
                charge_grid[i] += stored
            soc[i:j] = [value + stored for value in soc[i:j]]
        if sink_kind == _HOME:
            to_home[j] += stored * eta
        else:
            to_grid[j] += stored * eta
    return plan, soc, limited


def _summarize(
    timeline: Timeline,
    actions: _Actions,
    battery: Battery,
    strategy: Strategy,
    keep_hourly: bool,
) -> SimulationResult:
    """Add up the hours month by month; months and years follow in order."""
    hours = timeline.hours
    eta = battery.round_trip_efficiency
    usable = battery.usable_kwh
    wear = battery.wear_cost_per_kwh
    charge_solar = actions.charge_solar
    charge_grid = actions.charge_grid
    to_home = actions.to_home
    to_grid = actions.to_grid
    baseline = timeline.baseline
    months = timeline.months
    by_month: dict[tuple[int, int], Totals] = {}
    hourly: list[HourResult] | None = [] if keep_hourly else None
    stored = 0.0
    month: Totals | None = None
    current: tuple[int, int] | None = None
    for index, hour in enumerate(hours):
        if months[index] != current:
            current = months[index]
            month = by_month.get(current)
            if month is None:
                month = by_month[current] = Totals()
        solar = charge_solar[index]
        grid = charge_grid[index]
        home = to_home[index]
        sold_battery = to_grid[index]
        delivered = home + sold_battery
        bought = hour.import_kwh - home + grid
        sold = hour.export_kwh - solar + sold_battery
        month.hours += 1
        month.baseline_cost += baseline[index]
        month.cost += bought * hour.buy_price - sold * hour.sell_price
        month.wear_cost += delivered * wear
        month.delivered_to_home_kwh += home
        month.sold_from_battery_kwh += sold_battery
        month.charged_from_solar_kwh += solar
        month.charged_from_grid_kwh += grid
        if usable > _EPS:
            month.full_cycles += delivered / eta / usable
        if hourly is not None:
            stored += solar + grid - delivered / eta
            hourly.append(
                HourResult(
                    start=hour.start,
                    charged_from_solar=solar,
                    charged_from_grid=grid,
                    delivered_to_home=home,
                    sold_from_battery=sold_battery,
                    stored_kwh=stored,
                )
            )
    total = Totals()
    by_year: dict[int, Totals] = {}
    for (year, _month), totals in by_month.items():
        total.add(totals)
        by_year.setdefault(year, Totals()).add(totals)
    return SimulationResult(
        battery=battery,
        strategy=strategy,
        total=total,
        by_year=by_year,
        by_month=by_month,
        hourly=hourly,
    )
