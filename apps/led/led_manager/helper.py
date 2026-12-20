# SPDX-License-Identifier: GPL-3.0-or-later
"""What BC-250 LED Manager does as root: turn the netdev trigger on for the network LEDs, so their settings can be
read, set what an LED shows, and keep that over a restart.

    helper.py read
    helper.py apply <led>=<condition>,<condition> ...      a condition: link_10, link_100, link_1000, traffic
    helper.py restore <led>=<condition>,... ...            set them and remove the service
    helper.py boot                                         the service: set the saved LEDs again

A network chip forgets what its LEDs show at a restart. So apply saves the setting in /etc/bc250-led/leds.json and
turns on bc250-led.service, which sets the saved LEDs again at each start-up. restore removes both.

The app runs it through polkit (pkexec) with the system Python in isolated mode (-I), so nothing from the user's
environment or the current folder is imported into the root process. It needs only the standard library, and it
prints one JSON line: {"ok": true} or {"ok": false, "error": "..."}."""

from __future__ import annotations

import errno
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

SYSTEM_PYTHON = "/usr/bin/python3"
LEDS = Path("/sys/class/leds")
TRIGGER = "netdev"
MODULE = "ledtrig-netdev"
TRAFFIC = "traffic"
LINK = re.compile(r"link_\d+")
NOT_AUTHORIZED = (126, 127)             # pkexec: the password dialog was canceled or refused
FOLDER = "bc250-led"                    # in /etc
UNIT = "bc250-led.service"
MANUAL_URL = "https://robertotorino.github.io/bc250-bazzite/apps/led/"
APP_NAME = "BC-250 LED Manager"
WAIT_S = 30                             # at start-up, for the network driver to show its LEDs


@dataclass(frozen=True)
class Paths:
    etc: Path = Path("/etc")

    @property
    def folder(self) -> Path:
        return self.etc / FOLDER

    @property
    def script(self) -> Path:
        return self.folder / "helper.py"

    @property
    def config(self) -> Path:
        return self.folder / "leds.json"

    @property
    def unit(self) -> Path:
        return self.etc / "systemd" / "system" / UNIT


def paths_from_env() -> Paths:
    return Paths(Path(os.environ.get("BC250_SYSTEM_ROOT", "/")) / "etc")       # another root only for testing


def run(argv: list[str]) -> int:
    try:
        return subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15).returncode
    except (OSError, subprocess.TimeoutExpired):
        return 127


def network_leds(leds: Path = LEDS) -> list[Path]:
    """The LEDs whose device is a network interface."""
    try:
        return sorted(folder for folder in leds.iterdir() if (folder / "device" / "ifindex").is_file())
    except OSError:
        return []


def triggers(folder: Path) -> tuple[str, list[str]]:
    """The LED's active trigger and all it offers."""
    names = (folder / "trigger").read_text(encoding="utf-8").split()
    active = next((name[1:-1] for name in names if name.startswith("[")), "")
    return active, [name.strip("[]") for name in names]


def turn_on(folder: Path, modprobe=subprocess.run) -> None:
    """The netdev trigger on the LED. The chip keeps what the LED shows; the kernel then reads it from the chip."""
    active, names = triggers(folder)
    if active == TRIGGER:
        if offered(folder) != [TRAFFIC] or shown(folder):
            return
        # Turned on before the network port was up, the trigger has no link speeds, and it never gets them later
        # (the owner's board, 19-12-2026). Off and on again, the kernel asks the port anew.
        (folder / "trigger").write_text("none", encoding="utf-8")
    if TRIGGER not in names:
        modprobe(["modprobe", MODULE], check=False)
        if TRIGGER not in triggers(folder)[1]:
            raise ValueError(f"The kernel has no {TRIGGER} trigger for {folder.name}.")
    (folder / "trigger").write_text(TRIGGER, encoding="utf-8")


def offered(folder: Path) -> list[str]:
    """The conditions the LED has, once its trigger is netdev."""
    links = [path.name for path in folder.iterdir() if LINK.fullmatch(path.name)]
    traffic = (folder / "tx").is_file() and (folder / "rx").is_file()
    return [*links, *([TRAFFIC] if traffic else [])]


def shown(folder: Path) -> set[str]:
    """The conditions that are on."""
    on = {name for name in offered(folder) if name != TRAFFIC and _is_on(folder / name)}
    if TRAFFIC in offered(folder) and _is_on(folder / "tx") and _is_on(folder / "rx"):
        on.add(TRAFFIC)
    return on


def _is_on(path: Path) -> bool:
    return path.read_text(encoding="utf-8").strip() == "1"


def _set(path: Path, on: bool) -> None:
    if _is_on(path) != on:
        path.write_text("1" if on else "0", encoding="utf-8")


def set_led(folder: Path, wanted: set[str], modprobe=subprocess.run) -> None:
    """Sets what the LED shows and checks that the chip took it."""
    turn_on(folder, modprobe)
    unknown = wanted - set(offered(folder))
    if unknown:
        raise ValueError(f"{folder.name} has no {', '.join(sorted(unknown))}.")
    for name in offered(folder):
        if name != TRAFFIC:
            _set(folder / name, name in wanted)
    if TRAFFIC in offered(folder):
        # A chip blinks for sent and received together. The kernel refuses the first of the two writes, because
        # tx and rx then differ, but keeps the value; the second write makes the pair whole and the chip takes it.
        try:
            _set(folder / "tx", TRAFFIC in wanted)
        except OSError as exc:
            if exc.errno != errno.EOPNOTSUPP:
                raise
        _set(folder / "rx", TRAFFIC in wanted)
    if shown(folder) != wanted or not _is_on(folder / "offloaded"):
        now = ", ".join(sorted(shown(folder))) or "off"
        raise ValueError(f"{folder.name} did not take the setting. It shows: {now}.")


