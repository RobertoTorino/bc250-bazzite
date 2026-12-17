# SPDX-License-Identifier: GPL-3.0-or-later
"""Kernel Errors' service (BC-250 Quickfix, owner, 17-12-2026: 11,952 framebuffer errors went by unseen). It runs as
your own user, without a window, from a systemd user service, with the system python3 in isolated mode (-I) and the
standard library only.

It follows the kernel's log of this boot. It counts the errors, and the warnings that tell of trouble, by kind, per
day and per boot. The first one of a kind in a boot shows a notification. When more of that kind come, a notification
with their count follows, at most once per 10 minutes. The first 2 minutes after a start are left out: every boot has
its errors there."""

from __future__ import annotations

import datetime
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

SERVICE = "bc250-quickfix-kernel-errors.service"         # your own user's, in ~/.config/systemd/user
SYSTEM_PYTHON = "/usr/bin/python3"
FOLDER = "bc250-quickfix-kernel-errors"                   # in ~/.local/share: a file per day, and the cursor
GRACE = 120.0                                             # s after the start that are left out
EVERY = 600.0                                             # s at least between two notifications of a kind
SAVE = 5.0                                                # s at most between a count and its file
ERROR = 3                                                 # syslog's err: this and lower numbers count
WARNINGS = ("page allocation failure", "WARNING: CPU", "BUG:", "Out of memory")     # warnings that count
# Errors that tell of nothing wrong with the board (owner, 17-12-2026): a container's start, such as the text
# check's LanguageTool in podman, has the kernel refuse a mount
IGNORED = ("VFS: Mount too revealing",)

_PCI = re.compile(r"^(\S+) [0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-9a-f]: ")
_DRM = re.compile(r"^\[drm:\S+ \[(\w+)\]\] \*ERROR\* ")
_NUMBER = re.compile(r"\b\d+\b")


def kind(message: str) -> str:
    """The message without what changes from one to the next: a device's address and numbers."""
    for warning in WARNINGS[:1]:
        if warning in message:
            return "Page allocation failure"
    text = message.strip()
    if found := _DRM.match(text):
        text = f"{found[1]}: {text[found.end():]}"
    elif found := _PCI.match(text):
        text = f"{found[1]}: {text[found.end():]}"
    text = text.replace("[drm] *ERROR* ", "")
    return _NUMBER.sub("#", text)[:160]


def counts(priority: int, message: str) -> bool:
    if any(message.startswith(ignored) for ignored in IGNORED):
        return False
    return priority <= ERROR or any(warning in message for warning in WARNINGS)


def day_file(folder: Path, day: datetime.date) -> Path:
    return folder / f"{day.isoformat()}.json"


def read_day(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"kinds": {}}
    return data if isinstance(data.get("kinds"), dict) else {"kinds": {}}


@dataclass
class Told:
    """A kind's notifications in this boot."""
    last: float = 0.0           # when the last one showed
    since: int = 0              # how many came after it


@dataclass
class Counter:
    folder: Path
    boot: str
    notify: object                                        # notify(title, text)
    day: dict = field(default_factory=dict)
    date: datetime.date | None = None
    told: dict[str, Told] = field(default_factory=dict)
    dirty: bool = False

    def add(self, when: datetime.datetime, priority: int, message: str, now: float) -> None:
        name = kind(message)
        if self.date != when.date():
            self.save()
            self.date = when.date()
            self.day = read_day(day_file(self.folder, self.date))
        entry = self.day["kinds"].setdefault(name, {"count": 0, "last": "", "level": "", "boots": {}})
        entry["count"] += 1
        entry["last"] = when.strftime("%H:%M:%S")
        entry["level"] = "Error" if priority <= ERROR else "Warning"
        entry["boots"][self.boot] = entry["boots"].get(self.boot, 0) + 1
        self.dirty = True
        told = self.told.get(name)
        if told is None:
            self.told[name] = Told(now)
            self.notify(f"Kernel error: {name}", f"It came at {entry['last']}. Quickfix's Kernel Errors counts them.")
        else:
            told.since += 1
            self.tick(now)

    def tick(self, now: float) -> None:
        for name, told in self.told.items():
            if told.since and now - told.last >= EVERY:
                minutes = round((now - told.last) / 60)
                self.notify(f"Kernel error: {name}", f"{told.since:,} times in the last {minutes} minutes.")
                told.last, told.since = now, 0

    def save(self, cursor: str = "") -> None:
        if self.dirty and self.date is not None:
            self.folder.mkdir(parents=True, exist_ok=True)
            path = day_file(self.folder, self.date)
            path.with_suffix(".tmp").write_text(json.dumps(self.day, indent=1), encoding="utf-8")
            path.with_suffix(".tmp").replace(path)
            self.dirty = False
        if cursor:
            self.folder.mkdir(parents=True, exist_ok=True)
            (self.folder / "cursor.json").write_text(json.dumps({"boot": self.boot, "cursor": cursor}),
                                                      encoding="utf-8")


