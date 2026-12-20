# SPDX-License-Identifier: GPL-3.0-or-later
"""What the board pauses for a series, beside the programs that close (owner, 20-12-2026: as Win Game Benchmark does). Nexus
Flight Recorder stops, and the timer of Bazzite's updates (uupd.timer, which also updates the Flatpaks) waits. Both are
system units: the series' helper stops them with the password and starts them again after it. A stopped unit is not
turned off, so a restart of the board starts both again."""

from __future__ import annotations

import subprocess

from bc250_core.full.before import RECORDER, RECORDER_NAME
from bc250_core.programs import Program

UPDATES = "uupd.timer"                  # Bazzite's daily update of the system and the Flatpaks
UPDATING = "uupd.service"               # an update that runs now
BACK = "Back after the series"


def active(unit: str, run=subprocess.run) -> bool:
    try:
        return run(["systemctl", "is-active", "--quiet", unit], timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def rows(on=active) -> list[Program]:
    """The question's rows for what runs now. Each is checked at every series: a fair series needs it."""
    found = []
    if on(RECORDER):
        found.append(Program(RECORDER, RECORDER_NAME, True, note=BACK))
    if on(UPDATES):
        found.append(Program(UPDATES, "Pause the updates of Bazzite and Flatpak", True,
                             note=f"Asks for your password. {BACK}"))
    return found
