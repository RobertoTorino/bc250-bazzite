# SPDX-License-Identifier: GPL-3.0-or-later
"""Print: a picture of what an app's window shows, in a preview first, then Save, Copy or Share, as BC-250 Board Test's
Print results (owner, 16-12-2026). Save writes a PNG where the user chooses. Copy puts the picture on the clipboard.
Share is a menu: a phone paired with KDE Connect, an email, or the file manager, whose own Share has the rest of what
KDE offers. Share writes the picture to the app's cache folder first, overwritten each time. The app draws the picture
and opens the dialog from a camera symbol (symbols.camera)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QSize, QStandardPaths, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel, QMenu, QVBoxLayout, QWidget

from .platform import private, show_in_folder
from .widgets import ActionPill, hint_label, same_width

PREVIEW = QSize(720, 560)       # the picture scaled down to fit in this, never up
TIMEOUT_S = 10

# argv -> (exit code, output); tests pass a fake
Run = Callable[[list[str]], tuple[int, str]]


def run(argv: list[str]) -> tuple[int, str]:
    try:
        done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=TIMEOUT_S)
    except (OSError, subprocess.SubprocessError) as error:
        return 1, str(error)
    return done.returncode, (done.stdout + done.stderr).strip()


def phones(run_: Run = run) -> list[tuple[str, str]]:
    """The KDE Connect devices in reach now, as (id, name); none without kdeconnect-cli."""
    if shutil.which("kdeconnect-cli") is None:
        return []
    code, out = run_(["kdeconnect-cli", "--list-available", "--id-name-only"])
    if code != 0:
        return []
    found = [line.strip().partition(" ") for line in out.splitlines()]
    return [(device, name) for device, _space, name in found if device and name]


def share_folder(app_id: str) -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / app_id


class PictureDialog(QDialog):
    """*picture* at a readable size with its pills. *name* is its title and its file's name, *folder* where Share
    writes it (share_folder()). *preview*: the size it fits in here."""

    def __init__(self, picture: QPixmap, name: str, folder: Path, parent: QWidget | None = None, run_: Run = run,
                 preview: QSize = PREVIEW):
        super().__init__(parent)
        self.setWindowTitle("Print")
        self.picture, self.name, self.folder, self.run = picture, name, folder, run_
        self.file_name = (re.sub(r'[\\/:*?"<>|\x00-\x1f\s]+', " ", name).strip(" .") or "picture") + ".png"
        layout = QVBoxLayout(self)
        shown = QLabel()
        shown.setAlignment(Qt.AlignmentFlag.AlignCenter)
        fits = picture.width() <= preview.width() and picture.height() <= preview.height()
        shown.setPixmap(picture if fits else picture.scaled(
            preview, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        layout.addWidget(shown, 1)
        row = QHBoxLayout()
        self.save_pill = ActionPill("Save", "As a picture", "Save the picture as a PNG where you choose")
        self.copy_pill = ActionPill("Copy", "To paste it", "Put the picture on the clipboard, to paste it in a chat")
        self.share_pill = ActionPill("Share", "Phone or email",
                                     "Send it to your phone, email it, or share it from the file manager")
        self.save_pill.clicked.connect(self.save)
        self.copy_pill.clicked.connect(self.copy)
        self.menu = QMenu(self)
        self.menu.aboutToShow.connect(self.fill_menu)
        self.menu.triggered.connect(lambda action: self.share(*action.data()))
        self.share_pill.setMenu(self.menu)
        pills = [self.save_pill, self.copy_pill, self.share_pill]
        same_width(pills)
        for pill in pills:
            row.addWidget(pill)
        self.note = hint_label("")              # what Save, Copy or Share did
        row.addWidget(self.note, 1)
        layout.addLayout(row)

    def save(self) -> None:
        pictures = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
        target, _filter = QFileDialog.getSaveFileName(self, "Save the picture", str(Path(pictures) / self.file_name),
                                                      "PNG picture (*.png)")
        if not target:
            return
        if not target.lower().endswith(".png"):
            target += ".png"
        saved = self.picture.save(target, "PNG")
        self.note.setText(f"Saved as {private(target)}" if saved else f"Not saved: {private(target)}")

    def copy(self) -> None:
        QApplication.clipboard().setPixmap(self.picture)
        self.note.setText("Copied. Paste it where you want to share it.")

    def fill_menu(self) -> None:
        """The menu, read again each time it opens: a phone may have come in reach since."""
        self.menu.clear()
        found = phones(self.run)
        for device, name in found:
            self.menu.addAction(f"Send to {name} (KDE Connect)").setData(("phone", device, name))
        if not found:
            self.menu.addAction("No phone in reach (KDE Connect)").setEnabled(False)
        self.menu.addAction("Email…").setData(("email",))
        self.menu.addSeparator()
        self.menu.addAction("Show in file manager").setData(("files",))

    def share(self, how: str, device: str = "", name: str = "") -> None:
        """Share the picture *how*: "phone", "email" or "files". The note says what came of it."""
        path = self.folder / self.file_name
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            for old in self.folder.glob("*.png"):       # the picture shared before this one
                old.unlink()
        except OSError as error:
            self.note.setText(f"Not shared: {private(error.strerror or str(error))}")
            return
        if not self.picture.save(str(path), "PNG"):
            self.note.setText(f"Not shared. {private(path)} could not be written.")
        elif how == "phone":
            code, out = self.run(["kdeconnect-cli", "--share", str(path), "-d", device])
            self.note.setText(f"Sent to {name}." if code == 0 else f"Not sent to {name}: {private(out or str(code))}")
        elif how == "email":
            code, out = self.run(["xdg-email", "--subject", self.name, "--attach", str(path)])
            self.note.setText("Your mail app opens with the picture." if code == 0 else
                              f"No mail app opened: {private(out or str(code))}")
        else:
            self.note.setText("The file manager shows the picture." if show_in_folder(path) else
                              f"The file manager did not open. The picture is {private(path)}")
