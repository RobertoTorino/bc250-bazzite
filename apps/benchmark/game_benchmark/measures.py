# SPDX-License-Identifier: GPL-3.0-or-later
"""What MangoHud measured of the GPU during a run (owner, 17-12-2026): its power, clock and temperature, the mean
over the rows of the game's MangoHud log between the run's start and end. A log's name holds the time it began, and
each row the nanoseconds since then."""

from __future__ import annotations

import csv
import datetime
import re
from pathlib import Path

from . import board

COLUMNS = {"GPU power": ("gpu_power", "W"), "GPU clock": ("gpu_core_clock", "MHz"), "GPU temp": ("gpu_temp", "°C")}
_BEGAN = re.compile(r"_(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})\.csv$")


def began(log: Path) -> float | None:
    match = _BEGAN.search(log.name)
    if not match:
        return None
    return datetime.datetime.strptime(match.group(1), "%Y-%m-%d_%H-%M-%S").timestamp()


def find(folders: list[Path], program: str, start: float) -> Path | None:
    """The newest MangoHud log of *program* that began before *start*."""
    stem = Path(program).stem
    logs = [log for folder in folders for log in folder.glob(f"{stem}_*.csv")
            if (time := began(log)) is not None and time <= start]
    return max(logs, key=began, default=None)


def between(folders: list[Path], program: str, start: float, end: float) -> list[Path]:
    """The MangoHud logs of *program* that began between *start* and *end*."""
    stem = Path(program).stem
    return [log for folder in folders for log in folder.glob(f"{stem}_*.csv")
            if (time := began(log)) is not None and start <= time <= end]


def measure(log: Path, start: float, end: float) -> dict[str, str]:
    """The means between *start* and *end*, as text; a dash when MangoHud has none."""
    zero = began(log)
    sums = {name: [0.0, 0] for name in COLUMNS}
    try:
        with log.open(newline="", encoding="utf-8", errors="replace") as fh:
            rows = csv.reader(fh)
            header: list[str] = []
            for row in rows:
                if row and row[0] == "fps":
                    header = row
                    break
            if zero is None or "elapsed" not in header:
                raise ValueError
            at = header.index("elapsed")
            where = {name: header.index(column) for name, (column, _unit) in COLUMNS.items() if column in header}
            for row in rows:
                try:
                    time = zero + int(row[at]) / 1e9
                except (IndexError, ValueError):
                    continue
                if time < start:
                    continue
                if time > end:
                    break
                for name, column in where.items():
                    try:
                        sums[name][0] += float(row[column])
                        sums[name][1] += 1
                    except (IndexError, ValueError):
                        pass
    except (OSError, ValueError):
        return {name: board.NONE for name in COLUMNS}
    return {name: f"{total / count:.0f} {COLUMNS[name][1]}" if count else board.NONE
            for name, (total, count) in sums.items()}
