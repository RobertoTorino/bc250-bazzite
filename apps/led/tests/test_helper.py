# SPDX-License-Identifier: GPL-3.0-or-later
"""helper.py: the root side. It touches only a network port's LEDs, and it checks what the chip took."""

from __future__ import annotations

import errno
import json
import subprocess
import sys
from pathlib import Path

import pytest
from board import ON_TRIGGERS, make, turn_on

from led_manager import helper


def no_modprobe(*_args, **_kwargs):
    raise AssertionError("modprobe was not needed")


def test_read_turns_the_trigger_on_for_the_network_leds_only(tmp_path):
    leds, _net = make(tmp_path)
    helper.read(leds, no_modprobe)
    for name in ("enp4s0-0::lan", "enp4s0-1::lan", "enp4s0-2::lan"):
        assert (leds / name / "trigger").read_text() == "netdev"
    assert (leds / "input9::capslock" / "trigger").read_text() == "none [kbd-capslock]\n"


def test_the_module_is_loaded_when_the_trigger_is_missing(tmp_path):
    leds, _net = make(tmp_path)
    folder = leds / "enp4s0-0::lan"
    (folder / "trigger").write_text("[none] disk-activity\n")
    calls = []

    def modprobe(argv, **_kwargs):
        calls.append(argv)
        (folder / "trigger").write_text("[none] disk-activity netdev\n")

    helper.turn_on(folder, modprobe)
    assert calls == [["modprobe", "ledtrig-netdev"]] and (folder / "trigger").read_text() == "netdev"
    (folder / "trigger").write_text("[none] disk-activity\n")
    with pytest.raises(ValueError, match="no netdev trigger"):
        helper.turn_on(folder, lambda *_a, **_k: None)


def test_apply_sets_and_checks(tmp_path):
    leds, _net = make(tmp_path, read={0: {"link_1000"}, 1: set()})
    helper.apply(["enp4s0-0::lan=traffic", "enp4s0-1::lan=link_10,link_100"], leds, no_modprobe)
    first, second = leds / "enp4s0-0::lan", leds / "enp4s0-1::lan"
    assert helper.shown(first) == {"traffic"} and (first / "link_1000").read_text() == "0"
    assert helper.shown(second) == {"link_10", "link_100"}
    helper.apply(["enp4s0-0::lan="], leds, no_modprobe)             # nothing checked: off
    assert helper.shown(first) == set()


def test_the_refused_first_half_of_traffic_is_expected(tmp_path, monkeypatch):
    """The kernel answers "Operation not supported" to tx alone and keeps the value, as on the board."""
    leds, _net = make(tmp_path, read={0: {"link_1000"}})
    plain = helper._set

    def kernel(path: Path, on: bool) -> None:
        plain(path, on)
        if path.name == "tx":
            raise OSError(errno.EOPNOTSUPP, "Operation not supported")

    monkeypatch.setattr(helper, "_set", kernel)
    helper.apply(["enp4s0-0::lan=link_1000,traffic"], leds, no_modprobe)
    assert helper.shown(leds / "enp4s0-0::lan") == {"link_1000", "traffic"}


def test_another_error_is_not_swallowed(tmp_path, monkeypatch):
    leds, _net = make(tmp_path, read={0: set()})

    def kernel(path: Path, on: bool) -> None:
        raise OSError(errno.EACCES, "Permission denied")

    monkeypatch.setattr(helper, "_set", kernel)
    with pytest.raises(OSError):
        helper.apply(["enp4s0-0::lan=traffic"], leds, no_modprobe)


def test_a_setting_the_chip_did_not_take_is_an_error(tmp_path, monkeypatch):
    leds, _net = make(tmp_path, read={0: {"link_1000"}})
    monkeypatch.setattr(helper, "_set", lambda path, on: None)      # the write changes nothing
    with pytest.raises(ValueError, match="did not take the setting. It shows: link_1000"):
        helper.apply(["enp4s0-0::lan=link_10"], leds, no_modprobe)
    (leds / "enp4s0-0::lan" / "offloaded").write_text("0\n")         # the chip no longer drives the LED
    with pytest.raises(ValueError, match="did not take"):
        helper.apply(["enp4s0-0::lan=link_1000"], leds, no_modprobe)


