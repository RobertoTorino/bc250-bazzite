# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the title with the round symbols at its right end (the state, read again and the info symbol with
the version), the port and the pills on the row under it, then a row per light of the board from left to right: a
dot in the light's color, lit when the light is on now, its name, what it shows and what that does now. A light
that can be set has a list to pick from. Custom in that list opens a box to check for each condition the LED has.
What changes the LEDs runs helper.py as root through polkit (pkexec)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QVBoxLayout, QWidget,
)

from bc250_core import SUITE_MANUAL_URL, window_title
from bc250_core.settings import SettingsStore
from bc250_core.symbols import InfoSymbol, RoundSymbol, StateSymbol
from bc250_core.theme import GREEN, GREY, ORANGE
from bc250_core.widgets import ActionPill, AppHeader, MetricBox, hint_label, same_width

from . import APP_NAME, INFO, __version__, drawings, helper, privileged
from . import leds as leds_
from . import lights
from .leds import Led

MANUAL_URL = f"{SUITE_MANUAL_URL}apps/led/"
ABOUT = (f"<b>{APP_NAME}</b><br>Version {__version__}<br><br>It sets what the LEDs of the Ethernet port show."
         "<br><br><b>What it changes.</b> The network chip's setting for each LED, after you give your password. "
         "The chip forgets it at a restart, so a system service sets the LEDs again at each start-up. Restore sets "
         "the LEDs back to what they showed at the first read and removes the service."
         f"<br><br><a href='{MANUAL_URL}'>{APP_NAME} in the wiki</a>")
HINT = "A dot shows whether an LED is on now. Custom lets you pick the link speeds yourself."
ROW_MAX = 5                             # boxes and pills on one row under the title, as core's card
CUSTOM = "Custom"
FIRST_READ = "leds/first_read"          # what each LED showed when the app first read it, as JSON


class LedSettings(SettingsStore):
    DEFAULTS: dict = {FIRST_READ: "{}"}


