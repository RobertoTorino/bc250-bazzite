# SPDX-License-Identifier: GPL-3.0-or-later
"""A copy of /sys/class/leds and /sys/class/net as the owner's board shows them (RTL8168h, r8169, read on
05-12-2026): three LEDs on enp4s0, each with the netdev trigger's files once that trigger is on."""

from __future__ import annotations

from pathlib import Path

# The files of an LED whose trigger is netdev, with the values the first LED had at start-up.
NETDEV = {"device_name": "enp4s0", "full_duplex": "0", "half_duplex": "0", "interval": "50", "link": "0",
          "link_10": "0", "link_100": "0", "link_1000": "1", "offloaded": "1", "rx": "0", "rx_err": "0", "tx": "0",
          "tx_err": "0"}
OFF_TRIGGERS = "[none] usb-gadget disk-activity panic r8169-0-400:00:link netdev\n"
ON_TRIGGERS = "none usb-gadget disk-activity panic r8169-0-400:00:link [netdev]\n"
NAMES = ("enp4s0-0::lan", "enp4s0-1::lan", "enp4s0-2::lan")


def turn_on(folder: Path, shown: set[str] = frozenset({"link_1000"})) -> None:
    """What the kernel does when root writes netdev to the LED's trigger: the files appear, with the chip's setting."""
    (folder / "trigger").write_text(ON_TRIGGERS)
    for name, value in NETDEV.items():
        (folder / name).write_text(value + "\n")
    for name in ("link_10", "link_100", "link_1000"):
        (folder / name).write_text("1\n" if name in shown else "0\n")
    for name in ("tx", "rx"):
        (folder / name).write_text("1\n" if "traffic" in shown else "0\n")


def make(root: Path, read: dict[int, set[str]] | None = None, interface: str = "enp4s0",
         names: tuple[str, ...] = NAMES) -> tuple[Path, Path]:
    """The board's folders under *root*: (leds, net). *read*: the LEDs whose trigger is netdev, with what they
    show. A keyboard's LED stands beside them, as on the board."""
    leds, net = root / "leds", root / "net"
    (net / interface).mkdir(parents=True)
    (net / interface / "ifindex").write_text("2\n")
    (net / interface / "operstate").write_text("up\n")
    (net / interface / "speed").write_text("1000\n")
    for number, name in enumerate(names):
        folder = leds / name
        folder.mkdir(parents=True)
        (folder / "device").symlink_to(net / interface)
        (folder / "brightness").write_text("0\n")
        (folder / "trigger").write_text(OFF_TRIGGERS)
        if read and number in read:
            turn_on(folder, read[number])
    keyboard = leds / "input9::capslock"
    (keyboard / "device").mkdir(parents=True)
    (keyboard / "trigger").write_text("none [kbd-capslock]\n")
    return leds, net
