# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window: the setup screen, whose own row holds the About page, the BIOS page (the stock/modded verdict and
where the values come from) and the actions (this board, open a dump, read the BIOS chip, show hidden items)."""

from __future__ import annotations

import os
from pathlib import Path

from PyQt6.QtCore import QProcess, Qt
from PyQt6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                             QVBoxLayout, QWidget)

from bc250_core import SUITE_MANUAL_URL, window_title
from bc250_core import __version__ as CORE_VERSION
from bc250_core.platform import data_home
from bc250_core.settings import SettingsStore
from bc250_core.widgets import Terminal

from . import APP_ID, APP_NAME, INFO, __version__
from . import bios as biosmod
from . import dump, table
from .screen import BiosScreen, Line

MANUAL_URL = f"{SUITE_MANUAL_URL}apps/bios/#reading-the-bios-flash-chip-optional"


class ReaderSettings(SettingsStore):
    DEFAULTS = {"show_hidden": False, "last_dir": ""}


def dumps_dir() -> Path:
    return data_home() / APP_ID / "dumps"


class MainWindow(QMainWindow):
    def __init__(self, sys_root: Path = Path("/sys"), tables_dir: Path = table.TABLES_DIR):
        super().__init__()
        self.resize(1100, 720)
        self.sys_root = sys_root
        self.tables_dir = tables_dir
        self.settings = ReaderSettings(INFO, self)
        self.bios: biosmod.Bios | None = None

        self.verdict: biosmod.Verdict | None = None
        self.screen = BiosScreen()
        self.screen.board_requested.connect(self.load_board)
        self.screen.open_requested.connect(self.open_dump)
        self.screen.read_requested.connect(self.read_chip)

        central = QWidget()
        lay = QVBoxLayout(central)
        lay.addWidget(self.screen, 1)
        self.setCentralWidget(central)
        QShortcut(QKeySequence("H"), self, activated=lambda: self.screen.set_show_hidden(not self.screen.show_hidden))

        geometry = self.settings.window_state("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        self.screen.set_show_hidden(self.settings.get("show_hidden"))
        self.screen.show_hidden_changed.connect(self._hidden_changed)
        self._process: QProcess | None = None

    # --- Loading ----------------------------------------------------------------------------------------------

    def load_board(self) -> None:
        self.set_bios(biosmod.load_running(self.sys_root, self.tables_dir))

    def load_dump_file(self, path: Path) -> bool:
        try:
            loaded = biosmod.load_dump(path, self.sys_root)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, window_title("Open dump"), f"Could not read {path.name}:\n{exc}")
            return False
        self.set_bios(loaded)
        return True

    def set_bios(self, loaded: biosmod.Bios) -> None:
        self.bios = loaded
        self.screen.set_bios(loaded)
        self.verdict = biosmod.verdict(loaded, self._stock_screens(loaded))
        self.screen.set_pages(self.about_lines(), self.bios_lines())
        self.screen.set_board_enabled(loaded.source == "dump")

    def _stock_screens(self, loaded: biosmod.Bios) -> biosmod.Screens | None:
        """The stock release's screens with this BIOS's values, to name the menus a modded BIOS opens."""
        if loaded.source != "dump" or not loaded.version:
            return None
        path = table.table_path(loaded.version, self.tables_dir)
        if not path.is_file():
            return None
        version, date, formsets, defaults = table.load_table(path)
        return biosmod.Screens(biosmod.Bios(formsets, loaded.values, defaults, "table", version, date))

    def about_lines(self) -> list[Line]:
        lines: list[Line] = [(APP_NAME, None), ("Version", __version__), ("Core", CORE_VERSION), ("", None),
                             ("Reads only, changes nothing", None)]
        if self.bios is not None and self.bios.note:
            lines += [("", None), (self.bios.note, None)]
        return lines

    def bios_lines(self) -> list[Line]:
        """What is shown (the board or a dump), the verdict and what it rests on."""
        loaded, verdict = self.bios, self.verdict
        if loaded is None or verdict is None:
            return [("BIOS", None)]
        hidden = len(list(self.screen.screens.hidden_forms())) if self.screen.screens else 0
        if loaded.source == "dump":
            lines: list[Line] = [("BIOS", None), ("Version", loaded.version or "?"), ("Date", loaded.date),
                                 ("Verdict", verdict.title), ("Shown", f"Dump {Path(loaded.dump_path).name}"),
                                 ("SHA-256", f"{loaded.dump_sha256[:12]}…")]
        else:
            lines = [("BIOS", None), ("Installed version", loaded.dmi.version or "?"), ("Date", loaded.dmi.date),
                     ("Verdict", verdict.title), ("Shown", "This board"),
                     ("Values", "From the UEFI variables Linux can read")]
        lines.append(("Menus hidden in the BIOS", str(hidden)))
        reasons = list(verdict.reasons)
        if not verdict.certain and loaded.source == "running":
            reasons.append("From the version string only. Read the BIOS chip for proof.")
        if reasons:
            lines.append(("", None))
            lines += [(reason, None) for reason in reasons]
        return lines

    # --- Actions ----------------------------------------------------------------------------------------------

    def _hidden_changed(self, on: bool) -> None:
        self.settings.set("show_hidden", on)

    def open_dump(self) -> None:
        start = self.settings.get("last_dir") or str(dumps_dir() if dumps_dir().is_dir() else Path.home())
        path, _ = QFileDialog.getOpenFileName(self, window_title("Open dump"), start,
                                              "BIOS images (*.bin *.rom *.img *.cap);;All files (*)")
        if path:
            self.settings.set("last_dir", str(Path(path).parent))
            self.load_dump_file(Path(path))

    def read_chip(self) -> None:
        flashrom = dump.find_flashrom()
        if flashrom is None:
            box = QMessageBox(QMessageBox.Icon.Information, window_title("Read BIOS chip"),
                              "flashrom is not installed in a form that can read the board's own chip.", parent=self)
            box.setTextFormat(Qt.TextFormat.RichText)
            box.setInformativeText(
                "Homebrew's flashrom cannot, because it lacks the <i>internal</i> programmer. Unpack Fedora's flashrom "
                f"into ~/flashrom as the <a href='{MANUAL_URL}'>wiki</a> describes, then try again.")
            box.exec()
            return
        folder = dumps_dir()
        first, second = dump.dump_paths(folder)
        answer = QMessageBox.question(
            self, window_title("Read BIOS chip"),
            "Read the BIOS flash chip?\n\n"
            "flashrom reads the chip twice and writes nothing.\n"
            "The app compares the two reads.\n"
            "It takes about a minute.\n\n"
            f"flashrom: {flashrom.binary}\nThe dump goes to: {first}\n\n"
            "A dump is this board's own firmware with its settings. Keep it to yourself.\n\n"
            "You will be asked for your password.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        folder.mkdir(parents=True, exist_ok=True)
        dialog = ReadDialog(dump.read_command(flashrom, first, second, f"{os.getuid()}:{os.getgid()}"), self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        problem = dump.check_reads(first, second)
        if problem:
            QMessageBox.warning(self, window_title("Read BIOS chip"), problem)
            return
        self.load_dump_file(first)

    def closeEvent(self, event: QCloseEvent) -> None:
        self.settings.set_window_state("geometry", self.saveGeometry())
        self.settings.sync()
        super().closeEvent(event)


class ReadDialog(QDialog):
    """Runs the read command and shows flashrom's output; accepted when it exits with 0."""

    def __init__(self, command: list[str], parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(window_title("Read BIOS chip"))
        self.resize(760, 420)
        self.output = Terminal()
        self.status = QLabel("Reading… (flashrom runs twice)")
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.buttons.rejected.connect(self.reject)
        self.buttons.setEnabled(False)
        lay = QVBoxLayout(self)
        lay.addWidget(self.status)
        lay.addWidget(self.output, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self.buttons)
        lay.addLayout(row)
        self._text = ""
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self._read)
        self.process.finished.connect(self._finished)
        self.process.errorOccurred.connect(self._error)
        self.process.start(command[0], command[1:])

    def _read(self) -> None:
        self._text += bytes(self.process.readAllStandardOutput()).decode("utf-8", "replace")
        self.output.set_text(self._text)

    def _finished(self, code: int, _status) -> None:
        self.buttons.setEnabled(True)
        if code == 0:
            self.status.setText("Done. Both reads finished.")
            self.accept()
        elif code in (126, 127):
            self.status.setText("Not authorized: the password dialog was canceled or refused.")
        else:
            self.status.setText(f"flashrom stopped with exit code {code}. See its output above.")

    def _error(self, _error) -> None:
        self.buttons.setEnabled(True)
        self.status.setText(f"Could not start pkexec: {self.process.errorString()}")

    def reject(self) -> None:
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return                              # never leave flashrom running without its window
        super().reject()
