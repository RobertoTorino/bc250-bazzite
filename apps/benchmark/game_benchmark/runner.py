# SPDX-License-Identifier: GPL-3.0-or-later
"""A series of runs of a game's own benchmark, with nobody at the keys (owner, 17-12-2026). The agreed settings are
written first. The board is read before every run and must stay as it was at the start. The first run builds the
shaders and warms the board, so it does not count. The game's results file must show the agreed settings, or the
series stops. The frame times of the runs that count are copied to the app's runs folder, where Compare finds them.
When the keys do not reach the benchmark, the series waits for it to be started by hand.

The series watches every run (owner, 17-12-2026: a frozen board meant starting all over again). A run that does not
end in time, or whose game stops using the CPU, hung: the game is ended by force. The series keeps its state in
series.json in the runs folder after every step. After a hang, or a restart of the whole board, Resume goes on with
the runs that are left, after a new warm-up."""

from __future__ import annotations

import datetime
import json
import os
import shutil
import signal
import socket
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from bc250_core.platform import xdg_open

from . import APP_ID, board, games, keys, logs, measures, overlay
from .profiles import POINTER, Profile

RUNS, WARM_UP = 5, 1                    # owner, 17-12-2026: one warm-up and four that count, on every game
COUNTED = RUNS - WARM_UP
STATE = "series.json"                   # in the runs folder
STALL = 60                              # s without CPU time for the game: it hung
PASSWORD_WAIT = 120                     # s for the password that stops Nexus Flight Recorder
# Run as root by pkexec: stops the recorder, waits while the flag file is there and the app runs, starts it again.
_HELPER = 'systemctl stop "$1" || exit 1; while [ -e "$2" ] && kill -0 "$3" 2>/dev/null; do sleep 2; done; '           'systemctl start "$1"'
POLL = 1.0                              # s between two looks at the game
WINDOW_WAIT = 180                       # s for the launcher, the first start of a prefix is slow
START_WAIT = 30                         # s for a run to start after its keys
BY_HAND = 600                           # s to start it by hand after that
RUN_WAIT = 900                          # s for a run to end
RESULTS_WAIT = 30                       # s for its results file
SHOWN_WAIT = 60                         # s for the results screen
SETTLE = 3                              # s after it shows, before a key
QUIET = 15                              # s without a freeze in the game's log before keys go in
CALM_WAIT = 240                         # s at most for that quiet
RETRY = 15                              # s before the keys of a run that did not start are pressed once more
QUIT_WAIT = 60                          # s for the game to end
WINE_WAIT = 30                          # s for Wine to stop writing the registry
LOG_WAIT = 30                           # s for MangoHud's log of the game, once it shows its main menu


class Stopped(Exception):
    """Why the series stopped, as the window says it."""


def _commands(path: Path) -> str:
    try:
        return path.read_bytes().replace(b"\0", b" ").decode("utf-8", errors="replace")
    except OSError:
        return ""


def _prefix_of(process: Path) -> Path | None:
    """The WINEPREFIX of a process; its environment is split by 0 bytes, and a prefix of Heroic's has spaces."""
    try:
        values = process.joinpath("environ").read_bytes().split(b"\0")
    except OSError:
        return None
    found = next((value[len(b"WINEPREFIX="):] for value in values if value.startswith(b"WINEPREFIX=")), None)
    return Path(found.decode("utf-8", errors="replace")).resolve() if found else None