def test_only_network_leds_and_their_own_conditions(tmp_path):
    leds, _net = make(tmp_path, read={0: set()})
    with pytest.raises(ValueError, match="Not a network LED: input9::capslock"):
        helper.apply(["input9::capslock=traffic"], leds, no_modprobe)
    with pytest.raises(ValueError, match="Not a network LED"):
        helper.apply(["../../etc=traffic"], leds, no_modprobe)
    with pytest.raises(ValueError, match="has no link_2500"):
        helper.apply(["enp4s0-0::lan=link_2500"], leds, no_modprobe)
    with pytest.raises(ValueError, match="Not a setting"):
        helper.apply(["enp4s0-0::lan"], leds, no_modprobe)


def test_apply_turns_the_trigger_on_first(tmp_path, monkeypatch):
    leds, _net = make(tmp_path)
    folder = leds / "enp4s0-2::lan"
    plain = helper.turn_on

    def kernel(target: Path, modprobe) -> None:
        plain(target, modprobe)
        turn_on(target, set())

    monkeypatch.setattr(helper, "turn_on", kernel)
    helper.apply(["enp4s0-2::lan=link_100"], leds, no_modprobe)
    assert helper.shown(folder) == {"link_100"} and (folder / "trigger").read_text() == ON_TRIGGERS


def test_command_and_answer():
    cmd = helper.command(["read"])
    assert cmd[0] == "pkexec" and cmd[2] == "-I" and cmd[3].endswith("helper.py") and cmd[4:] == ["read"]
    assert helper.answer(0, '{"ok": true}\n') == ""
    assert helper.answer(1, 'noise\n{"ok": false, "error": "No."}\n') == "No."
    assert "canceled" in helper.answer(126, "")
    assert "exit code 2" in helper.answer(2, "Traceback")


def test_it_runs_isolated_with_the_standard_library_only():
    """As root it starts with -I: no user site, no current folder, so it must not need the package."""
    done = subprocess.run([sys.executable, "-I", str(Path(helper.__file__)), "nonsense"], capture_output=True,
                          text=True)
    assert done.returncode == 1 and json.loads(done.stdout)["ok"] is False


# --- Over a restart ------------------------------------------------------------------------------------------------

def systemctl(calls: list, code: int = 0):
    def run(argv: list[str]) -> int:
        calls.append(argv)
        return code
    return run


def test_install_saves_the_leds_and_turns_the_service_on(tmp_path):
    paths, calls = helper.Paths(tmp_path / "etc"), []
    helper.install(paths, {"enp4s0-0::lan": {"traffic"}}, systemctl(calls))
    helper.install(paths, {"enp4s0-2::lan": set()}, systemctl(calls))           # another LED: the first one is kept
    assert helper.saved(paths) == {"enp4s0-0::lan": {"traffic"}, "enp4s0-2::lan": set()}
    assert paths.script.read_bytes() == Path(helper.__file__).read_bytes()
    unit = paths.unit.read_text()
    assert "ExecStart=/usr/bin/python3 -I /etc/bc250-led/helper.py boot" in unit and "Type=oneshot" in unit
    assert ["systemctl", "enable", "bc250-led.service"] in calls and ["systemctl", "daemon-reload"] in calls


def test_a_service_that_cannot_be_turned_on_is_said(tmp_path):
    with pytest.raises(ValueError, match="could not be turned on"):
        helper.install(helper.Paths(tmp_path / "etc"), {"enp4s0-0::lan": set()}, systemctl([], 1))


