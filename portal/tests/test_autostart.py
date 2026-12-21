# SPDX-License-Identifier: GPL-3.0-or-later
"""Start at login: the XDG autostart entry and its pill on the Settings page."""

from __future__ import annotations

from bc250_portal import APP_ID, autostart

from test_bigpicture import made, start  # noqa: F401 (the fixture)


def test_on_and_off(tmp_path):
    config, home = tmp_path / "config", tmp_path / "home"
    assert not autostart.enabled(config)
    autostart.set_enabled(True, config, home)
    entry = config / "autostart" / f"{APP_ID}.desktop"
    assert autostart.enabled(config)
    assert f"Exec={home}/.local/bin/{APP_ID} {autostart.LOGIN}" in entry.read_text().splitlines()
    autostart.set_enabled(False, config, home)
    assert not entry.exists()
    autostart.set_enabled(False, config, home)


def test_an_earlier_portals_entry_gets_the_login_argument(tmp_path):
    config, home = tmp_path / "config", tmp_path / "home"
    autostart.refresh(config, home)                     # no entry: none is made
    assert not autostart.enabled(config)
    autostart.set_enabled(True, config, home)
    entry = autostart.entry_path(config)
    new = entry.read_text()
    entry.write_text(new.replace(f" {autostart.LOGIN}", "") + "Hidden=true\n")
    autostart.refresh(config, home)
    assert entry.read_text() == new + "Hidden=true\n"   # off stays off
    entry.write_text(new.replace("Exec=", "Exec=env A=1 "))
    autostart.refresh(config, home)
    assert "Exec=env A=1 " in entry.read_text()         # the user's own line stays


def test_an_entry_the_desktop_hid_is_off(tmp_path):
    """The desktop's own autostart settings may keep the file and mark it Hidden=true, as Steam's entry is."""
    config = tmp_path / "config"
    autostart.set_enabled(True, config, tmp_path / "home")
    entry = autostart.entry_path(config)
    entry.write_text(entry.read_text() + "Hidden=true\n")
    assert not autostart.enabled(config)
    autostart.set_enabled(True, config, tmp_path / "home")
    assert autostart.enabled(config)


def test_the_pill_writes_and_removes_the_entry(made, home):
    entry = home / ".config" / "autostart" / f"{APP_ID}.desktop"
    window, _ = made()
    start(window)
    assert not window.login_box.isChecked() and window.login_box.value.text() == "No"
    window.login_box.click()
    assert window.login_box.value.text() == "Yes" and autostart.enabled()
    assert f"Exec={home}/.local/bin/{APP_ID} {autostart.LOGIN}" in entry.read_text().splitlines()
    window.login_box.click()
    assert not entry.exists()
    autostart.set_enabled(True)
    again, _ = made()
    assert again.login_box.isChecked()                  # read from the entry when the portal opens
