# SPDX-License-Identifier: GPL-3.0-or-later
"""A game's files: its prefix in Steam's library, its registry values, and the results of its own benchmark."""

from __future__ import annotations

import json

import os

from fake_game import prefix, settings

from game_benchmark import board, games
from game_benchmark.profiles import SOTTR, for_title


def test_the_prefix_is_in_the_library_of_the_game(tmp_path):
    steam = games.installed(tmp_path, SOTTR)
    apps = tmp_path / ".local/share/Steam/steamapps"
    (apps / "compatdata/750920/pfx").mkdir(parents=True)
    assert games.prefix(tmp_path, steam) is None                    # not installed
    (apps / "appmanifest_750920.acf").write_text('"AppState"\n{\n}\n', encoding="utf-8")
    assert games.prefix(tmp_path, steam) is None                    # never started: no registry yet
    (apps / "compatdata/750920/pfx/user.reg").write_text("", encoding="utf-8")
    assert games.prefix(tmp_path, steam) == (apps / "compatdata/750920/pfx").resolve()


def test_values_are_written_once(tmp_path):
    reg = prefix(tmp_path) / "user.reg"
    assert games.write_values(reg, SOTTR) == len(SOTTR.values) - 1   # AA was right already
    assert games.write_values(reg, SOTTR) == 0


def test_a_result_and_its_frame_times(tmp_path):
    result = tmp_path / "SOTTR_BC250-1_2026-12-17_11.24.31.txt"
    result.write_text("Raw Benchmark Statistics for 1 run:\r\n\t\tAverage FPS: 76.6\r\n\t\tNum Frames: 12051\r\n"
                      f"\r\nSettings:\r\n\r\n{settings(VSync='true')}\x00", encoding="utf-8")
    twin = tmp_path / "SOTTR_BC250-1_frametimes_2026-12-17_11.24.31.txt"
    twin.write_text("Frame, Time (ms), Delta (ms) , Memory (mb)\r\n", encoding="utf-8")
    read = games.read_result(result)
    assert (read.average, read.frames, read.frametimes) == (76.6, 12051, twin)
    assert games.differences(read, SOTTR) == ["VSync"]
    os.utime(result, (100, 100))
    assert games.results(tmp_path, 50) == [result] and games.results(tmp_path, 200) == []


def test_the_profile_is_found_by_its_title():
    assert for_title("shadow of the tomb raider") is SOTTR and for_title("Other") is None
    assert SOTTR.values["FullscreenWidth"] == 1920 and SOTTR.checked["VSync"] == "false"


def test_the_board_is_read_without_admin_rights(tmp_path):
    cpu = tmp_path / "sys/devices/system/cpu"
    (cpu / "cpu0/cpufreq").mkdir(parents=True)
    (cpu / "online").write_text("0-3\n")
    for n in range(4):
        (cpu / f"cpu{n}/topology").mkdir(parents=True)
        (cpu / f"cpu{n}/topology/core_id").write_text(str(n // 2))
    (cpu / "cpu0/cpufreq/scaling_max_freq").write_text("3200000\n")
    dev = tmp_path / "sys/class/drm/card1/device"
    dev.mkdir(parents=True)
    (dev / "mem_info_vram_total").write_text(str(512 * 2**20))
    (dev / "pp_dpm_sclk").write_text("0: 1000Mhz\n1: 31Mhz *\n2: 2000Mhz\n")
    masks, governor = tmp_path / "masks", tmp_path / "config.toml"
    masks.write_text("0x1f,0x1f,0x1f,0x1b\n")
    found = board.read(tmp_path / "sys", tmp_path / "proc", masks, governor,
                       run=lambda *_a, **_k: type("Out", (), {"stdout": "driverInfo = Mesa 26.3.1\nLoadState=loaded\n"
                                                                    "ActiveState=inactive\n"})())
    assert found == {"Cores": "2 cores, 4 threads", "CUs": "38 (0x1f,0x1f,0x1f,0x1b)", "GPU clock limit": "2000 MHz",
                     "Memory split": "512 MB", "CPU clock limit": "3200 MHz", "Kernel": "—", "Mesa": "Mesa 26.3.1",
                     "Flight Recorder": "Off", "System": "—", "Update waiting": "—"}
    governor.write_text("[frequency-range]\nmin = 1000    # MHz\nmax = 1850   # MHz\n\n[timing]\nmax = 9\n")
    assert board.gpu_clock(tmp_path / "sys", governor) == "1850 MHz"
    masks.write_text("")
    assert board.cus(masks) == "Not set at boot"
    assert board.changed(found, {**found, "Mesa": "Mesa 26.4", "Update waiting": "45.20261224"}) == ["Mesa"]


def test_an_update_that_waits_for_a_restart():
    def status(deployments):
        text = json.dumps({"deployments": deployments})
        return lambda *_a, **_k: type("Out", (), {"stdout": text})()
    assert board.system(status([{"booted": True, "version": "45.20261217"}, {"version": "45.20261207"}])) == (
        "45.20261217", "No")
    assert board.system(status([{"version": "45.20261224"}, {"booted": True, "version": "45.20261217"}])) == (
        "45.20261217", "45.20261224")
    assert board.system(lambda *_a, **_k: type("Out", (), {"stdout": "no json"})()) == ("—", "—")
