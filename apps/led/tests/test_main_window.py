# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the title row's round symbols, a row per light from left to right, and Read, Apply and Restore
through the helper."""

from __future__ import annotations

import pytest
from board import make, turn_on
from PyQt6.QtWidgets import QMessageBox

from led_manager import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, helper
from led_manager.main_window import MainWindow


class Helper:
    """The helper without root: it works on the copy of the board and remembers what it was asked."""

    def __init__(self, leds, problem: str = "", paths: helper.Paths | None = None):
        self.leds, self.problem, self.calls, self.paths = leds, problem, [], paths

    def __call__(self, args: list[str]) -> str:
        self.calls.append(args)
        if self.problem:
            return self.problem
        if args == ["read"]:
            for folder in helper.network_leds(self.leds):
                turn_on(folder)
        else:
            helper.apply(args[1:], self.leds, lambda *_a, **_k: None)
            if args[0] == "apply":
                helper.install(self.paths, helper.parse(args[1:]), lambda _argv: 0)
            else:
                helper.uninstall(self.paths, lambda _argv: 0)
        return ""


@pytest.fixture
def yes(monkeypatch):
    asked, warnings = [], []
    monkeypatch.setattr(QMessageBox, "question",
                        lambda _p, _t, text: asked.append(text) or QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, "warning", lambda _p, _t, text: warnings.append(text))
    return asked, warnings


def window(tmp_path, read=None, problem: str = "") -> tuple[MainWindow, Helper]:
    leds, net = make(tmp_path, read)
    paths = helper.Paths(tmp_path / "etc")
    runner = Helper(leds, problem, paths)
    return MainWindow(leds, net, runner, paths, bc250=True), runner


def row(win: MainWindow, name: str) -> int:
    return next(number for number, (light, _led) in enumerate(win.rows) if light.name == name)


def text(win: MainWindow, name: str) -> str:
    return win.texts[row(win, name)].text()


def lit(win: MainWindow, name: str) -> bool:
    light = win.rows[row(win, name)][0]
    return f"color:{light.colour};" in win.dots[row(win, name)].styleSheet()


def pick(win: MainWindow, led: str, entry: str) -> None:
    win.lists[led].setCurrentIndex(win.lists[led].findText(entry))


LEFT, GREEN, ORANGE = "enp4s0-2::lan", "enp4s0-0::lan", "enp4s0-1::lan"
FACTORY = {0: {"link_1000"}, 1: {"link_100"}, 2: {"link_10", "link_100", "link_1000", "traffic"}}


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_title_row_has_the_name_and_round_symbols_only(qapp, tmp_path):
    win, _runner = window(tmp_path, FACTORY)
    win.show()
    assert win.windowTitle() == APP_NAME and win.header.title.text() == APP_NAME      # no version, no state text
    symbols = [win.header.title_row.itemAt(i).widget() for i in range(2, win.header.title_row.count())]
    assert symbols == [win.state, win.refresh_button, win.info]
    assert {symbol.width() for symbol in symbols} == {28}
    assert f"Version {__version__}" in win.info.text_ and "apps/led/" in win.info.text_
    assert win.port_box.value.text() == "1 Gbps" and win.count_box.value.text() == "3 of 7"
    win.refresh_button.click()
    assert win.width() == win.card_width(win.port_box.minimumWidth())
    win.close()


def test_the_lights_from_left_to_right(qapp, tmp_path):
    win, _runner = window(tmp_path, FACTORY)
    assert [light.name for light, _led in win.rows] == [
        "SSD", "Blue", "Power", "GPU load", "Ethernet, left",
        "Ethernet, right, green", "Ethernet, right, orange"]
    assert [led.name if led else None for _light, led in win.rows] == [None, None, None, None, LEFT, GREEN, ORANGE]
    for name in ("SSD", "Blue", "Power", "GPU load"):       # they cannot be set: always lit
        assert text(win, name) == "Cannot be set" and lit(win, name)
    assert set(win.lists) == {LEFT, GREEN, ORANGE}


def test_the_dots_show_what_is_on_now(qapp, tmp_path):
    win, _runner = window(tmp_path, FACTORY)
    assert lit(win, "Ethernet, left") and text(win, "Ethernet, left") == "On now, blinks with traffic"
    assert lit(win, "Ethernet, right, green") and text(win, "Ethernet, right, green") == "On now"
    assert not lit(win, "Ethernet, right, orange")
    assert text(win, "Ethernet, right, orange") == "Off now: the link is 1 Gbps"
    assert win.lists[GREEN].currentText() == "On at 1 Gbps only"
    assert win.lists[LEFT].currentText() == "On while connected, blinks with traffic"


def test_both_colors_of_the_right_light_are_dark(qapp, tmp_path):
    """Read on the board (owner, 05-12-2026): green and orange on together leave the right light off."""
    win, _runner = window(tmp_path, FACTORY)
    pick(win, ORANGE, "On at 1 Gbps only")
    for name in ("Ethernet, right, green", "Ethernet, right, orange"):
        assert not lit(win, name) and text(win, name) == "Off now: both colors of this LED are on"
    assert lit(win, "Ethernet, left")


def test_custom_opens_the_boxes_from_the_picked_setting(qapp, tmp_path):
    win, _runner = window(tmp_path, FACTORY)
    win.show()
    custom = win.customs[row(win, "Ethernet, left")]
    assert not custom.isVisible()
    pick(win, LEFT, "On while connected")
    pick(win, LEFT, "Custom")
    assert custom.isVisible()
    assert [c for c, box in win.boxes[LEFT].items() if box.isChecked()] == ["link_10", "link_100", "link_1000"]
    win.boxes[LEFT]["link_10"].setChecked(False)
    assert win.chosen(win.rows[row(win, "Ethernet, left")][1]) == {"link_100", "link_1000"}
    win.close()


def test_a_setting_without_a_name_is_custom(qapp, tmp_path):
    win, _runner = window(tmp_path, {0: {"link_10", "link_100"}, 1: set(), 2: set()})
    assert win.lists[GREEN].currentText() == "Custom" and win.state.text() == "Applied"


def test_before_the_read_nothing_can_be_set(qapp, tmp_path):
    win, _runner = window(tmp_path)
    assert win.state.text() == "Not read" and win.state.kind == "warn"
    assert win.read_button.isEnabled() and not win.apply_button.isEnabled() and not win.restore_button.isEnabled()
    assert all(not choice.isEnabled() and choice.currentText() == "Not read yet" for choice in win.lists.values())
    assert not lit(win, "Ethernet, left")


def test_read_shows_each_leds_setting(qapp, tmp_path, yes):
    win, runner = window(tmp_path)
    win.read_button.click()
    assert runner.calls == [["read"]] and yes == ([], [])           # no question: Read changes nothing
    assert win.state.text() == "Applied" and win.state.kind == "ok"
    assert not win.read_button.isEnabled() and not win.apply_button.isEnabled()
    assert [win.lists[GREEN].itemText(i) for i in range(win.lists[GREEN].count())] == [
        "Off", "On while connected", "On while connected, blinks with traffic", "Blinks with traffic",
        "On at 1 Gbps only", "On at 100 Mbps only", "On at 10 Mbps only", "Custom"]
    assert win.lists[GREEN].currentText() == "On at 1 Gbps only"


def test_apply_sets_only_the_changed_leds(qapp, tmp_path, yes):
    asked, warnings = yes
    win, runner = window(tmp_path, FACTORY)
    pick(win, LEFT, "Off")
    assert win.state.text() == "Changed" and win.apply_button.isEnabled()
    assert not lit(win, "Ethernet, left") and text(win, "Ethernet, left") == "Off"
    win.apply_button.click()
    assert runner.calls == [["apply", f"{LEFT}="]] and warnings == []
    assert asked[0].startswith("Set the LEDs as picked?\n\nEthernet, left: Off.\n"
                               "A system service sets them again at each start-up.\n")
    assert asked[0].endswith("You will be asked for your password.")
    assert win.kept() and "start-up" in win.state.toolTip()
    assert win.state.text() == "Applied" and not win.apply_button.isEnabled()      # applied: not again
    assert win.lists[LEFT].currentText() == "Off"


def test_no_to_the_question_changes_nothing(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *_a, **_k: QMessageBox.StandardButton.No)
    win, runner = window(tmp_path, FACTORY)
    pick(win, GREEN, "Off")
    win.apply_button.click()
    assert runner.calls == [] and win.state.text() == "Changed"


def test_restore_goes_back_to_the_first_read(qapp, tmp_path, yes):
    asked, _warnings = yes
    win, runner = window(tmp_path, FACTORY)
    assert not win.restore_button.isEnabled()
    pick(win, GREEN, "Blinks with traffic")
    win.apply_button.click()
    assert win.restore_button.isEnabled()
    # The first read is kept between starts.
    again = MainWindow(win.leds_folder, win.net_folder, runner, win.paths, True)
    assert again.restore_button.isEnabled()
    again.restore_button.click()
    assert runner.calls[-1][0] == "restore" and f"{GREEN}=link_1000" in runner.calls[-1]
    assert asked[-1].startswith("Set the LEDs back to what they showed at the first read?\n\n")
    assert "Ethernet, right, green: On at 1 Gbps.\n" in asked[-1]
    assert "The system service is removed.\n" in asked[-1]
    assert not again.kept() and not again.restore_button.isEnabled()
    assert again.lists[GREEN].currentText() == "On at 1 Gbps only"


def test_restore_also_removes_a_service_that_sets_the_first_read(qapp, tmp_path, yes):
    win, runner = window(tmp_path, FACTORY)
    helper.install(win.paths, {GREEN: {"link_1000"}}, lambda _argv: 0)
    win.refresh()
    assert win.restore_button.isEnabled()           # the LEDs are as first read, the service is still there
    win.restore_button.click()
    assert runner.calls[0][0] == "restore" and len(runner.calls[0]) == 4 and not win.kept()


def test_a_problem_is_said_and_the_leds_are_read_again(qapp, tmp_path, yes):
    _asked, warnings = yes
    win, _runner = window(tmp_path, FACTORY, problem="Not authorized: the password dialog was canceled or refused.")
    pick(win, GREEN, "Off")
    win.apply_button.click()
    assert warnings == ["Not authorized: the password dialog was canceled or refused."]
    assert win.lists[GREEN].currentText() == "On at 1 Gbps only"   # the row shows the LED again
    assert win.state.text() == "Applied"


def test_another_board_gets_numbered_leds_and_no_fixed_lights(qapp, tmp_path):
    leds, net = make(tmp_path, FACTORY)
    win = MainWindow(leds, net, Helper(leds), helper.Paths(tmp_path / "etc"), bc250=False)
    assert [light.name for light, _led in win.rows] == ["LED 1", "LED 2", "LED 3"]
    assert win.count_box.value.text() == "3 of 3"
    pick(win, ORANGE, "On at 1 Gbps only")          # no pair is known: both show as on
    assert win.texts[0].text() == "On now" and win.texts[1].text() == "On now"


def test_a_bc250_whose_port_shows_no_leds(qapp, tmp_path):
    leds, net = make(tmp_path, names=())
    win = MainWindow(leds, net, Helper(leds), helper.Paths(tmp_path / "etc"), bc250=True)
    assert win.state.text() == "No LEDs that can be set" and win.count_box.value.text() == "0 of 4"
    assert not win.read_button.isEnabled() and not win.apply_button.isEnabled()
