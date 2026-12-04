# SPDX-License-Identifier: GPL-3.0-or-later
"""The overlay: a frameless, see-through window with rounded corners and a thin border that stays on top. Drag it
with the left mouse button. The right button opens a menu with rows, background, always on top and quit. The window
remembers its position and choices."""

from __future__ import annotations

from collections import deque
from dataclasses import replace

from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import QAction, QActionGroup, QColor, QContextMenuEvent, QMouseEvent, QPainter, QPaintEvent, QPen
from PyQt6.QtWidgets import QGridLayout, QLabel, QMenu, QWidget

from bc250_core.sensors import Rail, Reading, Sensors
from bc250_core.settings import SettingsStore, restore_geometry, save_geometry
from bc250_core.theme import ACCENT, ORANGE, RED, THEME, header_font

from . import APP_NAME, INFO

INTERVAL_MS = 1000
# The GPU load is a snapshot: the governor counts a busy flag over 16 ms, about one frame. A reading between two
# frames is 0 % while the GPU works (27-11-2026: 2 % of the readings under a constant full load). So the overlay
# samples it more often and shows the average of the last second.
GPU_SAMPLE_MS = 200
GPU_SAMPLES = 5
RADIUS = 10
DASH = "—"
DOT = " · "
WARM, HOT = 80, 90                       # °C: a temperature turns orange, then red
# The window's own colors: a dark blue-gray with white values and a border in the accent. A theme with colors of its
# own for the round symbols has its window, text and silver border here too: Black (owner, 04-12-2026).
BACKGROUND = THEME.window if THEME.symbol else "#12121a"
VALUE, CAPTION = (THEME.text, THEME.text) if THEME.symbol else ("white", "#b8b8c8")
EDGE = THEME.text if THEME.symbol else ACCENT
BACKGROUNDS = {"Solid": 95, "Light see-through": 75, "See-through": 55, "Very see-through": 35}   # % opacity
ROWS = (("cpu", "CPU"), ("gpu", "GPU"), ("chip", "Chip power"), ("governor", "Governor"), ("gpu_volt", "GPU volt"), ("cpu_rail", "CPU rail"),
        ("gpu_rail", "GPU rail"), ("vin", "12 V input"), ("vram", "VRAM"), ("ram", "RAM"), ("refresh", "Screen"), ("fan", "Fan"),
        ("cpu_temp", "CPU temp"), ("gpu_temp", "GPU temp"), ("vrm_temp", "VRM temp"), ("cpu_vrm_temp", "CPU VRM temp"),
        ("gpu_vrm_temp", "GPU VRM temp"), ("nvme_temp", "NVMe temp"), ("net", "Network"), ("disk", "Disk"))
RAIL_ROWS = ("cpu_rail", "gpu_rail", "vin", "cpu_vrm_temp", "gpu_vrm_temp")       # the rows the bc250_vrm module fills
WIDEST = "↓ 100.0 MB/s · ↑ 100.0 MB/s"     # the longest value a row shows, for a steady width
Screen = tuple[int, int, float, float]     # the screen the window is on: width, height (pixels), refresh (Hz), scale


class OverlaySettings(SettingsStore):
    DEFAULTS = {"background": 75, "on_top": True, "hidden_rows": ""}       # hidden_rows: comma-separated keys


def _temp(value: float | None) -> tuple[str, str]:
    if value is None:
        return DASH, ""
    colour = RED if value >= HOT else ORANGE if value >= WARM else ""
    return f"{value:.0f} °C", colour


def _gb(pair: tuple[int, int] | None) -> str:
    return f"{pair[0] / 1e9:.1f} / {pair[1] / 1e9:.1f} GB" if pair else DASH


def _rate(value: float) -> str:
    for unit, size in (("MB/s", 1e6), ("KB/s", 1e3)):
        if value >= size:
            return f"{value / size:.1f} {unit}"
    return f"{value:.0f} B/s"


def _join(*parts: str | None) -> str:
    return DOT.join(p for p in parts if p) or DASH


def _rail(rail: Rail | None) -> str:
    if rail is None:
        return DASH
    return _join(f"{rail.mv} mV" if rail.mv is not None else None,
                 f"{rail.amps:.1f} A" if rail.amps is not None else None,
                 f"{rail.watts:.0f} W" if rail.watts is not None else None)


def _screen(screen: Screen | None) -> str:
    if screen is None:
        return DASH
    width, height, hz, scale = screen
    return _join(f"{width} × {height}", f"{scale * 100:.0f} %", f"{hz:.0f} Hz" if hz > 0 else None)


