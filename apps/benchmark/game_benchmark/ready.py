# SPDX-License-Identifier: GPL-3.0-or-later
"""What the board pauses for a series, beside the programs that close (owner, 20-12-2026: as Win Game Benchmark does). Nexus
Flight Recorder stops, and the timer of Bazzite's updates (uupd.timer, which also updates the Flatpaks) waits. Both are
system units: the series' helper stops them with the password and starts them again after it. A stopped unit is not
turned off, so a restart of the board starts both again."""

from __future__ import annotations

import subprocess

from bc250_core import instance
from bc250_core.full.before import RECORDER, RECORDER_NAME
from bc250_core.programs import Program

UPDATES = "uupd.timer"                  # Bazzite's daily update of the system and the Flatpaks
UPDATING = "uupd.service"               # an update that runs now
BACK = "Back after the series"
# The portal closes on request (owner, 20-12-2026: it stayed open behind the game). An app started from the portal runs
# in the portal's systemd group, so stopping that group would stop this app too: the portal's own process is asked.
PORTAL = "bc250-bazzite-suite"          # its app ID, also the .desktop name of its group
PORTAL_NAME = "BC250 Bazzite Suite"


def active(unit: str, run=subprocess.run) -> bool:
    try:
        return run(["systemctl", "is-active", "--quiet", unit], timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def portal_busy(ask=instance.ask) -> bool | None:
    """Whether the open portal is busy with an install or a download; None when it is not open or cannot be asked."""
    answer = ask(PORTAL, instance.BUSY)
    return {"yes": True, "no": False}.get(answer or "")


def quit_portal(ask=instance.ask) -> bool:
    """Asks the portal to close; False when it stays open, busy."""
    return ask(PORTAL, instance.QUIT) == "yes"


def rows(on=active, portal=portal_busy) -> list[Program]:
    """The question's rows for what runs now. Each is checked at every series: a fair series needs it. The portal is
    not checked while it is busy, and stays open then."""
    found = []
    busy = portal()
    if busy is not None:
        found.append(Program(PORTAL, f"Close {PORTAL_NAME}", not busy,
                             note="Busy with an install or a download" if busy else "Open it again after the series"))
    if on(RECORDER):
        found.append(Program(RECORDER, RECORDER_NAME, True, note=BACK))
    if on(UPDATES):
        found.append(Program(UPDATES, "Pause the updates of Bazzite and Flatpak", True,
                             note=f"Asks for your password. {BACK}"))
    return found
