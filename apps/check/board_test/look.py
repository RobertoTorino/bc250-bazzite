# SPDX-License-Identifier: GPL-3.0-or-later
"""Board Test's own surfaces. The output panel, the result views, the score window and the in-game overlay have a
fixed dark blue-gray in every theme, so their colored lines read on a light theme too. A theme with colors of its
own for the round symbols gives them its own field, text and edge instead: Black (owner, 04-12-2026: Board Test
black and silver too)."""

from __future__ import annotations

from bc250_core.theme import THEME

OWN = bool(THEME.symbol)                # the theme has its own colors for these surfaces


def own(themed: str, fixed: str) -> str:
    return themed if OWN else fixed


PANEL, PANEL_TEXT, PANEL_EDGE = own(THEME.base, "#111418"), own(THEME.text, "#d0d0d0"), own(THEME.edge, "#2a2f37")
VIEW, VIEW_TEXT = own(THEME.base, "#1e1f24"), own(THEME.text, "#e6e6e6")    # the findings and a run's results
DIALOG = own(THEME.window, "#14161c")   # the score window
BRIGHT = own(THEME.text, "#ffffff")     # a header line of the output, the score's number
TRACK = own(THEME.edge, "#2a2d36")      # the empty part of the score's ring and bars
CARD_EDGE = own(THEME.edge, "#3a3f4a")  # the frame of a card and a chip
OVERLAY = own(THEME.window, "#111418")  # the in-game overlay's background, mostly opaque
OVERLAY_EDGE = own(THEME.text, "#ce93d8")       # its thin border: the suite's purple text tint, silver in Black
OVERLAY_VALUE = own(THEME.text, "#e6e6e6")
