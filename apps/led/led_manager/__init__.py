# SPDX-License-Identifier: GPL-3.0-or-later
"""Sets what the Ethernet port's LEDs show."""

APP_NAME = "BC-250 LED Manager"
APP_ID = "bc250-led"
__version__ = "0.10.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in ~/.config/bc250-led/bc250-led.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="bc250-led-v",
               settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "INFO", "LOGO_PATH", "ROOT", "__version__"]
