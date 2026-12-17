# SPDX-License-Identifier: GPL-3.0-or-later
"""A game's files in its Proton prefix: its graphics settings in the registry or in a settings file, its log, and the
results its own benchmark writes. The registry of a prefix is the text file user.reg, which Wine reads at the start and
writes when it stops, so it is changed only while no Wine program runs. A game of Heroic's has its prefix where Heroic's
settings for it say, and Steam starts it through the shortcut that Heroic adds to Steam."""

from __future__ import annotations

import json
import os
import re
import struct
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core.steam import STEAM_DIRS

from .names import HEROIC, _json, _pairs
from .profiles import Profile

DOCUMENTS = "drive_c/users/steamuser/Documents"
FRAMETIMES = "_frametimes_"                 # the results file's twin with every frame
SUMMARY, FRAMES = "summary.json", "frames.csv"     # in a folder per run
_AVERAGE = re.compile(r"^\s*Average FPS:\s*([\d.]+)", re.M)
_FRAMES = re.compile(r"^\s*Num Frames:\s*(\d+)", re.M)
_DATED = re.compile(r"^(.*)_(\d{4}-\d{2}-\d{2}_[\d.]+)$")


class GameError(RuntimeError):
    """Why a game's files cannot be used, as the window says it."""


@dataclass
class Result:
    """One run, as the game's results file has it."""
    path: Path
    frametimes: Path | None
    average: float
    frames: int
    settings: dict[str, str] = field(repr=False)


def libraries(home: Path) -> list[Path]:
    """Every steamapps folder of Steam's libraries."""
    found: list[Path] = []
    for folder in STEAM_DIRS:
        steam = Path(folder.replace("~", str(home), 1))
        named = [value for name, value in _pairs(steam / "steamapps/libraryfolders.vdf") if name == "path"]
        for library in [steam, *map(Path, named)]:
            apps = (library / "steamapps").resolve()
            if apps.is_dir() and apps not in found:
                found.append(apps)
    return found


def prefix(home: Path, profile: Profile) -> Path | None:
    """The game's Proton prefix, in the library it is installed in or where Heroic keeps it; None before its first
    start."""
    if profile.heroic:
        for folder in HEROIC:
            found = _json(home / folder / "GamesConfig" / f"{profile.heroic}.json")
            game = found.get(profile.heroic) if isinstance(found, dict) else None
            place = game.get("winePrefix") if isinstance(game, dict) else None
            if isinstance(place, str) and place and (Path(place) / "user.reg").is_file():
                return Path(place)
        return None
    for apps in libraries(home):
        if (apps / f"appmanifest_{profile.steam_id}.acf").is_file():
            pfx = apps / "compatdata" / str(profile.steam_id) / "pfx"
            return pfx if (pfx / "user.reg").is_file() else None
    return None


def documents(pfx: Path, profile: Profile) -> Path:
    return pfx / DOCUMENTS / profile.documents


def _shortcuts(data: bytes) -> list[dict[str, object]]:
    """The entries of Steam's binary shortcuts.vdf: a 0 byte opens a map, 1 a text, 2 a number and 8 ends a map."""
    entries: list[dict[str, object]] = []
    at, depth, entry = 0, 0, None
    try:
        while at < len(data):
            kind = data[at]
            at += 1
            if kind == 8:
                depth -= 1
                if depth == 1 and entry is not None:
                    entries.append(entry)
                    entry = None
                continue
            end = data.index(b"\0", at)
            name, at = data[at:end].decode("utf-8", errors="replace").lower(), end + 1
            if kind == 0:
                depth += 1
                if depth == 2:
                    entry = {}
            elif kind == 1:
                end = data.index(b"\0", at)
                if entry is not None and depth == 2:
                    entry[name] = data[at:end].decode("utf-8", errors="replace")
                at = end + 1
            elif kind == 2:
                if entry is not None and depth == 2:
                    entry[name] = struct.unpack("<I", data[at:at + 4])[0]
                at += 4
            else:
                break
    except (ValueError, struct.error):
        pass
    return entries


def launch_address(home: Path, profile: Profile) -> str | None:
    """What starts the game in Steam: its number, or for a game of Heroic's the number of the shortcut Heroic added,
    found by the game's name in Heroic in its launch options. None when Steam has no such shortcut."""
    if not profile.heroic:
        return f"steam://rungameid/{profile.steam_id}"
    wanted = f"appName={profile.heroic}&"
    for folder in STEAM_DIRS:
        steam = Path(folder.replace("~", str(home), 1))
        for path in sorted(steam.glob("userdata/*/config/shortcuts.vdf")):
            try:
                data = path.read_bytes()
            except OSError:
                continue
            for entry in _shortcuts(data):
                options = f"{entry.get('exe', '')} {entry.get('launchoptions', '')}&"
                if wanted in options and isinstance(entry.get("appid"), int):
                    return f"steam://rungameid/{(entry['appid'] << 32) | 0x02000000}"
    return None