class Machine:
    """What a series does on the board. Tests use one of their own."""

    def __init__(self, home: Path, proc: Path = Path("/proc")) -> None:
        self.home, self.proc, self.keys = home, proc, keys.Keys()
        self.flag = keys.runtime() / f"{APP_ID}.recorder"     # while it is there, Nexus Flight Recorder stays off
        self.helper: subprocess.Popen | None = None

    def missing(self) -> list[str]:
        return keys.missing()

    def board(self) -> dict[str, str]:
        return board.read()

    def running(self, program: str) -> bool:
        return any(program in _commands(path / "cmdline") for path in self.proc.glob("[0-9]*"))

    def wine_running(self) -> bool:
        return any(_commands(path / "comm").strip() == "wineserver" for path in self.proc.glob("[0-9]*"))

    def prefix(self, profile: Profile) -> Path | None:
        return games.prefix(self.home, profile)

    def launch(self, profile: Profile) -> bool:
        address = games.launch_address(self.home, profile)
        return address is not None and xdg_open(address)

    def window(self, title: str) -> tuple[int, int] | None:
        return keys.window(title)

    def focus(self, title: str) -> None:
        keys.focus(title)

    def start_keys(self) -> bool:
        return self.keys.start()

    def press(self, name: str) -> bool:
        return self.keys.press(name)

    def stop_keys(self) -> None:
        self.keys.stop()

    def cpu_time(self, program: str) -> float | None:
        """The CPU time of the game's processes, in clock ticks; None when none runs."""
        total, found = 0, False
        for path in self.proc.glob("[0-9]*"):
            if program in _commands(path / "cmdline"):
                try:
                    fields = (path / "stat").read_text().rsplit(")", 1)[1].split()
                    total += int(fields[11]) + int(fields[12])          # utime and stime
                    found = True
                except (OSError, IndexError, ValueError):
                    continue
        return total if found else None

    def kill(self, profile: Profile, pfx: Path | None) -> None:
        """Ends the game by force, and the Wine server of its prefix."""
        for path in self.proc.glob("[0-9]*"):
            mine = profile.program in _commands(path / "cmdline")
            if not mine and pfx is not None and _commands(path / "comm").strip() == "wineserver":
                mine = _prefix_of(path) in (pfx.resolve(), (pfx / "pfx").resolve())
            if mine:
                try:
                    os.kill(int(path.name), signal.SIGKILL)
                except (OSError, ValueError):
                    pass

    def boot(self) -> str:
        return _commands(self.proc / "sys/kernel/random/boot_id").strip()

    def last_boot_kernel(self) -> str:
        """The kernel's last lines before the restart: what it saw of the hang."""
        try:
            return subprocess.run(["journalctl", "-k", "-b", "-1", "-n", "60", "--no-pager", "-o", "short-iso"],
                                  capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError):
            return ""

    def pause_recorder(self) -> bool:
        """Stops Nexus Flight Recorder until resume_recorder(), or until the app ends. One helper does both, so
        pkexec asks for the password once, at the start (17-12-2026: a question at the end was behind the game)."""
        self.flag.touch()
        try:
            self.helper = subprocess.Popen(["pkexec", "/bin/sh", "-c", _HELPER, "sh", board.RECORDER, str(self.flag),
                                            str(os.getpid())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            self.flag.unlink(missing_ok=True)
            return False
        ends = time.monotonic() + PASSWORD_WAIT
        while time.monotonic() < ends:
            if board.recorder() == "Off":
                return True
            if self.helper.poll() is not None:
                break
            time.sleep(POLL)
        self.flag.unlink(missing_ok=True)
        return False

    def resume_recorder(self) -> bool:
        self.flag.unlink(missing_ok=True)
        ends = time.monotonic() + 15
        while time.monotonic() < ends:
            if board.recorder() == "On":
                return True
            time.sleep(POLL)
        return False

    def pointer_away(self) -> None:
        self.keys.pointer_away()

    def overlay(self, profile: Profile, text: str | None) -> bool:
        if text is None:
            overlay.remove(profile)
            return True
        return overlay.show(profile, text)

    def mangohud_logs(self, program: str, start: float, end: float) -> list[Path]:
        return measures.between(logs.mangohud_folders(self.home), program, start, end)

    def measure_log(self, program: str, start: float) -> Path | None:
        return measures.find(logs.mangohud_folders(self.home), program, start)

    def measure(self, program: str, start: float, end: float) -> dict[str, str]:
        log = self.measure_log(program, start)
        return measures.measure(log, start, end) if log else {name: board.NONE for name in measures.COLUMNS}

    def wall(self) -> float:
        return time.time()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def now(self) -> float:
        return time.time()


class Series(QObject):
    """One series; its signals reach the window from the series' own thread."""

    checked = pyqtSignal(object, object)        # the board at the start, and now
    ran = pyqtSignal(int, str, str, str)        # run (0 is the first), state, average, note
    said = pyqtSignal(str)
    hand = pyqtSignal(str)                  # the series needs the owner's hand: what to do
    measured = pyqtSignal(int, dict)        # a run's GPU power, clock and temperature, from MangoHud's log                      # what the series does now
    done = pyqtSignal(bool, str)                # all runs done, and what to say

    def __init__(self, profile: Profile, machine: Machine, runs: Path, saved: dict | None = None) -> None:
        super().__init__()
        self.profile, self.machine, self.runs = profile, machine, runs
        self.stopping = False                   # Stop: no run after this one
        self.cancelled = False                  # the window closes: leave the game as it is
        self.abandoned = False                  # Stop the series in the window that asks for a hand: end the game
        self.copied: list[Path] = []
        self.saved = saved                      # a series to resume
        self.paused = False                     # Nexus Flight Recorder was stopped for the series
        self.state: dict = dict(saved) if saved else {"game": profile.title, "runs": []}
        self.pfx: Path | None = None
        self.launched = 0.0                     # when the game started, by the wall clock

    def start(self, threaded: bool = True) -> None:
        if threaded:
            threading.Thread(target=self.work, daemon=True).start()
        else:
            self.work()

    def stop_after_this_run(self) -> None:
        self.stopping = True

    def abandon(self) -> None:
        self.abandoned = True

    # --- The series ----------------------------------------------------------------------------------------------

    def work(self) -> None:
        try:
            counted = self._series()
        except Stopped as error:
            if "board" in self.state:               # a series that began: Resume goes on with it
                self._save(busy=False)
            self.done.emit(False, str(error))
        else:
            finished = sum(run["counts"] for run in self.state["runs"]) >= COUNTED
            if finished:
                forget(self.runs)
            else:
                self._save(busy=False)
            self.done.emit(True, f"{counted} {'run counts' if counted == 1 else 'runs count'}. Compare shows them.")
        finally:
            self.machine.stop_keys()
            self.machine.overlay(self.profile, None)
            if self.paused and not self.machine.resume_recorder():
                self.said.emit("Nexus Flight Recorder did not start again. Start it in Nexus Dashboard.")

    def _save(self, busy: bool) -> None:
        self.state["busy"] = busy
        save(self.runs, self.state)

    def _record(self, row: int, state: str, average: str, note: str, counts: bool = False, file: str = "") -> None:
        runs = self.state["runs"]
        while len(runs) <= row:
            runs.append({"state": "Waiting", "average": "—", "note": "", "counts": False, "file": ""})
        runs[row] = {**runs[row], "state": state, "average": average, "note": note, "counts": counts, "file": file}
        self._save(busy=True)
        self.ran.emit(row, state, average, note)

    def _series(self) -> int:
        m, profile = self.machine, self.profile
        if missing := m.missing():
            raise Stopped(f"Not installed: {', '.join(missing)}")
        if m.running(profile.program):
            raise Stopped(f"{profile.title} is running. Quit it first.")
        start = m.board()
        if start.get("Update waiting") not in ("No", board.NONE, None):
            raise Stopped(f"A system update waits for a restart ({start['Update waiting']}). Restart the board first, "
                          "so the series runs on the system it keeps.")
        if start.get("Flight Recorder") == "On":                # owner, 17-12-2026: off for the benchmarks
            self.said.emit("Stopping Nexus Flight Recorder for the series")
            if not m.pause_recorder():
                raise Stopped("Nexus Flight Recorder still runs. Give the password to stop it for the series.")
            self.paused = True
            start = m.board()
        if self.saved:
            if changed := board.changed(self.saved["board"], start):
                self.checked.emit(self.saved["board"], start)
                raise Stopped(f"The board differs from the start of the series: {', '.join(changed)}. "
                              "Discard it and start a new one.")
            start = self.saved["board"]
        self.state.update(board=start, boot=m.boot())
        self._save(busy=True)
        self.checked.emit(start, m.board() if self.saved else start)
        pfx = self.pfx = m.prefix(profile)
        if pfx is None:
            raise Stopped(f"Start {profile.title} once from Steam first.")
        self._wait(lambda: not m.wine_running(), WINE_WAIT, "Waiting for Wine to stop",
                   "Wine still runs. Close the other Windows games.", game=False)
        try:
            if profile.settings:
                games.write_settings(pfx / profile.settings, profile)
            else:
                games.write_values(pfx / "user.reg", profile)
        except games.GameError as error:
            raise Stopped(str(error)) from error
        if not m.start_keys():
            raise Stopped("ydotool's daemon did not start.")
        if not m.overlay(profile, "BC-250 Game Benchmark: starting"):
            self.said.emit(f"MangoHud keeps its own settings for {profile.title}: the run line is not shown.")
        self.said.emit(f"Starting {profile.title}")
        self.launched = m.wall()
        if not m.launch(profile) and profile.heroic:
            raise Stopped(f"Steam has no shortcut to {profile.title}. Add it to Steam in Heroic first.")
        self._wait(lambda: m.window(profile.window) is not None, WINDOW_WAIT, "Waiting for the game's launcher",
                   "The game's launcher did not open.", game=False)
        m.sleep(2)
        self._keys(profile.launcher)
        m.pointer_away()                                        # owner, 17-12-2026: no pointer over the game
        self.said.emit("Waiting for the main menu")
        self._pause(profile.menu_wait)
        folder = games.documents(pfx, profile)
        log = folder / profile.log if profile.log else folder / ".no-log"
        self._calm(log)
        text = _commands(log)
        if profile.desktop and profile.desktop not in text:
            raise Stopped(f"The game did not see a desktop of {profile.desktop.replace('Resolution: ', '')}.")
        self._mangohud_logs()
        counted = 0
        first = len(self.state["runs"])                         # the rows of the series so far
        need = COUNTED - sum(run["counts"] for run in self.state["runs"])
        plan = [False] * WARM_UP + [True] * need                # every start of the game warms up first
        for step, counts in enumerate(plan):
            run = first + step
            if step:
                now = m.board()
                self.checked.emit(start, now)
                if changed := board.changed(start, now):
                    raise Stopped(f"The board changed: {', '.join(changed)}.")
            began = m.now()
            starts, stops = self._counts(folder, log)
            warm = "" if counts else "Warm-up, does not count"
            total = first + len(plan)
            what = "warm-up" if not counts else "counts"
            m.overlay(profile, f"Run {run + 1} of {total} ({what}): running")
            m.pointer_away()
            self._record(run, "Running", "—", warm)
            self._calm(log)
            self._keys(profile.again if step else profile.to_benchmark)
            if not self._started(folder, log, starts, profile.again if step else profile.to_benchmark):
                self._record(run, "Waiting", "—", "Start the benchmark by hand")
                self.said.emit("The keys did not start it. Start the benchmark in the game by hand.")
                self.hand.emit(f"The keys did not start the benchmark. {profile.by_hand or 'Start it in the game by hand.'}")
                self._wait(lambda: self._counts(folder, log)[0] > starts, BY_HAND,
                           "Waiting for the benchmark", "The benchmark did not start.")
                self._record(run, "Running", "—", warm)
            self.said.emit(f"Run {run + 1}")
            span = [m.wall()]
            self._watch(run, lambda: self._counts(folder, log)[1] > stops)
            span.append(m.wall())
            self.state["runs"][run]["span"] = span
            shown = len(_commands(log))
            result = self._result(folder, began)
            self._shown(log, shown)
            if wrong := games.differences(result, profile):
                self._record(run, "Refused", f"{result.average:.1f}", "Other settings")
                raise Stopped(f"The run had other settings: {', '.join(wrong)}.")
            if not counts:
                self._record(run, "Done", f"{result.average:.1f}", warm)
                self._measured(span)
            elif result.frametimes is None:
                self._record(run, "Done", f"{result.average:.1f}", "No frame times")
            else:
                copied = self._copy(result.frametimes)
                self.copied.append(copied)
                counted += 1
                self._record(run, "Done", f"{result.average:.1f}", "", counts=True, file=copied.name)
            m.overlay(profile, f"Run {run + 1} of {total}: done, {result.average:.1f} FPS")
            if self.stopping:
                break
        m.overlay(profile, "BC-250 Game Benchmark: quitting")
        self._quit()
        self._measure(first)
        return counted

    def _measure(self, first: int) -> None:
        """The GPU of each run of this game session, from its MangoHud log; MangoHud has written it all by now."""
        for row, run in enumerate(self.state["runs"][first:], first):
            if "span" in run:
                run["gpu"] = self.machine.measure(self.profile.program, *run["span"])
                self.measured.emit(row, run["gpu"])
        self._save(busy=True)
        # Every change of the run line starts a new MangoHud log: those of the menu and the quitting hold no run.
        m, program = self.machine, self.profile.program
        used = {m.measure_log(program, run["span"][0]) for run in self.state["runs"][first:] if "span" in run}
        extra = [log.name for log in m.mangohud_logs(program, self.launched, m.wall()) if log not in used]
        if extra:
            logs.hide(self.runs, extra)

    def _mangohud_logs(self) -> None:
        """MangoHud logs the game before a run starts (18-12-2026: Heroic started Cyberpunk 2077 without MangoHud, and a
        whole series had no GPU columns)."""
        m, profile = self.machine, self.profile
        where = ("with MANGOHUD=1 in the game's environment variables in Heroic" if profile.heroic
                 else "with MANGOHUD=1 %command% in the game's launch options in Steam")
        self._wait(lambda: bool(m.mangohud_logs(profile.program, self.launched, m.wall())), LOG_WAIT,
                   "Waiting for MangoHud's log", f"MangoHud writes no log of {profile.title}. "
                   f"Turn MangoHud on {where}.")

    def _measured(self, span: list[float]) -> None:
        """MangoHud measured the GPU during the warm-up, so the runs that count get their GPU columns."""
        values = self.machine.measure(self.profile.program, *span)
        if missing := [name for name, value in values.items() if value == board.NONE]:
            raise Stopped(f"MangoHud measured no {', '.join(missing)} in the warm-up. No run counts without them.")

    def _watch(self, run: int, ended: Callable[[], bool]) -> None:
        """Until the run ends. It hung when it takes too long, or when the game uses no CPU time for a while."""
        m = self.machine
        ends = m.now() + RUN_WAIT
        used, since = m.cpu_time(self.profile.program), m.now()
        while not ended():
            self._check()
            now, cpu = m.now(), m.cpu_time(self.profile.program)
            if cpu is None:
                self._record(run, "Closed", "—", "The game closed")
                raise Stopped(f"{self.profile.title} closed during run {run + 1}. Resume goes on from here.")
            if cpu != used:
                used, since = cpu, now
            elif now - since >= STALL:
                self._hung(run, f"the game stood still for {STALL} s")
            if now >= ends:
                self._hung(run, f"it did not end in {RUN_WAIT // 60} minutes")
            m.sleep(POLL)

    def _hung(self, run: int, why: str) -> None:
        self.machine.kill(self.profile, self.pfx)
        self._record(run, "Hung", "—", why[0].upper() + why[1:])
        raise Stopped(f"Run {run + 1} hung: {why}. The game was ended. Resume goes on from here.")

    def _keys(self, steps) -> None:
        self.machine.focus(self.profile.window)
        for name, wait in steps:
            self._check()
            if name == POINTER:
                self.machine.pointer_away()
            else:
                self.machine.press(name)
            self.machine.sleep(wait)

    def _counts(self, folder: Path, log: Path) -> tuple[int, int]:
        """How many runs began and ended: by the game's folder per run, or by its log's lines."""
        if self.profile.results:
            return games.run_folders(folder / self.profile.results)
        text = _commands(log)
        return text.count(self.profile.started), text.count(self.profile.stopped)

    def _started(self, folder: Path, log: Path, starts: int, keys) -> bool:
        """Whether the run started; its keys are pressed once more when it did not start soon."""
        again = self.machine.now() + RETRY
        ends = self.machine.now() + START_WAIT
        while self.machine.now() < ends:
            if self._counts(folder, log)[0] > starts:
                return True
            self._alive()
            if again is not None and self.machine.now() >= again:
                again = None
                self._keys(keys)
            self.machine.sleep(POLL)
        return False

    def _shown(self, log: Path, mark: int) -> None:
        """Until the results are on screen (17-12-2026: an R pressed before them was lost), and a moment more."""
        if self.profile.shown:
            ends = self.machine.now() + SHOWN_WAIT
            while self.profile.shown not in _commands(log)[mark:] and self.machine.now() < ends:
                self._alive()
                self.machine.sleep(POLL)
        self.machine.sleep(self.profile.settle or SETTLE)

    def _result(self, folder: Path, began: float) -> games.Result:
        ends = self.machine.now() + RESULTS_WAIT
        per_run = bool(self.profile.results)
        while True:
            found = games.results(folder / self.profile.results if per_run else folder, began, per_run)
            if found:
                try:
                    return games.read_result(found[-1])
                except games.GameError:
                    pass                        # still being written
            if self.machine.now() >= ends:
                raise Stopped("The game wrote no results.")
            self.machine.sleep(POLL)

    def _copy(self, frametimes: Path) -> Path:
        """A frames.csv in a folder per run gets the name of a results file's twin, which Compare reads the game from:
        <program>_<host>_frametimes_<the folder's date>.csv."""
        self.runs.mkdir(parents=True, exist_ok=True)
        name = frametimes.name
        if self.profile.results:
            stamp = frametimes.parent.name.removeprefix("benchmark_")
            name = f"{Path(self.profile.program).stem}_{socket.gethostname()}{games.FRAMETIMES}{stamp}{frametimes.suffix}"
        target = self.runs / name
        shutil.copy2(frametimes, target)
        return target

    def _quit(self) -> None:
        self.said.emit(f"Quitting {self.profile.title}")
        self._keys(self.profile.quit)
        ends = self.machine.now() + QUIT_WAIT
        while self.machine.running(self.profile.program) and self.machine.now() < ends:
            self.machine.sleep(POLL)
        if self.machine.running(self.profile.program):
            self.said.emit(f"Quit {self.profile.title} yourself.")

    def _calm(self, log: Path) -> None:
        """Until the game's log shows no freeze for QUIET seconds (17-12-2026: keys pressed while the game stood
        still were lost), CALM_WAIT at most."""
        if not self.profile.frozen:
            return
        m = self.machine
        count, since, ends = _commands(log).count(self.profile.frozen), m.now(), m.now() + CALM_WAIT
        while m.now() - since < QUIET and m.now() < ends:
            self._alive()
            now = _commands(log).count(self.profile.frozen)
            if now != count:
                count, since = now, m.now()
                self.said.emit("Waiting for the game to stop freezing")
            m.sleep(POLL)

    def _check(self) -> None:
        if self.abandoned:
            self.machine.kill(self.profile, self.pfx)
            raise Stopped("Stopped by hand. The game was ended.")
        if self.cancelled:
            raise Stopped("Canceled.")

    def _pause(self, seconds: float) -> None:
        ends = self.machine.now() + seconds
        while self.machine.now() < ends:
            self._alive()
            self.machine.sleep(POLL)

    def _alive(self) -> None:
        self._check()
        if not self.machine.running(self.profile.program):
            raise Stopped(f"{self.profile.title} closed.")

    def _wait(self, ready: Callable[[], bool], seconds: float, doing: str, failed: str, game: bool = True) -> None:
        """Until *ready*; with *game* the game must run all the while."""
        self.said.emit(doing)
        ends = self.machine.now() + seconds
        while not ready():
            if self.machine.now() >= ends:
                raise Stopped(failed)
            if game:
                self._alive()
            else:
                self._check()
            self.machine.sleep(POLL)


# --- The saved series --------------------------------------------------------------------------------------------

def load(runs: Path) -> dict | None:
    try:
        state = json.loads((runs / STATE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return state if isinstance(state, dict) and isinstance(state.get("runs"), list) else None


def save(runs: Path, state: dict) -> None:
    runs.mkdir(parents=True, exist_ok=True)
    temporary = runs / f".{STATE}"
    temporary.write_text(json.dumps(state, indent=1), encoding="utf-8")
    os.replace(temporary, runs / STATE)


def forget(runs: Path) -> None:
    (runs / STATE).unlink(missing_ok=True)


def left(state: dict) -> int:
    return max(0, COUNTED - sum(run.get("counts", False) for run in state["runs"]))


def after_restart(runs: Path, machine: Machine) -> dict | None:
    """A series that was busy when the board restarted: its run is marked hung, and the kernel's last lines before
    the restart go to a file in the runs folder. The state with "restarted" naming that file; None otherwise."""
    state = load(runs)
    if not state or not state.get("busy") or state.get("boot") == machine.boot():
        return None
    for run in state["runs"]:
        if run["state"] in ("Running", "Waiting"):
            run.update(state="Hung", average="—", note="The board restarted")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H.%M.%S")
    report = runs / f"restart-{stamp}.txt"
    report.write_text(machine.last_boot_kernel() or "The journal has no lines of the boot before.\n", encoding="utf-8")
    state.update(busy=False, restarted=report.name)
    save(runs, state)
    return state