class MainWindow(QMainWindow):
    def __init__(self, leds: Path = leds_.LEDS, net: Path = Path("/sys/class/net"),
                 runner: Callable[[list[str]], str] = privileged.run, paths: helper.Paths | None = None,
                 bc250: bool | None = None) -> None:
        """*leds* and *net*: the kernel's folders; *runner*: runs the helper as root, *paths*: where the service
        is, and *bc250*: whether this is a BC-250 (None: ask the board), for tests."""
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.leds_folder, self.net_folder, self.runner = leds, net, runner
        self.paths = paths or helper.paths_from_env()
        self.bc250 = lights.is_bc250() if bc250 is None else bc250
        self.settings = LedSettings(INFO, self)
        self.leds: list[Led] = []
        self.rows: list[tuple[lights.Light, Led | None]] = []
        self.boxes: dict[str, dict[str, QCheckBox]] = {}      # LED name -> condition -> its box, under Custom
        self.lists: dict[str, QComboBox] = {}                 # LED name -> what it shows, by name
        self.dots: list[QLabel] = []                          # a row's dot, its text and its Custom boxes
        self.texts: list[QLabel] = []
        self.customs: list[QWidget | None] = []

        # The title alone, then the round symbols at its right end: the version is behind the info symbol.
        self.header = AppHeader(APP_NAME)
        self.state = StateSymbol("The LEDs", drawings.light, GREEN, ORANGE)
        self.refresh_button = RoundSymbol("Read the LEDs again", drawings.refresh)
        self.refresh_button.clicked.connect(lambda: self.refresh())
        self.info = InfoSymbol(ABOUT, "The version, what the app changes and the wiki")
        for symbol in (self.state, self.refresh_button, self.info):
            self.header.add_action(symbol)
        for symbol in (self.refresh_button, self.info):         # the focus stays off them when the window opens:
            symbol.setFocusPolicy(Qt.FocusPolicy.ClickFocus)    # a symbol with the focus has a silver ring

        self.port_box, self.count_box = MetricBox("Port"), MetricBox("Can be set")
        self.read_button = ActionPill("Read", "The LEDs' settings",
                                      "Read what each LED shows now. You will be asked for your password")
        self.apply_button = ActionPill("Apply", "The settings below",
                                       "Set the LEDs as picked below. You will be asked for your password")
        self.restore_button = ActionPill("Restore", "As first read",
                                         "Set the LEDs back to what they showed at the first read")
        self.read_button.clicked.connect(self.on_read)
        self.apply_button.clicked.connect(self.on_apply)
        self.restore_button.clicked.connect(self.on_restore)
        places = [self.port_box, self.count_box, self.read_button, self.apply_button, self.restore_button]
        for place in places:
            self.header.add_second(place)
        self.header.second_row.addStretch(1)
        same_width(places)

        contents = QWidget()
        self.page = QVBoxLayout(contents)
        self.page.addLayout(self.header)
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(18)
        self.grid.setVerticalSpacing(10)
        self.grid.setColumnStretch(3, 1)
        self.page.addLayout(self.grid)
        self.page.addWidget(hint_label(HINT))
        self.page.addStretch(1)
        self.setCentralWidget(contents)
        self.resize(self.card_width(places[0].minimumWidth()), 420)
        self.refresh()

    def card_width(self, place: int) -> int:
        """The window's width with five places of *place* pixels, as core's card."""
        margins, gap = self.page.contentsMargins(), self.header.second_row.spacing()
        return margins.left() + margins.right() + ROW_MAX * place + (ROW_MAX - 1) * gap

    # --- State ------------------------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads the LEDs and builds a row for each light. The refresh symbol calls it."""
        self.leds = leds_.find(self.leds_folder)
        first = self.first_read()
        new = {led.name: sorted(led.shown) for led in self.leds if led.read and led.name not in first}
        if new:
            self.settings.set(FIRST_READ, json.dumps({**first, **new}, sort_keys=True))
        while self.grid.count():
            self.grid.takeAt(0).widget().deleteLater()
        self.rows = lights.rows(self.leds, self.bc250)
        self.boxes, self.lists, self.dots, self.texts, self.customs = {}, {}, [], [], []
        for row, (light, led) in enumerate(self.rows):
            dot, name, text = QLabel("\u25cf"), QLabel(f"<b>{light.name}</b>"), QLabel()
            text.setStyleSheet("color:palette(placeholder-text);")
            self.dots.append(dot)
            self.texts.append(text)
            self.grid.addWidget(dot, 2 * row, 0)
            self.grid.addWidget(name, 2 * row, 1)
            self.grid.addWidget(text, 2 * row, 3)
            if led is None:                             # a light that cannot be set: what it shows, as text
                self.grid.addWidget(QLabel(light.shows), 2 * row, 2)
                self.customs.append(None)
                continue
            name.setToolTip(f"LED {led.number} of {led.interface}: {led.name}")
            choice = QComboBox()
            for entry, conditions in lights.choices(led.offered) if led.read else ():
                choice.addItem(entry, conditions)
            choice.addItem(CUSTOM if led.read else "Not read yet", None)
            named = [index for index in range(choice.count()) if choice.itemData(index) == led.shown]
            choice.setCurrentIndex(named[0] if named else choice.count() - 1)
            choice.setEnabled(led.read)
            self.lists[led.name] = choice
            self.grid.addWidget(choice, 2 * row, 2)
            custom = QWidget()                          # the row under it: a box per condition, for Custom
            boxes = QHBoxLayout(custom)
            boxes.setContentsMargins(0, 0, 0, 0)
            boxes.setSpacing(18)
            self.boxes[led.name] = {}
            for condition in led.offered:
                box = QCheckBox(leds_.label(condition))
                box.setChecked(condition in led.shown)
                box.toggled.connect(lambda _on: self._update())
                self.boxes[led.name][condition] = box
                boxes.addWidget(box)
            boxes.addStretch(1)
            self.customs.append(custom)
            self.grid.addWidget(custom, 2 * row + 1, 2, 1, 2)
            choice.currentIndexChanged.connect(lambda _index, led=led: self._chose(led))
        self._update()

    def _chose(self, led: Led) -> None:
        """A setting picked by name: the boxes under Custom follow it, so Custom starts from it."""
        conditions = self.lists[led.name].currentData()
        if conditions is not None:
            for condition, box in self.boxes[led.name].items():
                box.blockSignals(True)
                box.setChecked(condition in conditions)
                box.blockSignals(False)
        self._update()

    def first_read(self) -> dict[str, list[str]]:
        """What each LED showed when the app first read it, by the LED's name."""
        try:
            data = json.loads(self.settings.get(FIRST_READ))
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}

    def kept(self) -> bool:
        """Whether the service that sets the LEDs at start-up is installed."""
        return self.paths.unit.is_file()

    def restorable(self) -> list[Led]:
        """The LEDs Restore sets: with the service installed every LED that was read, else the ones that show
        something else than at the first read."""
        first = self.first_read()
        known = [led for led in self.leds if led.read and led.name in first]
        return known if self.kept() else [led for led in known if set(first[led.name]) != led.shown]

    def chosen(self, led: Led) -> frozenset[str]:
        """The conditions picked in the LED's row: by name, or the checked boxes under Custom."""
        picked = self.lists[led.name].currentData() if led.name in self.lists else None
        if picked is not None:
            return picked
        return frozenset(c for c, box in self.boxes.get(led.name, {}).items() if box.isChecked())

    def changed(self) -> list[Led]:
        """The read LEDs whose row differs from what they show."""
        return [led for led in self.leds if led.read and self.chosen(led) != led.shown]

    def lit(self, link: str) -> list[tuple[bool, str]]:
        """Per row: whether the light is on now with what is picked, and that in words. Two colors of one light
        that are both on leave it dark."""
        found = []
        for light, led in self.rows:
            if led is None:
                found.append((True, lights.FIXED))
            elif not led.read:
                found.append((False, ""))
            else:
                found.append(lights.now(self.chosen(led), link))
        by_led = {light.led: row for row, (light, led) in enumerate(self.rows) if led is not None}
        for row, (light, led) in enumerate(self.rows):
            other = by_led.get(light.pair) if led is not None and light.pair else None
            if other is not None and found[row][0] and found[other][0] and row < other:
                found[row] = found[other] = (False, "Off now: both colors of this LED are on")
        return found

    def _update(self) -> None:
        """The boxes, the state symbol, each row's dot and text and which pills are on."""
        found, unread = self.leds, [led for led in self.leds if not led.read]
        interfaces = sorted({led.interface for led in found})
        link = leds_.link(interfaces[0], self.net_folder) if interfaces else "\u2014"
        self.port_box.set_value(link, ", ".join(interfaces) or "No network port with LEDs was found.")
        self.port_box.set_colour(GREEN if interfaces and link != "No link" else GREY)
        self.count_box.set_value(f"{len(found)} of {len(self.rows)}" if self.rows else "None",
                                 "The LEDs that can be set, of the LEDs shown. They are the network chip's.")
        self.count_box.set_colour(GREEN if found else GREY)
        for row, ((light, led), (lit, text)) in enumerate(zip(self.rows, self.lit(link))):
            self.texts[row].setText(text)
            self.dots[row].setStyleSheet(f"color:{light.colour if lit else GREY}; font-size:18px;")
            if led is not None:
                self.dots[row].setToolTip("On now" if lit else "Off now")
                self.customs[row].setVisible(led.read and self.lists[led.name].currentData() is None)
        changed = self.changed()
        if not found:
            self.state.set_status("No LEDs that can be set", "neutral",
                                  "The kernel shows no LED of a network port on this board.")
        elif changed:
            self.state.set_status("Changed", "warn", "Apply sets the LEDs as picked.")
        elif unread:
            self.state.set_status("Not read", "warn", "Read shows what each LED is set to.")
        else:
            self.state.set_status("Applied", "ok", "A system service sets the LEDs again at each start-up."
                                  if self.kept() else "")
        self.read_button.setEnabled(bool(unread))
        self.apply_button.setEnabled(bool(changed))        # what is applied already cannot be applied again
        self.apply_button.set_colour(ORANGE if changed else GREY)
        self.restore_button.setEnabled(bool(self.restorable()))

    # --- Actions ----------------------------------------------------------------------------------------------

    def _ask(self, title: str, text: str) -> bool:
        answer = QMessageBox.question(self, window_title(title), text)
        return answer == QMessageBox.StandardButton.Yes

    def _run(self, title: str, args: list[str]) -> None:
        """Runs the helper as root, says what went wrong and reads the LEDs again."""
        problem = self.runner(args)
        if problem:
            QMessageBox.warning(self, window_title(title), problem)
        self.refresh()

    def _name(self, led: Led) -> str:
        return next(light.name for light, own in self.rows if own is not None and own.name == led.name)

    def on_read(self) -> None:
        self._run("Read", ["read"])

    def _set(self, action: str, question: str, after: str, wanted: dict[str, frozenset[str] | set[str]]) -> None:
        by_name = {led.name: led for led in self.leds}
        lines = [f"{self._name(by_name[name])}: {leds_.describe(conditions)}." for name, conditions in wanted.items()]
        if self._ask(action.capitalize(), f"{question}\n\n" + "\n".join(lines) + f"\n{after}\n"
                     "You will be asked for your password."):
            self._run(action.capitalize(),
                      [action, *(f"{name}={','.join(sorted(c))}" for name, c in wanted.items())])

    def on_apply(self) -> None:
        changed = self.changed()
        if changed:
            self._set("apply", "Set the LEDs as picked?",
                      "A system service sets them again at each start-up.",
                      {led.name: self.chosen(led) for led in changed})

    def on_restore(self) -> None:
        first = self.first_read()
        restorable = self.restorable()
        if restorable:
            self._set("restore", "Set the LEDs back to what they showed at the first read?",
                      "The system service is removed.",
                      {led.name: set(first[led.name]) for led in restorable})
