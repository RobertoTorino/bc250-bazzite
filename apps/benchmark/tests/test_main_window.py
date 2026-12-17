# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the runs of both systems side by side, the logs viewed, cut, left out, opened and deleted, and the graphs
printed."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFileDialog
from fake_game import FakeMachine
from samples import mangohud, presentmon

from bc250_core.keep_dialog import KeepDialog
from bc250_core.picture_dialog import PictureDialog
from game_benchmark import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, main_window, runner
from game_benchmark.charts import verdict
from game_benchmark.log_dialog import LogDialog
from game_benchmark.main_window import MainWindow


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
    assert window.windowTitle() == APP_NAME and window.game_pill.title == "Game"
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [3, 3]
    assert verdict(window.stats, "avg") == "Windows -16.5%"
    assert "at least 3" not in window.runs_info.text_
    window.show()
    window.grab()                               # paints both charts


def test_a_window_without_logs(qapp, tmp_path):
    window = MainWindow(home=tmp_path, windows=tmp_path / "none", threaded=False)
    window.show()
    window.grab()
    assert window.message_symbol.text_.startswith("No logs yet") and not window.save_pill.isEnabled()
    assert window.game_pill.title == "Shadow of the Tomb Raider"         # the Run tab's game, before any log
    assert not window.print_button.isEnabled() and window.start_pill.isEnabled()
    assert not any(p.isEnabled() for p in (window.view_pill, window.edit_pill, window.delete_pill))
    window.close()


def test_the_pages_are_tabs_and_their_pills_follow_the_game(window):
    """Tabs under the header, and Game, Add, Save; Game, View, Edit, Delete, Folder; Game, Start, Stop (owner,
    17-12-2026)."""
    window.show()
    assert [window.tabs.tabText(n) for n in range(window.tabs.count())] == ["Compare", "Logs", "Run"]
    row = [window.centralWidget().layout().itemAt(0).right.itemAt(1).layout().itemAt(n).widget() for n in range(9)]

    def seen():
        return [pill.text() for pill in row if pill.isVisible()]
    assert seen() == ["Game", "Add", "Save"] and window.print_button.isVisible()
    window.tabs.setCurrentIndex(1)
    assert seen() == ["Game", "View", "Edit", "Delete", "Folder"] and not window.print_button.isVisible()
    window.show_page(2)
    assert seen() == ["Game", "Start", "Stop"] and window.tabs.currentIndex() == 2


def test_the_game_pill_is_as_wide_as_two_pills(window):
    window.show()
    two = 2 * window.add_pill.width() + 8
    for page in (0, 1, 2):
        window.show_page(page)
        window.centralWidget().layout().activate()
        assert window.game_pill.width() == two
    title = "Warhammer 40,000: Space Marine 2 - Anniversary Edition"
    height = window.game_pill.height()
    assert height == window.add_pill.height()
    window.games = {"long": title}
    window.choose_game("long")
    assert window.game_pill.value.text().endswith("…") and window.game_pill.height() == height
    assert window.game_pill.title == title and window.width() == 820


def test_the_pages_are_in_line_with_the_header(window):
    window.show()
    window.show_page(1)
    left = window.game_pill.mapTo(window, window.game_pill.rect().topLeft()).x()
    assert window.table.mapTo(window, window.table.rect().topLeft()).x() == left


def test_the_game_pill_chooses_the_game_of_both_pages(window, tmp_path):
    mangohud(tmp_path / "mangohud-logs/Other_2026-12-15_16-20-30.csv", [10.0] * 1000)
    (tmp_path / "mangohud-logs/broken.csv").write_text("x\n", encoding="utf-8")
    window.refresh()
    assert window.game_pill.title == "Game" and window.table.rowCount() == 7     # and the log that is refused
    other = next(action for action in window.game_menu.actions() if action.text() == "Other")
    other.trigger()
    assert window.game_pill.title == "Other" and window.table.rowCount() == 2
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [1, 0]
    window.refresh()
    assert window.game_pill.title == "Other"


def test_print_shows_the_graphs_without_their_symbols(window, monkeypatch):
    shown = []
    monkeypatch.setattr(PictureDialog, "exec", lambda dialog: shown.append(dialog))
    window.show()
    window.print_button.click()
    assert shown[0].name == "Game on Bazzite and Windows" and shown[0].picture.width() > window.charts.width()
    assert all(symbol.isVisible() for symbol in window.symbols)


def test_print_of_one_log(window, monkeypatch):
    shown = []
    monkeypatch.setattr(PictureDialog, "exec", lambda dialog: shown.append(dialog))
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
    window.view_pill.click()
    assert window.part(window.entries[row].path) == (2.0, 8.0)
    assert window.table.item(row, 3).text() == "6" and window.table.item(row, 5).text() == "Cut"
    assert window.entries[row].path.read_bytes() == before


def test_view_of_a_whole_log_stores_nothing(window, monkeypatch):
    monkeypatch.setattr(LogDialog, "exec", lambda _dialog: LogDialog.DialogCode.Accepted)
    window.table.selectRow(0)
    window.view_pill.click()
    assert window.part(window.entries[0].path) == (0.0, 0.0)