def parse(settings: list[str]) -> dict[str, set[str]]:
    """ "enp4s0-0::lan=link_1000,traffic" per LED; "enp4s0-0::lan=" is off."""
    wanted = {}
    for setting in settings:
        name, equals, conditions = setting.partition("=")
        if not equals or not name:
            raise ValueError(f"Not a setting: {setting}")
        wanted[name] = {c for c in conditions.split(",") if c}
    return wanted


def read(leds: Path = LEDS, modprobe=subprocess.run) -> None:
    for folder in network_leds(leds):
        turn_on(folder, modprobe)


def apply(settings: list[str], leds: Path = LEDS, modprobe=subprocess.run) -> None:
    folders = {folder.name: folder for folder in network_leds(leds)}
    wanted = parse(settings)
    unknown = sorted(set(wanted) - set(folders))
    if unknown:                                     # only a network interface's LED, never another path
        raise ValueError(f"Not a network LED: {', '.join(unknown)}")
    for name, conditions in wanted.items():
        set_led(folders[name], conditions, modprobe)


# --- Over a restart ------------------------------------------------------------------------------------------------

def saved(paths: Paths) -> dict[str, set[str]]:
    """The LEDs the service sets at start-up, {} when there is no readable file."""
    try:
        data = json.loads(paths.config.read_text(encoding="utf-8"))
        return {str(name): {str(c) for c in conditions} for name, conditions in data.items()}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def unit_text() -> str:
    return "\n".join([
        "[Unit]",
        f"Description={APP_NAME}: sets the network LEDs as saved",
        f"Documentation={MANUAL_URL}",
        "",
        "[Service]",
        "Type=oneshot",
        f"ExecStart={SYSTEM_PYTHON} -I {Paths().script} boot",
        "",
        "[Install]",
        "WantedBy=multi-user.target",
        "",
    ])


def write(path: Path, data: bytes) -> None:
    """Root-owned, readable by everyone, written whole."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.new")
    temp.write_bytes(data)
    temp.chmod(0o644)
    temp.replace(path)


def install(paths: Paths, wanted: dict[str, set[str]], run=run, own: Path = Path(__file__)) -> None:
    """Saves *wanted* with what was saved before and turns the service on."""
    keep = {**saved(paths), **wanted}
    write(paths.script, own.read_bytes())
    write(paths.config, (json.dumps({name: sorted(c) for name, c in sorted(keep.items())}, indent=2) + "\n").encode())
    write(paths.unit, unit_text().encode())
    if shutil.which("restorecon"):                  # the SELinux labels of the files (Fedora, Bazzite)
        run(["restorecon", "-R", str(paths.folder), str(paths.unit)])
    run(["systemctl", "daemon-reload"])
    if run(["systemctl", "enable", UNIT]) != 0:
        raise ValueError("The LEDs are set, but the service that sets them again at start-up could not be turned on.")


def uninstall(paths: Paths, run=run) -> None:
    run(["systemctl", "disable", UNIT])
    for path in (paths.unit, paths.config, paths.script):
        path.unlink(missing_ok=True)
    try:
        paths.folder.rmdir()
    except OSError:
        pass
    run(["systemctl", "daemon-reload"])


def _ready(folder: Path, conditions: set[str], modprobe) -> bool:
    turn_on(folder, modprobe)
    return conditions <= set(offered(folder))


def boot(paths: Paths, leds: Path = LEDS, modprobe=subprocess.run, sleep=time.sleep) -> None:
    """Sets the saved LEDs. The network driver may show its LEDs, and their link speeds, a moment after the service
    starts."""
    wanted = saved(paths)
    for _second in range(WAIT_S):
        folders = {folder.name: folder for folder in network_leds(leds)}
        if set(wanted) <= set(folders) and all(_ready(folders[name], wanted[name], modprobe) for name in wanted):
            break
        sleep(1)
    apply([f"{name}={','.join(sorted(c))}" for name, c in wanted.items()], leds, modprobe)


# --- Asked for by the app ------------------------------------------------------------------------------------------

def command(args: list[str], own: Path = Path(__file__)) -> list[str]:
    """This file as root, through polkit's password dialog."""
    python = SYSTEM_PYTHON if Path(SYSTEM_PYTHON).is_file() else sys.executable
    return ["pkexec", python, "-I", str(own.resolve()), *args]


def answer(code: int, out: str) -> str:
    """What went wrong ("" when nothing did): main() prints one JSON line; pkexec exits with 126 or 127 when the
    password dialog is canceled."""
    if code in NOT_AUTHORIZED:
        return "Not authorized: the password dialog was canceled or refused."
    for line in reversed(out.strip().splitlines()):
        try:
            data = json.loads(line)
        except ValueError:
            continue
        if isinstance(data, dict):
            return "" if data.get("ok") else str(data.get("error") or "It failed without saying why.")
    return f"The helper stopped with exit code {code} without an answer:\n{out.strip()}"


def main(argv: list[str]) -> int:
    try:
        if argv[:1] == ["read"] and len(argv) == 1:
            read()
        elif argv[:1] == ["apply"] and len(argv) > 1:
            apply(argv[1:])
            install(paths_from_env(), parse(argv[1:]))
        elif argv[:1] == ["restore"] and len(argv) > 1:
            apply(argv[1:])
            uninstall(paths_from_env())
        elif argv == ["boot"]:
            boot(paths_from_env())
        else:
            raise ValueError("Usage: helper.py read | apply <led>=<condition>,... ... | restore <led>=... | boot")
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1
    print(json.dumps({"ok": True}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
