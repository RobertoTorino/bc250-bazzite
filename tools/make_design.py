#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write DESIGN.md: every color of the suite, where it is defined and what it is for:

    python3 tools/make_design.py            # write DESIGN.md and its samples in design/colors/
    python3 tools/make_design.py --check    # only list what is out of date; exit 1 when anything is

A text color shows a sample sentence, any other color a block, each an SVG in design/colors/; a sample no
color uses any more is removed. The listing is the data below: change it here and run the script, not DESIGN.md
itself. The wiki's and the website's stylesheets are compared with their listings (STYLESHEETS): a color in the
stylesheet that the listing lacks, or a listed color the stylesheet no longer has, is reported by --check and by
tools/tests."""

from __future__ import annotations

import argparse
import re
import sys
import textwrap
from pathlib import Path

import design_icons                    # DESIGN.md's Icons, read from the repository

S = ("The BC250 Bazzite Suite: tools for the AMD BC-250 running Bazzite, each one a tile in the portal, built the "
     "same way, in the same colors, and released together.")
ROOT = Path(__file__).resolve().parent.parent
SPDX = "<!-- SPDX-License-Identifier: GPL-3.0-or-later -->\n"   # every file opens with it (tools/tests/test_spdx.py)
COLORS = "design/colors"                # beside DESIGN.md (owner, 28-10-2026)
DARK, LIGHT = "#22262a", "#eceef0"      # the backdrops: Gunmetal's and Silver's fields
FILES: dict[str, str] = {}              # what build() writes: path in the checkout -> text


def luminance(hex_):
    def channel(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(hex_[i:i + 2]) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def write(name, svg):
    FILES[f"{COLORS}/{name}"] = svg
    return f"{COLORS}/{name}"


def text_svg(hex_):
    backdrop = DARK if contrast(hex_, DARK) >= contrast(hex_, LIGHT) else LIGHT
    lines = textwrap.wrap(S, 74)
    width, height = 600, 16 + 20 * len(lines)
    spans = "".join(f'<tspan x="12" dy="{20 if i else 0}">{line}</tspan>' for i, line in enumerate(lines))
    return write(f"text-{hex_[1:]}.svg",
                 SPDX + f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                 f'viewBox="0 0 {width} {height}">\n'
                 f'  <rect width="{width}" height="{height}" rx="6" fill="{backdrop}"/>\n'
                 f'  <text x="12" y="25" fill="{hex_}" font-family="Inter, Segoe UI, Helvetica, Arial, sans-serif" '
                 f'font-size="14">{spans}</text>\n'
                 f'</svg>\n')


def block_svg(hex_):
    colour, alpha = hex_[:7], int(hex_[7:9], 16) / 255 if len(hex_) == 9 else None
    fill = f'<rect width="64" height="24" fill="{colour}"/>'
    checker = ""
    if alpha is not None:       # a translucent color over a checkerboard, so its opacity shows
        checker = ('  <defs><pattern id="c" width="8" height="8" patternUnits="userSpaceOnUse">'
                   '<rect width="8" height="8" fill="#ffffff"/><rect width="4" height="4" fill="#c4c8cd"/>'
                   '<rect x="4" y="4" width="4" height="4" fill="#c4c8cd"/></pattern></defs>\n'
                   '  <rect width="64" height="24" fill="url(#c)"/>\n')
        fill = f'<rect width="64" height="24" fill="{colour}" fill-opacity="{alpha:.3f}"/>'
    return write(f"block-{hex_[1:]}.svg",
                 SPDX + '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="24" viewBox="0 0 64 24">\n'
                 f'{checker}  {fill}\n'
                 '  <rect x="0.5" y="0.5" width="63" height="23" fill="none" stroke="#808080" stroke-opacity="0.5"/>\n'
                 '</svg>\n')


def text(rows):
    out = []
    for hex_, use in rows:
        out.append(f"- `{hex_}` {use}\n\n  ![Sample text in {hex_}]({text_svg(hex_)})\n")
    return "\n".join(out)


def blocks(rows):
    out = ["| Color | Hex | Used for |", "| --- | --- | --- |"]
    for hex_, use in rows:
        out.append(f"| ![{hex_}]({block_svg(hex_)}) | `{hex_}` | {use} |")
    return "\n".join(out) + "\n"


THEMES = [
    ("Gunmetal (dark, the default)",
     [("#c0c0c0", "Text on every surface, silver as in CU Unlock, in the apps and the portal."),
      ("#606060", "Muted text: hints, placeholders and disabled buttons. It mixes the text and window colors."),
      ("#ffffff", "Text on the accent (selected rows and items)."),
      ("#7e97ad", "Links.")],
     [("#000000", "Window and dialog background, and the selected tab. It is black, as in CU Unlock."),
      ("#22262a", "Text fields, lists, tables, tooltips, progress bars and scroll bars."),
      ("#292d32", "Every other row of a list or table."),
      ("#1a1a1a", "The apps' pills and buttons, top of their sheen, as in CU Unlock. Scroll bar handles use it too."),
      ("#0a0a0a", "The apps' pills and buttons, bottom of their sheen."),
      ("#4a5058", "The portal's pills and buttons, top of their sheen."),
      ("#3b4048", "The portal's pills and buttons, bottom of their sheen."),
      ("#222222", "Palette light, the apps' button face 30 % lighter."),
      ("#000000", "The apps' menus, a right-click menu too."),
      ("#333333", "A menu's edge and a round symbol's ring."),
      ("#14171a", "Borders and shadows."),
      ("#7e97ad", "Accent: selection, progress."),
      ("#c0c4c9", "Silver outline: the border under the mouse, with the focus and of the chosen tab or item "
                  "(owner, 05-11-2026).")]),
    ("Gunmetal Waves (dark)", [],
     [("#6a1b9a", "Three of the six wave lines and their glow, the logo's purple, drawn 90 % transparent."),
      ("#aa2bf6", "The bright line in the middle of a purple wave line, the purple 60 % lighter."),
      ("#ef6c00", "The other three wave lines and their glow, the suite's orange, drawn 90 % transparent."),
      ("#ffb97f", "The bright line in the middle of an orange wave line, the orange 60 % lighter.")],
     "Gunmetal's colors, with six slow wave lines behind the portal's main view (owner, 14-12-2026). The portal "
     "shows them only without a wallpaper. The apps look as in Gunmetal. The lines and their glow are `WAVES` in "
     "`core/bc250_core/theme.py`."),
    ("Gunmetal's particles", [],
     [("#ffd9b0", "The hot center of a falling particle's head."),
      ("#ffb97f", "The head's glow around that center."),
      ("#ef6c00", "The head's outer glow and the start of its tail, the suite's orange."),
      ("#5a3a2a", "The end of the tail, where the smoke turns gray-brown and fades.")],
     "The small orange particles that fall behind the portal's main view, with a tail of smoke (owner, "
     "14-12-2026). The **Particles** pill turns them on, in Gunmetal alone and only without a wallpaper. They are "
     "`PARTICLES` in `core/bc250_core/theme.py`."),
    ("Gunmetal's drifting particles", [],
     [("#ffd9b0", "The hot center of a small particle."),
      ("#ffb97f", "The glow around that center, and the middle of a big particle."),
      ("#ef6c00", "The outer glow of every particle, the suite's orange.")],
     "The orange particles in eight sizes that drift behind the portal's main view and follow the controller's "
     "motion (owner, 16-12-2026). Their radius goes from 1.6 to 30 px. The **Particles II** pill turns them on, in "
     "Gunmetal alone and only without a wallpaper. They are `DRIFT` in `core/bc250_core/theme.py`."),
    ("Silver (light)",
     [("#1e2226", "Text on every surface."),
      ("#7a7d81", "Muted text: versions, hints, placeholders and disabled buttons."),
      ("#ffffff", "Text on the accent."),
      ("#5f7f9c", "Links.")],
     [("#d5d8dc", "Window and dialog background, and the selected tab."),
      ("#eceef0", "Text fields, lists, tables, tooltips, progress bars and scroll bars."),
      ("#e2e5e8", "Every other row of a list or table."),
      ("#eef0f2", "Button face, top of its sheen. Scroll bar handles use it too."),
      ("#c4c8cd", "Button face, bottom of its sheen."),
      ("#ffffff", "Palette light, the button face 30 % lighter."),
      ("#8d9298", "Borders and shadows."),
      ("#5f7f9c", "Accent: selection, progress."),
      ("#7d8389", "Silver outline, darker on the light theme. It colors the border under the mouse, the border "
                  "with the focus and the border of the chosen tab or item.")]),
    ("Warm (dark)",
     [("#c0c0c0", "Text on every surface, silver as in CU Unlock, in the apps and the portal."),
      ("#606060", "Muted text: hints, placeholders and disabled buttons."),
      ("#1b1a18", "Text on the accent."),
      ("#b59a6e", "Links.")],
     [("#000000", "Window and dialog background, and the selected tab. It is black, as in CU Unlock."),
      ("#292826", "Text fields, lists, tables, tooltips, progress bars and scroll bars."),
      ("#302e2b", "Every other row of a list or table."),
      ("#1a1a1a", "The apps' pills and buttons, top of their sheen, as in CU Unlock. Scroll bar handles use it too."),
      ("#0a0a0a", "The apps' pills and buttons, bottom of their sheen."),
      ("#57534d", "The portal's pills and buttons, top of their sheen."),
      ("#45423d", "The portal's pills and buttons, bottom of their sheen."),
      ("#222222", "Palette light, the apps' button face 30 % lighter."),
      ("#000000", "The apps' menus, a right-click menu too."),
      ("#333333", "A menu's edge and a round symbol's ring."),
      ("#181716", "Borders and shadows."),
      ("#b59a6e", "Accent: selection, progress."),
      ("#c0c4c9", "Silver outline: the border under the mouse, with the focus and of the chosen tab or item "
                  "(owner, 05-11-2026).")]),
    ("Black (dark)",
     [("#c0c0c0", "Text on every surface."),
      ("#606060", "Muted text: hints, placeholders and disabled buttons."),
      ("#000000", "Text on the accent.")],
     [("#000000", "Window, dialog and menu background."),
      ("#050505", "Text fields, lists and tables."),
      ("#0c0c0c", "Every other row of a list or table."),
      ("#1a1a1a", "Pills and buttons, top of their sheen."),
      ("#0a0a0a", "Pills and buttons, bottom of their sheen."),
      ("#333333", "Borders, a menu's edge and a round symbol's ring."),
      ("#a8a9ad", "Accent: the chosen row."),
      ("#a0a0a0", "The frame of a check box. Qt draws it a bit darker than this."),
      ("#c0c0c0", "Silver outline: the border under the mouse, with the focus and of the open page's pill.")],
     "BC-250 CU Unlock's black design for an app that stays black whatever theme is chosen (owner, 16-12-2026). It is "
     "no choice of the user's. BC-250 Game Benchmark, BC-250 Game Loader, BC-250 Flight Recorder and BC-250 Garbage Remover have it, with orange for the focus. It is `BLACK` in `core/bc250_core/theme.py`."),
]

STATE_TEXT = [
    ("#2e7d32", "Green: Passed, a valid entry."),
    ("#ef6c00", "Orange: Failed, errors and problems in every app and the portal. There is no red (owner, "
                "05-12-2026). Examples are the upscaler's problems and a folder that is missing."),
    ("#ffffff", "Bright text, the palette's BrightText. It is the text on the state colors."),
]
STATE_BLOCKS = [
    ("#2e7d32", "Green, ok. It colors a state's edge or dot, an unlocked CU and a pressed controller button."),
    ("#ef6c00", "Orange, warn."),
    ("#ef6c00", "Orange, bad too: `RED` in `theme.py` is this orange. It also colors the bisect apps' Start over and "
                "**Clean up logs**."),
    ("#f57c00", "Those buttons under the pointer or pressed."),
    ("#1565c0", "Blue, info."),
    ("#3a3f4b", "Gray, neutral."),
    ("#6a1b9a", "Purple, the logo's purple."),
    ("#fdd835", "Yellow, running: never confused with a failed (orange) state."),
    ("#ef6c00", "Active: a toggle button while its state is on, in BC-250 GPU Manager and BC-250 ACE Queues."),
    ("#f57c00", "Active on hover."),
    ("#424242", "Off: a locked CU, a core without a state."),
    ("#1d4f91", "Steam artwork: the accent when an icon gives no bright color."),
]

WIKI_TEXT = [
    ("#ffffff", "Text in the header, hero, cards and footer. It also colors table headings, the stage pill and the "
                "buttons on the dark and accent sections."),
    ("#ffffffb3", "Dimmed text on the main and the hover color, for the search field's hint."),
    ("#a98bff", "Suite soft: links in the dark scheme, hover on the dark section and footer column headings."),
    ("#c9bfee", "Suite mist: card text and footer links."),
    ("#1e1340", "Suite deep: a button's text on hover in the dark and accent sections."),
]
WIKI_BLOCKS = [
    ("#5835ce", "Suite primary: Material's primary color, table headings, page icons, the hero and Get started "
                "gradients."),
    ("#7a5ce0", "Primary, light."),
    ("#4426a8", "Primary, dark."),
    ("#8a2be2", "Suite secondary: the accent and the end of the gradients. The accent shows as hover rings on "
                "linked images."),
    ("#8a2be21a", "The accent at 10 %."),
    ("#1e1340", "Suite deep: header and tabs, the hero's top, the Download button."),
    ("#120c22", "Suite ink: the dark section and the home page's footer."),
    ("#120c2273", "The shadow under the board and the controller at the top of the home page (45 %)."),
    ("#17141f", "Page background (the dark scheme)."),
    ("#8b4fd8", "The stage pill under the claim."),
    ("#ffffff", "Button background on hover in the dark and accent sections."),
    ("#ffffff1f", "Behind a link in the header under the pointer (12 %)."),
    ("#00000040", "The shadow under a button under the pointer (25 %)."),
    ("#00000059", "The strip with the notice at the bottom of the home page's footer (35 %)."),
]

NEXUS_APP_TEXT = [
    ("#c0c0c0", "Silver: the text, the title, the boxes' values and captions, the buttons, the tabs and the fields."),
    ("#010101", "Ink: text on the teal accent (a selected row)."),
]
NEXUS_APP_BLOCKS = [
    ("#010101", "Ink: the window, the header, the dialogs and every other row of a table. It is also the bottom of "
                "a button's or a box's sheen."),
    ("#0f0f0f", "Main color: the fields, lists and tables. It is also the top of a button's or a box's sheen."),
    ("#17b6a7", "Teal, the accent. It colors the selection and the outline of a selected cell or a focused field. "
                "A button or pill under the pointer takes it too. So do the main actions, such as **Commit**, "
                "**Start new release** and **Retract**, and the progress bar."),
    ("#80808066", "Dimmed silver at 40 %. It colors the borders of the fields, boxes, tabs and buttons, and a box's "
                  "neutral edge."),
]
RULES = """## The rules

