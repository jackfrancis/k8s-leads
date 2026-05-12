"""Compute quarterly snapshot dates."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

# The schema we rely on (`leadership.chairs`) was introduced 2018-03-15.
DEFAULT_START = date(2018, 3, 15)


@dataclass(frozen=True)
class Quarter:
    label: str  # e.g. "2024-Q1"
    end_date: date  # last day of the quarter


def _quarter_end(year: int, q: int) -> date:
    """Last day of quarter `q` (1..4) in `year`."""
    if q == 1:
        return date(year, 3, 31)
    if q == 2:
        return date(year, 6, 30)
    if q == 3:
        return date(year, 9, 30)
    if q == 4:
        return date(year, 12, 31)
    raise ValueError(f"invalid quarter {q!r}")


def quarters_between(start: date, end: date) -> list[Quarter]:
    """All quarter ends in [start, end], inclusive. Quarters whose end is
    after `end` are dropped; the last entry may be replaced by `end` itself
    so the most recent state is always included."""
    if end < start:
        return []
    out: list[Quarter] = []
    # Start at the first quarter whose end is >= start.
    year = start.year
    for q in (1, 2, 3, 4):
        if _quarter_end(year, q) >= start:
            cur_year, cur_q = year, q
            break
    else:  # pragma: no cover - unreachable
        cur_year, cur_q = year + 1, 1

    while True:
        qend = _quarter_end(cur_year, cur_q)
        if qend > end:
            break
        out.append(Quarter(label=f"{cur_year}-Q{cur_q}", end_date=qend))
        cur_q += 1
        if cur_q > 4:
            cur_q = 1
            cur_year += 1

    # If `end` falls partway through a quarter, append a synthetic snapshot
    # for the most recent state so users always see "today".
    if not out or out[-1].end_date < end:
        # Determine the in-progress quarter label
        if 1 <= end.month <= 3:
            inflight_q = 1
        elif 4 <= end.month <= 6:
            inflight_q = 2
        elif 7 <= end.month <= 9:
            inflight_q = 3
        else:
            inflight_q = 4
        # Only append if it's beyond the last completed quarter we already added
        if not out or _quarter_end(end.year, inflight_q) > out[-1].end_date:
            out.append(Quarter(label=f"{end.year}-Q{inflight_q}*", end_date=end))

    return out


def today() -> date:
    return date.today()
