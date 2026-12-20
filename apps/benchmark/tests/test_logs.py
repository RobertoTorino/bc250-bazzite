# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the logs are found, also a Flatpak's and the Benchmark page's, and copying the Windows ones."""

from __future__ import annotations

from samples import game, mangohud, presentmon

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


def test_a_games_own_logs_are_of_the_folder_they_are_in(tmp_path):
    runs, windows = tmp_path / "runs", tmp_path / "windows"
    game(runs / "SOTTR_BC250-1_frametimes_2026-12-17_11.24.31.txt", [10.0] * 200)
    game(windows / "SOTTR_BC-250_frametimes_2026-12-18_09.00.00.txt", [12.0] * 200)
    (runs / "SOTTR_BC250-1_2026-12-17_11.24.31.txt").write_text("Average FPS: 76.6")      # its results: no frames
    found = logs.read(logs.files(tmp_path, windows, runs), None, windows)
    assert sorted((entry.log.system, entry.game) for entry in found) == [
        ("Bazzite", "Shadow of the Tomb Raider"), ("Windows", "Shadow of the Tomb Raider")]


def test_the_run_tabs_csv_copies_are_listed(tmp_path):
    runs = tmp_path / "runs"
    runs.mkdir()
    times = "".join(f"{n}, 16.5, 16.5, 16.5, 16.5, 0.00\n" for n in range(200))
    (runs / "Cyberpunk2077_bc250-1_frametimes_2026-12-17_22-10-21.csv").write_text(
        "Frame index, Frame time (ms), DLSS Frame Generation (ms), FSR3 Frame Generation (ms), "
        "XeSS Frame Generation (ms), CPU memory (MB), GPU memory (MB)\n" + times)
    found = logs.read(logs.files(tmp_path, tmp_path / "windows", runs), None, tmp_path / "windows")
    assert [(entry.log.system, entry.game) for entry in found] == [("Bazzite", "Cyberpunk 2077")]


def test_add_windows_copies_a_games_own_logs_too(tmp_path):
    source, windows = tmp_path / "usb", tmp_path / "windows"
    game(source / "Shadow of the Tomb Raider/SOTTR_BC-250_frametimes_2026-12-18_09.00.00.txt", [12.0] * 200)
    assert logs.add_windows(source, windows) == 1


def test_add_windows_copies_only_new_presentmon_logs(tmp_path):
    source, windows = tmp_path / "game-logs", tmp_path / "windows"
    presentmon(source / "frames/one-1.csv", [10.0] * 200)
    mangohud(source / "Game_2026-12-16_16-21-30.csv", [10.0] * 200)
    (source / "one.csv").write_text("elapsed_s,fps\n2,60\n")
    assert logs.add_windows(source, windows) == 1 and [p.name for p in windows.iterdir()] == ["one-1.csv"]
    assert logs.add_windows(source, windows) == 0 and (source / "frames/one-1.csv").is_file()


def test_logs_a_series_hid_are_left_off(tmp_path):
    folder = tmp_path / "mangohud-logs"
    for name in ("SOTTR_2026-12-17_13-22-08.csv", "SOTTR_2026-12-17_13-22-52.csv"):
        mangohud(folder / name, [13.0] * 100)
    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / logs.HIDDEN).write_text('["SOTTR_2026-12-17_13-22-08.csv"]', encoding="utf-8")
    assert [path.name for path in logs.files(tmp_path, tmp_path / "windows", runs)] == ["SOTTR_2026-12-17_13-22-52.csv"]
    assert (folder / "SOTTR_2026-12-17_13-22-08.csv").exists()