A design is recognizable by a few colors used the same way everywhere. A palette that holds every color does not
make it recognizable. The suite and the development apps each have their own design. Neither is carried over to the
other.

### BC250 Bazzite Suite

- **The identity** is the purple of the board icon and the wiki, `#5835ce` with `#8a2be2`. The logo's purple is
  `#6a1b9a`. The apps' Gunmetal theme is part of it too, steel gray with the steel-blue accent `#7e97ad`. The font
  is Inter, with heavy titles. Every app has the icon of its category.
- **One theme for every app** comes from `core/bc250_core/theme.py`. The user chooses Gunmetal, Gunmetal Waves,
  Silver or Warm. The theme gives the surfaces, text and accent below. A border that shows under the mouse, with
  the focus or on what is chosen is silver, never the accent (owner, 05-11-2026). The thin border of every tooltip is silver too (owner,
  07-11-2026). An app adds no surface or text color of its own.
- **One state family** is the same in every theme. A state is an edge or a dot on the theme's surface. The family
  has these colors:
  - green `#2e7d32` for ok
  - orange `#ef6c00` for warn
  - orange `#ef6c00` for bad too, since there is no red (owner, 05-12-2026)
  - red `#c62828`, `ALARM_RED` in `theme.py`, as the one exception (owner, 06-12-2026): the second step of a state
    that has two. These are a temperature from 90 °C in System Overlay and a battery at 10 % or less in BC-250
    Controller Manager.
  - blue `#1565c0` for info
  - yellow `#fdd835` for running
  - gray `#3a3f4b` for neutral

  A header box or pill in the neutral state shows the blue as its edge (owner, 26-10-2026). It never shows the
  theme's dark edge color. The portal's pills are the exception (owner, 01-11-2026). They are rounded rectangles in a
  row. They take the theme's window color at 59 %, so the wallpaper shows through. An active pill is solid and framed
  in the silver outline. A button that deletes is the orange, and `#f57c00` when pressed. A toggled-on state is the
  orange too, `#f57c00` under the pointer.
