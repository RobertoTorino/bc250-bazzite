# SPDX-License-Identifier: GPL-3.0-or-later
"""Print: the picture saved, copied and shared."""

from __future__ import annotations

import pytest
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import QApplication, QFileDialog

from bc250_core import picture_dialog, symbols, theme
from bc250_core.picture_dialog import PREVIEW, PictureDialog, phones, share_folder


@pytest.fixture
def made(qapp, tmp_path, monkeypatch):
    """The dialog of a picture, and the commands it ran."""
    monkeypatch.setattr(picture_dialog.shutil, "which", lambda name: f"/usr/bin/{name}")
    picture = QPixmap(1000, 400)
    picture.fill(QColor("#ba68c8"))
    ran = []

    def run(argv):
        ran.append(argv)
        return 0, "abc123 My phone\n" if "--list-available" in argv else ""
    dialog = PictureDialog(picture, "Game: a/b", tmp_path / "share", run_=run)
    yield dialog, ran
    dialog.close()


def test_the_preview_is_scaled_down(made):
    dialog, _ran = made
    assert dialog.layout().itemAt(0).widget().pixmap().width() == PREVIEW.width()
    assert dialog.file_name == "Game a b.png"


def test_save_adds_the_ending(made, tmp_path, monkeypatch):
    dialog, _ran = made
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(tmp_path / "mine"), ""))
    dialog.save_pill.click()
    assert QPixmap(str(tmp_path / "mine.png")).width() == 1000 and dialog.note.text().startswith("Saved as")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(tmp_path / "none/mine.png"), ""))
    dialog.save_pill.click()
    assert dialog.note.text().startswith("Not saved")


def test_copy(made):
    dialog, _ran = made
    dialog.copy_pill.click()
    assert QApplication.clipboard().pixmap().width() == 1000 and dialog.note.text().startswith("Copied")


def test_share(made, monkeypatch):
    dialog, ran = made
    dialog.fill_menu()
    assert [action.text() for action in dialog.menu.actions() if action.text()] == [
        "Send to My phone (KDE Connect)", "Email…", "Show in file manager"]
    path = dialog.folder / dialog.file_name
    dialog.menu.actions()[0].trigger()
    assert ran[-1] == ["kdeconnect-cli", "--share", str(path), "-d", "abc123"] and path.is_file()
    dialog.share("email")
    assert ran[-1] == ["xdg-email", "--subject", "Game: a/b", "--attach", str(path)]
    shown = []
    monkeypatch.setattr(picture_dialog, "show_in_folder", lambda target: shown.append(target) or True)
    dialog.share("files")
    assert shown == [path] and [p.name for p in dialog.folder.iterdir()] == ["Game a b.png"]


def test_share_says_what_failed(made):
    dialog, _ran = made
    dialog.run = lambda _argv: (1, "no route")
    dialog.share("phone", "abc123", "My phone")
    assert dialog.note.text() == "Not sent to My phone: no route"
    dialog.share("email")
    assert dialog.note.text() == "No mail app opened: no route"


def test_no_phone_in_reach(made, monkeypatch):
    dialog, _ran = made
    dialog.run = lambda _argv: (0, "")
    dialog.fill_menu()
    assert not dialog.menu.actions()[0].isEnabled()
    monkeypatch.setattr(picture_dialog.shutil, "which", lambda _name: None)
    assert phones(lambda _argv: (0, "abc123 My phone")) == []


def test_the_share_folder_is_the_apps_cache(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert share_folder("my-app") == tmp_path / "my-app"


def test_the_camera_is_drawn(qapp):
    symbol = symbols.RoundSymbol("Print", symbols.camera)
    assert symbol.width() == 28 and not symbol.grab().isNull()


def test_the_black_theme():
    """CU Unlock's black design for any app (owner, 16-12-2026): its lists and fields are black too."""
    black = theme.BLACK
    assert (black.window, black.base, black.alt, black.menu) == ("#000000", "#050505", "#0c0c0c", "#000000")
    assert (black.text, black.edge, black.outline) == (theme.SILVER_TEXT, theme.RING, theme.SILVER_TEXT)
    assert black not in theme.THEMES.values()           # no choice of the user's
