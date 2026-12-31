# SPDX-License-Identifier: GPL-3.0-or-later
"""A series with nobody at the keys: the agreed settings written, the board checked before every run, the warm-up left
out, a run with other settings refused, and a run started by hand when the keys do not start it."""

from __future__ import annotations

import pytest
from fake_game import BOARD, FakeMachine

from game_benchmark import frames, games, hand, runner
from game_benchmark.profiles import SOTTR


@pytest.fixture
def machine(tmp_path):
    return FakeMachine(tmp_path / "board")


def series(machine, tmp_path, qapp):
    found = runner.Series(SOTTR, machine, tmp_path / "runs")
    seen = {"ran": [], "done": [], "checked": []}
    found.ran.connect(lambda *args: seen["ran"].append(args))
    found.done.connect(lambda *args: seen["done"].append(args))
    found.checked.connect(lambda *args: seen["checked"].append(args))
    return found, seen


def test_a_series_runs_five_times_and_four_count(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(True, "4 runs count. Compare shows them.")]
    done = [args for args in seen["ran"] if args[1] == "Done"]
    assert [args[0] for args in done] == [0, 1, 2, 3, 4] and done[0][3] == "Warm-up, does not count"
    assert [args[2] for args in done] == ["71.5", "72.5", "73.5", "74.5", "75.5"]
    assert sorted(path.name for path in (tmp_path / "runs").glob("*.txt")) == [path.name for path in found.copied]
    assert len(found.copied) == 4 and frames.read(found.copied[0]).game == "SOTTR"
    # From the bottom of the wrapping main menu: with or without a save, three times up is Options (17-12-2026)
    assert machine.pressed[:10] == ["enter", "up", "up", "up", "enter", "down", "down", "down", "enter", "r"]
    assert machine.pressed.count("r") == 5 and not machine.on          # and the game quit
    assert len(seen["checked"]) == 5


def test_the_agreed_settings_are_written_first(machine, tmp_path, qapp):
    found, _seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    text = (machine.pfx / "user.reg").read_text(encoding="utf-8")
    assert '"VSync"=dword:00000000' in text and '"FullscreenWidth"=dword:00000780' in text
    assert text.endswith('[Software\\\\Other] 1\n"X"=dword:00000001\n')      # another key stays as it was


def test_a_run_with_other_settings_stops_the_series(machine, tmp_path, qapp):
    machine.wrong = {"VSync": "true"}
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The run had other settings: VSync. The game was ended.")] and not machine.on
    assert seen["ran"][-1][1:] == ("Refused", "71.5", "Other settings") and not found.copied


def test_a_board_that_changes_stops_the_series(machine, tmp_path, qapp):
    machine.boards = [dict(BOARD), dict(BOARD), {**BOARD, "CUs": "24 (0x1f,0x1f,0x0,0x0)"}]
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The board changed: CUs. The game was ended.")] and machine.killed == 1
    assert len(found.copied) == 1 and seen["checked"][-1][1]["CUs"].startswith("24")


def test_a_run_the_keys_do_not_start_is_started_by_hand(machine, tmp_path, qapp):
    machine.by_hand_after = 200                 # the menu's wait, the keys, their half minute twice, and then a while
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert ("Waiting", "—", "Start the benchmark by hand") in [args[1:] for args in seen["ran"]]
    assert seen["done"][0][0] is True


