# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the runs of both systems side by side, the logs viewed, cut, left out, opened and deleted, and the graphs
printed."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QFileDialog
from fake_game import FakeMachine
from samples import mangohud, presentmon

from bc250_core.full import status
from bc250_core.keep_dialog import KeepDialog
from bc250_core.picture_dialog import PictureDialog
from game_benchmark import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, main_window, runner
from game_benchmark.charts import verdict
from game_benchmark.log_dialog import LogDialog
from game_benchmark.main_window import MainWindow


@pytest.fixture(autouse=True)
def no_batteries(monkeypatch):
    monkeypatch.setattr(status, "batteries", lambda: pytest.fail("the app shows none"))


def chosen(window) -> str:
    """The title of the box that is orange."""
    return next((box.title for box in window.boxes.values() if box.selected), "")


@pytest.fixture
def window(qapp, tmp_path):
    for n in range(3):
        mangohud(tmp_path / f"mangohud-logs/Game_2026-12-16_16-2{n}-30.csv", [10.0 + n / 10] * 1000)
        presentmon(tmp_path / f"windows/run-{n}.csv", [12.0 + n / 10] * 1000)
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False)
    yield window
    window.close()


def row_of(window, name: str) -> int:
    return next(n for n, entry in enumerate(window.entries) if entry.path.name == name)


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_both_systems_side_by_side(window):
    assert window.windowTitle() == APP_NAME and chosen(window) == "Game"
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [3, 3]
    assert verdict(window.stats, "avg") == "Windows -16.5%"
    assert "at least 3" not in window.runs_info.text_
    window.show()
    window.grab()                               # paints both charts


def test_a_window_without_logs(qapp, tmp_path):
    window = MainWindow(home=tmp_path, windows=tmp_path / "none", threaded=False)
    window.show()
    window.grab()
    assert window.said.startswith("No logs yet") and not window.save_button.isEnabled()
    assert chosen(window) == "Shadow of the Tomb Raider"                # a game the Benchmark page knows, before any log
    assert not window.print_button.isEnabled() and window.play_button.isEnabled()
    assert not any(b.isEnabled() for b in (window.view_button, window.edit_button, window.delete_button))
    window.close()


def test_each_page_has_its_own_symbols(window):
    window.show()
    assert [button.text() for button in window.page_buttons] == ["Benchmark", "Previous", "Runs", "Compare", "Logs"]

    def seen():
        return [number for number, buttons in enumerate(window.own_buttons) if any(b.isVisible() for b in buttons)]
    assert window.page == main_window.BENCHMARK and seen() == [] and not window.print_button.isEnabled()
    window.page_buttons[main_window.COMPARE].click()
    assert window.page == main_window.COMPARE and seen() == [main_window.COMPARE] and window.print_button.isEnabled()
    window.step_page(1)                                 # the controller's RB
    assert window.page == main_window.LOGS and seen() == [main_window.LOGS] and window.page_buttons[-1].lit
    window.step_page(1)
    assert window.page == main_window.BENCHMARK


def test_the_boxes_are_small_over_the_charts_and_the_logs(window):
    window.resize(1920, 1080)
    window.show()
    box = window.boxes["game"]
    assert window.scale == 1.0 and (box.width(), box.height()) == (440, 220)
    window.show_page(main_window.COMPARE)
    assert (box.width(), box.height()) == (430, 92)
    window.resize(1280, 720)                            # narrower than the cards: the width sets the scale
    assert window.width() == 1280 and window.scale == max(1280 / window.FULL_WIDTH, 0.68)


def test_a_box_chooses_the_game_of_all_pages(window, tmp_path):
    mangohud(tmp_path / "mangohud-logs/Other_2026-12-15_16-20-30.csv", [10.0] * 1000)
    (tmp_path / "mangohud-logs/broken.csv").write_text("x\n", encoding="utf-8")
    window.refresh()
    assert chosen(window) == "Game" and window.table.rowCount() == 7             # and the log that is refused
    window.boxes["other"].click()
    assert chosen(window) == "Other" and window.table.rowCount() == 2
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [1, 0]
    window.refresh()
    assert chosen(window) == "Other" and window.boxes["other"].state == "Only compared"


