# SPDX-License-Identifier: GPL-3.0-or-later
"""lights.py: the board's lights in order, the named settings and what a setting does at the port's link."""

from __future__ import annotations

from board import make

from led_manager import leds, lights


def test_the_board_is_read_from_its_name(tmp_path):
    name = tmp_path / "board_name"
    assert not lights.is_bc250(name)                # no such file
    for text, known in (("AMD BC-250\n", True), ("BC250\n", True), ("B650M\n", False)):
        name.write_text(text)
        assert lights.is_bc250(name) is known


def test_a_bc250_port_with_another_number_of_leds_keeps_numbers(tmp_path):
    folder, _net = make(tmp_path, names=("enp4s0-0::lan", "enp4s0-1::lan"))
    rows = lights.rows(leds.find(folder), bc250=True)
    assert [light.name for light, _led in rows][4:] == ["LED 1", "LED 2"] and len(rows) == 6


def test_the_named_settings_follow_what_the_led_has():
    assert lights.choices(()) == [("Off", frozenset())]
    assert [name for name, _c in lights.choices(("link_1000", "traffic"))] == [
        "Off", "On while connected", "On while connected, blinks with traffic", "Blinks with traffic"]
    names = dict(lights.choices(("link_100", "link_1000", "link_2500")))
    assert list(names) == ["Off", "On while connected", "On at 2.5 Gbps only", "On at 1 Gbps only",
                           "On at 100 Mbps only"]
    assert names["On while connected"] == {"link_100", "link_1000", "link_2500"}


def test_what_a_setting_does_now():
    assert lights.now(set(), "1 Gbps") == (False, "Off")
    assert lights.now({"link_1000"}, "1 Gbps") == (True, "On now")
    assert lights.now({"link_1000", "traffic"}, "1 Gbps") == (True, "On now, blinks with traffic")
    assert lights.now({"traffic"}, "100 Mbps") == (True, "Blinks with traffic")
    assert lights.now({"link_100"}, "1 Gbps") == (False, "Off now: the link is 1 Gbps")
    assert lights.now({"link_100", "traffic"}, "No link") == (False, "Off now: no link")
