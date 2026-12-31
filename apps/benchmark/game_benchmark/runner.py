# SPDX-License-Identifier: GPL-3.0-or-later
"""A series of runs of a game's own benchmark, with nobody at the keys (owner, 17-12-2026). The agreed settings are
written first. The board is read before every run and must stay as it was at the start. The first run builds the
shaders and warms the board, so it does not count. The game's results file must show the agreed settings, or the
series stops. The frame times of the runs that count are copied to the app's runs folder, where Compare finds them.
When the keys do not reach the benchmark, the series waits for it to be started by hand, as long as it takes.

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

from bc250_core import programs, umu
from bc250_core.platform import xdg_open
from bc250_core.programs import Program
from bc250_core.sensors import Sensors

from . import APP_ID, baseline, board, frames, games, hand, history, keys, logs, measures, ready, screen
from .profiles import POINTER, Profile, See

RUNS, WARM_UP = 5, 1                    # owner, 17-12-2026: one warm-up and four that count, on every game
COUNTED = RUNS - WARM_UP                # as history.COUNTED
STATE = "series.json"                   # in the runs folder
STEPS = "steps.log"                     # there too: every step of the series, with its time (owner, 21-12-2026)
STALL = 60                              # s without CPU time for the game: it hung
PASSWORD_WAIT = 120                     # s for the password that stops BC-250 Flight Recorder and the updates
# Run as root by pkexec: stops the units, waits while the flag file is there and the app runs, starts them again.
_HELPER = ('f="$1"; p="$2"; shift 2; systemctl stop "$@" || exit 1; '
           'while [ -e "$f" ] && kill -0 "$p" 2>/dev/null; do sleep 2; done; systemctl start "$@"')
POLL = 1.0                              # s between two looks at the game
WINDOW_WAIT = 180                       # s for the launcher, the first start of a prefix is slow
START_WAIT = 30                         # s for a run to start after its keys
RUN_WAIT = 900                          # s for a run to end
RESULTS_WAIT = 30                       # s for its results file
SHOWN_WAIT = 60                         # s for the results screen
SETTLE = 3                              # s after it shows, before a key
RETRY = 15                              # s before the keys of a run that did not start are pressed once more
SEE_EVERY = 0.5                         # s between two screenshots while a screen is waited for; each takes 0.7 s
QUIT_WAIT = 60                          # s for the game to end
WINE_WAIT = 30                          # s for Wine to stop writing the registry
LOW = history.LOW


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


def _times(frametimes: Path | None) -> list[float]:
    """The game writes them as the benchmark ends, so its readings are those of their sum before that."""
    try:
        return frames.read(frametimes).times if frametimes else []
    except (OSError, frames.LogError):
        return []


class Machine:
    """What a series does on the board. Tests use one of their own."""

    def __init__(self, home: Path, proc: Path = Path("/proc")) -> None:
        self.home, self.proc, self.keys = home, proc, keys.Keys()
        self.flag = keys.runtime() / f"{APP_ID}.recorder"     # while it is there, the paused units stay off
        self.helper: subprocess.Popen | None = None
        self.sensors = Sensors(governor=lambda: None)
        self.reader = measures.Reader(self.sensors, None)
        self.game_processes: list[Path] = []            # those of the game, so a run does not search all of /proc
        self.baseline = baseline.Baseline(logs.runs_folder(), home)

    def settings_check(self, profile: Profile) -> list[str]:
        """What is not right for a series (baseline.py). Slow after a restart: vkpeak runs."""
        return self.baseline.check(profile, self.boot())

    def remember_settings(self) -> None:
        self.baseline.remember()

    def open_programs(self) -> list[Program]:
        return [program for program in programs.programs() if program.key != ready.PORTAL]    # its own row

    def quit_portal(self) -> bool:
        return ready.quit_portal()

    def steps(self) -> list[Program]:
        return ready.rows()

    def active(self, unit: str) -> bool:
        return ready.active(unit)

    def missing(self) -> list[str]:
        return keys.missing() + screen.missing()

    def board(self) -> dict[str, str]:
        return board.read()

    def running(self, program: str) -> bool:
        return any(program in _commands(path / "cmdline") for path in self.proc.glob("[0-9]*"))

    def wine_running(self) -> bool:
        return any(_commands(path / "comm").strip() == "wineserver" for path in self.proc.glob("[0-9]*"))

    def prefix(self, profile: Profile) -> Path | None:
        return games.prefix(self.home, profile)

    def launch(self, profile: Profile) -> str:
        """Starts the game: a GOG game with umu-run (owner, 19-12-2026: no Steam or Heroic beside it, for the lowest load),
        Steam's own through Steam. Why it cannot start, or ""."""
        if not profile.heroic:
            xdg_open(f"steam://rungameid/{profile.steam_id}")
            return ""
        game = games.umu_game(self.home, profile)
        if game is None:
            return f"{profile.title} from GOG is not installed. Install it with Heroic first."
        if game.problem:
            return f"{profile.title} cannot start. {game.problem}."
        if not umu.available():
            return "Not installed: umu-run"
        umu.start(game, APP_ID)
        return ""

    def window(self, title: str) -> tuple[int, int] | None:
        return keys.window(title)

    def focus(self, title: str) -> bool:
        return keys.focus(title)

    def start_keys(self) -> bool:
        return self.keys.start()

    def press(self, name: str) -> bool:
        return self.keys.press(name)

    def look(self, marks: list[screen.Mark]) -> dict[screen.Mark, float]:
        """How much each of the marks is on the screen now."""
        return screen.scores(screen.capture(), marks)

    def stop_keys(self) -> None:
        self.keys.stop()

    def cpu_time(self, program: str) -> float | None:
        """The CPU time of the game's processes, in clock ticks; None when none runs. All of /proc is searched only when
        one of them is gone."""
        try:
            return self._ticks() if self.game_processes else self._find_ticks(program)
        except (OSError, IndexError, ValueError):
            return self._find_ticks(program)

    def _ticks(self) -> int:
        total = 0
        for path in self.game_processes:
            fields = (path / "stat").read_text().rsplit(")", 1)[1].split()
            if fields[0] in "ZX":                                   # ended, not collected yet
                raise ValueError
            total += int(fields[11]) + int(fields[12])              # utime and stime
        return total

    def _find_ticks(self, program: str) -> int | None:
        self.game_processes = [path for path in self.proc.glob("[0-9]*") if program in _commands(path / "cmdline")]
        try:
            return self._ticks() if self.game_processes else None
        except (OSError, IndexError, ValueError):                   # one ended just now
            self.game_processes = []
            return 0

    def mangohud(self, program: str) -> bool:
        """Whether MangoHud runs in the game."""
        return any("MangoHud" in _commands(path / "maps") for path in self.proc.glob("[0-9]*")
                   if program in _commands(path / "cmdline"))

    def start_reading(self, profile: Profile) -> None:
        place = games.place(self.home, profile)
        self.reader = measures.Reader(self.sensors, measures.drive(place) if place else None)

    def reading(self) -> measures.Sample:
        return self.reader.read(time.time())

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

    def pause(self, units: list[str]) -> bool:
        """Stops the system's *units* until resume(), or until the app ends. One helper does both, so pkexec asks for the
        password once, at the start (17-12-2026: a question at the end was behind the game)."""
        self.flag.touch()
        try:
            self.helper = subprocess.Popen(["pkexec", "/bin/sh", "-c", _HELPER, "sh", str(self.flag), str(os.getpid()),
                                            *units], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            self.flag.unlink(missing_ok=True)
            return False
        ends = time.monotonic() + PASSWORD_WAIT
        while time.monotonic() < ends:
            if not any(self.active(unit) for unit in units):
                return True
            if self.helper.poll() is not None:
                break
            time.sleep(POLL)
        self.flag.unlink(missing_ok=True)
        return False

    def resume(self, units: list[str]) -> bool:
        self.flag.unlink(missing_ok=True)
        ends = time.monotonic() + 15
        while time.monotonic() < ends:
            if all(self.active(unit) for unit in units):
                return True
            time.sleep(POLL)
        return False

    def pointer_away(self) -> None:
        self.keys.pointer_away()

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
    measured = pyqtSignal(int, dict)        # what the GPU and the drive did in a run
    starting = pyqtSignal()                 # the game starts: the window steps aside
    done = pyqtSignal(bool, str)                # all runs done, and what to say

    def __init__(self, profile: Profile, machine: Machine, runs: Path, saved: dict | None = None,
                 pauses: set[str] | None = None) -> None:
        super().__init__()
        self.profile, self.machine, self.runs = profile, machine, runs
        self.stopping = False                   # Stop: no run after this one
        self.cancelled = False                  # the window closes: leave the game as it is
        self.abandoned = False                  # Stop the series in the window that asks for a hand: end the game
        self.opened = False                     # the series started the game, so it may end it too
        self.copied: list[Path] = []
        self.saved = saved                      # a series to resume
        self.pauses = {board.RECORDER} if pauses is None else pauses    # the units the question let pause
        self.paused: list[str] = []             # the units stopped for the series
        self.state: dict = dict(saved) if saved else {"game": profile.title, "runs": []}
        self.pfx: Path | None = None
        self.kept = True                        # the history has the series
        self.found = (-1, -1)                   # the runs begun and ended, as the log has them last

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

    def _log(self, text: str) -> None:
        """A line in the runs folder's steps.log: what the series does or sees, and when."""
        stamp = datetime.datetime.now().strftime("%d-%m-%Y %H:%M:%S.%f")[:-3]
        try:
            self.runs.mkdir(parents=True, exist_ok=True)
            with (self.runs / STEPS).open("a", encoding="utf-8") as fh:
                fh.write(f"{stamp}  {text}\n")
        except OSError:
            pass

    def work(self) -> None:
        self._log(f"{'Resume' if self.saved else 'Start'}: {self.profile.title}")
        try:
            counted = self._series()
        except Stopped as error:
            self._log(f"Stopped: {error}")
            if "board" in self.state:               # a series that began: Resume goes on with it
                self._end(str(error))
            ended = self.opened and not self.cancelled and self.machine.running(self.profile.program)
            if ended:                               # it would stay open, and keep the GPU busy
                self._kill()
                self._log("The game was ended")
            self.done.emit(False, str(error) + " The game was ended." * ended + self._unkept())
        else:
            finished = sum(run["counts"] for run in self.state["runs"]) >= COUNTED
            self._end("All runs done" if finished else "Stopped after a run")
            if finished:
                forget(self.runs)
            self._log(f"Done: {counted} counted")
            self.done.emit(True, f"{counted} {'run counts' if counted == 1 else 'runs count'}. Compare shows them."
                           + self._unkept())
        finally:
            self.machine.stop_keys()
            if self.paused and not self.machine.resume(self.paused):
                self.said.emit("BC-250 Flight Recorder or the updates did not start again. Restart the board.")

    def _save(self, busy: bool) -> None:
        self.state["busy"] = busy
        self.kept = save(self.runs, self.state)

    def _end(self, outcome: str) -> None:
        self.state.update(ended=self.machine.now(), outcome=outcome)
        self._save(busy=False)

    def _unkept(self) -> str:
        return "" if self.kept else " Previous does not have all of it: its history could not be saved."

    def _record(self, row: int, state: str, average: str, note: str, counts: bool = False, file: str = "") -> None:
        runs = self.state["runs"]
        while len(runs) <= row:
            runs.append({"state": "Waiting", "average": "—", "note": "", "counts": False, "file": ""})
        runs[row] = {**runs[row], "state": state, "average": average, "note": note, "counts": counts, "file": file}
        self._save(busy=True)
        self._log(f"Row {row + 1}: {state}, {average.replace('—', '-')}, {note or '-'}")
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
        units = [board.RECORDER] if start.get("Flight Recorder") == "On" and board.RECORDER in self.pauses else []
        if ready.UPDATES in self.pauses and m.active(ready.UPDATES):    # owner, 20-12-2026: no update during a series
            units.append(ready.UPDATES)
        if units:                                               # owner, 17-12-2026: the recorder is off for the benchmarks
            self.said.emit("Stopping BC-250 Flight Recorder for the series" if units == [board.RECORDER] else
                           "Pausing BC-250 Flight Recorder and the updates for the series" if len(units) > 1 else
                           "Pausing the updates for the series")
            if not m.pause(units):
                raise Stopped("BC-250 Flight Recorder still runs. Give the password to stop it for the series."
                              if board.RECORDER in units else "The updates still run. Give the password to pause them.")
            self.paused = units
            start = m.board()
        if self.saved:
            if changed := board.changed(self.saved["board"], start):
                self.checked.emit(self.saved["board"], start)
                raise Stopped(f"The board differs from the start of the series: {', '.join(changed)}. "
                              "Discard it and start a new one.")
            start = self.saved["board"]
        if not self.state.get("id"):                            # a series to resume keeps its own
            began = m.now()
            self.state.update(id=f"{socket.gethostname()} {began:.0f}", started=began)
        self.state.update(board=start, boot=m.boot(), ended=None, outcome="")
        self._save(busy=True)
        self.checked.emit(start, m.board() if self.saved else start)
        pfx = self.pfx = m.prefix(profile)
        if pfx is None:
            raise Stopped(f"Start {profile.title} once from {'BC-250 Game Loader' if profile.heroic else 'Steam'} first.")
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
        self.said.emit(f"Starting {profile.title}")
        self._log(f"Starting {profile.title}")
        self.starting.emit()
        if problem := m.launch(profile):
            raise Stopped(problem)
        self.opened = True
        self._wait(lambda: m.window(profile.window) is not None, WINDOW_WAIT, "Waiting for the game's launcher",
                   "The game's launcher did not open.", game=False)
        m.sleep(2)
        self._keys(profile.launcher)
        m.pointer_away()                                        # owner, 17-12-2026: no pointer over the game
        self.said.emit("Waiting for the main menu")
        self._pause(profile.menu_wait)
        folder = games.documents(pfx, profile)
        log = folder / profile.log if profile.log else folder / ".no-log"
        text = _commands(log)
        if profile.desktop and profile.desktop not in text:
            raise Stopped(f"The game did not see a desktop of {profile.desktop.replace('Resolution: ', '')}.")
        if m.mangohud(profile.program):
            raise Stopped(f"MangoHud runs in {profile.title} and costs frames. Remove it from the game's launch options in "
                          "Steam.")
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
            m.pointer_away()
            self._record(run, "Running", "—", warm)
            steps = profile.again if step else profile.to_benchmark
            if not (self._keys(steps) and self._started(folder, log, starts, steps)):
                self._record(run, "Waiting", "—", "Start the benchmark by hand")
                self.said.emit("The keys did not start it. Start the benchmark in the game by hand.")
                self.hand.emit(hand.todo(run + 1, first + len(plan), profile.by_hand_again if step else profile.by_hand))
                self._wait(lambda: self._counts(folder, log)[0] > starts, None, "Waiting for the benchmark", "")
                self._record(run, "Running", "—", warm)
            self.said.emit(f"Run {run + 1}")
            samples = self._watch(run, lambda: self._counts(folder, log)[1] > stops)
            shown = len(_commands(log))
            result = self._result(folder, began)
            self._shown(log, shown)
            if wrong := games.differences(result, profile):
                self._record(run, "Refused", f"{result.average:.1f}", "Other settings")
                raise Stopped(f"The run had other settings: {', '.join(wrong)}.")
            if not counts:
                self._record(run, "Done", f"{result.average:.1f}", warm)
                self._measured(run, samples, result.frametimes)
            elif result.frametimes is None:
                self._record(run, "Done", f"{result.average:.1f}", "No frame times")
                self._measured(run, samples, result.frametimes)
            else:
                copied = self._copy(result.frametimes)
                self.copied.append(copied)
                counted += 1
                self._record(run, "Done", f"{result.average:.1f}", "", counts=True, file=copied.name)
                self._measured(run, samples, result.frametimes)
                measures.write(measures.beside(copied), samples)
            if self.stopping:
                break
        self._quit()
        return counted

    def _measured(self, run: int, samples: list[measures.Sample], frametimes: Path | None) -> None:
        """The GPU and the drive in a run, without its loading. A series goes on only when the warm-up had the GPU's
        values, so the runs that count have them too (18-12-2026: a whole series had no GPU columns)."""
        times = _times(frametimes)
        values = measures.means(measures.during(samples, frametimes.stat().st_mtime, sum(times) / 1000) if times else samples)
        found = frames.stats(times)
        values[LOW] = f"{found.low1:.1f}" if found else board.NONE
        self.state["runs"][run]["gpu"] = values
        self._save(busy=True)
        self.measured.emit(run, values)
        missing = [name for name in measures.NEEDED if values[name] == board.NONE]
        if missing and not self.state["runs"][run]["counts"]:
            raise Stopped(f"The board gave no {', '.join(missing)} in the warm-up. No run counts without them.")

    def _watch(self, run: int, ended: Callable[[], bool]) -> list[measures.Sample]:
        """Until the run ends; the readings of it. The run hung when it takes too long, or when the game uses no CPU time
        for a while."""
        m = self.machine
        ends = m.now() + RUN_WAIT
        used, since = m.cpu_time(self.profile.program), m.now()
        m.start_reading(self.profile)
        samples = [m.reading()]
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
            samples.append(m.reading())
        return samples

    def _kill(self) -> None:
        self.machine.kill(self.profile, self.pfx)
        self.opened = False

    def _hung(self, run: int, why: str) -> None:
        self._kill()
        self._record(run, "Hung", "—", why[0].upper() + why[1:])
        raise Stopped(f"Run {run + 1} hung: {why}. The game was ended. Resume goes on from here.")

    def _keys(self, steps) -> bool:
        """Presses the keys of *steps*. False when a screen they wait for did not come: the keys after it would be lost."""
        self._log(f"Game window: {'brought to the front' if self.machine.focus(self.profile.window) else 'NOT found'}")
        for step in steps:
            self._check()
            if isinstance(step, See):
                if not self._see(step):
                    return False
                continue
            name, wait = step
            if name == POINTER:
                self.machine.pointer_away()
                self._log("Pointer to the corner")
            else:
                self._press(name, f", then {wait:g} s")
            self.machine.sleep(wait)
        return True

    def _press(self, name: str, then: str = "") -> None:
        self._log(f"Key {name}: {'sent' if self.machine.press(name) else 'NOT sent'}{then}")

    def _see(self, see: See) -> bool:
        """Until the screen shows the mark, see.wait seconds at most. The log keeps how sure it was."""
        m, began, best, looks = self.machine, self.machine.now(), 0.0, 0
        while (waited := m.now() - began) < see.wait:
            self._alive()
            found = m.look([mark for mark in (see.mark, see.other, see.skip) if mark])
            there = max(found[see.mark], found[see.other] if see.other else 0.0)
            best, looks = max(best, there), looks + 1
            if see.skip and found[see.skip] >= screen.SEEN:
                self._press(see.skip_key, f", on {see.skip.name}, {found[see.skip]:.2f}")
            elif there >= screen.SEEN:
                self._log(f"Screen {see.mark.name}: seen after {waited:.1f} s, {there:.2f}")
                m.sleep(see.then)
                return True
            elif see.press:
                self._press(see.press, f", until {see.mark.name}")
            m.sleep(SEE_EVERY)
        self._log(f"Screen {see.mark.name}: NOT seen in {see.wait:g} s, {best:.2f} at most, {looks} looks")
        return False

    def _counts(self, folder: Path, log: Path) -> tuple[int, int]:
        """How many runs began and ended: by the game's folder per run, or by its log's lines."""
        if self.profile.results:
            found = games.run_folders(folder / self.profile.results)
        else:
            text = _commands(log)
            found = text.count(self.profile.started), text.count(self.profile.stopped)
        if found != self.found:
            self._log(f"Runs begun {found[0]}, ended {found[1]}")
            self.found = found
        return found

    def _started(self, folder: Path, log: Path, starts: int, keys) -> bool:
        """Whether the run started. Keys that do not look at the screen are pressed once more when it did not start
        soon, and the wait counts again from their end (21-12-2026: it ended while they were still pressed, and the run
        they started was taken for none). Keys that look at the screen were not lost, so they are not pressed again."""
        blind = not any(isinstance(step, See) for step in keys)
        again = self.machine.now() + RETRY if blind else None
        ends = self.machine.now() + START_WAIT
        while self.machine.now() < ends:
            if self._counts(folder, log)[0] > starts:
                return True
            self._alive()
            if again is not None and self.machine.now() >= again:
                again = None
                self._keys(keys)
                ends = max(ends, self.machine.now() + START_WAIT)
            self.machine.sleep(POLL)
        return self._counts(folder, log)[0] > starts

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
        self._log(f"Quitting {self.profile.title}")
        self._keys(self.profile.quit)
        ends = self.machine.now() + QUIT_WAIT
        while self.machine.running(self.profile.program) and self.machine.now() < ends:
            self.machine.sleep(POLL)
        if self.machine.running(self.profile.program):
            self.said.emit(f"Quit {self.profile.title} yourself.")

    def _check(self) -> None:
        if self.abandoned:
            self._kill()
            raise Stopped("Stopped by hand. The game was ended.")
        if self.cancelled:
            raise Stopped("Canceled.")

    def _pause(self, seconds: float) -> None:
        self._log(f"Wait {seconds:.1f} s")
        ends = self.machine.now() + seconds
        while self.machine.now() < ends:
            self._alive()
            self.machine.sleep(POLL)

    def _alive(self) -> None:
        self._check()
        if not self.machine.running(self.profile.program):
            raise Stopped(f"{self.profile.title} closed.")

    def _wait(self, ready: Callable[[], bool], seconds: float | None, doing: str, failed: str, game: bool = True) -> None:
        """Until *ready*, without an end when *seconds* is None; with *game* the game must run all the while."""
        self.said.emit(doing)
        self._log(doing)
        ends = None if seconds is None else self.machine.now() + seconds
        while not ready():
            if ends is not None and self.machine.now() >= ends:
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


def save(runs: Path, state: dict) -> bool:
    """For Resume, and in the history; False when the history did not take it."""
    runs.mkdir(parents=True, exist_ok=True)
    temporary = runs / f".{STATE}"
    temporary.write_text(json.dumps(state, indent=1), encoding="utf-8")
    os.replace(temporary, runs / STATE)
    return history.store(runs, state)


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