def test_uninstall_removes_only_its_own_files(tmp_path):
    paths, calls = helper.Paths(tmp_path / "etc"), []
    helper.install(paths, {"enp4s0-0::lan": {"traffic"}}, systemctl(calls))
    other = paths.unit.with_name("other.service")
    other.write_text("[Unit]\n")
    helper.uninstall(paths, systemctl(calls))
    assert not paths.folder.exists() and not paths.unit.exists() and other.is_file()
    assert ["systemctl", "disable", "bc250-led.service"] in calls
    helper.uninstall(paths, systemctl(calls))                                   # nothing there: no error


def test_boot_sets_the_saved_leds(tmp_path):
    leds, _net = make(tmp_path, read={0: {"link_1000"}, 1: {"link_100"}})
    paths = helper.Paths(tmp_path / "etc")
    helper.install(paths, {"enp4s0-0::lan": set(), "enp4s0-1::lan": {"link_1000", "traffic"}}, systemctl([]))
    helper.boot(paths, leds, no_modprobe, sleep=lambda _s: pytest.fail("the LEDs are there"))
    assert helper.shown(leds / "enp4s0-0::lan") == set()
    assert helper.shown(leds / "enp4s0-1::lan") == {"link_1000", "traffic"}


def test_boot_waits_for_the_driver_and_gives_up(tmp_path):
    leds, net = make(tmp_path, names=())
    paths, naps = helper.Paths(tmp_path / "etc"), []
    helper.install(paths, {"enp4s0-0::lan": {"link_10"}}, systemctl([]))

    def driver_loads(seconds: int) -> None:
        naps.append(seconds)
        if len(naps) == 3:                          # the LED appears after three seconds
            folder = leds / "enp4s0-0::lan"
            folder.mkdir()
            (folder / "device").symlink_to(net / "enp4s0")
            turn_on(folder, set())

    helper.boot(paths, leds, no_modprobe, driver_loads)
    assert len(naps) == 3 and helper.shown(leds / "enp4s0-0::lan") == {"link_10"}
    helper.install(paths, {"gone-0::lan": set()}, systemctl([]))
    naps.clear()
    with pytest.raises(ValueError, match="Not a network LED: gone-0::lan"):
        helper.boot(paths, leds, no_modprobe, naps.append)
    assert len(naps) == helper.WAIT_S


def test_boot_waits_for_the_link_speeds(tmp_path, monkeypatch):
    """The trigger turned on before the port is up has no link speeds until it is turned off and on again."""
    leds, _net = make(tmp_path)
    folder, naps, writes = leds / "enp4s0-1::lan", [], []
    plain = Path.write_text

    def kernel(path: Path, text: str, **more) -> int:
        if path == folder / "trigger" and text in ("none", "netdev"):
            writes.append(text)
            for name in helper.network_leds(leds)[1].glob("link_*"):
                name.unlink()
            if text == "none":
                return plain(path, "[none] netdev\n")
            plain(path, "none [netdev]\n")
            for name in ("tx", "rx", "offloaded"):
                plain(folder / name, "0\n")
            if len(naps) >= 2:                      # the port is up after two seconds
                for name in ("link_10", "link_100", "link_1000"):
                    plain(folder / name, "0\n")
                plain(folder / "offloaded", "1\n")
            return len(text)
        return plain(path, text, **more)

    monkeypatch.setattr(Path, "write_text", kernel)
    paths = helper.Paths(tmp_path / "etc")
    helper.install(paths, {"enp4s0-1::lan": {"link_1000"}}, systemctl([]))
    helper.boot(paths, leds, no_modprobe, naps.append)
    assert naps == [1, 1] and helper.shown(folder) == {"link_1000"}
    assert writes == ["netdev", "none", "netdev", "none", "netdev"]


def test_boot_without_a_file_sets_nothing(tmp_path):
    leds, _net = make(tmp_path, read={0: {"link_1000"}})
    helper.boot(helper.Paths(tmp_path / "etc"), leds, no_modprobe, sleep=lambda _s: None)
    assert helper.shown(leds / "enp4s0-0::lan") == {"link_1000"}
