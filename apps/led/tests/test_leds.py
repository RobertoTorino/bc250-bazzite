# SPDX-License-Identifier: GPL-3.0-or-later
"""leds.py: which LEDs are a network port's, what each shows and how that reads on screen."""

from __future__ import annotations

from board import make

from led_manager import leds


def test_only_a_network_ports_leds_are_found(tmp_path):
    folder, _net = make(tmp_path)
    found = leds.find(folder)
    assert [led.name for led in found] == ["enp4s0-0::lan", "enp4s0-1::lan", "enp4s0-2::lan"]
    assert [led.number for led in found] == [1, 2, 3] and {led.interface for led in found} == {"enp4s0"}
    assert not any(led.read for led in found)       # their trigger is none: nothing to read yet


def test_a_led_with_the_netdev_trigger_is_read(tmp_path):
    folder, _net = make(tmp_path, read={0: {"link_1000"}, 2: {"link_10", "traffic"}})
    first, second, third = leds.find(folder)
    assert first.read and first.by_chip and first.shown == {"link_1000"}
    assert first.offered == ("link_10", "link_100", "link_1000", "traffic")     # by speed, traffic last
    assert not second.read and second.offered == ()
    assert third.shown == {"link_10", "traffic"}


def test_traffic_is_sent_and_received_together(tmp_path):
    folder, _net = make(tmp_path, read={0: set()})
    (folder / "enp4s0-0::lan" / "tx").write_text("1\n")         # half a pair: the chip does not blink
    assert leds.find(folder)[0].shown == set()


def test_leds_are_numbered_per_interface(tmp_path):
    folder, net = make(tmp_path, names=("enp4s0-0::lan",))
    (net / "eth1").mkdir()
    (net / "eth1" / "ifindex").write_text("3\n")
    for name in ("eth1-0::lan", "eth1-1::lan"):
        (folder / name).mkdir()
        (folder / name / "device").symlink_to(net / "eth1")
        (folder / name / "trigger").write_text("[none] netdev\n")
    assert [(led.interface, led.number) for led in leds.find(folder)] == [("enp4s0", 1), ("eth1", 1), ("eth1", 2)]


def test_no_leds_folder_is_no_leds(tmp_path):
    assert leds.find(tmp_path / "missing") == []


def test_labels_and_descriptions():
    assert [leds.label(c) for c in ("link_10", "link_100", "link_1000", "link_2500", "traffic")] == \
        ["10 Mbps", "100 Mbps", "1 Gbps", "2.5 Gbps", "Traffic"]
    assert leds.describe(set()) == "Off"
    assert leds.describe({"link_1000"}) == "On at 1 Gbps"
    assert leds.describe({"traffic"}) == "Blinks on traffic"
    assert leds.describe({"link_100", "link_10", "traffic"}) == "On at 10 Mbps, 100 Mbps, blinks on traffic"


def test_link_of_the_port(tmp_path):
    _folder, net = make(tmp_path)
    assert leds.link("enp4s0", net) == "1 Gbps"
    (net / "enp4s0" / "operstate").write_text("down\n")
    assert leds.link("enp4s0", net) == "No link"
    assert leds.link("missing", net) == "No link"
