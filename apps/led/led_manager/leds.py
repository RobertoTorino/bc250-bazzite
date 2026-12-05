# SPDX-License-Identifier: GPL-3.0-or-later
"""The LEDs of the network ports, as the kernel shows them in /sys/class/leds, and what each one shows.

A network chip that drives its own LEDs offers them through the kernel's netdev trigger: one file per condition
(link_10, link_100, link_1000, tx, rx), 1 or 0. The files exist only while the LED's trigger is netdev, which only
root can set, so an LED is "not read" until the helper (helper.py) has turned the trigger on."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path

LEDS = Path("/sys/class/leds")
TRIGGER = "netdev"
TRAFFIC = "traffic"                     # tx and rx together: a chip blinks its LED for both or for neither
LINK = re.compile(r"link_(\d+)")


@dataclass(frozen=True)
class Led:
    name: str                           # the folder in /sys/class/leds
    interface: str                      # the network interface it belongs to
    read: bool = False                  # the netdev trigger is on, so the conditions below are known
    by_chip: bool = False               # the chip drives the LED itself (offloaded)
    offered: tuple[str, ...] = ()       # the conditions this LED has: "link_10", ..., "traffic"
    shown: frozenset[str] = frozenset()  # the conditions that are on
    number: int = 1                     # its place among its interface's LEDs, for the name on screen


def label(condition: str) -> str:
    """ "link_1000" as "1 Gbps", "link_100" as "100 Mbps", "traffic" as "Traffic"."""
    match = LINK.fullmatch(condition)
    if match is None:
        return "Traffic"
    speed = int(match.group(1))
    return f"{speed / 1000:g} Gbps" if speed >= 1000 else f"{speed} Mbps"


def describe(shown: frozenset[str] | set[str]) -> str:
    """What a LED with these conditions does, in a few words."""
    links = sorted((c for c in shown if c != TRAFFIC), key=lambda c: int(LINK.fullmatch(c).group(1)))
    parts = []
    if links:
        parts.append("On at " + ", ".join(label(c) for c in links))
    if TRAFFIC in shown:
        parts.append("blinks on traffic" if links else "Blinks on traffic")
    return ", ".join(parts) if parts else "Off"


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def active_trigger(folder: Path) -> str:
    """The trigger in square brackets in the LED's trigger file, "" when it cannot be read."""
    match = re.search(r"\[([^\]]+)\]", _text(folder / "trigger"))
    return match.group(1) if match else ""


def read_led(folder: Path) -> Led | None:
    """The LED in *folder*, or None when it is not a network interface's LED."""
    device = folder / "device"
    if not (device / "ifindex").is_file():      # the LED's device is a network interface
        return None
    interface = device.resolve().name
    if active_trigger(folder) != TRIGGER:
        return Led(folder.name, interface)
    links = sorted((p.name for p in folder.iterdir() if LINK.fullmatch(p.name)),
                   key=lambda name: int(LINK.fullmatch(name).group(1)))
    traffic = (folder / "tx").is_file() and (folder / "rx").is_file()
    shown = {name for name in links if _text(folder / name) == "1"}
    if traffic and _text(folder / "tx") == "1" and _text(folder / "rx") == "1":
        shown.add(TRAFFIC)
    return Led(folder.name, interface, True, _text(folder / "offloaded") == "1",
               (*links, *([TRAFFIC] if traffic else [])), frozenset(shown))


def find(leds: Path = LEDS) -> list[Led]:
    """Every LED of a network interface, by interface and name."""
    found = []
    try:
        folders = sorted(leds.iterdir())
    except OSError:
        return found
    for folder in folders:
        led = read_led(folder)
        if led is not None:
            found.append(led)
    found.sort(key=lambda led: (led.interface, led.name))
    count: dict[str, int] = {}
    for place, led in enumerate(found):
        count[led.interface] = count.get(led.interface, 0) + 1
        found[place] = replace(led, number=count[led.interface])
    return found


def link(interface: str, net: Path = Path("/sys/class/net")) -> str:
    """The interface's link as text: "1 Gbps", "100 Mbps" or "No link"."""
    if _text(net / interface / "operstate") != "up":
        return "No link"
    speed = _text(net / interface / "speed")
    return label(f"link_{speed}") if speed.isdigit() and int(speed) > 0 else "Up"
