# SPDX-License-Identifier: GPL-3.0-or-later
"""Rescue's controller service (BC-250 Quickfix, owner, 17-12-2026): a frozen game or screen, undone from the
controller. It runs as your own user, without a window, from a systemd user service, with the system python3 in
isolated mode (-I) and the standard library only.

It reads every game controller's input device, on USB or Bluetooth. A controller is found by its buttons, never by
a name: an input device with the Home button (the PS button) and Select (Create). Holding both:

    5 s     ends the running game by force, from Steam, Heroic, umu-run or any other launcher; one rumble
    15 s    keeps the kernel's last lines in a file, then restarts the board (systemctl reboot); two rumbles first

A controller that comes later is found within a few seconds.

After the hardware watchdog restarted the board, the firmware can set another memory split (17-12-2026: 512 MB became
8 GB). At its start the service compares the split with the one of the last normal boot and shows a notification
with Open Memory Manager when it changed."""

from __future__ import annotations

import datetime
import fcntl
import os
import select
import shutil
import signal
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

EV_KEY, EV_FF = 0x01, 0x15
BTN_SOUTH, BTN_SELECT, BTN_MODE = 0x130, 0x13A, 0x13C          # A or Cross, Select or Create, Home or PS
FF_RUMBLE = 0x50
EVENT = struct.Struct("llHHi")                                 # struct input_event: time, type, code, value
EFFECT = struct.Struct("HhHHHHH2xHH28x")                       # struct ff_effect, 48 bytes: a rumble
EVIOCSFF = 0x40000000 | (EFFECT.size << 16) | (ord("E") << 8) | 0x80
END_GAME, RESTART = 5.0, 15.0                                  # s held
GRACE = 1.0                                                    # s a button may be let go without counting
SERVICE = "bc250-quickfix-rescue.service"                      # your own user's, in ~/.config/systemd/user
SYSTEM_PYTHON = "/usr/bin/python3"
SCAN = 3.0                                                     # s between looks for new controllers
SPLIT = "split.txt"                                            # the memory split of the last normal boot, in MB
WARNED = "warned.txt"                                          # the boot whose changed split was told
WATCHDOG_REASON = "hardware watchdog timer expired"            # in the kernel's "Previous system reset reason"
MEMORY_MANAGER = "bc250-memory-manager"
NOTIFY_TRIES, NOTIFY_WAIT = 12, 10.0                           # the desktop's notifications may come after us
INPUT = Path("/sys/class/input")
DEV = Path("/dev/input")


def keys(event: str, root: Path = INPUT) -> set[int]:
    """The key codes an input device has, from the bitmap in sysfs (words of the machine's long, highest first)."""
    try:
        words = (root / event / "device" / "capabilities" / "key").read_text().split()
    except OSError:
        return set()
    bits = 8 * struct.calcsize("l")
    found = set()
    for place, word in enumerate(reversed(words)):
        value = int(word, 16)
        found |= {place * bits + bit for bit in range(bits) if value >> bit & 1}
    return found


def controllers(root: Path = INPUT) -> list[str]:
    """The input devices with the PS (Home), Create (Select) and Cross (South) buttons: game controllers."""
    return sorted(path.name for path in root.glob("event*")
                  if {BTN_MODE, BTN_SELECT, BTN_SOUTH} <= keys(path.name, root))


def rumble(fd: int, times: int) -> None:
    """Rumbles *times* times, when the controller can; nothing happens otherwise."""
    try:
        effect = bytearray(EFFECT.pack(FF_RUMBLE, -1, 0, 0, 0, 700, 0, 0xFFFF, 0xFFFF))      # full strength: felt
        fcntl.ioctl(fd, EVIOCSFF, effect)
        number = struct.unpack_from("h", effect, 2)[0]
        for _ in range(times):
            os.write(fd, EVENT.pack(0, 0, EV_FF, number, 1))
            time.sleep(1.0)
    except OSError:
        pass


