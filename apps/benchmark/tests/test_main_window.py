# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the runs of both systems side by side, the logs viewed, cut, left out, opened and deleted, and the graphs
printed."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFileDialog
from samples import mangohud, presentmon

from bc250_core.keep_dialog import KeepDialog
from bc250_core.picture_dialog import PictureDialog
from bc250_core.widgets import outline
from game_benchmark import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, main_window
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
    assert window.note.text().startswith("No logs yet") and not window.save_pill.isEnabled()
    assert not window.game_pill.isEnabled() and not window.print_button.isEnabled()
    assert not any(p.isEnabled() for p in (window.view_pill, window.edit_pill, window.delete_pill))
    window.close()


def test_the_pages_are_pills_with_their_own_after_them(window):
    """Compare, Logs, Game, Add, Save, and Compare, Logs, Game, View, Edit, Delete, Folder (owner, 16-12-2026)."""
    window.show()
    row = [window.centralWidget().layout().itemAt(0).right.itemAt(1).layout().itemAt(n).widget() for n in range(9)]

    def seen():
        return [pill.text() for pill in row if pill.isVisible()]
    assert seen() == ["Compare", "Logs", "Game", "Add", "Save"] and window.print_button.isVisible()
    window.logs_pill.click()
    assert seen() == ["Compare", "Logs", "Game", "View", "Edit", "Delete", "Folder"] and not window.print_button.isVisible()
    assert window.pages.currentIndex() == 1
    framed = f"#pill {{ border-color:{outline()}; }}"
    assert framed in window.logs_pill.styleSheet() and framed not in window.compare_pill.styleSheet()


def test_a_controller_steps_through_the_pages(window):
    window.step_page(1)
    assert window.pages.currentIndex() == 1
    window.step_page(1)
    assert window.pages.currentIndex() == 0


def test_the_game_pill_is_as_wide_as_four_pills(window):
    window.show()
    four = 4 * window.logs_pill.width() + 3 * 8
    for page in (0, 1):
        window.show_page(page)
        window.centralWidget().layout().activate()
        assert window.game_pill.width() == four
    title = "Warhammer 40,000: Space Marine 2 - Anniversary Edition"
    height = window.game_pill.height()
    assert height == window.logs_pill.height()
    window.games = {"long": title}
    window.choose_game("long")
    assert window.game_pill.value.text() == title and window.game_pill.height() == height
    window.resize(1100, 780)                    # a small screen: the pill gives way, not the window
    assert window.width() == 1100 and window.game_pill.value.text().endswith("…")
    assert window.game_pill.title == title


def test_the_pages_are_in_line_with_the_header(window):
    window.show()
    window.show_page(1)
    left = window.compare_pill.mapTo(window, window.compare_pill.rect().topLeft()).x()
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
    assert len(window.stats["Windows"]) == 4 and window.note.text() == "1 Windows run added."


def test_save_writes_one_page(window, tmp_path, monkeypatch):
    target = tmp_path / "Game.html"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(target), ""))
    window.save_pill.click()
    text = target.read_text(encoding="utf-8")
    assert "Windows -16.5%" in text and "data:image/webp;base64,UklGR" in text and "7.3.6-ogc4.1" in text
    assert str(tmp_path) not in text