- **Text in a state color sits on a dark surface** in the next lighter tint of the same hue. These are Material's 300
  tints:
  - orange `#ffb74d`, for errors too
  - green `#81c784`
  - blue `#64b5f6`
  - purple `#ce93d8`

  They are there because the state fills read poorly as text on the dark views. The log in the check app uses them.
  A second tint of a hue is a deviation.
- **Brand and hardware colors stay what they are.** These are:
  - PlayStation blue and the face-button colors in the PlayStation apps
  - the pure colors of the light bar and the color wheel in BC-250 Controller Manager
  - a game's own artwork
  - the gaming blue `#0a55b0` of the gaming apps, in the emulator managers
  - the red `#c62828` of a real LED in BC-250 LED Manager, `LED_RED` in `theme.py`

  The gaming apps' icon has been a blue controller with circuits since 30-12-2026.
- **Anything else is a deviation.** Color families below lists each one with the app it is in. A new color goes
  into the family it belongs to, or it needs a reason here.

### The development apps

- **Nexus's design** is near-black ink `#010101`, silver text `#c0c0c0` and one teal `#17b6a7`. The teal is the
  icon's, and it colors every link, title and icon. Nothing else is used. A Nexus app takes Nexus's design (owner,
  26-10-2026). The font is Inter, with heavy titles.
- **The apps in `dev/`** have this design in their windows, and the Nexus icon. Nexus Release Tool is one of them.
  Their design comes from core's `nexus.py`, a theme for core's widgets. An app sets it with
  `create_app(theme=NEXUS)`. The theme has ink surfaces, silver text and the teal accent.
- **Their states**, such as the working tree and a build, use the apps' state family, since a build passes or fails
  there too. A failure stays red, `#c62828`, Nexus's own `RED` in `nexus.py`. Their info and refresh symbols stay
  filled in the teal.
