# SPDX-License-Identifier: GPL-3.0-or-later
"""Rescue: the controller service's reading of the buttons, the watchdog's file, and the window."""

from __future__ import annotations

import struct

from quickfix import rescue, state, system, windows


def bitmap(*codes: int) -> str:
    """A sysfs key bitmap: words of 64 bits, the highest first."""
    words = [0] * 12
    for code in codes:
        words[code // 64] |= 1 << code % 64
    return " ".join(f"{word:x}" for word in reversed(words))


def device(root, name, *codes):
    folder = root / name / "device" / "capabilities"
    folder.mkdir(parents=True)
    (folder / "key").write_text(bitmap(*codes) + "\n")


def test_a_controller_is_found_by_its_buttons(tmp_path):
    device(tmp_path, "event10", rescue.BTN_SOUTH, rescue.BTN_SELECT, rescue.BTN_MODE)
    device(tmp_path, "event3", 30, 31, 32)                                      # a keyboard
    device(tmp_path, "event12", rescue.BTN_SOUTH)                               # a touchpad's click
    assert rescue.controllers(tmp_path) == ["event10"]
    assert rescue.keys("event10", tmp_path) == {rescue.BTN_SOUTH, rescue.BTN_SELECT, rescue.BTN_MODE}


def test_holding_ps_and_create_ends_the_game_then_restarts():
    watch = rescue.Watch()
    watch.key(5, rescue.BTN_MODE, True, 0.0)
    assert watch.due(5, 10.0) == ""                     # PS alone does nothing
    watch.key(5, rescue.BTN_SELECT, True, 1.0)
    assert watch.due(5, 5.9) == "" and watch.due(5, 6.0) == "end" and watch.due(5, 7.0) == ""
    assert watch.due(5, 16.0) == "restart" and watch.due(5, 30.0) == ""
    watch.key(5, rescue.BTN_SELECT, False, 31.0)
    assert watch.due(5, 32.0) == ""                                     # let go for a second: it starts over
    watch.key(5, rescue.BTN_SELECT, True, 33.0)
    assert watch.due(5, 37.9) == "" and watch.due(5, 38.0) == "end"


def test_a_short_release_does_not_count():
    watch = rescue.Watch()
    watch.key(5, rescue.BTN_MODE, True, 0.0)
    watch.key(5, rescue.BTN_SELECT, True, 0.0)
    watch.key(5, rescue.BTN_SELECT, False, 0.4)
    assert watch.due(5, 0.9) == ""
    watch.key(5, rescue.BTN_SELECT, True, 1.0)                          # back within a second
    assert watch.due(5, 5.0) == "end"                                   # counted from the first press


def test_a_steam_game_is_every_process_under_its_reaper(tmp_path):
    def process(pid, parent, *argv):
        folder = tmp_path / str(pid)
        folder.mkdir()
        (folder / "stat").write_text(f"{pid} (x) S {parent} 0 0")
        (folder / "cmdline").write_bytes(b"\0".join(arg.encode() for arg in argv) + b"\0")
    process(1, 0, "/usr/lib/systemd/systemd")
    process(100, 1, "/usr/bin/steam")
    process(200, 100, "/home/u/.local/share/Steam/steamrt64/reaper", "SteamLaunch", "AppId=750920")
    process(201, 200, "pressure-vessel")
    process(202, 201, "S:\\SOTTR.exe")
    found = rescue.game_processes(tmp_path)
    assert sorted(found[:-1]) == [201, 202] and found[-1] == 200        # the reaper last


def test_a_windows_game_is_found_whatever_started_it(tmp_path):
    """Heroic's and umu-run's games have no Steam reaper: Rescue ended 0 processes (owner's board, 19-12-2026)."""
    def process(pid, parent, exe, *argv):
        folder = tmp_path / str(pid)
        folder.mkdir()
        (folder / "stat").write_text(f"{pid} (x) S {parent} 0 0")
        (folder / "cmdline").write_bytes(b"\0".join(arg.encode() for arg in argv) + b"\0")
        if exe:
            (folder / "exe").symlink_to(exe)
    process(1, 0, "", "/usr/lib/systemd/systemd")                       # another user's: its exe cannot be read
    process(100, 1, "/usr/bin/konsole", "konsole")
    process(101, 100, "/usr/bin/python3.15", "python3", "/usr/bin/umu-run", "game.exe")
    process(102, 101, "/proton/files/bin/wineserver", "wineserver")
    process(103, 1, "/proton/files/bin/wine64-preloader", "S:\\Cyberpunk2077.exe")
    process(200, 1, "/steam/reaper", "/steam/reaper", "SteamLaunch", "AppId=750920")
    process(201, 200, "/proton/files/bin/wine64-preloader", "S:\\SOTTR.exe")
    found = rescue.game_processes(tmp_path)
    assert sorted(found) == [102, 103, 200, 201] and found[-1] == 200       # each once, the desktop's never


def test_the_service_runs_with_the_system_python(tmp_path):
    text = rescue.unit(tmp_path / "rescue.py")
    assert f"ExecStart=/usr/bin/python3 -I {tmp_path / 'rescue.py'}" in text and "WantedBy=default.target" in text
    assert struct.calcsize("HhHHHHH2xHH28x") == 48 and rescue.EVIOCSFF == 0x40304580


def test_the_watchdog_file_on_and_off(tmp_path, monkeypatch):
    ran = []
    monkeypatch.setattr(system, "run", lambda argv: ran.append(argv) or 0)
    assert system.main(["rescue", "on"], etc=tmp_path) == 0
    assert "RuntimeWatchdogSec=30s" in (tmp_path / system.RESCUE_CONF).read_text()
    assert ran[-1][-2:] == ["t", "30000000"]
    assert system.main(["rescue", "off"], etc=tmp_path) == 0
    assert not (tmp_path / system.RESCUE_CONF).exists() and ran[-1][-2:] == ["t", "0"]


def test_the_window_turns_on_both(qapp, tmp_path, monkeypatch):
    root, home = tmp_path / "root", tmp_path / "home"
    watchdog = root / "sys" / system.WATCHDOG
    watchdog.mkdir(parents=True)
    (watchdog / "identity").write_text("SP5100 TCO timer\n")
    (watchdog / "state").write_text("inactive\n")
    device(root / "sys" / "class" / "input", "event10", rescue.BTN_SOUTH, rescue.BTN_SELECT, rescue.BTN_MODE)
    asked, started = [], []

    def run_root(argv):
        asked.append(argv[-2:])
        (root / "etc" / system.RESCUE_CONF).parent.mkdir(parents=True, exist_ok=True)
        (root / "etc" / system.RESCUE_CONF).write_text("x")
        (watchdog / "state").write_text("active\n")
        from quickfix import runner
        return runner.Result(0, "")

    def service_on(where):
        started.append(where)
        rescue.user_unit(where).parent.mkdir(parents=True)
        rescue.user_unit(where).write_text("x")
        return True

    window = windows.RescueWindow(root=root, home=home, run_root=run_root, service_on=service_on,
                                  active=lambda unit: unit == state.SERVICE)
    assert window.boxes["Watchdog"].value.text() == "Off" and window.boxes["Controllers"].value.text() == "1"
    assert window.on_button.isEnabled() and not window.off_button.isEnabled()
    window.on_button.click()
    assert asked == [["rescue", "on"]] and started == [home]
    assert window.boxes["Watchdog"].value.text() == "On" and window.boxes["Controller service"].value.text() == "Runs"
    assert not window.on_button.isEnabled() and window.off_button.isEnabled()


def test_a_watchdog_restart_that_changed_the_split_is_told_once(tmp_path):
    folder = tmp_path / "rescue"
    assert rescue.split_change(folder, 512, False, "a") == ""                   # a normal boot records 512 MB
    text = rescue.split_change(folder, 8192, True, "b")
    assert text == ("The watchdog restarted the board. The firmware then set the memory split to 8 GB. It was "
                    "512 MB. Memory Manager sets it back, after a restart.")
    assert rescue.split_change(folder, 8192, True, "b") == ""                   # once per boot
    assert rescue.split_change(folder, 512, True, "c") == ""                    # the same split: nothing to tell
    assert (folder / rescue.SPLIT).read_text() == "512\n"                       # only a normal boot records


def test_the_reset_reason_and_the_split_are_read(tmp_path):
    line = "x86/amd: Previous system reset reason [0x42000400]: hardware watchdog timer expired\n"
    out = lambda text: lambda *_a, **_k: type("Out", (), {"stdout": text})()  # noqa: E731
    assert rescue.after_watchdog(out(line)) and not rescue.after_watchdog(out(line.replace("hardware watchdog timer "
                                                                                             "expired", "software")))
    dev = tmp_path / "class/drm/card1/device"
    dev.mkdir(parents=True)
    (dev / "mem_info_vram_total").write_text(str(8192 * 2**20))
    assert rescue.vram_mb(tmp_path) == 8192 and rescue.vram_mb(tmp_path / "none") is None


def test_the_notification_waits_for_the_desktop(monkeypatch):
    calls, waits = [], []
    monkeypatch.setattr(rescue, "memory_manager", lambda: None)
    answers = iter([1, 1, 0])
    def run(args, **_kwargs):
        calls.append(args)
        return type("Out", (), {"returncode": next(answers), "stdout": ""})()
    rescue.notify("text", run, waits.append)
    assert len(calls) == 3 and len(waits) == 2 and calls[0][-2:] == ["The memory split changed", "text"]
