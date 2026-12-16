# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the runs of both systems side by side, and the logs viewed, cut, left out, opened and deleted."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFileDialog
from samples import mangohud, presentmon

from bc250_core.keep_dialog import KeepDialog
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
    assert window.windowTitle() == APP_NAME and window.game_box.count() == 1
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [3, 3]
    assert verdict(window.stats, "avg") == "Windows -16.5%"
    assert "at least 3" not in window.runs_note.text()
    window.show()
    window.grab()                               # paints both charts


def test_a_window_without_logs(qapp, tmp_path):
    window = MainWindow(home=tmp_path, windows=tmp_path / "none", threaded=False)
    window.show()
    window.grab()
    assert window.logs_note.text().startswith("No logs yet") and not window.save_pill.isEnabled()
    assert not any(p.isEnabled() for p in (window.view_pill, window.edit_pill, window.delete_pill))
    window.close()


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
    assert len(window.stats["Windows"]) == 2 and "at least 3" in window.runs_note.text()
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
    assert len(window.stats["Windows"]) == 4 and window.runs_note.text() == "1 Windows run added."


def test_save_writes_one_page(window, tmp_path, monkeypatch):
    target = tmp_path / "Game.html"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(target), ""))
    window.save_pill.click()
    text = target.read_text(encoding="utf-8")
    assert "Windows -16.5%" in text and "data:image/webp;base64,UklGR" in text and "7.3.6-ogc4.1" in text
    assert str(tmp_path) not in text