"""

# The hues of the BC250 Bazzite Suite: every tint in use, what it is and why. kind: family, tint, brand, hardware,
# deviation. A deviation is a second color for a job the family already has a color for.
FAMILIES = [
    ("Red", [
        ("#c62828", "hardware", "A real LED's red in BC-250 LED Manager, `LED_RED`. It is also Nexus's failure color "
                                "and a line of Board Test's graphs. The apps and the portal have no red, but for "
                                "`ALARM_RED`: a temperature from 90 °C in System Overlay and a battery at 10 % or "
                                "less in BC-250 Controller Manager."),
        ("#e8505b", "brand", "PlayStation's circle, for BC-250 Controller Manager's circle button and DatStation's circle "
                             "symbol."),
        ("#ff2020", "hardware", "The light bar's red. The color wheel's red is `#ff0000`."),
    ]),
    ("Orange and yellow", [
        ("#ef6c00", "family", "Warn and bad: failed, an error or a problem. The buttons that delete use it too, and a "
                              "toggle button while its state is on."),
        ("#f57c00", "family", "Those buttons pressed or under the pointer."),
        ("#fdd835", "family", "Running."),
        ("#ffb74d", "tint", "Orange text on a dark surface. The check app uses it for warnings and errors, the log, "
                            "in-game checks, history and scores. ACPI, CU Unlock and Core Unlock use it for error "
                            "labels. SFTP Tools uses it for password advice not followed."),
        ("#ffb97f", "line", "The bright line in the middle of Gunmetal Waves' orange lines, the orange 60 % lighter."),
        ("#ffd9b0", "line", "The hot center of the particles in Gunmetal."),
        ("#ffd166", "brand", "DatStation's PS News symbol."),
        ("#ffd700", "brand", "BC-250 PlayStation Quiz's gold, for trophies and stars. Its silver is `#c0c0c0` and its bronze "
                             "`#cd7f32`."),
        ("#ffff00", "hardware", "The color wheel's yellow."),
    ]),
    ("Green", [
        ("#2e7d32", "family", "Ok: passed, valid, unlocked and a pressed controller button. It also marks a right "
                              "answer."),
        ("#81c784", "tint", "Green text on a dark surface. The check app uses it for log success, in-game ok, a better "
                            "result in its history and full scores. SFTP Manager uses it for password advice "
                            "followed."),
        ("#3dbf9c", "brand", "PlayStation's triangle, for BC-250 Controller Manager's triangle button."),
        ("#10d040", "hardware", "The light bar's green. The color wheel's green is `#00ff00`."),
    ]),
    ("Blue", [
        ("#1565c0", "family", "Info. It also colors the check app's GPU score box and HDMI CEC's adapter and display "
                              "boxes."),
        ("#64b5f6", "tint", "Blue text on a dark surface, for the check app's info and hint findings."),
        ("#0a55b0", "brand", "Gaming blue, the gaming apps' color. It is the emulator managers' primary button and "
                             "BC-250 PlayStation Quiz's blue. The "
                             "button is `#2a6cc4` under the pointer and `#08448d` pressed. Their links are "
                             "`#5b93da`."),
        ("#003791", "brand", "PlayStation blue, in DatStation. Its light blue is `#0072ce`. It is `#1a85e0` under the "
                             "pointer and `#00589f` pressed. Its links are `#4da3ef`."),
        ("#6f9fe8", "brand", "PlayStation's cross, for BC-250 Controller Manager's cross button and DatStation's cross symbol. "
                             "The square is `#e48fc0` in both."),
        ("#1f3e9c", "brand", "BIOS Reader's bar and selection, with `#0b2a8a` and `#10205a`. Together they look like a "
                             "classic BIOS screen."),
        ("#0050ff", "hardware", "The light bar's blue, the default. The color wheel's blue is `#0000ff`."),
    ]),
    ("Purple", [
        ("#6a1b9a", "family", "The logo's purple, the suite's own state color."),
        ("#5835ce", "family", "The wiki's purple, with `#8a2be2`. It is the suite's identity on the web."),
        ("#ce93d8", "tint", "Purple text on a dark surface. The check app uses it for log hints, the **Show in log** "
                            "link and the in-game accent. The overlay uses it for its frame rate and border."),
        ("#8b4fd8", "family", "The stage pill under the claim on the wiki's home page."),
        ("#aa2bf6", "line", "The bright line in the middle of Gunmetal Waves' purple lines, the purple 60 % lighter."),
        ("#a020f0", "hardware", "The light bar's purple. The color wheel's magenta is `#ff00ff`."),
    ]),
    ("Palettes of their own", [
        ("#8a5a2e", "brand", "Upscaler's copper boxes. Its teal `#0e6f75` boxes and cyan `#26a9b0` outlines go with "
                             "them. These are the icon's colors."),
        ("#ad1457", "brand", "The check app's System overview, a chart with a color for each series. Cores use this "
                             "color. Threads use `#00796b`, upload `#3949ab` and NVMe `#6d4c41`. Packages use "
                             "`#5e35b1`, BIOS `#00838f` and a seventh series `#5d4037`. Each series stands apart "
                             "from the others."),
        ("#ba68c8", "brand", "Game Benchmark's charts. Bazzite has this purple and Windows the amber `#d28e05`. A "
                             "color-blind person can tell them apart."),
    ]),
]
KINDS = {"family": "the family", "tint": "text tint", "line": "line tint", "brand": "brand or icon",
         "hardware": "hardware", "deviation": "deviation"}


def families() -> str:
    out = ["## Color families", "",
           "This part lists every tint of each hue in the BC250 Bazzite Suite, and why it is there. The **Kind** "
           "column says what a tint is:", "",
           "- *the family* is the suite's state color",
           "- *text tint* is its lighter tint for text on a dark surface",
           "- *line tint* is its lighter tint for the bright middle of a glowing line or particle",
           "- *brand or icon* is a color that belongs to something else, such as PlayStation, a ported tool or an icon",
           "- *hardware* is a color the device shows",
           "- *deviation* is a second color for a job the family already has a color for", "",
           "There is no deviation. The last ones were unified on 26-10-2026.", ""]
    for hue, rows in FAMILIES:
        out += [f"### {hue}", "", "| Color | Hex | Kind | Where and why |", "| --- | --- | --- | --- |"]
        for hex_, kind, use in rows:
            out.append(f"| ![{hex_}]({block_svg(hex_)}) | `{hex_}` | {KINDS[kind]} | {use} |")
        out.append("")
    return "\n".join(out)


WEBSITE = "dev/website/nexus_website/article.css"   # the website's stylesheet, compared with its listing too
WEBSITE_TEXT = [
    ("#f3f6ff", "Headings, numbers, links and the open page in the menu bar."),
    ("#ffffff", "A link and a button under the pointer, the blue button's text, the hover tip and the end of a bar."),
    ("#b9c1d4", "Running text."),
    ("#8791a8", "Captions, the menu bar and the small words over a part."),
    ("#c0c0c0", "Silver: the license and the disclaimer (owner, 25-12-2026)."),
    ("#4a5570", "A result that is still to come. It is also the dashed 100% line and the note in the trend's graph."),
]
WEBSITE_BLOCKS = [
    ("#05060a", "Page background, near-black."),
    ("#1c2130", "The edge of a box and the line between two parts."),
    ("#1e9bff", "Windows' blue: the main button, marks, the open page's line and Windows in every result."),
    ("#ff5a00", "Bazzite's orange: Bazzite in every result and the orange words of the headline."),
    ("#ef6c00", "Changes the board: the portal's orange."),
    ("#2a3245", "The edge of a button, and a free place in the trend's graph."),
    ("#2f3850", "The edge of a box under the pointer."),
    ("#222a3d", "The floor under the run lines."),
    ("#141925", "The lines of a graph's grid."),
    ("#10131d", "The track behind a bar."),
    ("#0b0d14", "The band with the safety notice."),
    ("#0d1018", "The hover tip."),
    ("#323a50", "The hover tip's edge."),
    ("#05060ab2", "Behind the play symbol on the video (70 %)."),
    ("#00000099", "The shadow under a picture (60 %)."),
    ("#ffffff05", "A box (2 %)."),
    ("#ffffff06", "An app's card (2.5 %)."),
    ("#ffffff08", "A small touch under And more, and a step of Get it (3 %)."),
    ("#ffffff0f", "A button under the pointer (6 %)."),
    ("#ff5a0014", "The orange glow behind the title and And more (8 %)."),
    ("#1e9bff1a", "The blue glow behind a part (10 %)."),
    ("#1e9bff1f", "The blue glow around a picture (12 %)."),
    ("#1e9bff26", "The glow of a box under the pointer (15 %)."),
    ("#1e9bff29", "The blue glow behind the title (16 %)."),
    ("#1e9bff2e", "The glow of an app's card under the pointer (18 %)."),
    ("#1e9bff80", "The glow of the main button (50 %)."),
    ("#1e9bffb2", "The glow of the play symbol (70 %)."),
    ("#1e9bffcc", "The glow of the main button under the pointer (80 %)."),
]
# The colors the trend page's code draws with (dev/website/nexus_website/trend.py)
WEBSITE_GRAPHS = [
    ("#2bb88c", "The first game."),
    ("#b8891a", "The second game."),
    ("#a77bdb", "The third game."),
    ("#cfe9ff", "The ring of a point of the average."),
]
# The website's font sizes, read from its stylesheet: the selector and what it is
WEBSITE_SIZES = [
    ("body", "Running text"),
    (".site .name", "The suite's name in the menu bar"),
    (".site a", "The menu bar's links"),
    (".slogan", "The slogan over Home's title"),
    (".hero h1", "Home's title"),
    (".trend h1", "The trend page's title"),
    (".hero__claim", "The words under Home's title"),
    ("section h2", "The title of a part"),
    (".kicker", "The small words over a part"),
    (".tile b", "The large number in a box"),
    (".tile .game", "A game's frame rate in a box"),
    (".tile small", "The caption in a box"),
    (".legal, .legal h4", "The license and the disclaimer on Home"),
]
WEBSITE_RULES = """`dev/website/nexus_website/article.css`, the website of the BC250 Bazzite Suite. It has the look of the benchmark
report. The page is near-black, with one blue for Windows and one orange for Bazzite, and both glow. The font is Saira,
in `dev/website/nexus_website/fonts/`. Titles are wide and heavy. The report keeps its own style inside its file, with
the same colors and font.

