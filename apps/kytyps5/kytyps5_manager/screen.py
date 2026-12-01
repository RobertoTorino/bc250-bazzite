# SPDX-License-Identifier: GPL-3.0-or-later
"""A game's Screen setting (owner, 01-12-2026: the column the other game managers have, with a window of 1280x720,
full screen, or what KytyPS5-Native's own settings say). KytyPS5-Native takes the screen on its command line, so the
choice is kept in the app's own settings, per game, and goes on the line that starts the game: Start game's and the
Steam shortcut's. The run wrapper leaves a size or --fullscreen on the line as it is, and reads KytyPS5-Native's
settings only for a line without them."""

from __future__ import annotations

from .games import Game

SETTINGS, WINDOW, FULL = "settings", "window", "full"
WIDTH, HEIGHT = 1280, 720               # KytyPS5-Native's own default window (its --help)
SCREENS = {SETTINGS: "KytyPS5 settings", WINDOW: f"Window {WIDTH}x{HEIGHT}", FULL: "Full screen"}
OPTIONS = {SETTINGS: (), WINDOW: ("--screen-width", str(WIDTH), "--screen-height", str(HEIGHT)),
           FULL: ("--fullscreen",)}
GROUP = "screen"                        # the group in the app's settings, a key per game
TIP = ("KytyPS5 settings follows the screen set in KytyPS5-Native's own window. "
       f"Window {WIDTH}x{HEIGHT} shows the game in a window of that size. Full screen fills the screen.")


def options(screen: str) -> list[str]:
    """What the choice *screen* adds to the line that starts a game; nothing for one that is not known."""
    return list(OPTIONS.get(screen, ()))


def key(game: Game) -> str:
    """The game's key in the settings: its ID, else its folder's name."""
    return f"{GROUP}/{game.title_id or game.folder.name}"