def format_reading(reading: Reading, screen: Screen | None) -> dict[str, tuple[str, str]]:
    """Row key -> (text, color; "" = the normal text color)."""
    r = reading
    return {
        "cpu": (_join(f"{r.cpu_load:.0f} %" if r.cpu_load is not None else None,
                      f"{r.cpu_mhz} MHz" if r.cpu_mhz else None), ""),
        "gpu": (_join(f"{r.gpu_load:.0f} %" if r.gpu_load is not None else None,
                      f"{r.gpu_mhz} MHz" if r.gpu_mhz else None,
                      f"{r.gpu_rail.watts:.0f} W" if r.gpu_rail and r.gpu_rail.watts is not None else None), ""),
        # The GPU driver's own power value is the whole chip's (its label is PPT): CPU, GPU and the rest together.
        "chip": (f"{r.chip_watts:.0f} W" if r.chip_watts is not None else DASH, ""),
        "governor": (f"{r.governor[0]}–{r.governor[1]} MHz" if r.governor else DASH, ""),
        "gpu_volt": (f"{r.gpu_mv} mV" if r.gpu_mv else DASH, ""),
        "cpu_rail": (_rail(r.cpu_rail), ""),
        "gpu_rail": (_rail(r.gpu_rail), ""),
        "vin": (f"{r.vin_mv / 1000:.2f} V" if r.vin_mv else DASH, ""),
        "vram": (_gb(r.vram), ""),
        "ram": (_gb(r.ram), ""),
        "refresh": (_screen(screen), ""),          # the key from when the row showed the refresh rate alone
        "fan": (f"{r.fan.rpm} RPM" if r.fan else DASH, ""),
        "cpu_temp": _temp(r.cpu_temp),
        "gpu_temp": _temp(r.gpu_temp),
        "vrm_temp": _temp(r.vrm_temp),
        "cpu_vrm_temp": _temp(r.cpu_rail.temp if r.cpu_rail else None),
        "gpu_vrm_temp": _temp(r.gpu_rail.temp if r.gpu_rail else None),
        "nvme_temp": _temp(r.nvme_temp),
        "net": (f"↓ {_rate(r.net[0])}{DOT}↑ {_rate(r.net[1])}" if r.net else DASH, ""),
        "disk": (f"R {_rate(r.disk[0])}{DOT}W {_rate(r.disk[1])}" if r.disk else DASH, ""),
    }