These parts are the same on every page:

- The menu bar is on top, with the suite's name at the left. The open page has a blue line under it.
- A box has a thin edge, corners of 18 px and a black that is a step lighter than the page.
- A game has one color, in every graph and bar.
- The runs are drawn as lines behind each other, from the games' own frame times.

These are the owner's decisions:

- The website gives no counts of apps, categories or quickfixes, as they go out of date (25-12-2026). Home has the lines
  "A Smart Ecosystem." in their place.
- A slogan is a row of short lines, each with an exclamation mark.
- The license and the disclaimer are silver and smaller than the text around them (25-12-2026). Home has them in full.
- The Nagi logo is on the Windows suite's website only.
"""

# A stylesheet and the listing of its colors, the wiki's and the website's: the two must name the same colors.
STYLESHEETS = {
    "docs/stylesheets/suite.css": (WIKI_TEXT, WIKI_BLOCKS),
    WEBSITE: (WEBSITE_TEXT, WEBSITE_BLOCKS),
}

GAMING_TEXT = [
    ("#5b93da", "Links on a dark window in PS Remote Play, XB Remote Play, PCSX2, PPSSPP, RPCS3, shadPS4, Vita3K "
                "and Xenia. BC-250 Controller Manager uses it for its lit parts."),
    ("#ffffff", "Text on the blue primary button in PS Remote Play and XB Remote Play, and on the shortcut artwork."),
    ("#c0c0c0", "Silver, every text in the emulator managers. It is also on the blue primary button, the table header "
                "and the chosen tab, and the info symbol's sign and text."),
]
GAMING_BLOCKS = [
    ("#0a55b0", "Gaming blue: the primary button and hover borders. It is the gaming apps' color. Their icon has "
                "been a blue controller with circuits since 30-12-2026. In the emulator managers it is a state symbol's "
                "sign while all is well."),
    ("#ef6c00", "Orange in the emulator managers: a state symbol's sign when not all is well, and error text. It "
                "takes the place of red."),
    ("#000000", "The emulator managers' window, whatever the theme, and the round symbols' circle."),
    ("#050505", "The emulator managers' fields and tables."),
    ("#0c0c0c", "The emulator managers' every other table row."),
    ("#1a1a1a", "The top of a pill's sheen in the emulator managers."),
    ("#0a0a0a", "The bottom of a pill's sheen in the emulator managers."),
    ("#333333", "The emulator managers' lines and the round symbols' ring."),
    ("#2a6cc4", "Gaming blue on hover."),
    ("#08448d", "Gaming blue while pressed."),
    ("#0a55b01a", "Blue tint at 10 %. It colors hover and every other table row."),
    ("#0a55b059", "Blue line at 35 %. It colors outlines and a pressed button."),
    ("#80808080", "Disabled (50 % gray)."),
    ("#5b93da", "BC-250 Controller Manager: lit parts of the controller, the chosen card."),
    ("#0b1d3a", "shadPS4 shortcut artwork, top of the gradient."),
    ("#030810", "shadPS4 shortcut artwork, bottom."),
    ("#16123a", "RPCS3 shortcut artwork, top."),
    ("#05040f", "RPCS3 shortcut artwork, bottom."),
    ("#0d2a4a", "PPSSPP shortcut artwork, top."),
    ("#04080f", "PPSSPP shortcut artwork, bottom."),
    ("#3a2c0d", "Vita3K shortcut artwork, top."),
    ("#0f0b03", "Vita3K shortcut artwork, bottom."),
    ("#000000", "PS Remote Play's stream view."),
]

DAT_TEXT = [
    ("#4da3ef", "Links on a dark window."),
    ("#0072ce", "Links on a light window."),
    ("#e8505b", "Circle: the History symbol. The symbols take the face-button colors, as BC-250 Controller Manager "
                "draws them."),
    ("#6f9fe8", "Cross: the System Version History symbol."),
    ("#e48fc0", "Square: the Region Codes symbol."),
    ("#ffd166", "The PS News symbol."),
]
DAT_BLOCKS = [
    ("#003791", "PlayStation blue."),
    ("#0072ce", "PlayStation light blue: hover borders."),
    ("#1a85e0", "Blue on hover."),
    ("#00589f", "Blue while pressed."),
]

QUIZ_TEXT = [
    ("#5b93da", "Links on the black window."),
    ("#3dbf9c", "Triangle: the Quick Quiz symbol. The symbols take the face-button colors, as BC-250 Controller "
                "Manager draws them."),
    ("#e8505b", "Circle: the Scores & Trophies symbol."),
    ("#6f9fe8", "Cross: the Music symbol."),
    ("#e48fc0", "Square: the Menu symbol."),
    ("#ffd700", "Gold: a perfect round, gold stars."),
    ("#c0c0c0", "Silver stars."),
    ("#cd7f32", "Bronze stars."),
    ("#2e7d32", "Right answers: the count and the feedback."),
    ("#ef6c00", "Wrong answers: the count. It also shows that little time is left."),
]
QUIZ_BLOCKS = [
    ("#000000", "The window's background and the menu."),
    ("#111418", "Tiles and cards."),
    ("#1a1a1a", "The top of a button's gradient, as CU Unlock's pills."),
    ("#0a0a0a", "The bottom of a button's gradient."),
    ("#262b33", "The edge of tiles and cards."),
    ("#0b0d10", "Lists, tables and a pressed button."),
    ("#0a55b0", "Gaming blue: a tile's left edge, the primary button, the time bar and the selection."),
    ("#2a6cc4", "Blue on hover."),
    ("#08448d", "Blue while pressed."),
    ("#0a55b01a", "Blue tint at 10 %, under the pointer."),
    ("#0a55b059", "Blue line at 35 %, the outline of a button."),
    ("#2e7d32", "A right answer's button."),
    ("#c62828", "A wrong answer's button."),
]

UPSCALER_TEXT = [
    ("#3fc8cf", "Links on a dark window."),
    ("#0e6f75", "Links on a light window."),
]
UPSCALER_BLOCKS = [
    ("#8a5a2e", "Copper: boxes, white text on them."),
    ("#0e6f75", "Teal: boxes, white text on them."),
    ("#26a9b0", "Cyan, the icon's: button outlines."),
]

CHECK_TEXT = [
    ("#9aa0a6", "Muted: versions, hints, notes, baselines, the in-game and overlay labels."),
    ("#e6e6e6", "Text in the results and history views, on idle buttons, the overlay's values."),
    ("#e8e8e8", "Code blocks in the README view."),
    ("#d0d0d0", "The log, and a disabled **Clean up logs** button."),
    ("#1a1a1a", "Text on the yellow running button."),
    ("#222222", "Text on the system score boxes."),
    ("#333333", "Labels on the graph's bars."),
    ("#e57373", "Error findings, a worse result in the history, a low score and the log's errors. It also colors "
                "error labels and the in-game error. ACPI, CU Unlock and Core Unlock use it for error labels too."),
    ("#ffb74d", "Warning findings, a middle score, the log's warnings and the in-game warning."),
    ("#64b5f6", "Info and hint findings."),
    ("#81c784", "A better result in the history, the log's success, a full score and the in-game ok."),
    ("#fdd835", "A score's warning, in the running yellow."),
    ("#ce93d8", "The log's hints, the **Show in log** link and the in-game accent. The overlay uses it for its frame "
                "rate and thin border."),
    ("#90a4ae", "Log: note."),
    ("#ffffff", "README table headings."),
]
CHECK_BLOCKS = [
    ("#111418", "The log and the overlay's background at 82 %."),
    ("#1e1f24", "The results and history views, and code blocks in the README view."),
    ("#14161c", "The results card and the score dialog."),
    ("#2a2d36", "The empty part of a score ring."),
    ("#2a2f37", "The log's border."),
    ("#3a3f4a", "The borders of the preview, setup, checks and stat cards."),
    ("#555555", "The screenshot's border."),
    ("#888888", "README table borders."),
    ("#3a3f4b", "Idle buttons, README table headings and a disabled **Clean up logs** button."),
    ("#b71c1c", "Clean up logs under the pointer and pressed."),
    ("#f8fafc", "The system score boxes."),
    ("#1565c0", "The GPU score box, in the info blue."),
    ("#ad1457", "System overview: cores."),
    ("#00796b", "System overview: threads."),
    ("#3949ab", "System overview: upload speed."),
    ("#6d4c41", "System overview: NVMe."),
    ("#5e35b1", "System overview: packages."),
    ("#00838f", "System overview: BIOS. It is also the graph's sixth series."),
    ("#5d4037", "The graph's seventh series."),
]

OTHER_TEXT = [
    ("#888888", "Busy and hint labels in italics (ACPI)."),
    ("#ef6c00", "An incomplete ACPI override, and a CU mask that needs checking."),
    ("#b8b8c8", "System Overlay: the names of the values."),
    ("#dddddd", "PS Remote Play's stream view."),
    ("#ffb74d", "SFTP: the password warning."),
    ("#e57373", "SFTP: password advice not followed."),
    ("#81c784", "SFTP: password advice followed."),
    ("#ffffff", "BIOS Reader: tabs, crumbs, the legend and the selection."),
    ("#0b2a8a", "BIOS Reader: the screen's text."),
    ("#10205a", "BIOS Reader: subtitles."),
    ("#6e6e6e", "BIOS Reader: hidden items."),
    ("#7d7d8c", "BIOS Reader: locked items."),
    ("#2e7d32", "Installer Tests: passed."),
]
OTHER_BLOCKS = [
    ("#1f3e9c", "BIOS Reader: the bar and the selection."),
    ("#c6c6c6", "BIOS Reader: the screen."),
    ("#1565c0", "HDMI-CEC: the adapter and display boxes."),
    ("#000000", "BC-250 Controller Manager: the light bar off."),
    ("#c62828", "SFTP: the errors button."),
    ("#5f6368", "VRAM: firmware in the memory map."),
    ("#00838f", "VRAM: zswap in the memory map."),
    ("#3dbf9c", "BC-250 Controller Manager: the triangle button."),
    ("#e8505b", "BC-250 Controller Manager: the circle button."),
    ("#6f9fe8", "BC-250 Controller Manager: the cross button."),
    ("#e48fc0", "BC-250 Controller Manager: the square button."),
    ("#0050ff", "BC-250 Controller Manager: the light bar's blue, the default."),
    ("#ff2020", "Light bar: red."),
    ("#10d040", "Light bar: green."),
    ("#a020f0", "Light bar: purple."),
    ("#ffffff", "Light bar: white."),
    ("#ff0000", "The color wheel's red, for the light bar."),
    ("#ffff00", "Color wheel: yellow."),
    ("#00ff00", "Color wheel: green."),
    ("#00ffff", "Color wheel: cyan."),
    ("#0000ff", "Color wheel: blue."),
    ("#ff00ff", "Color wheel: magenta."),
    ("#04060c", "Portal: the intro's backdrop, `PORTAL_COLORS.intro_backdrop`."),
    ("#1b1b1b", "Portal: the outline of the update badge on a tile, `PORTAL_COLORS.mark_edge`."),
    ("#808080", "Portal: a category tab on hover (16 %), `PORTAL_COLORS.tab_hover`."),
]

def section(title, intro, text_rows, block_rows):
    parts = [f"### {title}\n", intro + "\n" if intro else ""]
    if text_rows:
        parts += ["Text colors:\n", text(text_rows)]
    if block_rows:
        parts += ["Background colors:\n", blocks(block_rows)]
    return "\n".join(p for p in parts if p)


PORTAL_DESIGN = "portal/bc250_portal/design.py"     # the portal's sizes and fonts (owner, 05-12-2026)
# Nexus Dashboard: the portal's Big Picture layout in Nexus's colors (owner, 11-12-2026)
DASHBOARD = """The dashboard has the portal's Big Picture layout in Nexus's colors. It opens fullscreen. Its sizes are the portal's
`design.py`, copied in `dev/dash/nexus_dashboard/bigview.py`. `dev/dash/tests/test_bigview.py` fails when the two
differ. Its tiles are 244 px wide, and as high as what the tiles of the tab show. The icon is 184 px. The title
is 44 px. Minimize and close are the portal's 78 px symbols.