def notify_send(title: str, text: str) -> None:
    try:
        subprocess.Popen(["notify-send", "--app-name=BC-250 Quickfix", "--icon=dialog-warning", title, text],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def journal_args(folder: Path, boot: str) -> list[str]:
    """journalctl that follows this boot's kernel lines, from where the service stopped in this boot."""
    args = ["journalctl", "-k", "-b", "-f", "-o", "json", "--no-pager", "-n", "all"]
    try:
        saved = json.loads((folder / "cursor.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return args
    if saved.get("boot") == boot and saved.get("cursor"):
        args.append(f"--after-cursor={saved['cursor']}")
    return args


def unit(script: Path, python: str = SYSTEM_PYTHON) -> str:
    return ("# Written by BC-250 Quickfix (Kernel Errors): counts the kernel's errors.\n"
            "[Unit]\n"
            "Description=BC-250 Quickfix (Kernel Errors): counts the kernel's errors and shows notifications\n\n"
            "[Service]\n"
            f"ExecStart={python} -I {script}\n"
            "Restart=always\n"
            "RestartSec=5\n\n"
            "[Install]\n"
            "WantedBy=default.target\n")


def user_unit(home: Path) -> Path:
    return home / ".config" / "systemd" / "user" / SERVICE


def systemctl(*args: str) -> int:
    try:
        return subprocess.run(["systemctl", "--user", *args], capture_output=True, timeout=30).returncode
    except (OSError, subprocess.SubprocessError):
        return 1


def turn_on(home: Path, script: Path = Path(__file__)) -> bool:
    """The service, started now and at every login; False when systemd did not start it."""
    path = user_unit(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(unit(script.resolve()), encoding="utf-8")
    return systemctl("daemon-reload") == 0 and systemctl("enable", "--now", SERVICE) == 0


def turn_off(home: Path) -> None:
    path = user_unit(home)
    if path.is_file():
        systemctl("disable", "--now", SERVICE)
        path.unlink()
        systemctl("daemon-reload")


def boot_id() -> str:
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")


def main(folder: Path) -> int:
    boot = boot_id()
    counter = Counter(folder, boot, notify_send)
    journal = subprocess.Popen(journal_args(folder, boot), stdout=subprocess.PIPE, text=True)
    lines: queue.Queue[str] = queue.Queue()
    # A thread reads: select() does not see the lines Python's buffer holds already (17-12-2026: one line per 5 s)
    threading.Thread(target=lambda: [lines.put(line) for line in journal.stdout] and lines.put(""),
                     daemon=True).start()
    print("Kernel Errors follows the kernel's log.", flush=True)
    cursor, saved_at = "", time.monotonic()
    while True:
        try:
            line: str | None = lines.get(timeout=SAVE)
        except queue.Empty:
            line = None
        now = time.monotonic()
        if line is not None:
            if not line:
                counter.save(cursor)
                return 1                                    # journalctl ended: systemd starts the service again
            try:
                record = json.loads(line)
                message, priority = str(record.get("MESSAGE", "")), int(record.get("PRIORITY", 6))
                since_boot = int(record.get("__MONOTONIC_TIMESTAMP", 0)) / 1e6
                when = datetime.datetime.fromtimestamp(int(record["__REALTIME_TIMESTAMP"]) / 1e6)
                cursor = record.get("__CURSOR", cursor)
            except (ValueError, KeyError, TypeError):
                continue
            if since_boot >= GRACE and counts(priority, message):
                counter.add(when, priority, message, now)
        counter.tick(now)
        if now - saved_at >= SAVE:
            counter.save(cursor)
            saved_at = now


if __name__ == "__main__":
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    sys.exit(main(data / FOLDER))                         # beside the app's folder: removing the app keeps it
