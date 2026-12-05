# SPDX-License-Identifier: GPL-3.0-or-later
"""The lights of the board from left to right, which LED of the network chip each one is, and the choices a row
offers.

The kernel numbers a chip's LEDs and says nothing of where they sit or what color they are, and it shows no other
light of the board at all. For the BC-250 the owner read both from the board (05-12-2026): four lights that cannot be
set, then the Ethernet port's left light, the chip's third LED, and its right light, whose green and orange are the
chip's first and second LED. The right light is dark while both are on. Another board gets its network LEDs as
"LED 1", "LED 2" and so on."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from bc250_core.theme import BLUE, GREEN, LED_RED, ORANGE

from .leds import LINK, TRAFFIC, Led, label

BOARD_NAME = Path("/sys/class/dmi/id/board_name")
FIXED = "Cannot be set"


@dataclass(frozen=True)
class Light:
    name: str
    colour: str                         # the dot's color while the light is on
    shows: str = ""                     # a light that cannot be set: what it shows
    led: int = 0                        # a light that can: the chip's LED, from 1
    pair: int = 0                       # the LED of the other color in the same light: both on is dark


BC250 = (
    Light("SSD", LED_RED, "Blinks red"),
    Light("Blue", BLUE, "Bright blue"),
    Light("Power", GREEN, "Green"),
    Light("GPU load", LED_RED, "Red, green under heavy GPU load"),
    Light("Ethernet, left", GREEN, led=3),
    Light("Ethernet, right, green", GREEN, led=1, pair=2),
    Light("Ethernet, right, orange", ORANGE, led=2, pair=1),
)


def is_bc250(board_name: Path = BOARD_NAME) -> bool:
    try:
        return "BC-250" in board_name.read_text(encoding="utf-8").upper().replace("BC250", "BC-250")
    except OSError:
        return False


def rows(leds: list[Led], bc250: bool) -> list[tuple[Light, Led | None]]:
    """The window's rows from left to right on the board: each light with its LED, None for one that cannot be set.
    The BC-250's Ethernet names hold for its one port with three LEDs."""
    several = len({led.interface for led in leds}) > 1
    plain = [(Light(f"{led.interface} LED {led.number}" if several else f"LED {led.number}", BLUE, led=led.number), led)
             for led in leds]
    if not bc250:
        return plain
    fixed = [(light, None) for light in BC250 if not light.led]
    settable = [light for light in BC250 if light.led]
    if several or len(leds) != len(settable):
        return [*fixed, *plain]
    by_number = {led.number: led for led in leds}
    return [*fixed, *((light, by_number[light.led]) for light in settable)]


def choices(offered: tuple[str, ...]) -> list[tuple[str, frozenset[str]]]:
    """The settings a row offers by name, from the conditions the LED has."""
    links = frozenset(c for c in offered if c != TRAFFIC)
    found: list[tuple[str, frozenset[str]]] = [("Off", frozenset())]
    if links:
        found.append(("On while connected", links))
    if links and TRAFFIC in offered:
        found.append(("On while connected, blinks with traffic", links | {TRAFFIC}))
    if TRAFFIC in offered:
        found.append(("Blinks with traffic", frozenset({TRAFFIC})))
    if len(links) > 1:
        for condition in sorted(links, key=lambda c: -int(LINK.fullmatch(c).group(1))):
            found.append((f"On at {label(condition)} only", frozenset({condition})))
    return found


def now(shown: frozenset[str] | set[str], link: str) -> tuple[bool, str]:
    """Whether an LED with these conditions is lit at the port's *link* ("1 Gbps", "No link"), and that in words."""
    if not shown:
        return False, "Off"
    if link == "No link":
        return False, "Off now: no link"
    links = {label(c) for c in shown if c != TRAFFIC}
    if link in links:
        return True, "On now, blinks with traffic" if TRAFFIC in shown else "On now"
    if not links:
        return True, "Blinks with traffic"
    return False, f"Off now: the link is {link}"
