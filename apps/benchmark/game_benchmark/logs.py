# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the logs are. MangoHud's stay where MangoHud writes them. The Windows ones are copied into a folder of
their own. A Flatpak, such as Heroic, has a home folder of its own in ~/.var/app, so MangoHud's folder is looked for there
as well."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from bc250_core.platform import data_home

from . import APP_ID, frames, names

CONFIGS = (".config/MangoHud/MangoHud.conf", ".config/bc250-board-test/MangoHud.conf")
DEFAULT_FOLDER = "mangohud-logs"                    # BC-250 Quickfix's MangoHud Config sets it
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


def files(home: Path, windows: Path) -> list[Path]:
    """Every log file, the newest first; MangoHud's summaries left out."""
    found = [path for folder in [*mangohud_folders(home), windows] if folder.is_dir()
             for path in folder.glob("*.csv") if not path.name.endswith("_summary.csv")]
    return sorted(found, key=lambda path: path.stat().st_mtime, reverse=True)


def read(paths: list[Path], known: names.Titles | None = None) -> list[Entry]:
    """The logs at *paths*, each with its game's title. *known*: the installed games."""
    entries = []
    for path in paths:
        try:
            entries.append(Entry(path, frames.read(path)))
        except frames.LogError as error:
            entries.append(Entry(path, None, str(error)))
    games = names.games((entry.log.game for entry in entries if entry.log), known or names.Titles())
    for entry in entries:
        entry.game = games[entry.log.game] if entry.log else ""
    return entries


def add_windows(source: Path, windows: Path) -> int:
    """Copies the PresentMon logs in *source* and the folders in it, and returns how many. One that is there already
    stays as it is."""
    added = 0
    for path in sorted(source.rglob("*.csv")):
        target = windows / path.name
        if target.exists():
            continue
        try:
            if frames.read(path).system != frames.WINDOWS:
                continue
        except frames.LogError:
            continue
        windows.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        added += 1
    return added
