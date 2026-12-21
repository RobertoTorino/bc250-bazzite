# SPDX-License-Identifier: GPL-3.0-or-later
"""What a game shows, read off a screenshot (owner, 21-12-2026: keys on timers came before the game took them, or a
minute after it could). A mark is a spot of a screen that looks the same every time, such as a menu or a button, as a
picture of the size of the spot. The screenshot's spot is compared with that picture: the lightness of the two, each
less its mean, as a correlation. On 170 screenshots of a series of Cyberpunk 2077 a mark on screen scored 0.98 to
1.00, and other screens at most 0.30. The marks are cut from a screen of 1920 x 1080, and a screenshot of another
size is scaled to it first. Spectacle takes the screenshot, in 0.7 s, between runs only."""

from __future__ import annotations

import math
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QImage

from . import APP_ID

MARKS = Path(__file__).parent / "marks"
SIZE = QSize(1920, 1080)
SEEN = 0.9                              # the correlation from which a mark counts as on screen
STEP = 2                                # every second pixel of every second row: as sure, and four times as quick
TOOL = "spectacle"


@dataclass(frozen=True)
class Mark:
    name: str                           # its picture is marks/<name>.webp
    x: int                              # where it is on a screen of 1920 x 1080
    y: int

    def picture(self) -> QImage:
        return QImage(str(MARKS / f"{self.name}.webp")).convertToFormat(QImage.Format.Format_Grayscale8)


# Cut from the screenshots of the series of 21-12-2026 on the Bazzite board
CYBERPUNK_INTRO = Mark("cyberpunk-intro", 1500, 918)           # "Press Space to continue" below the intro video
CYBERPUNK_TITLE = Mark("cyberpunk-title", 810, 855)            # "PRESS Space TO CONTINUE" on the title screen
CYBERPUNK_MENU = Mark("cyberpunk-menu", 180, 410)              # the main menu's list
CYBERPUNK_SETTINGS = Mark("cyberpunk-settings", 840, 925)      # DEFAULTS, on every page of Settings
CYBERPUNK_GRAPHICS = Mark("cyberpunk-graphics", 120, 170)      # B RUN BENCHMARK, on the Graphics page only
CYBERPUNK_QUESTION = Mark("cyberpunk-question", 650, 310)      # the question "Run Benchmark" after B


def missing() -> list[str]:
    return [] if shutil.which(TOOL) else [TOOL]


def capture() -> QImage | None:
    """The whole screen, as a picture of 1920 x 1080 in shades of gray; None when Spectacle takes none."""
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
    path = runtime / f"{APP_ID}.screen.png"
    try:
        subprocess.run([TOOL, "--background", "--nonotify", "--fullscreen", "--output", str(path)],
                       capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return None
    image = QImage(str(path))
    path.unlink(missing_ok=True)
    if image.isNull():
        return None
    if image.size() != SIZE:
        image = image.scaled(SIZE, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return image.convertToFormat(QImage.Format.Format_Grayscale8)


def _values(image: QImage) -> list[int]:
    data = image.constBits().asstring(image.sizeInBytes())
    line = image.bytesPerLine()
    return [data[row * line + column] for row in range(0, image.height(), STEP)
            for column in range(0, image.width(), STEP)]


def score(screen: QImage, mark: Mark, picture: QImage | None = None) -> float:
    """How much the screen's spot looks like the mark, from -1 to 1."""
    picture = picture or mark.picture()
    spot = screen.copy(QRect(mark.x, mark.y, picture.width(), picture.height()))
    if spot.size() != picture.size():
        return 0.0
    ours, theirs = _values(spot), _values(picture)
    mean_ours, mean_theirs = sum(ours) / len(ours), sum(theirs) / len(theirs)
    a = [value - mean_ours for value in ours]
    b = [value - mean_theirs for value in theirs]
    size = math.sqrt(sum(value * value for value in a) * sum(value * value for value in b))
    return sum(x * y for x, y in zip(a, b)) / size if size else 0.0


def seen(screen: QImage | None, marks) -> list[Mark]:
    """The marks that are on the screen."""
    return [mark for mark in marks if screen is not None and score(screen, mark) >= SEEN]