def test_a_key_on_the_chosen_box_starts_on_the_benchmark_page_only(window, monkeypatch):
    started = []
    monkeypatch.setattr(window, "start_series", lambda: started.append(window.game))
    key = "cyberpunk 2077"
    window.show_page(main_window.LOGS)
    QTest.keyClick(window.boxes[key], Qt.Key.Key_Return)
    QTest.keyClick(window.boxes[key], Qt.Key.Key_Return)
    assert window.game == key and not started
    window.show_page(main_window.BENCHMARK)
    QTest.keyClick(window.boxes[key], Qt.Key.Key_Return)
    assert started == [key]


def test_print_shows_the_graphs_without_their_symbols(window, monkeypatch):
    shown = []
    monkeypatch.setattr(PictureDialog, "exec", lambda dialog: shown.append(dialog))
    window.show()
    window.show_page(main_window.COMPARE)
    window.print_button.click()
    assert shown[0].name == "Game on Bazzite and Windows" and shown[0].picture.width() > window.charts.width()
    assert all(symbol.isVisible() for symbol in window.chart_symbols)


def test_print_of_one_log(window, monkeypatch):
    shown = []
    monkeypatch.setattr(PictureDialog, "exec", lambda dialog: shown.append(dialog))
    assert window.chart_symbols == (window.runs_info, window.lines_info)        # what a picture leaves out
    dialog = LogDialog(window.entries[0].log, "Game", 0, 0, window)
    dialog.print_button.click()
    assert shown[0].name in ("Game on Windows", "Game on Bazzite")


def test_the_logs_are_read_off_the_gui_thread(qapp, tmp_path):
    import time
    mangohud(tmp_path / "mangohud-logs/Game_2026-12-16_16-21-30.csv", [10.0] * 1000)
    window = MainWindow(home=tmp_path, windows=tmp_path / "none")
    end = time.monotonic() + 5
    while not window.entries and time.monotonic() < end:
        qapp.processEvents()
    assert len(window.entries) == 1 and window.refresh_button.isEnabled()
    window.close()


def test_an_unchecked_log_does_not_count(window, tmp_path):
    row = row_of(window, "run-0.csv")
    window.table.item(row, 0).setCheckState(Qt.CheckState.Unchecked)
    assert len(window.stats["Windows"]) == 2 and "at least 3" in window.runs_info.text_
    window.refresh()
    assert window.table.item(row, 0).checkState() == Qt.CheckState.Unchecked
    window.table.item(row, 0).setCheckState(Qt.CheckState.Checked)
    assert len(window.stats["Windows"]) == 3


def test_view_cuts_the_part_that_counts(window, monkeypatch):
    row = row_of(window, "run-0.csv")
    before = window.entries[row].path.read_bytes()

    def choose(dialog):
        dialog.start.setValue(2)
        dialog.end.setValue(8)
        assert dialog.boxes["seconds"].value.text() == "6"
        return LogDialog.DialogCode.Accepted
    monkeypatch.setattr(LogDialog, "exec", choose)
    window.table.selectRow(row)
    window.view_button.click()
    assert window.part(window.entries[row].path) == (2.0, 8.0)
    assert window.table.item(row, 3).text() == "6" and window.table.item(row, 5).text() == "Cut"
    assert window.entries[row].path.read_bytes() == before


def test_view_of_a_whole_log_stores_nothing(window, monkeypatch):
    monkeypatch.setattr(LogDialog, "exec", lambda _dialog: LogDialog.DialogCode.Accepted)
    window.table.selectRow(0)
    window.view_button.click()
    assert window.part(window.entries[0].path) == (0.0, 0.0)


def test_edit_opens_the_file(window, monkeypatch):
    opened = []
    monkeypatch.setattr(main_window, "xdg_open", opened.append)
    window.table.selectRow(1)
    window.edit_button.click()
    assert opened == [window.entries[1].path]


def test_delete_asks_what_to_keep(window, monkeypatch):
    window.table.selectAll()
    names = [entry.path for entry in window.entries]

    def keep_all_but_the_first(dialog):
        for box in dialog.boxes[1:]:
            box.setChecked(False)
        return KeepDialog.DialogCode.Accepted
    monkeypatch.setattr(KeepDialog, "exec", lambda _dialog: KeepDialog.DialogCode.Rejected)
    window.delete_button.click()
    assert all(path.exists() for path in names)
    monkeypatch.setattr(KeepDialog, "exec", keep_all_but_the_first)
    window.delete_button.click()
    assert [path.exists() for path in names] == [False] + [True] * 5 and len(window.entries) == 5