class OverlayWindow(QWidget):
    def __init__(self, sensors: Sensors | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(APP_NAME)
        self.sensors = sensors or Sensors()
        self.settings = OverlaySettings(INFO, self)
        self._drag_offset = None                # manual drag when the platform cannot move the window itself
        self._apply_flags()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        grid = QGridLayout(self)
        grid.setContentsMargins(14, 10, 14, 10)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(3)
        self._font = header_font()
        self.captions: dict[str, QLabel] = {}
        self.values: dict[str, QLabel] = {}
        for row, (key, caption) in enumerate(ROWS):
            name = QLabel(caption)
            name.setStyleSheet(f"{self._font} color:{CAPTION}; font-size:12px; font-weight:600;")
            value = QLabel(DASH)
            value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            # Wide enough for the longest value, so the window does not change size every second.
            value.setMinimumWidth(value.fontMetrics().horizontalAdvance(WIDEST) + 12)
            grid.addWidget(name, row, 0)
            grid.addWidget(value, row, 1)
            self.captions[key], self.values[key] = name, value
        self._apply_rows()

        self._save_timer = QTimer(self, singleShot=True, interval=500)
        self._save_timer.timeout.connect(lambda: save_geometry(self, self.settings.qsettings))
        self.timer = QTimer(self, interval=INTERVAL_MS)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.gpu_samples: deque[float] = deque(maxlen=GPU_SAMPLES)
        self.gpu_timer = QTimer(self, interval=GPU_SAMPLE_MS)
        self.gpu_timer.timeout.connect(self.sample_gpu)
        self.gpu_timer.start()

        restore_geometry(self, self.settings.qsettings)
        self.refresh()

    # ----------------------------------------------------------------- values
    def screen_mode(self) -> Screen | None:
        """The screen the window is on: its resolution in pixels (its size times the scale), refresh rate and
        scale, as Qt reports them."""
        screen = self.screen()
        if screen is None:
            return None
        scale, size = screen.devicePixelRatio(), screen.geometry().size()
        return round(size.width() * scale), round(size.height() * scale), screen.refreshRate(), scale

    def sample_gpu(self) -> None:
        """One more GPU load snapshot for the average; without a reading the samples go."""
        load = self.sensors.gpu_load()
        if load is None:
            self.gpu_samples.clear()
        else:
            self.gpu_samples.append(load)

    def refresh(self) -> None:
        reading = self.sensors.read()
        if reading.gpu_load is not None and self.gpu_samples:
            reading = replace(reading, gpu_load=sum(self.gpu_samples) / len(self.gpu_samples))
        for key, (text, colour) in format_reading(reading, self.screen_mode()).items():
            label = self.values[key]
            label.setText(text)
            label.setStyleSheet(f"{self._font} color:{colour or VALUE}; font-size:12px; font-weight:700;")
        self.values["fan"].setToolTip("\n".join(f"{f.label}: {f.rpm} RPM" for f in reading.fans) or "No fan reports a speed.")
        if reading.gpu_load is None:
            self.values["gpu"].setToolTip("No GPU load. The BC-250 reports one only when the GPU governor's "
                                          "fix-metrics is on (GPU Manager, GPU Usage).")
        else:
            self.values["gpu"].setToolTip("")
        for key in RAIL_ROWS:
            self.values[key].setToolTip("" if reading.cpu_rail or reading.gpu_rail else
                                        "No reading. Turn on VRM Sensors in BC-250 Quickfix. It loads the "
                                        "bc250_vrm kernel module.")

    # ------------------------------------------------------------------- rows
    def hidden_rows(self) -> set[str]:
        return {k for k in self.settings.get("hidden_rows").split(",") if k}

    def set_row_visible(self, key: str, visible: bool) -> None:
        hidden = self.hidden_rows()
        hidden.discard(key) if visible else hidden.add(key)
        if len(hidden) >= len(ROWS):
            return                              # keep at least one row, or there is nothing left to right-click
        self.settings.set("hidden_rows", ",".join(k for k, _ in ROWS if k in hidden))
        self._apply_rows()

    def _apply_rows(self) -> None:
        hidden = self.hidden_rows()
        for key, _ in ROWS:
            self.captions[key].setVisible(key not in hidden)
            self.values[key].setVisible(key not in hidden)
        self.adjustSize()                       # shrink or grow with the rows that are shown

    # ------------------------------------------------------------- look, feel
    def _apply_flags(self) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.settings.get("on_top"):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        background = QColor(BACKGROUND)
        background.setAlphaF(self.settings.get("background") / 100)
        painter.setBrush(background)
        painter.setPen(QPen(QColor(EDGE), 1))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), RADIUS, RADIUS)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.windowHandle()
            if handle is None or not handle.startSystemMove():
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def moveEvent(self, event) -> None:  # noqa: N802
        self._save_timer.start()
        super().moveEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        save_geometry(self, self.settings.qsettings)
        super().closeEvent(event)

    # ------------------------------------------------------------------- menu
    def build_menu(self) -> QMenu:
        menu = QMenu(self)
        rows = menu.addMenu("Rows")
        hidden = self.hidden_rows()
        for key, caption in ROWS:
            action = QAction(caption, rows, checkable=True)
            action.setChecked(key not in hidden)
            action.toggled.connect(lambda on, k=key: self.set_row_visible(k, on))
            rows.addAction(action)
        background = menu.addMenu("Background")
        group = QActionGroup(background)
        for name, opacity in BACKGROUNDS.items():
            action = QAction(name, background, checkable=True)
            action.setChecked(self.settings.get("background") == opacity)
            action.triggered.connect(lambda _=False, o=opacity: self.set_background(o))
            group.addAction(action)
            background.addAction(action)
        on_top = QAction("Always on top", menu, checkable=True)
        on_top.setChecked(self.settings.get("on_top"))
        on_top.toggled.connect(self.set_on_top)
        menu.addAction(on_top)
        menu.addSeparator()
        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(self.close)
        menu.addAction(quit_action)
        return menu

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:  # noqa: N802
        self.build_menu().exec(event.globalPos())

    def set_background(self, opacity: int) -> None:
        self.settings.set("background", opacity)
        self.update()

    def set_on_top(self, on: bool) -> None:
        self.settings.set("on_top", on)
        visible = self.isVisible()
        self._apply_flags()             # changing the flags hides the window; show it again where it was
        if visible:
            self.show()
