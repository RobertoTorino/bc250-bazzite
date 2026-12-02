# SPDX-License-Identifier: GPL-3.0-or-later
"""BC-250 PlayStation Quiz: the quiz of the DatStation Android app, on Bazzite. Rounds against the clock in a category,
the scores and the trophies of perfect rounds. A Python + Qt port of github.com/RobertoTorino/DatStation, built the
way the BC250 Bazzite Suite builds its apps (bc250_core, the same installer and launcher)."""

APP_NAME = "BC-250 PlayStation Quiz"
APP_ID = "bc250-playstation-quiz"
__version__ = "0.1.0"

from pathlib import Path  # noqa: E402  (constants first, as the suite's apps do)

from bc250_core import AppInfo  # noqa: E402

PACKAGE_DIR = Path(__file__).resolve().parent
ROOT = PACKAGE_DIR.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"
DATA_DIR = PACKAGE_DIR / "data"                 # the questions, as JSON
SOUNDS_DIR = PACKAGE_DIR / "sounds"             # the quiz music
REPO_URL = "https://github.com/RobertoTorino/bc250-bazzite"

# Settings in ~/.config/bc250-playstation-quiz/bc250-playstation-quiz.ini; scores in ~/.local/share/bc250-playstation-quiz/.
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH,
               tag_prefix="bc250-quiz-v", settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "DATA_DIR", "INFO", "LOGO_PATH", "PACKAGE_DIR", "REPO_URL",
           "ROOT", "SOUNDS_DIR", "__version__"]