def test_add_windows_runs(window, tmp_path, monkeypatch):
    presentmon(tmp_path / "usb/game-logs/frames/new-1.csv", [12.0] * 1000)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a: str(tmp_path / "usb"))
    window.add_button.click()
    assert len(window.stats["Windows"]) == 4 and window.said == "1 Windows run added."


def test_save_writes_one_page(window, tmp_path, monkeypatch):
    target = tmp_path / "Game.html"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(target), ""))
    window.save_button.click()
    text = target.read_text(encoding="utf-8")
    assert "Windows -16.5%" in text and "data:image/webp;base64,UklGR" in text and "7.3.6-ogc4.1" in text
    assert str(tmp_path) not in text


def test_run_starts_a_series_of_the_chosen_game(qapp, tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path / "board")
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    assert chosen(window) == "Shadow of the Tomb Raider" and window.play_button.isEnabled()
    seen = []
    monkeypatch.setattr(window, "showMinimized", lambda: seen.append((window.series is not None, window.exit_keys)))
    window.play_button.click()
    assert seen == [(True, False)] and not window.aside and window.exit_keys
    assert window.said == "4 runs count. Compare shows them." and window.series is None
    assert window.boxes[window.game].state == "4 runs count" and window.focusWidget() is window.boxes[window.game]
    page = window.run_page
    assert [page.text(n, "Average") for n in range(5)] == ["71.5", "72.5", "73.5", "74.5", "75.5"]
    assert [page.text(n, "State") for n in range(5)] == ["Warm-up", "Done", "Done", "Done", "Done"]
    assert (page.text(1, "GPU load"), page.text(1, "Chip power"), page.text(1, "Swap")) == ("97 %", "95 W", "—")
    assert page.text(1, "1% low") != "—"
    assert page.board["CUs"].text() == "38" and page.board["CUs"].toolTip() == "38 (0x1f,0x1f,0x1f,0x1b)"
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [4, 0]
    assert window.table.rowCount() == 4 and window.play_button.isEnabled() and not window.stop_button.isEnabled()
    window.close()


def test_run_needs_a_game_it_knows(window):
    assert chosen(window) == "Game" and not window.play_button.isEnabled()
    window.start_series()
    assert window.series is None


def test_a_board_that_restarted_offers_resume_and_discard(qapp, tmp_path):
    machine = FakeMachine(tmp_path / "board")
    runs = tmp_path / "runs"
    runner.save(runs, {"game": "Shadow of the Tomb Raider", "board": {}, "boot": "boot-0", "busy": True,
                       "runs": [{"state": "Done", "average": "71.5", "note": "", "counts": False, "file": ""},
                                {"state": "Running", "average": "—", "note": "", "counts": False, "file": ""}]})
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=runs, machine=machine)
    assert "The board restarted during a series" in window.said
    assert window.play_button.toolTip() == "Resume: 4 runs left" and window.boxes[window.game].state == "Stopped: 4 runs left"
    assert window.stop_button.toolTip().startswith("Discard") and window.stop_button.isEnabled()
    assert window.run_page.text(1, "State") == "Hung" and len(window.run_page.rows) == 2
    window.pad_button("y")                              # the controller's Y never discards
    assert runner.load(runs) is not None
    window.stop_button.click()
    assert runner.load(runs) is None and window.play_button.toolTip().startswith("Start") and not window.stop_button.isEnabled()
    window.close()


def test_the_line_at_the_bottom_holds_what_the_app_says(window, tmp_path, monkeypatch):
    window.show()
    assert window.message.text() == "" and not window.keys.isVisible()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(tmp_path / "no/such/Game.html"), ""))
    window.save_button.click()
    assert window.message.text().startswith("Not saved")


def test_a_changed_board_is_orange_and_says_what_it_was(window):
    window.run_page.show_board({"CUs": "38 (a)", "Cores": "8 cores, 16 threads"}, {"CUs": "40 (b)", "Cores": "8 cores, 16 threads"})
    cus, cores = window.run_page.board["CUs"], window.run_page.board["Cores"]
    assert (cus.text(), cus.property("part")) == ("40", "changed") and cus.toolTip() == "40 (b). At the start of the series: 38 (a)"
    assert (cores.text(), cores.property("part")) == ("8 / 16", "setting")


def test_exit_ends_the_game_of_a_series_and_closes(qapp, tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path / "board")
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    window.show()
    killed = []
    monkeypatch.setattr(machine, "kill", lambda *_: killed.append(1))
    monkeypatch.setattr(window, "showMinimized", window.exit)           # Exit while the game starts
    window.play_button.click()
    assert killed and window.closed and window.series is None


