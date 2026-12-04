# SPDX-License-Identifier: GPL-3.0-or-later
"""Board Test's own surfaces in the theme Black (owner, 04-12-2026): the theme's field, text and edge in place of the
fixed dark blue-gray."""

from __future__ import annotations

from bc250_core import theme
from board_test import look, overlay, widgets


def test_black_gives_the_panels_its_own_colors(qapp):
    black = theme.THEMES["black"]
    assert theme.THEME is black and look.OWN                               # the default
    assert (look.PANEL, look.PANEL_TEXT, look.PANEL_EDGE) == (black.base, black.text, black.edge)
    assert (look.VIEW, look.VIEW_TEXT, look.DIALOG) == (black.base, black.text, black.window)
    assert (look.BRIGHT, look.TRACK, look.CARD_EDGE) == (black.text, black.edge, black.edge)
    sheet = widgets.Terminal().styleSheet()
    assert f"background:{black.base}" in sheet and f"color:{black.text}" in sheet and black.edge in sheet
    assert widgets.LINE_COLORS["header"] == black.text


def test_the_in_game_overlay_is_black_with_a_silver_border():
    assert overlay.BACKGROUND.name() == "#000000" and overlay.BACKGROUND.alpha() == 208
    assert overlay.EDGE == overlay.VALUE == "#c0c0c0"
    assert overlay.ACCENT == "#ce93d8"                                     # the frame rate keeps its tint


def test_another_theme_keeps_the_fixed_colors():
    assert look.own("#000000", "#111418") == "#000000"
    look_own = look.OWN
    try:
        look.OWN = False
        assert look.own("#000000", "#111418") == "#111418"
    finally:
        look.OWN = look_own