def test_edit_opens_the_file(window, monkeypatch):
    opened = []
    monkeypatch.setattr(main_window, "xdg_open", opened.append)
    window.table.selectRow(1)
    window.edit_pill.click()
    assert opened == [window.entries[1].path]


def test_delete_asks_what_to_keep(window, monkeypatch):
    window.table.selectAll()
    names = [entry.path for entry in window.entries]

    def keep_all_but_the_first(dialog):
        for box in dialog.boxes[1:]:
            box.setChecked(False)
        return KeepDialog.DialogCode.Accepted
    monkeypatch.setattr(KeepDialog, "exec", lambda _dialog: KeepDialog.DialogCode.Rejected)
    window.delete_pill.click()
    assert all(path.exists() for path in names)
    monkeypatch.setattr(KeepDialog, "exec", keep_all_but_the_first)
    window.delete_pill.click()
    assert [path.exists() for path in names] == [False] + [True] * 5 and len(window.entries) == 5


def test_add_windows_runs(window, tmp_path, monkeypatch):
    presentmon(tmp_path / "usb/game-logs/frames/new-1.csv", [12.0] * 1000)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a: str(tmp_path / "usb"))
    window.add_pill.click()
    assert len(window.stats["Windows"]) == 4 and window.message_symbol.text_ == "1 Windows run added."


def test_save_writes_one_page(window, tmp_path, monkeypatch):
    target = tmp_path / "Game.html"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(target), ""))
    window.save_pill.click()
    text = target.read_text(encoding="utf-8")
    assert "Windows -16.5%" in text and "data:image/webp;base64,UklGR" in text and "7.3.6-ogc4.1" in text
    assert str(tmp_path) not in text


def test_run_starts_a_series_of_the_chosen_game(qapp, tmp_path):
    machine = FakeMachine(tmp_path / "board")
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    assert window.game_pill.title == "Shadow of the Tomb Raider" and window.start_pill.isEnabled()
    window.show_page(2)
    window.start_pill.click()
    assert window.message_symbol.text_ == "4 runs count. Compare shows them." and window.series is None
    assert [window.run_page.runs.item(n, 2).text() for n in range(5)] == ["71.5", "72.5", "73.5", "74.5", "75.5"]
    assert window.run_page.board.item(1, 1).text() == "38 (0x1f,0x1f,0x1f,0x1b)"
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [4, 0]
    assert window.table.rowCount() == 4 and window.start_pill.isEnabled() and not window.stop_pill.isEnabled()
    window.close()


def test_run_needs_a_game_it_knows(window):
    assert window.game_pill.title == "Game" and not window.start_pill.isEnabled()
    window.start_series()
    assert window.series is None


def test_a_board_that_restarted_offers_resume_and_discard(qapp, tmp_path):
    machine = FakeMachine(tmp_path / "board")
    runs = tmp_path / "runs"
    runner.save(runs, {"game": "Shadow of the Tomb Raider", "board": {}, "boot": "boot-0", "busy": True,
                       "runs": [{"state": "Done", "average": "71.5", "note": "", "counts": False, "file": ""},
                                {"state": "Running", "average": "—", "note": "", "counts": False, "file": ""}]})
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=runs, machine=machine)
    assert window.message_symbol.problem and "The board restarted during a series" in window.message_symbol.text_
    assert (window.start_pill.text(), window.start_pill.caption.text()) == ("Resume", "4 runs left")
    assert window.stop_pill.text() == "Discard" and window.stop_pill.isEnabled()
    assert window.run_page.runs.item(1, 1).text() == "Hung" and window.run_page.runs.rowCount() == 2
    window.stop_pill.click()
    assert runner.load(runs) is None and window.start_pill.text() == "Start" and not window.stop_pill.isEnabled()
    window.close()


def test_the_speech_bubble_holds_what_the_app_says(window, tmp_path, monkeypatch):
    assert window.message_symbol.text_ == "Nothing to report." and not window.message_symbol.problem
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(tmp_path / "no/such/Game.html"), ""))
    window.save_pill.click()
    assert window.message_symbol.text_.startswith("Not saved") and window.message_symbol.problem
    window.show()
    window.grab()                               # paints the orange bubble


def test_a_series_that_needs_a_hand_says_so_on_top(qapp, tmp_path, monkeypatch):
    from game_benchmark import hand
    rings = []
    monkeypatch.setattr(hand, "ring", lambda: rings.append(1))
    machine = FakeMachine(tmp_path / "board")
    window = MainWindow(home=tmp_path, windows=tmp_path / "windows", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    window.show_page(2)
    shown = []
    monkeypatch.setattr(main_window.HandPopup, "show_on_top", lambda popup: (shown.append(popup.label.text()),
                                                                              hand.ring()))
    machine.by_hand_after = 120
    window.start_pill.click()
    assert shown == ["The keys did not start the benchmark. Click in the game first. Press Esc until you see the main menu. Choose Options, "
                     "then Display and Graphics, and press R. The series goes on by itself once the benchmark runs."]
    assert rings == [1]
    assert window.hand_popup is None                # the run started by hand: it closed
    window.close()