- `#c0c0c0` Silver: the open tab's frame and the line under the header, where the portal has white.
- `#17b6a7` Teal: a tile's or a symbol's frame with the focus, and its fill under the mouse.
- The output box under the tabs is 170 px high, the dashboard's own size."""
THEME_FILE = "core/bc250_core/theme.py"             # PortalColors: the portal's own colors in PORTAL_THEMES
_COLOR = re.compile(r'^    ([a-z_]+): str = "([^"]+)"\s+# (.*)$')
_VALUE = re.compile(r"^([A-Z][A-Z_0-9]*(?:, [A-Z][A-Z_0-9]*)*) = (.+?)(?:\s+# (.*))?$")


def portal_colors(root: Path = ROOT) -> list[str]:
    """The table of the portal's own colors, read from PortalColors in core's theme.py: a row for each with its
    comment."""
    lines = (root / THEME_FILE).read_text(encoding="utf-8").split("class PortalColors:", 1)[1].split("\n\n\n")[0]
    rows = [m.groups() for m in map(_COLOR.match, lines.splitlines()) if m]
    return ["### The portal's own colors", "",
            "Every color of the portal is in `PORTAL_THEMES`. Its own colors are `PORTAL_COLORS`, a `PortalColors` in "
            f"`{THEME_FILE}`, the same in each of its themes. The rest come from the theme.", "",
            "| Name | Color | What it is |", "|---|---|---|", *(f"| `{n}` | `{v}` | {c} |" for n, v, c in rows), ""]


