# SPDX-License-Identifier: GPL-3.0-or-later
"""What the board does during a run, read by the app itself once a second (owner, 19-12-2026: MangoHud costs time on every
frame, for three numbers): the GPU, the CPU, the power and the memory with core's sensors, and the work and temperature
of the drive the game is on, from the kernel's own counters. Nothing runs in the game."""

from __future__ import annotations

import csv
import re
from pathlib import Path

from bc250_core.sensors import SECTOR, Sensors

from . import board

COLUMNS = {"GPU load": "%", "GPU clock": "MHz", "GPU temp": "°C", "GPU memory": "GB",
           "CPU load": "%", "CPU temp": "°C", "GPU power": "W", "Chip power": "W", "RAM": "GB", "Swap": "GB",
           "SSD read": "MB/s", "SSD write": "MB/s", "SSD busy": "%", "SSD temp": "°C"}
GROUPS = (("GPU", ("GPU load", "GPU clock", "GPU temp", "GPU memory")), ("CPU", ("CPU load", "CPU temp")),
          ("Power", ("GPU power", "Chip power")), ("Memory", ("RAM", "Swap")),
          ("SSD", ("SSD read", "SSD write", "SSD busy", "SSD temp")))
GB = 1024 ** 3
TEMP_EVERY = 10                                     # s between two looks at the drive's temperature, a question to it
NEEDED = ("GPU power", "GPU clock", "GPU temp")     # no run counts without them; a drive may give no temperature
READINGS, FRAMETIMES = "_readings_", "_frametimes_"      # in the name of a run's readings, and of its frame times
Sample = tuple[float | None, ...]                   # the time, then COLUMNS' values


def drive(place: Path, root: Path = Path("/")) -> Path | None:
    """The whole drive *place* is on, in /sys/class/block: the longest mount point above it, its partition's drive, and
    the drive under an encrypted one. None for a place on no drive, such as a network folder."""
    try:
        lines = (root / "proc/self/mountinfo").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    best, source = "", ""
    for line in lines:
        fields, _dash, rest = line.partition(" - ")
        mount = re.sub(r"\\([0-7]{3})", lambda code: chr(int(code[1], 8)), fields.split()[4])    # a space is \040
        if place.is_relative_to(mount) and len(mount) >= len(best):
            best, source = mount, rest.split()[1]
    if not source.startswith("/dev/"):
        return None
    found = root / "sys/class/block" / (root / source[1:]).resolve().name
    while under := sorted(found.glob("slaves/*")):
        found = found.parent / under[0].name
    if (found / "partition").exists():
        found = found.resolve().parent
    return found if (found / "stat").is_file() else None


def _gb(size: int | None) -> float | None:
    return None if size is None else size / GB


def _thousandth(path: Path) -> float | None:
    try:
        return int(path.read_text()) / 1000
    except (OSError, ValueError):
        return None


class Reader:
    """One run's readings. The drive's and the CPU's load are since the reading before, so a first one has none."""

    def __init__(self, sensors: Sensors, disk: Path | None) -> None:
        self.sensors, self.disk = sensors, disk
        self.last: tuple[float, list[int]] | None = None
        self.warm: tuple[float, float | None] | None = None         # the drive's last temperature, and when
        self.sources = sorted(disk.glob("device/hwmon*/**/temp1_input")) if disk else []
        sensors.cpu_load()                                  # counts from now, not from the run before

    def read(self, time: float) -> Sample:
        s = self.sensors
        ram, swap = s.ram(), s.swap()
        return (time, s.gpu_load(), s.gpu_mhz(), s.gpu_temp(), _gb(s.gpu_memory()), s.cpu_load(), s.cpu_temp(),
                s.gpu_watts(), s.chip_watts(), _gb(ram and ram[0]), _gb(swap and swap[0]), *self._work(time), self._temp(time))

    def _work(self, time: float) -> tuple[float | None, float | None, float | None]:
        """Read and written MB a second, and the share of the time the drive had work."""
        try:
            fields = [int(field) for field in (self.disk / "stat").read_text().split()] if self.disk else []
        except (OSError, ValueError):
            fields = []
        last, self.last = self.last, (time, fields) if len(fields) > 9 else None
        if not self.last or not last or time <= last[0]:
            return None, None, None
        read, written, busy = (fields[n] - last[1][n] for n in (2, 6, 9))      # sectors, sectors, ms
        seconds = time - last[0]
        return read * SECTOR / 1e6 / seconds, written * SECTOR / 1e6 / seconds, min(100.0, busy / 10 / seconds)

    def _temp(self, time: float) -> float | None:
        if self.warm is None or time - self.warm[0] >= TEMP_EVERY:
            self.warm = time, next((value for path in self.sources if (value := _thousandth(path)) is not None), None)
        return self.warm[1]


def during(samples: list[Sample], end: float, seconds: float) -> list[Sample]:
    """The readings of the benchmark itself, its last *seconds* up to *end*, without the loading before it; all of them
    when none is in it."""
    return [sample for sample in samples if end - seconds <= sample[0] <= end] or samples


def means(samples: list[Sample]) -> dict[str, str]:
    """The means over the run, as text; a dash for what the board does not give."""
    found = {}
    for column, (name, unit) in enumerate(COLUMNS.items(), 1):
        values = [row[column] for row in samples if row[column] is not None]
        mean = sum(values) / len(values) if values else 0
        digits = 1 if unit == "GB" or mean < 10 and name.startswith("SSD") else 0
        found[name] = f"{mean:.{digits}f} {unit}" if values else board.NONE
    return found


def beside(frametimes: Path) -> Path:
    """The readings' file of a run, beside its frame times."""
    return frametimes.with_name(frametimes.stem.replace(FRAMETIMES, READINGS) + ".csv")


def read(path: Path) -> list[Sample]:
    """The readings write() left, or [] without them. A column the file does not have gives no value."""
    try:
        with path.open(newline="", encoding="utf-8", errors="replace") as fh:
            rows = list(csv.reader(fh))
    except (OSError, csv.Error):
        return []
    names = [name.partition(" (")[0] for name in rows[0]] if rows else []
    places = [names.index(name) if name in names else None for name in ("Time", *COLUMNS)]
    samples = []
    for row in rows[1:]:
        values = [_float(row[at]) if at is not None and at < len(row) else None for at in places]
        if values[0] is not None:
            samples.append(tuple(values))
    return samples


def _float(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def write(path: Path, samples: list[Sample]) -> None:
    """Every reading of a run, its loading too, beside its frame times."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        rows = csv.writer(fh)
        rows.writerow(["Time (s)", *(f"{name} ({unit})" for name, unit in COLUMNS.items())])
        rows.writerows([f"{row[0]:.1f}", *("" if value is None else round(value, 2) for value in row[1:])]
                       for row in samples)
