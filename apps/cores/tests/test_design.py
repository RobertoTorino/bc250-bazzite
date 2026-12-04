# SPDX-License-Identifier: GPL-3.0-or-later
"""Core Unlock in the suite's theme (owner, 04-12-2026: CU Unlock's trial design became the Black theme): the window, the share
window and the round symbols take the theme's colors."""

from __future__ import annotations

import pytest
from PyQt6.QtGui import QColor, QPalette

from cores_bisect import share, theme, widgets


def test_the_window_takes_the_theme(qapp):
    before = qapp.palette(), qapp.styleSheet()
    theme.apply_theme(qapp, theme.HOVER_STYLESHEET)
    palette = qapp.palette()
    qapp.setPalette(before[0])
    qapp.setStyleSheet(before[1])
    assert palette.color(QPalette.ColorRole.Window).name() == theme.THEME.window
    assert palette.color(QPalette.ColorRole.WindowText).name() == theme.THEME.text
    assert theme.THEME.button in theme.surface_style()


def test_share_window_is_black_without_colors(tmp_path):
    share.write_widget(tmp_path / "bc250-core-unlock-results-bc250-1.json", tmp_path)
    qml = (tmp_path / "plasma" / "plasmoids" / share.WIDGET_ID / "contents" / "ui" / "main.qml").read_text()
    assert (share.WINDOW, share.TEXT, share.EDGE) == ("#000000", "#c0c0c0", "#333333")
    assert f'color: "{share.WINDOW}"' in qml
    assert f'color: "{share.TEXT}"' in qml
    assert "PlasmaComponents.Button" not in qml


@pytest.mark.parametrize("name", list(theme.THEMES))
def test_share_window_takes_the_themes_colors(tmp_path, name):
    chosen = theme.THEMES[name]
    share.write_widget(tmp_path / "bc250-core-unlock-results-bc250-1.json", tmp_path, {
        "window": chosen.window, "text": chosen.text, "edge": chosen.edge, "button": chosen.button,
        "button_down": chosen.button_low})
    qml = (tmp_path / "plasma" / "plasmoids" / share.WIDGET_ID / "contents" / "ui" / "main.qml").read_text()
    assert f'color: "{chosen.window}"' in qml and f'color: "{chosen.text}"' in qml
    assert f'color: area.pressed ? "{chosen.button_low}" : "{chosen.button}"' in qml
    assert f'border.color: area.containsMouse ? "{chosen.text}" : "{chosen.edge}"' in qml


def _sign_box(button) -> tuple[int, int, int, int]:
    """Where the sign is lit inside the ring: left, top, right, bottom."""
    image = button.grab().toImage()
    middle = (button.SIZE - 1) / 2
    lit = [(x, y) for x in range(button.SIZE) for y in range(button.SIZE)
           if (x - middle) ** 2 + (y - middle) ** 2 < (middle - 3) ** 2 and image.pixelColor(x, y).lightness() > 90]
    xs, ys = [x for x, _ in lit], [y for _, y in lit]
    return min(xs), min(ys), max(xs), max(ys)


def test_the_symbols_take_the_themes_symbol_colors(qapp):
    """In Black: the window's black, a silver sign and a thin silver ring. Each sign is centered and one size."""
    symbols = [widgets.InfoButton("text"), widgets.RefreshButton(), widgets.ShareButton()]
    assert [s.width() for s in symbols] == [28] * 3                                      # as core's symbols
    fill, sign, ring, _hover = theme.symbol_colours()
    assert (fill, sign, ring) == ("#000000", "#c0c0c0", "#c0c0c0")                       # the default theme, Black
    for symbol in symbols:
        image = symbol.grab().toImage()
        assert image.pixelColor(14, 0).name() != fill                                    # the ring
        assert image.pixelColor(4, 14).name() == fill                                    # inside it
        left, top, right, bottom = _sign_box(symbol)
        assert abs((left + right) - 27) <= 2 and abs((top + bottom) - 27) <= 2         # the sign is centered
        assert 10 <= bottom - top <= 15                                                  # and one size


def test_a_symbol_that_is_off_has_a_gray_sign(qapp):
    share_button = widgets.ShareButton()
    share_button.setEnabled(False)
    image = share_button.grab().toImage()
    assert image.pixelColor(4, 14).name() == theme.symbol_colours()[0]                   # the fill stays
    inside = [image.pixelColor(x, y).lightness() for x in range(6, 28 - 6) for y in range(6, 28 - 6)]
    assert QColor(theme.THEME.window).lightness() < max(inside) <= QColor(theme.muted()).lightness()