def test_stop_ends_the_series_after_the_run(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.ran.connect(lambda run, state, *_: found.stop_after_this_run() if state == "Running" and run == 1 else None)
    found.start(threaded=False)
    assert seen["done"] == [(True, "1 run counts. Compare shows them.")] and not machine.on


def test_the_desktop_must_be_the_agreed_one(machine, tmp_path, qapp):
    machine.desktop = "Resolution: 3840 x 2160, Refresh rate: 120hz"
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The game did not see a desktop of 1920 x 1080, Refresh rate: 60hz. The game was ended.")]


def test_a_running_game_or_one_never_started_is_refused(machine, tmp_path, qapp):
    machine.on = True
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Shadow of the Tomb Raider is running. Quit it first.")]
    assert machine.on and not machine.killed                            # the user's own game stays open
    machine.on = False
    machine.pfx = None
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Start Shadow of the Tomb Raider once from BC-250 Game Loader first.")]


def test_a_game_that_closes_stops_the_series(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.said.connect(lambda text: setattr(machine, "on", False) if text == "Waiting for the main menu" else None)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Shadow of the Tomb Raider closed.")]


def test_a_settings_key_the_game_has_not_written_yet(tmp_path):
    reg = tmp_path / "user.reg"
    reg.write_text("WINE REGISTRY Version 2\n", encoding="utf-8")
    with pytest.raises(games.GameError, match="Start the game once"):
        games.write_values(reg, SOTTR)


def test_a_run_that_hangs_ends_the_game_and_resume_goes_on(machine, tmp_path, qapp):
    machine.frozen_run = 3                      # the third run stands still
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Run 3 hung: the game stood still for 60 s. The game was ended. "
                                    "Resume goes on from here.")]
    assert machine.killed == 1 and not machine.on
    saved = runner.load(tmp_path / "runs")
    assert [run["state"] for run in saved["runs"]] == ["Done", "Done", "Hung"] and runner.left(saved) == 3
    machine.frozen_run = None
    again, seen = series_of(machine, tmp_path, saved)
    again.start(threaded=False)
    assert seen["done"] == [(True, "3 runs count. Compare shows them.")]
    assert [args[0] for args in seen["ran"] if args[1] == "Done"] == [3, 4, 5, 6]      # a warm-up, then three
    assert runner.load(tmp_path / "runs") is None and len(list((tmp_path / "runs").glob("*.txt"))) == 4


def test_resume_needs_the_board_of_the_start(machine, tmp_path, qapp):
    saved = {"game": SOTTR.title, "board": {**BOARD, "CUs": "24"}, "runs": [], "busy": False}
    found, seen = series_of(machine, tmp_path, saved)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The board differs from the start of the series: CUs. "
                                    "Discard it and start a new one.")]


def test_a_restart_of_the_board_during_a_series(machine, tmp_path):
    runs = tmp_path / "runs"
    runner.save(runs, {"game": SOTTR.title, "board": BOARD, "boot": "boot-0", "busy": True,
                       "runs": [{"state": "Done", "average": "71.5", "note": "", "counts": False, "file": ""},
                                {"state": "Running", "average": "—", "note": "", "counts": False, "file": ""}]})
    state = runner.after_restart(runs, machine)
    assert [run["state"] for run in state["runs"]] == ["Done", "Hung"] and not state["busy"]
    assert (runs / state["restarted"]).read_text() == "amdgpu: ring gfx timeout\n"
    assert runner.after_restart(runs, machine) is None             # told once


def series_of(machine, tmp_path, saved):
    found = runner.Series(SOTTR, machine, tmp_path / "runs", saved)
    seen = {"ran": [], "done": []}
    found.ran.connect(lambda *args: seen["ran"].append(args))
    found.done.connect(lambda *args: seen["done"].append(args))
    return found, seen


def test_flight_recorder_is_off_for_the_series(machine, tmp_path, qapp):
    machine.boards = [{**BOARD, "Flight Recorder": "On"}]
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert machine.recorder_calls == [False, True] and seen["done"][0][0] is True
    assert seen["checked"][0][0]["Flight Recorder"] == "Off"


def test_no_password_no_series(machine, tmp_path, qapp):
    machine.boards = [{**BOARD, "Flight Recorder": "On"}]
    machine.password = False
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "BC-250 Flight Recorder still runs. Give the password to stop it for the series.")]
    assert machine.recorder_calls == [False]