def portal_sizes(root: Path = ROOT) -> str:
    """DESIGN.md's section on the portal's colors, sizes and fonts: its own colors (portal_colors), then its sizes
    and fonts read from its design.py, a table for each of its groups (a comment line of its own), a row for each value
    with its comment."""
    out = ["## The portal's colors, sizes and fonts", "",
           f"The portal's default design is `{PORTAL_DESIGN}`, beside its colors in `PORTAL_THEMES`. A size is in "
           "pixels on a window 1000 pixels high or higher. A lower window draws the view smaller. `Size(full, least)` "
           "is a size at full scale and the least it shrinks to. A share is a part of the screen.", "",
           *portal_colors(root)]
    rows: list[list[str]] = []
    started = False
    for line in (root / PORTAL_DESIGN).read_text(encoding="utf-8").splitlines():
        if line.startswith("# ") and not line.startswith("# SPDX"):
            started = True
            if rows:
                out += ["| Name | Value | What it is |", "|---|---|---|",
                        *(f"| `{n}` | `{v}` | {c} |" for n, v, c in rows), ""]
                rows = []
            out += [f"### {line[2:]}", ""]
        elif started and (match := _VALUE.match(line)):
            rows.append([match[1], match[2], match[3] or ""])
        elif started and rows and line.strip().startswith("# "):
            rows[-1][2] += " " + line.strip()[2:]
    if rows:
        out += ["| Name | Value | What it is |", "|---|---|---|", *(f"| `{n}` | `{v}` | {c} |" for n, v, c in rows), ""]
    return "\n".join(out)


def website_section(root: Path = ROOT) -> str:
    """DESIGN.md's part on the website: its rules, colors and the font sizes as its stylesheet has them now."""
    css = re.sub(r"/\*.*?\*/", "", (root / WEBSITE).read_text(encoding="utf-8"), flags=re.S)
    out = ["## The website\n", WEBSITE_RULES, "### The website's colors\n", "Text colors:\n", text(WEBSITE_TEXT),
           "Background colors, edges and glows:\n", blocks(WEBSITE_BLOCKS), "The graphs' own colors:\n",
           blocks(WEBSITE_GRAPHS), "### The website's font sizes\n", "| What it is | Size | In the stylesheet |", "| --- | --- | --- |"]
    for selector, use in WEBSITE_SIZES:
        rule = re.search(r"^%s\s*\{([^}]*)\}" % re.escape(selector), css, flags=re.M).group(1)
        size = re.search(r"font-size:\s*([^;]+);|font:\s*\d+ (\d+px)", rule)
        out.append(f"| {use} | {size.group(1) or size.group(2)} | `{selector}` |")
    return "\n".join(out) + "\n"