def game_processes(proc: Path = Path("/proc")) -> list[int]:
    """The running games' processes: every process under one of Steam's reapers (SteamLaunch), and every Windows
    program, whatever started it (Heroic, Lutris, umu-run): Wine and Proton run those as wine-preloader,
    wine64-preloader and wineserver. The reapers last."""
    parents: dict[int, int] = {}
    reapers: list[int] = []
    wine: list[int] = []
    for path in proc.glob("[0-9]*"):
        try:
            stat = (path / "stat").read_text().rsplit(")", 1)[1].split()
            cmdline = (path / "cmdline").read_bytes().split(b"\0")
        except (OSError, IndexError):
            continue
        parents[int(path.name)] = int(stat[1])
        if any(part.endswith(b"/reaper") or part == b"reaper" for part in cmdline[:1]) and b"SteamLaunch" in cmdline:
            reapers.append(int(path.name))
        try:
            if os.path.basename(os.readlink(path / "exe")).startswith("wine"):
                wine.append(int(path.name))
        except OSError:                                         # a kernel thread, or another user's process
            pass
    under = [pid for pid in parents if _under(pid, set(reapers), parents)]
    return under + [pid for pid in wine if pid not in under] + reapers


def _under(pid: int, tops: set[int], parents: dict[int, int]) -> bool:
    seen = 0
    while pid in parents and seen < 64:
        pid = parents[pid]
        if pid in tops:
            return True
        seen += 1
    return False


def end_game() -> int:
    ended = 0
    for pid in game_processes():
        try:
            os.kill(pid, signal.SIGKILL)
            ended += 1
        except OSError:
            pass
    print(f"Ended {ended} game processes.", flush=True)
    return ended