def test_the_updates_pause_with_the_recorder_and_come_back(machine, tmp_path, qapp):
    machine.boards = [{**BOARD, "Flight Recorder": "On"}]
    machine.timer = True
    found = runner.Series(SOTTR, machine, tmp_path / "runs", None, {"nexus-flight-recorder.service", "uupd.timer"})
    done = []
    found.done.connect(lambda *args: done.append(args))
    found.start(threaded=False)
    assert machine.paused_units == [["nexus-flight-recorder.service", "uupd.timer"]] and machine.timer and done[0][0]


def test_a_row_left_unchecked_is_not_paused(machine, tmp_path, qapp):
    machine.boards = [{**BOARD, "Flight Recorder": "On"}]
    machine.timer = True
    found = runner.Series(SOTTR, machine, tmp_path / "runs", None, set())
    found.start(threaded=False)
    assert machine.paused_units == [] and machine.recorder_calls == []


def test_the_gpu_and_the_drive_are_read_during_each_run(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    measured = []
    found.measured.connect(lambda *args: measured.append(args))
    ends = iter([False, False, True] * runner.RUNS)         # a run that lasts two looks at it
    watch = found._watch
    found._watch = lambda run, _ended: watch(run, lambda: next(ends))
    found.start(threaded=False)
    assert [row for row, _values in measured] == [0, 1, 2, 3, 4] and machine.pointer == 6
    assert measured[1][1] == {
        "GPU load": "97 %", "GPU clock": "1850 MHz", "GPU temp": "58 °C", "GPU memory": "4.6 GB", "CPU load": "55 %",
        "CPU temp": "70 °C", "GPU power": "26 W", "Chip power": "95 W", "RAM": "6.1 GB", "Swap": "—",
        "SSD read": "12 MB/s", "SSD write": "0.2 MB/s", "SSD busy": "3.0 %", "SSD temp": "—", "1% low": measured[1][1]["1% low"]}
    files = sorted((tmp_path / "runs").glob("SOTTR_*_readings_*.csv"))
    assert len(files) == 4 and len(files[0].read_text(encoding="utf-8").splitlines()) == 4      # a title and three readings


def test_a_waiting_system_update_stops_the_series_before_it_starts(machine, tmp_path, qapp):
    machine.boards = [{**BOARD, "Update waiting": "45.20261224"}]
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "A system update waits for a restart (45.20261224). Restart the board first, so "
                                    "the series runs on the system it keeps.")]
    assert not machine.on


