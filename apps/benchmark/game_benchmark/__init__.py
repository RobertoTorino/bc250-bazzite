# SPDX-License-Identifier: GPL-3.0-or-later
"""Compares a game's frame rate on Bazzite and Windows, from a log of every frame."""

APP_NAME = "BC-250 Game Benchmark"
APP_ID = "bc250-game-benchmark"
__version__ = "0.1.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in ~/.config/bc250-game-benchmark/bc250-game-benchmark.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="bc250-benchmark-v",
               settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "INFO", "LOGO_PATH", "ROOT", "__version__"]
