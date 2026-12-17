# SPDX-License-Identifier: GPL-3.0-or-later
"""MangoHud's settings for the game while a series runs (owner, 17-12-2026): at the top center, so it no longer covers
the game's own numbers, with a line on what the series does, as the game covers the app. MangoHud reads one file per
program, the game's own instead of MangoHud.conf, so the file holds MangoHud.conf's lines too. MangoHud reads it
again when it changes, so the line follows the series. The file is removed after the series."""

from __future__ import annotations

from pathlib import Path

from bc250_core.platform import config_home

from .profiles import Profile

MARK = "# BC-250 Game Benchmark: during a series only, removed afterward"
OURS = ("position", "legacy_layout", "custom_text")
SHOWN = ("position=top-center", "legacy_layout=0")
ITEMS = ("gpu_stats", "cpu_stats", "fps", "frametime", "frame_timing")      # MangoHud's own first lines


def path(profile: Profile, config: Path | None = None) -> Path:
    """MangoHud's file for a Windows program: wine-<name>.conf."""
    return (config or config_home()) / "MangoHud" / f"wine-{Path(profile.program).stem}.conf"


def _ours(target: Path) -> bool:
    try:
        return target.read_text(encoding="utf-8").startswith(MARK)
    except OSError:
        return False


def show(profile: Profile, text: str, config: Path | None = None) -> bool:
    """MangoHud at the top center with *text* above its lines; False when the game has a file of the user's."""
    target = path(profile, config)
    if target.exists() and not _ours(target):
        return False
    try:
        base = (target.parent / "MangoHud.conf").read_text(encoding="utf-8").splitlines()
    except OSError:
        base = []
    kept = [line for line in base if line.split("=", 1)[0].strip() not in OURS]
    lines = [MARK, *kept, *SHOWN, f"custom_text={text}", *ITEMS]
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as fh:      # in place: MangoHud watches this file
            fh.write("\n".join(lines) + "\n")
    except OSError:
        return False
    return True


def remove(profile: Profile, config: Path | None = None) -> None:
    target = path(profile, config)
    if _ours(target):
        target.unlink(missing_ok=True)
