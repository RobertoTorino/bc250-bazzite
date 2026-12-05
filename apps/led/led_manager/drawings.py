# SPDX-License-Identifier: GPL-3.0-or-later
"""The app's own signs for the title row's round symbols (core's symbols.py), on the same 64 x 64 grid."""

from __future__ import annotations

from math import cos, radians, sin

from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QColor, QPainter, QPolygonF


def light(painter: QPainter, colour: QColor) -> None:
    """A lit LED: a disc with eight rays: what the lights are set to."""
    painter.setBrush(colour)
    painter.drawEllipse(QPointF(32, 32), 9, 9)
    for angle in range(0, 360, 45):
        x, y = cos(radians(angle)), sin(radians(angle))
        painter.drawLine(QPointF(32 + 19 * x, 32 + 19 * y), QPointF(32 + 26 * x, 32 + 26 * y))


def refresh(painter: QPainter, colour: QColor) -> None:
    """A round arrow: read again."""
    painter.drawArc(QRectF(12, 12, 40, 40), 100 * 16, 290 * 16)        # open at the top right
    painter.drawPolyline(QPolygonF([QPointF(30, 2), QPointF(40, 11), QPointF(29, 19)]))
