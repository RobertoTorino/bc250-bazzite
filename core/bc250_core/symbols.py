# SPDX-License-Identifier: GPL-3.0-or-later
"""Round symbols for an app's title row, in BC-250 CU Unlock's look (owner, 03-12-2026): a circle in the window's
color, a thin ring (#333333 in a dark theme, the edge's color in a light one), silver under the mouse and with the focus, and a sign in the middle, 28 px.
The emulator managers show their states with them in place of words (owner, 04-12-2026). A state symbol takes one
color while all is well and another otherwise (gaming.py: the blue and the orange). An info symbol opens its text
on a click, as core's InfoButton does. Each sign is drawn to the same square in the ring's center, so a letter and a
drawing are one size and centered alike. The drawings are the portal's glyphs (install, globe, Steam) on the same
64 x 64 grid, and a gamepad of their kind."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPolygonF
from PyQt6.QtWidgets import QToolButton, QWidget

from .theme import muted
from .widgets import InfoButton, current_theme, outline

GRID = 64                       # the drawings' grid, as the portal's glyphs
RING = "#333333"                # the ring on a dark window: CU Unlock's line


def ring(theme) -> str:
    """The ring's color in *theme*. A dark theme's own edge is as dark as its black window, so the ring takes
    CU Unlock's line there. A light theme keeps its edge."""
    return RING if theme.dark else theme.edge


def _line(painter: QPainter, *points: tuple[float, float]) -> None:
    painter.drawPolyline(QPolygonF([QPointF(x, y) for x, y in points]))


def install(painter: QPainter, colour: QColor) -> None:
    """An arrow down into a tray: installed."""
    _line(painter, (32, 8), (32, 40))
    _line(painter, (19, 27), (32, 40), (45, 27))
    _line(painter, (10, 40), (10, 54), (54, 54), (54, 40))


def gamepad(painter: QPainter, colour: QColor) -> None:
    """A gamepad: its body, a cross on the left and two buttons on the right: a controller."""
    painter.drawRoundedRect(QRectF(6, 18, 52, 26), 13, 13)
    _line(painter, (14, 31), (24, 31))
    _line(painter, (19, 26), (19, 36))
    painter.drawPoint(QPointF(42, 28))
    painter.drawPoint(QPointF(48, 34))


def globe(painter: QPainter, colour: QColor) -> None:
    """A globe: an online service (shadNet, RPCN)."""
    pen = painter.pen()
    pen.setWidthF(5)
    painter.setPen(pen)
    painter.drawEllipse(QRectF(12, 12, 40, 40))
    painter.drawEllipse(QRectF(24, 12, 16, 40))
    _line(painter, (12, 32), (52, 32))


def steam(painter: QPainter, colour: QColor) -> None:
    """Steam: a disc with a piston's rod cut out of it, a large ring at its head and a small one at its foot."""
    painter.setBrush(colour)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(QPointF(32, 32), 27, 27)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
    cut = QPen(colour, 4.5)
    cut.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(cut)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(QPointF(41, 25), 9.5, 9.5)          # the head: a ring
    cut.setWidthF(9)
    painter.setPen(cut)
    _line(painter, (33, 33), (21, 41))                      # the rod
    cut.setWidthF(4.5)
    painter.setPen(cut)
    painter.drawEllipse(QPointF(18, 42), 6, 6)              # the foot


Drawing = Callable[[QPainter, QColor], None]


