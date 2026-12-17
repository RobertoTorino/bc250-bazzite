# SPDX-License-Identifier: GPL-3.0-or-later
"""MangoHud's settings during a series, and what MangoHud measured of a run."""

from __future__ import annotations

import datetime

from game_benchmark import board, measures, overlay
from game_benchmark.profiles import SOTTR


def test_the_game_gets_mangohud_at_the_top_center_with_a_line(tmp_path):
    (tmp_path / "MangoHud").mkdir()
    (tmp_path / "MangoHud/MangoHud.conf").write_text("output_folder=/logs\nautostart_log=1\nposition=top-left\n")
    assert overlay.show(SOTTR, "Run 2 of 5 (counts): running", tmp_path)
    lines = (tmp_path / "MangoHud/wine-SOTTR.conf").read_text().splitlines()
    assert lines[0] == overlay.MARK and "output_folder=/logs" in lines and "autostart_log=1" in lines
    assert "position=top-left" not in lines and "position=top-center" in lines
    assert "custom_text=Run 2 of 5 (counts): running" in lines
    overlay.remove(SOTTR, tmp_path)
    assert not (tmp_path / "MangoHud/wine-SOTTR.conf").exists()


def test_a_file_of_the_users_stays_as_it_is(tmp_path):
    own = tmp_path / "MangoHud/wine-SOTTR.conf"
    own.parent.mkdir()
    own.write_text("fps_limit=60\n")
    assert not overlay.show(SOTTR, "Run 1", tmp_path)
    overlay.remove(SOTTR, tmp_path)
    assert own.read_text() == "fps_limit=60\n"


def test_the_gpu_of_a_run_from_mangohuds_log(tmp_path):
    log = tmp_path / "SOTTR_2026-12-17_12-43-42.csv"
    rows = ["os,cpu,gpu", "Steam Runtime 4,AMD BC-250,AMD BC-250",
            "fps,frametime,gpu_temp,gpu_core_clock,gpu_power,elapsed"]
    rows += [f"75,13.3,{50 + n},{1500 + n},{20 + n},{n * 1_000_000_000}" for n in range(10)]
    log.write_text("\n".join(rows) + "\n")
    zero = datetime.datetime(2026, 12, 17, 12, 43, 42).timestamp()
    assert measures.find([tmp_path], "SOTTR.exe", zero + 5) == log
    assert measures.find([tmp_path], "SOTTR.exe", zero - 5) is None
    assert measures.measure(log, zero + 2, zero + 4) == {"GPU power": "23 W", "GPU clock": "1503 MHz",
                                                         "GPU temp": "53 °C"}
    assert measures.measure(log, zero + 20, zero + 30)["GPU power"] == board.NONE