def test_keys_lost_while_the_game_stands_still_do_no_harm(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.starting.connect(lambda: setattr(machine, "lost_until", machine.clock + 45))
    launch = machine.launch
    machine.launch = lambda profile: (launch(profile), setattr(machine, "page", "menu"))[0]     # the launcher's key came in
    found.start(threaded=False)
    assert seen["done"][0][0] is True and "Waiting" not in [args[1] for args in seen["ran"]]
    assert machine.pressed.count("up") > 3 and machine.runs == 5


def test_the_thanks_of_a_first_start_are_closed(machine, tmp_path, qapp):
    machine.thanks = True
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"][0][0] is True and machine.pressed[:3] == ["enter", "enter", "up"]


@pytest.mark.parametrize("row", range(5))
def test_the_menu_is_seen_whichever_row_is_chosen(machine, tmp_path, qapp, row):
    machine.first_row = row                     # 21-12-2026: Quit Game was, and the app waited for a menu that was there
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"][0][0] is True and machine.runs == 5


def test_the_log_says_which_keys_and_screens_came(machine, tmp_path, qapp):
    found, _seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    steps = (tmp_path / "runs" / runner.STEPS).read_text(encoding="utf-8")
    assert "Screen sottr-credits: seen after" in steps and "Key up: sent, until sottr-options" in steps
    assert steps.count("Screen sottr-results: seen after") == 4 and "Done: 4 counted" in steps


def test_a_series_waits_for_a_hand_as_long_as_it_takes(machine, tmp_path, qapp):
    machine.by_hand_after = 3000                # some 50 minutes: Win Game Benchmark waits so since 18-12-2026
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"][0][0] is True


def test_the_steps_for_a_hand_fit_the_screen_the_game_shows(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    asked = []
    found.hand.connect(lambda text: (asked.append(text), setattr(machine, "by_hand_after", machine.waits + 5)))
    found.ran.connect(lambda run, state, average, _note: setattr(machine, "by_hand_after", 10**9)
                      if run == 3 and state == "Done" else None)
    machine.by_hand_after = 10**9
    found.start(threaded=False)                 # 21-12-2026: round 5 stood on its results, the text began at the menu
    assert asked == [hand.todo(1, 5, SOTTR.by_hand), hand.todo(5, 5, SOTTR.by_hand_again)]
    assert "Results" not in asked[0] and "Results" in asked[1] and seen["done"][0][0] is True


def test_the_next_run_starts_as_soon_as_the_results_show(machine, tmp_path, qapp):
    found, _seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    times = [at for key, at in machine.keys_at if key == "r"]       # the fake game logs its results before the wait for them
    assert len(times) == 5 and all(later - at < runner.SHOWN_WAIT + 10 for at, later in zip(times, times[1:]))


def test_stop_in_the_hand_window_ends_the_game(machine, tmp_path, qapp):
    machine.by_hand_after = 10_000
    found, seen = series(machine, tmp_path, qapp)
    asked = []
    found.hand.connect(lambda text: (asked.append(text), found.abandon()))
    found.start(threaded=False)
    assert asked == [hand.todo(1, 5, SOTTR.by_hand)]
    assert seen["done"] == [(False, "Stopped by hand. The game was ended.")] and machine.killed == 1


def test_a_game_with_mangohud_stops_before_the_first_run(machine, tmp_path, qapp):
    machine.hud = True
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "MangoHud runs in Shadow of the Tomb Raider and costs frames. Remove it from the "
                                    "game's launch options in Steam. The game was ended.")]
    assert machine.runs == 0 and not seen["ran"]


def test_a_warm_up_without_gpu_values_stops_the_series(machine, tmp_path, qapp):
    machine.watts = None
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The board gave no GPU power in the warm-up. No run counts without them. The game was ended.")]
    assert machine.runs == 1 and not found.copied


def process(proc, pid: int, program: str, ticks: int, state: str = "S", maps: str = "") -> None:
    folder = proc / str(pid)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cmdline").write_text(program, encoding="utf-8")
    (folder / "stat").write_text(f"{pid} ({program[:15]}) {state} " + "0 " * 10 + f"{ticks} 1 0", encoding="utf-8")
    (folder / "maps").write_text(maps, encoding="utf-8")


def test_the_game_s_cpu_time_and_its_end(tmp_path):
    board = runner.Machine(tmp_path, tmp_path / "proc")
    process(board.proc, 10, "Z:\\SOTTR.exe", 100)
    process(board.proc, 11, "konsole", 500)
    assert board.cpu_time("SOTTR.exe") == 101
    process(board.proc, 10, "Z:\\SOTTR.exe", 150)
    assert board.cpu_time("SOTTR.exe") == 151                   # read again without a search
    process(board.proc, 10, "", 150, "Z")
    assert board.cpu_time("SOTTR.exe") is None
    process(board.proc, 12, "Z:\\SOTTR.exe", 7)
    assert board.cpu_time("SOTTR.exe") == 8


def test_mangohud_in_the_game_is_seen(tmp_path):
    board = runner.Machine(tmp_path, tmp_path / "proc")
    process(board.proc, 10, "Z:\\SOTTR.exe", 100)
    process(board.proc, 11, "konsole", 1, maps="/usr/lib64/mangohud/libMangoHud.so")
    assert not board.mangohud("SOTTR.exe")
    process(board.proc, 12, "Z:\\SOTTR.exe", 1, maps="/usr/lib64/mangohud/libMangoHud.so")
    assert board.mangohud("SOTTR.exe")
