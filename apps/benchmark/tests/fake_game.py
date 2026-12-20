# SPDX-License-Identifier: GPL-3.0-or-later
"""A board with Shadow of the Tomb Raider on it, for the series: the game answers the keys as the real one did on
17-12-2026. R starts a run that ends at once and writes the results, as the game does at its results screen. Cyberpunk
2077 is the other game: B and Enter run its benchmark, which writes a folder per run."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from game_benchmark import games
from game_benchmark.profiles import CYBERPUNK, SOTTR

BOARD = {"Cores": "8 cores, 16 threads", "CUs": "38 (0x1f,0x1f,0x1f,0x1b)", "GPU clock limit": "1850 MHz",
         "Memory split": "512 MB", "CPU clock limit": "3200 MHz", "Kernel": "7.3.6", "Mesa": "Mesa 26.3.1",
         "Flight Recorder": "Off"}
SECTION = r"[Software\\Eidos Montreal\\Shadow of the Tomb Raider\\Graphics] 1797501451"


def prefix(root: Path) -> Path:
    pfx = root / "pfx"
    pfx.mkdir(parents=True, exist_ok=True)
    (pfx / "user.reg").write_text(f'WINE REGISTRY Version 2\n\n{SECTION}\n#time=1dd8e0d0868acd6\n"VSync"=dword:00000001\n'
                                  '"AA"=dword:00000002\n\n[Software\\\\Other] 1\n"X"=dword:00000001\n', encoding="utf-8")
    return pfx


def settings(**changed: str) -> str:
    values = {**SOTTR.checked, **changed}
    return "".join(f"{name}={value}\r\n" for name, value in values.items())


class FakeMachine:
    def __init__(self, root: Path) -> None:
        self.pfx = prefix(root)
        self.folder = games.documents(self.pfx, SOTTR)
        self.folder.mkdir(parents=True)
        self.log = self.folder / SOTTR.log
        self.clock = time.time()
        self.on = False
        self.pressed: list[str] = []
        self.boards = [dict(BOARD)]             # one a read; the last stays
        self.by_hand_after: int | None = None   # the keys do not start a run; it starts by hand after so many waits
        self.waits = 0
        self.wrong: dict[str, str] = {}         # settings a run has otherwise
        self.desktop = SOTTR.desktop
        self.runs = 0
        self.focused = 0
        self.cpu = 0
        self.frozen_run: int | None = None      # the run during which the game stops
        self.killed = 0
        self.boot_id = "boot-1"
        self.recorder_calls: list[bool] = []
        self.password = True                    # given at pkexec's question
        self.paused_units: list[list[str]] = []
        self.timer = False                      # uupd.timer, Bazzite's updates
        self.checks = 0
        self.remembered = 0
        self.not_right: list[str] = []          # what settings_check() finds
        self.programs: list = []                # the open programs the question lists
        self.rows: list = []                    # its steps
        self.portal_quits = 0                   # the portal asked to close
        self.portal_stays = False               # the portal answers that it is busy
        self.pointer = 0
        self.freezes: list[float] = []          # clock times the game logs a freeze
        self.keys_at: list[tuple[str, float]] = []
        self.loads: float | None = 14.0         # s after Enter that the way back to the title ends; None: not seen
        self.hud = False                        # MangoHud runs in the game
        self.watts: float | None = 26.0         # the GPU's, as the board gives them

    def missing(self) -> list[str]:
        return []

    def board(self) -> dict[str, str]:
        return self.boards.pop(0) if len(self.boards) > 1 else self.boards[0]

    def running(self, program: str) -> bool:
        return self.on

    def wine_running(self) -> bool:
        return False

    def prefix(self, profile) -> Path:
        return self.pfx

    def launch(self, profile) -> str:
        self.on = True
        self.log.write_text(f"> [Validate Settings] Desktop settings ({self.desktop}, Multi-monitor: off)\r\n",
                            encoding="utf-8")
        return ""

    def window(self, title: str):
        return (790, 444) if self.on else None

    def focus(self, title: str) -> None:
        self.focused += 1

    def start_keys(self) -> bool:
        return True

    def stop_keys(self) -> None:
        pass

    def cpu_time(self, program: str):
        if not self.on:
            return None
        if self.frozen_run != self.runs:
            self.cpu += 1
        return self.cpu

    def kill(self, profile, pfx) -> None:
        self.killed += 1
        self.on = False

    def pause(self, units: list[str]) -> bool:
        self.paused_units.append(list(units))
        if "uupd.timer" in units and self.password:
            self.timer = False
        return self._recorder(False)

    def resume(self, units: list[str]) -> bool:
        if "uupd.timer" in units:
            self.timer = True
        return self._recorder(True)

    def active(self, unit: str) -> bool:
        return self.timer if unit == "uupd.timer" else self.board().get("Flight Recorder") == "On"

    def settings_check(self, profile) -> list[str]:
        self.checks += 1
        return list(self.not_right)

    def remember_settings(self) -> None:
        self.remembered += 1

    def open_programs(self) -> list:
        return list(self.programs)

    def steps(self) -> list:
        return list(self.rows)

    def quit_portal(self) -> bool:
        self.portal_quits += 1
        return not self.portal_stays

    def _recorder(self, on: bool) -> bool:
        self.recorder_calls.append(on)
        if self.password:
            self.boards = [{**read, "Flight Recorder": "On" if on else "Off"} for read in self.boards]
        return self.password

    def pointer_away(self) -> None:
        self.pointer += 1

    def mangohud(self, program: str) -> bool:
        return self.hud

    def start_reading(self, profile) -> None:
        pass

    def reading(self):
        return self.clock, 97.0, 1850, 58.0, 4.6, 55.0, 70.0, self.watts, 95.0, 6.1, None, 12.5, 0.25, 3.0, None

    def gpu_load(self) -> float | None:
        """The loading screen of Cyberpunk 2077 lasts from 2 to 14 s after Enter."""
        if self.loads is None:
            return None
        since = self.clock - self.keys_at[-1][1]
        return 85.0 if 2 <= since < self.loads else 12.0

    def boot(self) -> str:
        return self.boot_id

    def last_boot_kernel(self) -> str:
        return "amdgpu: ring gfx timeout\n"

    def first_key_at(self, name: str) -> float:
        return next(at for key, at in self.keys_at if key == name)

    def press(self, name: str) -> bool:
        self.pressed.append(name)
        self.keys_at.append((name, self.clock))
        if name == "r" and self.by_hand_after is None:
            if self.frozen_run == self.runs + 1:
                self.runs += 1                  # it starts, and never ends
                with self.log.open("a", encoding="utf-8") as fh:
                    fh.write(f"> {SOTTR.started}\r\n")
                return True
            self.run()
        if self.pressed[-7:] == ["esc", "esc", "esc", "down", "down", "enter", "enter"]:
            self.on = False
        return True

    def run(self) -> None:
        self.runs += 1
        stamp = f"2026-12-17_11.{20 + self.runs:02d}.00"
        with self.log.open("a", encoding="utf-8") as fh:
            fh.write(f"> {SOTTR.started}\r\n> {SOTTR.stopped}\r\n> {SOTTR.shown} Monitor #0\r\n")
        result = self.folder / f"SOTTR_BC250-1_{stamp}.txt"
        result.write_text(f"\tAverage FPS: {70 + self.runs}.5\r\n\t\tNum Frames: 12000\r\n\r\nSettings:\r\n\r\n"
                          f"{settings(**self.wrong)}\x00", encoding="utf-8")
        frames = self.folder / f"SOTTR_BC250-1_frametimes_{stamp}.txt"
        frames.write_text("Frame, Time (ms), Delta (ms) , Memory (mb)\r\n" +
                          "".join(f"{n:5d},{n * 13.0:.3f},{0 if n == 1 else 13.0:.3f},5248\r\n" for n in range(1, 400)),
                          encoding="utf-8")
        for path in (result, frames):
            os.utime(path, (self.clock, self.clock))

    def sleep(self, seconds: float) -> None:
        self.clock += seconds
        self.waits += 1
        while self.freezes and self.freezes[0] <= self.clock:
            self.freezes.pop(0)
            with self.log.open("a", encoding="utf-8") as fh:
                fh.write(f"> [Epic] LogEOS: {SOTTR.frozen} 23.2671\r\n")
        if self.by_hand_after is not None and self.waits >= self.by_hand_after:
            self.by_hand_after = None
            self.run()                          # started by hand

    def now(self) -> float:
        return self.clock


def cyberpunk_settings(**changed: object) -> dict:
    """A UserSettings.json with the agreed values, and *changed* (group/name: value) otherwise."""
    groups: dict[str, list[dict]] = {}
    for name, value in {**CYBERPUNK.values, **changed}.items():
        group, option = name.rsplit("/", 1)
        entry = {"name": option, "type": "string_list", "value": value, "index": 0}
        if option == "LODPreset":
            entry.update(values=["Low", "Medium", "High"], index=2 if value == "High" else 0)
        groups.setdefault(group, []).append(entry)
    return {"version": 154, "data": [{"group_name": group, "options": options} for group, options in groups.items()]}


class FakeCyberpunk(FakeMachine):
    """Cyberpunk 2077 from Heroic: no log, its settings in a JSON file, a folder per run in benchmarkResults."""

    def __init__(self, root: Path) -> None:
        FakeMachine.__init__(self, root)
        self.folder = games.documents(self.pfx, CYBERPUNK) / CYBERPUNK.results
        self.folder.mkdir(parents=True)
        self.settings_file = self.pfx / CYBERPUNK.settings
        self.settings_file.parent.mkdir(parents=True)
        self.settings_file.write_text(json.dumps(cyberpunk_settings(**{"/graphics/presets/ResolutionScaling": "FSR2",
                                                                     "/graphics/advanced/LODPreset": "Low"})),
                                      encoding="utf-8")

    def launch(self, profile) -> str:
        self.on = True
        return ""

    def press(self, name: str) -> bool:
        self.pressed.append(name)
        self.keys_at.append((name, self.clock))
        if self.pressed[-2:] == ["b", "enter"] and self.by_hand_after is None:
            self.run()
        if self.pressed[-4:] == ["left", "left", "up", "enter"]:
            self.on = False                     # Quit Game
        return True

    def run(self) -> None:
        self.runs += 1
        stamp = f"2026-12-17_19-{10 + self.runs:02d}-00"
        run = self.folder / f"benchmark_{stamp}"
        run.mkdir()
        data = {"averageFps": 58.5 + self.runs, "frameNumber": 3800, "renderWidth": 1920, "renderHeight": 1080,
                "windowMode": 2, "verticalSync": False, "fpsClamp": -1, "upscalingType": 0,
                "frameGenerationType": 0, "textureQualityPresetLocalizedName": "UI-Settings-Video-QualitySetting-High",
                "DLSSEnabled": False, "FSR2Enabled": False, "FSR3Enabled": False, "FSR4Enabled": False,
                "XeSSEnabled": False, "DRSEnabled": False, "rayTracingEnabled": False,
                "rayTracedPathTracingEnabled": False, **self.wrong}
        (run / games.FRAMES).write_text("Frame index, Frame time (ms), DLSS Frame Generation (ms), FSR3 Frame "
                                        "Generation (ms), XeSS Frame Generation (ms), CPU memory (MB), GPU memory (MB)\n"
                                        + "".join(f"{n}, 17.00, 17.00, 17.00, 17.00, 0.00\n" for n in range(400)),
                                        encoding="utf-8")
        (run / games.SUMMARY).write_text(json.dumps({"RootType": "worldBenchmarkSummary", "Data": data}),
                                         encoding="utf-8")
        for path in (run / games.FRAMES, run / games.SUMMARY):
            os.utime(path, (self.clock, self.clock))
