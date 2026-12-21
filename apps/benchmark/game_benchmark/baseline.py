# SPDX-License-Identifier: GPL-3.0-or-later
"""The board's settings that a fair series needs, looked at when Play is pressed (owner, 20-12-2026: as Win Game Benchmark
does, so nobody has to remember them). FIXED ones have one right value. The others must be as they were at the last
series, so two series compare. So must the GPU's speed, which vkpeak measures once after each start of the board: it
falls when a CU is off. The app changes none of them, but the game's language: the series writes it with the game's
other settings."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from . import board, games, ready
from .profiles import Profile

STATE = "last-settings.json"                            # in the runs folder: what the last series ran with
DESKTOP, SCALE = "1920x1080", "100%"                   # every screen that is on (owner, 21-12-2026)
SPEED, SPEED_STATE = "GPU speed", "gpu-speed.json"      # GFLOPS, and the start of the board it was measured in
SPEED_OFF = 0.03                                        # two CUs are 5%, and two runs of vkpeak differ by 0.1%
NO_VKPEAK = "vkpeak did not measure the GPU's speed."
NOT_COMPARED = ("Update waiting", "Flight Recorder")    # FIXED, or a step of the question
LANGUAGES = {"en-us": "English"}
LANGUAGE_PARTS = {"Subtitles": "subtitles", "VoiceOver": "voices", "OnScreen": "screen texts"}


def _run(*command: str, timeout: int = 30) -> str:
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout).stdout or ""
    except (OSError, subprocess.SubprocessError):
        return ""


def screen(run=_run) -> tuple[str, str]:
    """The mode and the scale of the screens that are on, as KDE has them."""
    try:
        outputs = json.loads(run("kscreen-doctor", "-j") or "{}").get("outputs", [])
    except (ValueError, AttributeError):
        return board.NONE, board.NONE
    modes, scales = [], []
    for output in outputs:
        if not output.get("enabled"):
            continue
        mode = next((m for m in output.get("modes", []) if m.get("id") == output.get("currentModeId")), None)
        if mode:
            size = mode.get("size", {})
            modes.append(f"{size.get('width')}x{size.get('height')} at {round(float(mode.get('refreshRate', 0)))} Hz")
        scales.append(f"{round(float(output.get('scale', 1)) * 100)}%")
    return ", ".join(modes) or board.NONE, ", ".join(scales) or board.NONE


def desktop(mode: str, scale: str) -> dict[str, str]:
    """A line for the screen's size and one for its scale, by their names, when they are not the ones of a series. What
    KDE does not say is left to the comparison with the last series."""
    wrong = {}
    if mode != board.NONE and any(one.partition(" at ")[0] != DESKTOP for one in mode.split(", ")):
        wrong["Screen"] = f"Screen is {mode}. It must be {DESKTOP}."
    if scale != board.NONE and any(one != SCALE for one in scale.split(", ")):
        wrong["Display scale"] = f"Display scale is {scale}. It must be {SCALE}."
    return wrong


def cpu_policy(sys_root: Path = Path("/sys"), run=_run) -> str:
    governor = board._text(sys_root / "devices/system/cpu/cpu0/cpufreq/scaling_governor") or board.NONE
    tuned = run("tuned-adm", "active").strip().rpartition(": ")[2] or board.NONE
    return f"{governor}, tuned {tuned}"


def mitigations(proc: Path = Path("/proc")) -> str:
    """The processor's security mitigations, as the kernel was started: off, or the kernel's default."""
    found = re.search(r"(?:^|\s)mitigations=(\S+)", board._text(proc / "cmdline"))
    return found[1] if found else "default"


def vkpeak(run=_run) -> float | None:
    """The GPU's speed in GFLOPS, in about 8 s: the CUs that work x 0.128 x the clock in MHz. None when vkpeak gives none."""
    program = shutil.which("vkpeak") or str(Path.home() / ".local/bin/vkpeak")
    if not Path(program).is_file():
        return None
    found = re.search(r"fp32-scalar\s*=\s*([\d.]+)", run(program, "0", "fp32-scalar", timeout=60))
    return float(found[1]) if found and float(found[1]) > 0 else None