def test_a_series_that_needs_a_hand_says_so_on_top(qapp, tmp_path, monkeypatch):
    from game_benchmark import hand
    rings = []
    monkeypatch.setattr(hand, "ring", lambda: rings.append(1))
    machine = FakeMachine(tmp_path / "board")
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    shown = []
    monkeypatch.setattr(main_window.HandPopup, "show_on_top", lambda popup: (shown.append(popup.label.text()),
                                                                              hand.ring()))
    machine.by_hand_after = 200
    window.play_button.click()
    assert shown == ["The keys did not start the benchmark. Click in the game first. Press Esc until you see the main menu. Choose Options, "
                     "then Display and Graphics, and press R. The series goes on by itself once the benchmark runs."]
    assert rings == [1]
    assert window.hand_popup is None                # the run started by hand: it closed
    window.close()


def test_a_setting_that_is_not_right_stops_the_series_unless_you_choose_otherwise(qapp, tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path / "board")
    machine.not_right = ["An update of Bazzite waits for a restart.", "Mesa is 26.3.3. In the last series: 26.3.2."]
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    asked = []
    monkeypatch.setattr(main_window.popups, "confirm", lambda _w, question, facts, yes: asked.append((question, yes)) or False)
    window.play_button.click()
    assert asked == [("Not ready for a benchmark", "Start anyway")] and window.series is None and machine.remembered == 0
    assert window.said == "Not started. An update of Bazzite waits for a restart. And 1 more." and window.play_button.isEnabled()
    monkeypatch.setattr(main_window.popups, "confirm", lambda *_a: True)
    monkeypatch.setattr(window, "showMinimized", lambda: None)
    window.play_button.click()
    assert machine.remembered == 1 and window.said == "4 runs count. Compare shows them."
    window.close()


def test_the_question_before_a_series(qapp, tmp_path, monkeypatch):
    from bc250_core.programs import Program
    machine = FakeMachine(tmp_path / "board")
    machine.programs = [Program("steam", "Steam", True, 600, ["app-steam@1.service"]),
                        Program("org.mozilla.firefox", "Firefox", True, 1200, ["app-firefox-1.scope"])]
    machine.rows = [Program("uupd.timer", "Pause the updates of Bazzite and Flatpak", True, note="Asks for your password")]
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    window.settings.setValue("close/uupd.timer", "0")           # left out last time: checked again
    seen, closed = [], []
    def answer(dialog):
        seen.append((dialog.windowTitle(), [box.text() for box in dialog.boxes], [box.isChecked() for box in dialog.boxes],
                     dialog.close_button.text(), dialog.play_button))
        return main_window.before.CLOSE
    monkeypatch.setattr(main_window.popups, "ask", answer)
    monkeypatch.setattr(main_window.before, "close", closed.append)
    monkeypatch.setattr(main_window.before, "still_open", lambda _p: [])
    monkeypatch.setattr(window, "showMinimized", lambda: None)
    window.play_button.click()
    assert seen == [("Before the benchmark", ["Close Firefox", "Pause the updates of Bazzite and Flatpak"], [True, True],
                     "Start benchmark", None)]                  # Steam starts this game, so it is not offered
    assert [[p.name for p in batch] for batch in closed] == [["Firefox"]] and window.said == "4 runs count. Compare shows them."
    monkeypatch.setattr(main_window.popups, "ask", lambda _d: main_window.before.CANCEL)
    window.play_button.click()
    assert window.said == "Not started." and window.series is None
    window.close()


def test_the_portal_closes_on_request_and_is_no_unit_to_pause(qapp, tmp_path, monkeypatch):
    from bc250_core.programs import Program
    machine = FakeMachine(tmp_path / "board")
    machine.rows = [Program("bc250-bazzite-suite", "Close BC250 Bazzite Suite", True, note="Open it again after the series")]
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    monkeypatch.setattr(main_window.popups, "ask", lambda _d: main_window.before.CLOSE)
    monkeypatch.setattr(window, "showMinimized", lambda: None)
    window.play_button.click()
    assert machine.portal_quits == 1 and "bc250-bazzite-suite" not in str(machine.paused_units)
    assert window.said == "4 runs count. Compare shows them."
    machine.portal_stays = True
    monkeypatch.setattr(main_window.MainWindow, "begin_series", lambda self, *_a: None)
    window.play_button.click()
    assert window.said == "BC250 Bazzite Suite is busy, so it stays open."
    window.close()
