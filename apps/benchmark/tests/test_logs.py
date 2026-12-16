# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the logs are found, also a Flatpak's, and copying the Windows ones."""

from __future__ import annotations

from samples import mangohud, presentmon

from game_benchmark import logs


def test_folders_of_the_settings_and_of_every_flatpak(tmp_path):
    conf = tmp_path / ".config/MangoHud/MangoHud.conf"
    conf.parent.mkdir(parents=True)
    conf.write_text("# output_folder=/no\noutput_folder=~/bench\n")
    for folder in ("bench", "mangohud-logs", ".var/app/org.example.Launcher/bench"):
        (tmp_path / folder).mkdir(parents=True)
    assert logs.mangohud_folders(tmp_path) == [tmp_path / "mangohud-logs", tmp_path / "bench",
                                               tmp_path / ".var/app/org.example.Launcher/bench"]


def test_files_leave_out_the_summaries(tmp_path):
    mangohud(tmp_path / "mangohud-logs/Game_2026-12-16_16-21-30.csv", [10.0] * 200)
    (tmp_path / "mangohud-logs/Game_2026-12-16_16-21-30_summary.csv").write_text("x")
    assert [p.name for p in logs.files(tmp_path, tmp_path / "none")] == ["Game_2026-12-16_16-21-30.csv"]


def test_add_windows_copies_only_new_presentmon_logs(tmp_path):
    source, windows = tmp_path / "game-logs", tmp_path / "windows"
    presentmon(source / "frames/one-1.csv", [10.0] * 200)
    mangohud(source / "Game_2026-12-16_16-21-30.csv", [10.0] * 200)
    (source / "one.csv").write_text("elapsed_s,fps\n2,60\n")
    assert logs.add_windows(source, windows) == 1 and [p.name for p in windows.iterdir()] == ["one-1.csv"]
    assert logs.add_windows(source, windows) == 0 and (source / "frames/one-1.csv").is_file()