def write_settings(path: Path, profile: Profile) -> int:
    """Writes the profile's values into the game's settings file at *path* and returns how many changed. A value of
    a list gets its place in the list too, where the file names the list. GameError when the file or a value is not
    there: the game writes them at its first start."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        options = {f"{group['group_name']}/{option['name']}": option
                   for group in data["data"] for option in group["options"]}
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise GameError("Start the game once first: its settings are not there yet") from error
    if missing := [name for name in profile.values if name not in options]:
        raise GameError(f"The game's settings lack {', '.join(missing)}")
    changed = 0
    for name, value in profile.values.items():
        option = options[name]
        if option.get("value") != value:
            option["value"] = value
            if isinstance(option.get("values"), list) and value in option["values"]:
                option["index"] = option["values"].index(value)
            changed += 1
    if changed:
        handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
        try:
            with os.fdopen(handle, "w", encoding="utf-8", newline="") as fh:
                json.dump(data, fh, indent=4)
            os.replace(temporary, path)
        except OSError as error:
            Path(temporary).unlink(missing_ok=True)
            raise GameError("The game's settings cannot be written") from error
    return changed


def _section(profile: Profile) -> str:
    return "[" + profile.registry.replace("\\", "\\\\") + "]"


def write_values(reg: Path, profile: Profile) -> int:
    """Writes the profile's values into the game's key in *reg* and returns how many changed. A value the key lacks is
    added. GameError when the key is not there: the game writes it at its first start."""
    try:
        lines = reg.read_text(encoding="utf-8", errors="surrogateescape").split("\n")
    except OSError as error:
        raise GameError("The game's settings cannot be read") from error
    head = _section(profile)
    start = next((n for n, line in enumerate(lines) if line.startswith(head + " ") or line == head), None)
    if start is None:
        raise GameError("Start the game once from Steam first: its settings are not there yet")
    end = next((n for n in range(start + 1, len(lines)) if not lines[n].strip()), len(lines))
    wanted = {name: f'"{name}"=dword:{value:08x}' for name, value in profile.values.items()}
    changed = 0
    for n in range(start + 1, end):
        name = lines[n].split('"=', 1)[0][1:] if lines[n].startswith('"') else ""
        if name in wanted:
            if lines[n] != wanted[name]:
                lines[n] = wanted[name]
                changed += 1
            del wanted[name]
    lines[end:end] = list(wanted.values())
    changed += len(wanted)
    if changed:
        _write(reg, "\n".join(lines))
    return changed


def _write(path: Path, text: str) -> None:
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".user.reg.")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
            fh.write(text)
        os.replace(name, path)
    except OSError as error:
        Path(name).unlink(missing_ok=True)
        raise GameError("The game's settings cannot be written") from error


def run_folders(folder: Path) -> tuple[int, int]:
    """How many runs a game with a folder per run began, and how many ended: the folder comes when a run starts, its
    summary.json when it ends."""
    try:
        found = [path for path in folder.iterdir() if path.is_dir()]
    except OSError:
        return 0, 0
    return len(found), sum((path / SUMMARY).is_file() for path in found)


def results(folder: Path, since: float, per_run: bool = False) -> list[Path]:
    """The results files written at *since* or later, the oldest first; their twins with every frame left out. With
    *per_run*, the summary.json in a folder per run."""
    if per_run:
        try:
            found = [path for path in folder.glob(f"*/{SUMMARY}") if path.stat().st_mtime >= since]
        except OSError:
            return []
        return sorted(found, key=lambda path: path.stat().st_mtime)
    try:
        found = [path for path in folder.glob("*.txt") if FRAMETIMES not in path.name
                 and path.stat().st_mtime >= since]
    except OSError:
        return []
    return sorted(found, key=lambda path: path.stat().st_mtime)


def _text(value: object) -> str:
    """A value of a summary.json as a results file would write it: false, 1920, Custom."""
    return str(value).lower() if isinstance(value, bool) else str(value)


def read_result(path: Path) -> Result:
    """The results file at *path*. GameError says why it cannot be used."""
    if path.name == SUMMARY:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))["Data"]
            average, frames = float(data["averageFps"]), int(data["frameNumber"])
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise GameError("No results in the file") from error
        twin = path.with_name(FRAMES)
        return Result(path, twin if twin.is_file() else None, average, frames,
                      {name: _text(value) for name, value in data.items()})
    try:
        text = path.read_bytes().decode("utf-8", errors="replace").replace("\x00", "")
    except OSError as error:
        raise GameError("The results cannot be read") from error
    average, frames = _AVERAGE.search(text), _FRAMES.search(text)
    if not average or not frames:
        raise GameError("No results in the file")
    settings = {}
    for line in text.split("Settings:", 1)[-1].splitlines():
        name, equal, value = line.strip().partition("=")
        if equal:
            settings[name] = value
    twin = _twin(path)
    return Result(path, twin if twin.is_file() else None, float(average.group(1)), int(frames.group(1)), settings)


def _twin(path: Path) -> Path:
    """SOTTR_<host>_<date>_<time>.txt has SOTTR_<host>_frametimes_<date>_<time>.txt beside it."""
    found = _DATED.match(path.stem)
    return path.with_name(f"{found[1]}{FRAMETIMES}{found[2]}{path.suffix}" if found else f"{path.stem}{FRAMETIMES}")


def differences(result: Result, profile: Profile) -> list[str]:
    """The checked settings the run had otherwise than agreed."""
    return [name for name, value in profile.checked.items() if result.settings.get(name) != value]