class RoundSymbol(QToolButton):
    """A round symbol of the title row: a thin ring and a sign in the middle, its text as a letter or *drawing*.
    The ring is silver under the mouse and with the focus, the sign gray while the symbol is off."""

    SIZE = 28
    SIGN = 0.5                  # the sign's square, as a part of SIZE

    def __init__(self, tooltip: str = "", drawing: Drawing | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.drawing = drawing
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(self.SIZE, self.SIZE)

    def colour(self) -> str:
        """The sign's color: the theme's text, gray while off."""
        theme = current_theme()
        return theme.text if self.isEnabled() else muted(theme)

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        theme = current_theme()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(outline() if self.hasFocus() or self.underMouse() else ring(theme)), 1))
        painter.setBrush(QColor(theme.window))
        painter.drawEllipse(QRectF(0.5, 0.5, self.SIZE - 1, self.SIZE - 1))
        side = self.SIZE * self.SIGN
        centre = QPointF(self.SIZE / 2, self.SIZE / 2)
        if self.drawing is not None:
            self.draw_drawing(painter, centre, side, QColor(self.colour()))
        else:
            self.draw_letter(painter, centre, side, QColor(self.colour()))

    def draw_drawing(self, painter: QPainter, centre: QPointF, side: float, colour: QColor) -> None:
        """The drawing, from its 64 x 64 grid, scaled to *side* and centered on *center*. Drawn on an image of its
        own first, so a cut (Steam's rod) takes out the sign only, not the circle under it."""
        pixels = max(1, round(side * max(1.0, self.devicePixelRatioF())))
        image = QImage(pixels, pixels, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        sign = QPainter(image)
        sign.setRenderHint(QPainter.RenderHint.Antialiasing)
        sign.scale(pixels / GRID, pixels / GRID)
        pen = QPen(colour, 6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        sign.setPen(pen)
        self.drawing(sign, colour)
        sign.end()
        painter.drawImage(QRectF(centre.x() - side / 2, centre.y() - side / 2, side, side), image)

    def draw_letter(self, painter: QPainter, centre: QPointF, side: float, colour: QColor) -> None:
        """The button's text as a shape, scaled to fit *side* and centered on *center*."""
        font = QFont(self.font())
        font.setWeight(QFont.Weight.ExtraBold)
        path = QPainterPath()
        path.addText(0, 0, font, self.text())
        box = path.boundingRect()
        scale = side / max(box.width(), box.height())
        painter.translate(centre)
        painter.scale(scale, scale)
        painter.translate(-box.center())
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawPath(path)


class StateSymbol(RoundSymbol):
    """A state as a symbol (owner, 04-12-2026: in place of a word such as Steam): the sign in *good* while the
    kind is ok and in *bad* otherwise. The same set_status(), text() and kind as core's StatusText; the tooltip
    gives the state, with *name* before it when the state does not say it."""

    def __init__(self, name: str, drawing: Drawing, good: str, bad: str, parent: QWidget | None = None):
        super().__init__("", drawing, parent)
        self.name, self.good, self.bad = name, good, bad
        self.setCursor(Qt.CursorShape.ArrowCursor)       # it shows, a click does nothing
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.kind, self.state = "", ""
        self.set_status("Unknown", "neutral")

    def set_status(self, text: str, kind: str, tooltip: str = "") -> None:
        self.kind, self.state = kind, text
        first = text if self.name.lower() in text.lower() else f"{self.name}: {text}"
        self.setToolTip("\n".join(t for t in (first, tooltip) if t))
        self.update()

    def text(self) -> str:  # noqa: D102 (StatusText's)
        return self.state

    def colour(self) -> str:
        return self.good if self.kind == "ok" else self.bad


class InfoSymbol(InfoButton):
    """Core's InfoButton as a round symbol: an italic "i" in the ring, 28 px. Its text opens below it in a frame of
    the outline's silver, as BC-250 CU Unlock's."""

    SIZE = RoundSymbol.SIZE
    SIGN = RoundSymbol.SIGN

    def __init__(self, text: str, tooltip: str = "What this does", parent: QWidget | None = None):
        super().__init__(text, tooltip, parent)
        self.drawing = None
        font = QFont("Georgia")                     # the italic serif "i"
        font.setStyleHint(QFont.StyleHint.Serif)
        font.setItalic(True)
        self.setFont(font)

    def restyle(self) -> None:
        """Drawn in paintEvent, in the theme the widgets draw with: no style sheet."""
        self.setStyleSheet("")

    def border(self) -> str:
        return outline()

    colour = RoundSymbol.colour
    paintEvent = RoundSymbol.paintEvent
    draw_letter = RoundSymbol.draw_letter
    draw_drawing = RoundSymbol.draw_drawing
