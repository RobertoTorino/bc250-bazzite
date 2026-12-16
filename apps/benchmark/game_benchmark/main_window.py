# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: Compare shows a game's runs on both systems, Logs lists the files they come from. Every log counts until
it is unchecked. Which logs count and which part of each are the app's settings, so no log file is changed. The logs are
read off the GUI thread: an hour of play is a file of some 20 MB."""

from __future__ import annotations

import datetime
import threading
from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice, QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QMainWindow,
                             QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from bc250_core import keep
from bc250_core.keep_dialog import KeepDialog
from bc250_core.platform import private, show_in_folder, xdg_open
from bc250_core.settings import open_settings
from bc250_core.widgets import ActionPill, AppHeader, RefreshButton, hint_label, same_width

from . import APP_NAME, INFO, __version__, frames, logs, report
from .charts import Bars, Lines, legend
from .log_dialog import LogDialog

WIKI = "https://robertotorino.github.io/bc250-bazzite/apps/benchmark/"
ABOUT = ("Compares how a game runs on Bazzite and on Windows, from logs that hold every frame. MangoHud writes them on "
         "Bazzite, and Win Board Test on Windows.<br><b>1% low</b> is the frame rate of the slowest 1% of the frames. "
         "Both systems' numbers come from the same math.<br><b>Within run spread</b> means the runs of the two systems "
         f'overlap, so the difference may be chance.<br><a href="{WIKI}">The wiki</a> says how to record a run.')
COLUMNS = ("Game", "System", "Recorded", "Seconds", "Average", "Note")


class _Reader(QObject):
    """logs.read() in a thread of its own; done carries the entries."""

    done = pyqtSignal(object)

    def __init__(self, paths: list[Path]) -> None:
        super().__init__()
        self.paths = paths

    def start(self) -> None:
        threading.Thread(target=self.read, daemon=True).start()

    def read(self) -> None:
        self.done.emit(logs.read(self.paths))


class MainWindow(QMainWindow):
    def __init__(self, home: Path | None = None, windows: Path | None = None, threaded: bool = True) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(900, 780)
        self.home, self.windows, self.threaded = home or Path.home(), windows or logs.windows_folder(), threaded
        self.settings = open_settings(INFO, self)
        self.entries: list[logs.Entry] = []
        self.reader: _Reader | None = None          # kept alive until its thread reports
        self.runs_message = self.logs_message = ""  # what the next reading's notes say instead of their own text
        header = AppHeader(APP_NAME, __version__, ABOUT)
        self.refresh_button = RefreshButton("Read the logs again")
        self.refresh_button.clicked.connect(lambda: self.refresh())
        header.add_action(self.refresh_button)
        header.add_second(hint_label("A game on Bazzite and on Windows, frame by frame"), 1)
        contents = QWidget()
        layout = QVBoxLayout(contents)
        layout.addLayout(header)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._compare_page(), "Compare")
        self.tabs.addTab(self._logs_page(), "Logs")
        layout.addWidget(self.tabs, 1)
        self.setCentralWidget(contents)
        self.refresh()

    # --- The pages ---------------------------------------------------------------------------------------------

    def _compare_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        row = QHBoxLayout()
        row.addWidget(QLabel("Game"))
        self.game_box = QComboBox()
        self.game_box.setMinimumWidth(240)
        self.game_box.currentIndexChanged.connect(lambda: self.show_game())
        row.addWidget(self.game_box)
        row.addStretch(1)
        self.add_pill = ActionPill("Add", "Windows runs", "Copy the runs from Win Board Test's game-logs folder")
        self.add_pill.clicked.connect(self.add_windows)
        self.save_pill = ActionPill("Save", "As a page", "Save the comparison as a page for a browser")
        self.save_pill.clicked.connect(self.save_report)
        same_width([self.add_pill, self.save_pill])
        row.addWidget(self.add_pill)
        row.addWidget(self.save_pill)
        layout.addLayout(row)
        self.charts = QWidget()
        charts = QVBoxLayout(self.charts)
        charts.setContentsMargins(0, 0, 0, 0)
        self.bars, self.lines = Bars(), Lines()
        self.runs_note = hint_label("")
        charts.addWidget(legend("Frames per second"))
        charts.addWidget(self.bars)
        charts.addWidget(self.runs_note)
        charts.addWidget(legend("Frame time in ms"))
        charts.addWidget(self.lines, 1)
        charts.addWidget(hint_label("The slowest frame of every half second, in each system's middle run. Lower is "
                                    "smoother."))
        layout.addWidget(self.charts, 1)
        return page

    def _logs_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        row = QHBoxLayout()
        self.view_pill = ActionPill("View", "And cut", "Show the log and choose the part that counts")
        self.edit_pill = ActionPill("Edit", "The file", "Open the log in your text editor")
        self.delete_pill = ActionPill("Delete", "Choose which", "Choose which of the selected logs to delete")
        self.folder_pill = ActionPill("Folder", "Click to open", "Show the log in its folder")
        pills = [self.view_pill, self.edit_pill, self.delete_pill, self.folder_pill]
        for pill, action in zip(pills, (self.view_log, self.edit_log, self.delete_logs, self.open_folder)):
            pill.clicked.connect(action)
            row.addWidget(pill)
        same_width(pills)
        row.addStretch(1)
        layout.addLayout(row)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self.show_pills)
        self.table.itemChanged.connect(self.checked)
        self.table.itemDoubleClicked.connect(lambda _item: self.view_log())
        layout.addWidget(self.table, 1)
        self.logs_note = hint_label("")
        layout.addWidget(self.logs_note)
        return page

    # --- The logs ----------------------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads the logs again; the window follows when they are read."""
        self.refresh_button.setEnabled(False)
        self.reader = _Reader(logs.files(self.home, self.windows))
        self.reader.done.connect(self._read)
        if self.threaded:
            self.reader.start()
        else:
            self.reader.read()

    def _read(self, entries: list[logs.Entry]) -> None:
        if self.sender() is not self.reader:        # an older reading that ended late
            return
        self.refresh_button.setEnabled(True)
        self.show_logs(entries)
        if self.runs_message:
            self.runs_note.setText(self.runs_message)
        if self.logs_message:
            self.logs_note.setText(self.logs_message)
        self.runs_message = self.logs_message = ""

    def part(self, path: Path) -> tuple[float, float]:
        """The part of a log that counts, in seconds; (0, 0) is all of it."""
        try:
            start, end = (float(value) for value in str(self.settings.value(f"part/{path.name}", "0 0")).split())
        except ValueError:
            return 0.0, 0.0
        return start, end

    def counts(self, path: Path) -> bool:
        return self.settings.value(f"left_out/{path.name}") is None

    def show_logs(self, entries: list[logs.Entry]) -> None:
        self.entries = entries
        self.table.blockSignals(True)
        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            self._show_row(row, entry)
        self.table.blockSignals(False)
        self.logs_note.setText("Only checked logs count. A log runs from the game's start, so cut off its menus with "
                               "View." if entries else "No logs yet. BC-250 Quickfix's MangoHud Config turns them on.")
        chosen = self.game_box.currentData()
        games = {entry.log.game.lower(): entry.log.game for entry in entries if entry.log}
        self.game_box.blockSignals(True)
        self.game_box.clear()
        for key, game in games.items():
            self.game_box.addItem(game, key)
        self.game_box.setCurrentIndex(max(0, self.game_box.findData(chosen)) if games else -1)
        self.game_box.blockSignals(False)
        self.show_game()
        self.show_pills()

    def _show_row(self, row: int, entry: logs.Entry) -> None:
        log = entry.log
        recorded = datetime.datetime.fromtimestamp(entry.path.stat().st_mtime) if entry.path.exists() else None
        times = frames.cut(log.times, *self.part(entry.path)) if log else []
        found = frames.stats(times)
        note = entry.problem or ("Cut" if any(self.part(entry.path)) else "")
        texts = (log.game if log else entry.path.stem, log.system if log else "—",
                 f"{recorded:%d-%m-%Y %H:%M}" if recorded else "—", f"{frames.seconds(times):.0f}" if log else "—",
                 f"{found.avg:.1f}" if found else "—", note)
        for column, text in enumerate(texts):
            item = QTableWidgetItem(text)
            item.setToolTip(private(entry.path))
            self.table.setItem(row, column, item)
        first = self.table.item(row, 0)
        if log:
            first.setFlags(first.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            first.setCheckState(Qt.CheckState.Checked if self.counts(entry.path) else Qt.CheckState.Unchecked)

    def checked(self, item: QTableWidgetItem) -> None:
        if item.column() != 0:
            return
        key = f"left_out/{self.entries[item.row()].path.name}"
        if item.checkState() == Qt.CheckState.Checked:
            self.settings.remove(key)
        else:
            self.settings.setValue(key, "1")
        self.show_game()

    def selected(self) -> list[logs.Entry]:
        return [self.entries[index.row()] for index in self.table.selectionModel().selectedRows()]

    def show_pills(self) -> None:
        chosen = self.selected()
        self.view_pill.setEnabled(len(chosen) == 1 and chosen[0].log is not None)
        self.edit_pill.setEnabled(len(chosen) == 1)
        self.folder_pill.setEnabled(len(chosen) == 1)
        self.delete_pill.setEnabled(bool(chosen))

    def view_log(self) -> None:
        chosen = self.selected()
        if len(chosen) != 1 or chosen[0].log is None:
            return
        path = chosen[0].path
        dialog = LogDialog(chosen[0].log, *self.part(path), self)
        if dialog.exec() != LogDialog.DialogCode.Accepted:
            return
        start, end = dialog.part()
        if start or end:
            self.settings.setValue(f"part/{path.name}", f"{start:.1f} {end:.1f}")
        else:
            self.settings.remove(f"part/{path.name}")
        self.show_logs(self.entries)

    def edit_log(self) -> None:
        if chosen := self.selected():
            xdg_open(chosen[0].path)

    def open_folder(self) -> None:
        if chosen := self.selected():
            show_in_folder(chosen[0].path)

    def delete_logs(self) -> None:
        items = [keep.Item(str(entry.path), entry.path.name, (entry.path,)) for entry in self.selected()]
        if not items or KeepDialog("Delete logs", items, self).exec() != KeepDialog.DialogCode.Accepted:
            return
        gone = keep.chosen(items)
        failed = keep.delete([path for item in gone for path in item.paths])
        for item in gone:
            if not item.paths[0].exists():
                self.settings.remove(f"part/{item.label}")
                self.settings.remove(f"left_out/{item.label}")
        self.logs_message = f"Not deleted: {private(', '.join(failed))}" if failed else ""
        self.refresh()

    # --- The comparison ----------------------------------------------------------------------------------------

    def runs(self) -> dict[str, list[list[float]]]:
        """The chosen game's frame times, by system: the logs that count, each cut to its part."""
        found: dict[str, list[list[float]]] = {system: [] for system in frames.SYSTEMS}
        for entry in self.entries:
            if entry.log and entry.log.game.lower() == self.game_box.currentData() and self.counts(entry.path):
                times = frames.cut(entry.log.times, *self.part(entry.path))
                if len(times) >= frames.MIN_FRAMES:
                    found[entry.log.system].append(times)
        return found

    def show_game(self) -> None:
        runs = self.runs()
        self.stats = {system: [frames.stats(times) for times in found] for system, found in runs.items()}
        self.bars.show_stats(self.stats)
        self.lines.show_times({system: frames.middle(found) for system, found in runs.items()})
        counted = " and ".join(f"{len(found)} {system}" for system, found in runs.items())
        few = any(len(found) < 3 for found in runs.values())
        self.runs_note.setText(f"The median of {counted} runs. The white line runs from the worst run to the best."
                               + (" Record at least 3 runs on each." if few else ""))
        self.save_pill.setEnabled(any(self.stats.values()))

    def add_windows(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "The folder with the Windows runs", str(self.home))
        if not folder:
            return
        added = logs.add_windows(Path(folder), self.windows)
        self.runs_message = (f"{added} Windows {'run' if added == 1 else 'runs'} added." if added else
                             "No new PresentMon logs in that folder.")
        self.refresh()

    def picture(self) -> bytes:
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        self.charts.grab().save(buffer, "WEBP")
        return bytes(buffer.data())

    def save_report(self) -> None:
        game = self.game_box.currentText()
        name, _filter = QFileDialog.getSaveFileName(self, "Save the comparison", str(self.home / f"{game}.html"),
                                                    "Page (*.html)")
        if not name:
            return
        kernels = sorted({e.log.kernel for e in self.entries if e.log and e.log.kernel and self.counts(e.path)
                          and e.log.game.lower() == self.game_box.currentData()})
        try:
            Path(name).write_text(report.page(game, self.stats, kernels, self.picture()), encoding="utf-8")
        except OSError as error:
            self.runs_note.setText(f"Not saved: {private(error.strerror or str(error))}")
            return
        self.runs_note.setText(f"Saved as {private(name)}")