def build() -> dict[str, str]:
    """DESIGN.md and its samples: each path in the checkout with its text."""
    FILES.clear()
    out = [SPDX + """
# Design

This page lists every color of the suite, where it is defined and what it is for. A text color shows a sample
sentence in that color. Any other color shows a block. These are the surfaces, fills, borders and lines. The samples
are SVG files in `design/colors/`. A text sample sits on a dark or a light backdrop, whichever its color reads on. A
color with an opacity shows over a checkerboard. This page writes it as `#rrggbbaa`, and the Qt code as `#aarrggbb`.
`tools/make_design.py` writes this page. Change the listing there and run it.

The page has three parts:

- The rules say what makes each design recognizable.
- The color families say why each tint of a hue is there.
- The listings after them say where each color is used.
- The portal's colors, sizes and fonts come last but one, before the icons.
""", RULES, families(), """## The apps

The theme, the state colors and the style sheets are in `core/bc250_core/theme.py`. Core is bundled per app, and
every app takes them from there. The user picks one theme, and it holds for every app. The themes are
Gunmetal, Gunmetal Waves, Silver and Warm.
"""]
    for title, t, b, *intro in THEMES:
        out.append(section(title, intro[0] if intro else "", t, b))
    out.append(section("State colors", "A state shows as a colored edge or dot on the theme's surfaces. It looks "
                       "the same in every theme.", STATE_TEXT, STATE_BLOCKS))
    out.append("## The wiki\n\n`docs/stylesheets/suite.css`, Material's slate scheme with the suite's purple.\n")
    out.append(section("Wiki", "", WIKI_TEXT, WIKI_BLOCKS))
    out.append(website_section())
    out.append("## The development apps\n\nNexus's design, in the windows of the apps in `dev/`.\n")
    out.append(section("Nexus Release Tool", "The release tool's window takes Nexus's colors as a theme for core's "
                       "widgets. It sets them with `create_app(theme=NEXUS)`. Its style is in "
                       "`dev/nrt/nexus_release_tool/style.py`. Its states are the apps' state family. The pill of the step "
                       "that runs now is dark blue `#2f5d7c` all over, with white text.",
                       NEXUS_APP_TEXT, NEXUS_APP_BLOCKS))
    out.append(section("Nexus Dashboard for BC-250", DASHBOARD, [], []))
    out.append("## The apps' own colors\n\nThese colors come on top of the theme. They are in each app's "
               "`style.py` or in the code that uses them.\n")
    out.append(section("Gaming apps", "PS Remote Play, XB Remote Play, BC-250 Controller Manager, "
                       "PCSX2, PPSSPP, RPCS3, shadPS4, Vita3K and Xenia. The emulator managers take their look from "
                       "`core/bc250_core/gaming.py`. It is a black design of their own, whatever the theme, in five "
                       "colors: black, the blue, green, orange and silver.", GAMING_TEXT, GAMING_BLOCKS))
    out.append(section("DatStation", "", DAT_TEXT, DAT_BLOCKS))
    out.append(section("BC-250 PlayStation Quiz", "A black window with the gaming blue of the emulator managers.",
                       QUIZ_TEXT, QUIZ_BLOCKS))
    out.append(section("Upscaler", "", UPSCALER_TEXT, UPSCALER_BLOCKS))
    out.append(section("BC-250 Board Test (check)", "", CHECK_TEXT, CHECK_BLOCKS))
    out.append(section("Other apps", "", OTHER_TEXT, OTHER_BLOCKS))
    out.append(portal_sizes())
    out.append(design_icons.section(ROOT))
    FILES["DESIGN.md"] = "\n".join(out).rstrip("\n") + "\n"
    return dict(FILES)


def stylesheet_colours(css: str) -> set[str]:
    """The colors written in a stylesheet (its comments left out), as #rrggbb or #rrggbbaa in lower case."""
    code = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    found = set()
    for hex_ in re.findall(r"#[0-9a-fA-F]{3,8}\b", code):
        hex_ = hex_.lower()
        if len(hex_) in (4, 5):                         # #rgb and #rgba, written out
            hex_ = "#" + "".join(c + c for c in hex_[1:])
        found.add(hex_)
    for red, green, blue, seen in re.findall(r"rgba\((\d+), (\d+), (\d+), ([\d.]+)\)", code):
        found.add(f"#{int(red):02x}{int(green):02x}{int(blue):02x}{round(float(seen) * 255):02x}")
    if re.search(r":\s*silver\b", code):
        found.add("#c0c0c0")
    return found


def unlisted(root: Path = ROOT) -> list[str]:
    """What a stylesheet, the wiki's or the website's, and its listing disagree on: a color in the one but not in the other."""
    out = []
    for path, (text_rows, block_rows) in STYLESHEETS.items():
        sheet = root / path
        if not sheet.is_file():
            out.append(f"{path} is missing")
            continue
        listed = {hex_.lower() for hex_, _ in text_rows + block_rows}
        found = stylesheet_colours(sheet.read_text(encoding="utf-8"))
        out += [f"{path} has {hex_}, which the listing lacks" for hex_ in sorted(found - listed)]
        out += [f"{path} no longer has {hex_}, which the listing has" for hex_ in sorted(listed - found)]
    return out


def differences(files: dict[str, str], root: Path = ROOT) -> tuple[list[str], list[str]]:
    """The files that are missing or differ from *files*, and the samples in design/colors/ no color uses."""
    changed = [name for name, text in files.items()
               if not (root / name).is_file() or (root / name).read_text(encoding="utf-8") != text]
    folder = root / COLORS
    stale = sorted(f"{COLORS}/{p.name}" for p in folder.glob("*.svg") if f"{COLORS}/{p.name}" not in files) \
        if folder.is_dir() else []
    return changed, stale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only list what is out of date")
    args = parser.parse_args(argv)
    files = build()
    changed, stale = differences(files)
    disagree = unlisted() + [f"{name} is missing (the Icons listing names it)" for name in design_icons.missing(ROOT)]
    if args.check:
        for name in changed:
            print(f"out of date: {name}")
        for name in stale:
            print(f"no longer used: {name}")
        for line in disagree:
            print(f"not listed: {line}")
        if disagree:
            print("change the listing in tools/make_design.py and run it")
        if changed or stale:
            print("run python3 tools/make_design.py")
        if changed or stale or disagree:
            return 1
        print("DESIGN.md and its samples are up to date")
        return 0
    for line in disagree:
        print(f"not listed: {line}")
    for name in changed:
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(files[name], encoding="utf-8", newline="\n")
    for name in stale:
        (ROOT / name).unlink()
    print(f"wrote {len(changed)} files, removed {len(stale)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
