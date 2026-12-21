# SPDX-License-Identifier: GPL-3.0-or-later
"""Keys for a game, as a keyboard types them. ydotool writes them to the kernel's input device, so any window gets
them, an Xwayland one too. Its daemon runs only while a series runs, with a socket of the app's own. xdotool finds the
game's window and brings it to the front."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

from . import APP_ID

CODES = {"enter": 28, "esc": 1, "down": 108, "up": 103, "left": 105, "right": 106, "space": 57, "r": 19, "b": 48,
         "3": 4}                                                        # Linux input key codes
TOOLS = ("ydotool", "ydotoold", "xdotool")


def missing() -> list[str]:
    return [tool for tool in TOOLS if not shutil.which(tool)]


def runtime() -> Path:
    return Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")


class Keys:
    def __init__(self, socket: Path | None = None) -> None:
        self.socket = socket or runtime() / f"{APP_ID}.ydotool"
        self.daemon: subprocess.Popen | None = None

    def start(self) -> bool:
        """Starts ydotool's daemon; False when its socket does not come."""
        self.socket.unlink(missing_ok=True)
        try:
            self.daemon = subprocess.Popen(["ydotoold", f"--socket-path={self.socket}",
                                            f"--socket-own={os.getuid()}:{os.getgid()}"],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            return False
        for _ in range(50):
            if self.socket.exists():
                return True
            time.sleep(0.1)
        return False

    def press(self, name: str) -> bool:
        code = CODES[name]
        env = {**os.environ, "YDOTOOL_SOCKET": str(self.socket)}
        try:
            return subprocess.run(["ydotool", "key", f"{code}:1", f"{code}:0"], env=env, capture_output=True,
                                  timeout=10).returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def pointer_away(self) -> None:
        """The pointer to the lower right corner: a move far beyond the screen ends there."""
        env = {**os.environ, "YDOTOOL_SOCKET": str(self.socket)}
        try:
            subprocess.run(["ydotool", "mousemove", "-x", "10000", "-y", "10000"], env=env, capture_output=True,
                           timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass

    def stop(self) -> None:
        if self.daemon and self.daemon.poll() is None:
            self.daemon.terminate()
            try:
                self.daemon.wait(5)
            except subprocess.TimeoutExpired:
                self.daemon.kill()
        self.daemon = None
        self.socket.unlink(missing_ok=True)


def _xdotool(*args: str) -> str:
    try:
        return subprocess.run(["xdotool", *args], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def window(title: str) -> tuple[int, int] | None:
    """The size of the newest window with *title*, None when there is none."""
    ids = _xdotool("search", "--name", title).split()
    if not ids:
        return None
    values = dict(line.split("=", 1) for line in _xdotool("getwindowgeometry", "--shell", ids[-1]).splitlines()
                  if "=" in line)
    try:
        return int(values["WIDTH"]), int(values["HEIGHT"])
    except (KeyError, ValueError):
        return None


def focus(title: str) -> bool:
    """Whether the game has a window to bring to the front."""
    ids = _xdotool("search", "--name", title).split()
    if ids:
        _xdotool("windowactivate", ids[-1])
    return bool(ids)
