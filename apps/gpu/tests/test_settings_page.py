# SPDX-License-Identifier: GPL-3.0-or-later
"""The Settings page never shows the user's name: the autostart folder is written with ~ for the home folder."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QSettings

from gpu_governor import settings_page


def test_the_autostart_path_hides_the_home_folder(qapp, tmp_path, monkeypatch):
    home = tmp_path / "home" / "somebody"
    monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
    monkeypatch.setattr(settings_page, "AUTOSTART_FILE", home / ".config" / "autostart" / "x.desktop")
    monkeypatch.setattr(settings_page, "autostart_enabled", lambda: False)
    page = settings_page.SettingsPage(QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat), True)
    assert "~/.config/autostart" in page.autostart_info.text() and "somebody" not in page.autostart_info.text()
    assert settings_page.private(f"cannot write {home}/x") == "cannot write ~/x"