def languages(profile: Profile, settings: Path) -> list[str]:
    """A line for each of the game's languages that is not the profile's, read from its settings file."""
    wanted = {name: value for name, value in profile.values.items() if name.startswith("/language/")}
    if not wanted:
        return []
    try:
        data = json.loads(settings.read_text(encoding="utf-8-sig"))
        options = {f"{group['group_name']}/{option['name']}": option.get("value")
                   for group in data["data"] for option in group["options"]}
    except (OSError, ValueError, KeyError, TypeError):
        return []
    wrong = []
    for name, value in wanted.items():
        now = options.get(name, value)
        if now != value:
            part = name.rsplit("/", 1)[1]
            wrong.append(f"{profile.title}'s {LANGUAGE_PARTS.get(part, part)} are {now}. "
                         f"They must be {LANGUAGES.get(str(value), value)}.")
    return wrong


class Baseline:
    """Tests give functions of their own for what touches the board."""

    def __init__(self, folder: Path, home: Path, read: Callable[[], dict[str, str]] = board.read,
                 on: Callable[[str], bool] = ready.active, speed: Callable[[], float | None] = vkpeak,
                 extra: Callable[[], dict[str, str]] | None = None) -> None:
        self.folder, self.file, self.home, self.read, self.on, self.speed = folder, folder / STATE, home, read, on, speed
        self.extra = extra or self._extra
        self.now: dict[str, str] = {}                   # what check() found last, for remember()

    @staticmethod
    def _extra() -> dict[str, str]:
        mode, scale = screen()
        return {"CPU policy": cpu_policy(), "Mitigations": mitigations(), "Screen": mode, "Display scale": scale}

    def check(self, profile: Profile, boot: str) -> list[str]:
        """A line for each setting that is not right. None means that a series can start."""
        found = self.read()
        wrong = []
        if found.get("Update waiting") not in ("No", board.NONE, None):
            wrong.append("An update of Bazzite waits for a restart.")
        if self.on(ready.UPDATING):
            wrong.append("Bazzite is updating now. Wait until it is done.")
        pfx = games.prefix(self.home, profile)
        if pfx is not None and profile.settings:
            wrong += languages(profile, pfx / profile.settings)
        self.now = {name: value for name, value in found.items() if name not in NOT_COMPARED}
        self.now.update(self.extra())
        game = games.umu_game(self.home, profile) if profile.heroic else None
        if game is not None:
            self.now["Proton"] = game.proton.name if game.proton else "umu-run's own"
        fixed = desktop(self.now.get("Screen", board.NONE), self.now.get("Display scale", board.NONE))
        wrong += fixed.values()
        last = _read(self.file)
        for name, now in self.now.items():
            if name in last and last[name] != now and name not in fixed:
                wrong.append(f"{name} is {now}. In the last series: {last[name]}.")
        return wrong + self._speed(boot, last.get(SPEED, ""))

    def _speed(self, boot: str, last: str) -> list[str]:
        """Only a speed that is right is kept for the rest of this start, so one that was put right is measured again."""
        measured = _read(self.folder / SPEED_STATE)
        speed = float(measured[SPEED]) if boot and measured.get("boot") == boot and SPEED in measured else self.speed()
        if speed is None:
            return [NO_VKPEAK]
        self.now[SPEED] = f"{speed:.0f}"
        if last and abs(speed / float(last) - 1) > SPEED_OFF:
            return [f"The GPU's speed is {speed:.0f} GFLOPS. In the last series: {last}."]
        self.now[SPEED] = last or self.now[SPEED]       # the first one stays, so small steps never add up
        _write(self.folder / SPEED_STATE, {"boot": boot, SPEED: str(speed)})
        return []

    def remember(self) -> None:
        """A series starts with what check() found: the next one is compared with it."""
        if self.now:
            _write(self.file, {**_read(self.file), **self.now})


def _read(path: Path) -> dict[str, str]:
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(name): str(value) for name, value in found.items()} if isinstance(found, dict) else {}


def _write(path: Path, values: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(values, indent=1), encoding="utf-8")