def keep_kernel_lines(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    report = folder / f"rescue-{datetime.datetime.now():%Y-%m-%d_%H.%M.%S}.txt"
    try:
        lines = subprocess.run(["journalctl", "-k", "-b", "-n", "200", "--no-pager", "-o", "short-iso"],
                               capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        lines = ""
    report.write_text(lines or "The journal gave no lines.\n", encoding="utf-8")
    os.sync()
    print(f"Kept the kernel's lines in {report}", flush=True)


def vram_mb(sys_root: Path = Path("/sys")) -> int | None:
    """The memory split: the VRAM the GPU driver reports, in MB."""
    for path in sorted(sys_root.glob("class/drm/card*/device/mem_info_vram_total")):
        try:
            return int(path.read_text().strip()) // 2**20
        except (OSError, ValueError):
            continue
    return None


def after_watchdog(run=subprocess.run) -> bool:
    """Whether the hardware watchdog restarted the board before this boot, from the kernel's reset reason."""
    try:
        lines = run(["journalctl", "-k", "-b", "--no-pager", "-o", "cat", "--grep", "Previous system reset reason"],
                    capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return WATCHDOG_REASON in (lines or "")


def size_text(mb: int) -> str:
    return f"{mb // 1024} GB" if mb >= 1024 and mb % 1024 == 0 else f"{mb} MB"


def split_change(folder: Path, now: int | None, watchdog: bool, boot: str) -> str:
    """The notification's text when the watchdog's restart changed the split, once per boot; else "". A normal
    boot records its split."""
    record, warned = folder / SPLIT, folder / WARNED
    if now is None:
        return ""
    folder.mkdir(parents=True, exist_ok=True)
    if not watchdog:
        record.write_text(f"{now}\n", encoding="utf-8")
        return ""
    try:
        before = int(record.read_text().strip())
    except (OSError, ValueError):
        return ""
    if before == now or (warned.exists() and warned.read_text().strip() == boot):
        return ""
    warned.write_text(f"{boot}\n", encoding="utf-8")
    return (f"The watchdog restarted the board. The firmware then set the memory split to {size_text(now)}. "
            f"It was {size_text(before)}. Memory Manager sets it back, after a restart.")


def memory_manager() -> str | None:
    found = shutil.which(MEMORY_MANAGER) or Path.home() / ".local" / "bin" / MEMORY_MANAGER
    return str(found) if Path(found).exists() else None


def notify(text: str, run=subprocess.run, wait=time.sleep) -> None:
    """A notification that stays, with Open Memory Manager when the app is installed."""
    app = memory_manager()
    args = ["notify-send", "--urgency=critical", "--app-name=BC-250 Quickfix", "--icon=dialog-warning"]
    if app:
        args.append("--action=open=Open Memory Manager")
    for _ in range(NOTIFY_TRIES):
        try:
            out = run([*args, "The memory split changed", text], capture_output=True, text=True)
        except OSError:
            return
        if out.returncode == 0:
            if app and out.stdout.strip() == "open":
                subprocess.Popen([app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return
        wait(NOTIFY_WAIT)


def check_split(folder: Path) -> None:
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    if text := split_change(folder, vram_mb(), after_watchdog(), boot):
        print(text, flush=True)
        threading.Thread(target=notify, args=(text,), daemon=True).start()


def restart() -> None:
    subprocess.run(["systemctl", "reboot"], check=False)


def unit(script: Path, python: str = SYSTEM_PYTHON) -> str:
    return ("# Written by BC-250 Quickfix (Rescue): the controller's rescue buttons.\n"
            "[Unit]\n"
            "Description=BC-250 Quickfix (Rescue): hold PS and Create to end a game or restart the board\n\n"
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


class Watch:
    """Both buttons held on one controller: how long, and what was done. A release shorter than GRACE does not count
    (owner, 17-12-2026: a slipping thumb does not start the count over)."""

    def __init__(self) -> None:
        self.held: dict[int, set[int]] = {}
        self.since: dict[int, float] = {}
        self.released: dict[int, float] = {}
        self.done: dict[int, float] = {}

    def key(self, fd: int, code: int, down: bool, now: float) -> None:
        pressed = self.held.setdefault(fd, set())
        (pressed.add if down else pressed.discard)(code)
        if {BTN_MODE, BTN_SELECT} <= pressed:
            if fd not in self.since:
                print("PS and Create held", flush=True)
                self.since[fd] = now
            self.released.pop(fd, None)
        elif fd in self.since:
            self.released.setdefault(fd, now)

    def due(self, fd: int, now: float) -> str:
        """"end", "restart" or "" for what holding the buttons asks now."""
        start = self.since.get(fd)
        if start is None:
            return ""
        if fd in self.released:
            if now - self.released[fd] >= GRACE:
                print(f"Released after {self.released.pop(fd) - start:.1f} s", flush=True)
                self.since.pop(fd)
                self.done.pop(fd, None)
            return ""
        held, done = now - start, self.done.get(fd, 0.0)
        if held >= RESTART and done < RESTART:
            self.done[fd] = RESTART
            return "restart"
        if held >= END_GAME and done < END_GAME:
            self.done[fd] = END_GAME
            return "end"
        return ""


def main(folder: Path) -> int:
    opened: dict[str, int] = {}
    watch = Watch()
    next_scan = 0.0
    print("Rescue watches the controllers: hold PS and Create.", flush=True)
    check_split(folder)
    while True:
        now = time.monotonic()
        if now >= next_scan:
            for name in controllers():
                if name not in opened:
                    try:
                        opened[name] = os.open(DEV / name, os.O_RDWR | os.O_NONBLOCK)
                        print(f"Controller found: {name}", flush=True)
                    except OSError:
                        pass
            next_scan = now + SCAN
        fds = list(opened.values())
        ready = select.select(fds, [], [], 0.25)[0] if fds else time.sleep(0.25) or []
        for fd in ready:
            try:
                data = os.read(fd, EVENT.size * 64)
            except OSError:                                 # unplugged or out of range
                name = next(n for n, f in opened.items() if f == fd)
                os.close(opened.pop(name))
                watch.key(fd, BTN_MODE, False, now)
                print(f"Controller gone: {name}", flush=True)
                continue
            for start in range(0, len(data) - EVENT.size + 1, EVENT.size):
                seconds, micro, kind, code, value = EVENT.unpack_from(data, start)
                if kind == EV_KEY and code in (BTN_MODE, BTN_SELECT):
                    print(f"{'PS' if code == BTN_MODE else 'Create'} {'down' if value else 'up'} at "
                          f"{time.strftime('%H:%M:%S', time.localtime(seconds))}.{micro // 1000:03d}", flush=True)
                    watch.key(fd, code, value != 0, time.monotonic())
        for fd in list(opened.values()):
            due = watch.due(fd, time.monotonic())
            if due == "end":
                print("Ending the game", flush=True)
                rumble(fd, 1)
                end_game()
            elif due == "restart":
                rumble(fd, 2)
                keep_kernel_lines(folder)
                restart()


if __name__ == "__main__":
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    sys.exit(main(data / "bc250-quickfix-rescue"))                # beside the app's folder: removing the app keeps it
