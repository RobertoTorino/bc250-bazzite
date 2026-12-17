# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the logs are. MangoHud's stay where MangoHud writes them. The Windows ones are copied into a folder of
their own, and the Run tab copies the frame times of a game's own benchmark into another. A Flatpak, such as Heroic, has a home folder of its own in ~/.var/app, so MangoHud's folder is looked for there
as well."""

from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from bc250_core.platform import data_home

from . import APP_ID, frames, names, profiles

CONFIGS = (".config/MangoHud/MangoHud.conf", ".config/bc250-board-test/MangoHud.conf")
DEFAULT_FOLDER = "mangohud-logs"                    # BC-250 Quickfix's MangoHud Config sets it
GAME_LOGS = "*_frametimes_*.txt"                    # a game's own benchmark's, as Shadow of the Tomb Raider names them
COPIED_LOGS = (GAME_LOGS, "*_frametimes_*.csv")     # the Run tab's copies: these, and Cyberpunk 2077's frames.csv
_OUTPUT = re.compile(r"^\s*output_folder\s*=\s*(.+?)\s*$", re.M)


@dataclass
class Entry:
    """A file of the list: its log and the game it is of (names.py), or why it cannot be used."""
    path: Path
    log: frames.Log | None
    problem: str = ""
    game: str = ""


def windows_folder() -> Path:
    """Beside the app's own folder, which the installer removes: a recording stays when the app goes."""
    return data_home() / f"{APP_ID}-windows-logs"


def runs_folder() -> Path:
    """The Run tab's frame times, beside the app's own folder as the Windows logs."""
    return data_home() / f"{APP_ID}-runs"


def mangohud_folders(home: Path) -> list[Path]:
    """The folders MangoHud's settings name and the suite's own, each in the home folder and in every Flatpak's."""
    named = [home / DEFAULT_FOLDER]
    for config in CONFIGS:
        try:
            text = (home / config).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        named += [Path(re.sub(r"^~(?=/|$)", str(home), value)) for value in _OUTPUT.findall(text)]
    found: list[Path] = []
    for folder in named:
        places = [folder]
        if folder.is_relative_to(home):
            places += sorted((home / ".var" / "app").glob(f"*/{folder.relative_to(home)}"))
        found += [place for place in places if place.is_dir() and place not in found]
    return found


HIDDEN = "hidden.json"                  # in the runs folder: MangoHud logs of a series that hold no run


def hidden(runs: Path | None) -> set[str]:
    try:
        names_ = json.loads((runs / HIDDEN).read_text(encoding="utf-8")) if runs else []
    except (OSError, ValueError):
        return set()
    return {name for name in names_ if isinstance(name, str)} if isinstance(names_, list) else set()


def hide(runs: Path, more: list[str]) -> None:
    """Leaves MangoHud logs off the list; the files stay (owner, 17-12-2026: the menu's and the quitting's of a
    series)."""
    runs.mkdir(parents=True, exist_ok=True)
    (runs / HIDDEN).write_text(json.dumps(sorted(hidden(runs) | set(more)), indent=1), encoding="utf-8")


def files(home: Path, windows: Path, runs: Path | None = None) -> list[Path]:
    """Every log file, the newest first; MangoHud's summaries and the logs a series hid left out."""
    gone = hidden(runs)
    found = [path for folder in [*mangohud_folders(home), windows] if folder.is_dir()
             for path in folder.glob("*.csv") if not path.name.endswith("_summary.csv") and path.name not in gone]
    found += [path for path in windows.glob(GAME_LOGS)] if windows.is_dir() else []
    found += [path for pattern in COPIED_LOGS for path in runs.glob(pattern)] if runs and runs.is_dir() else []
    return sorted(found, key=lambda path: path.stat().st_mtime, reverse=True)


def read(paths: list[Path], known: names.Titles | None = None, windows: Path | None = None) -> list[Entry]:
    """The logs at *paths*, each with its game's title. *known*: the installed games. A game's own log in *windows* is
    of Windows, any other of Bazzite."""
    entries = []
    for path in paths:
        system = frames.WINDOWS if windows and path.parent == windows else frames.BAZZITE
        try:
            entries.append(Entry(path, frames.read(path, system)))
        except frames.LogError as error:
            entries.append(Entry(path, None, str(error)))
    known = known or names.Titles()
    for profile in profiles.PROFILES:               # the Run tab's games, whether installed here or not
        known.programs.setdefault(names.key(profile.program.removesuffix(".exe")), profile.title)
        if profile.title not in known.titles:
            known.titles.append(profile.title)
    games = names.games((entry.log.game for entry in entries if entry.log), known)
    for entry in entries:
        entry.game = games[entry.log.game] if entry.log else ""
    return entries


def add_windows(source: Path, windows: Path) -> int:
    """Copies the PresentMon logs and a game's own logs in *source* and the folders in it, and returns how many. One
    that is there already stays as it is."""
    added = 0
    for path in sorted([*source.rglob("*.csv"), *source.rglob(GAME_LOGS)]):
        target = windows / path.name
        if target.exists():
            continue
        try:
            if frames.read(path, frames.WINDOWS).system != frames.WINDOWS:
                continue
        except frames.LogError:
            continue
        windows.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        added += 1
    return added
