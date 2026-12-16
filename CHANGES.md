<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Changes since the icon removal

Made on 04-12-2026 from bc250-bazzite's CHANGELOGs, from 04-12-2026 09:39:47 on, and bc250-bazzite-suite's.
It lists what the other suites need to copy. Releases and pins are left out.

## Design

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 1 | 04-12 09:39 | core | `AppHeader` has no icon anymore. It takes the name and the version and starts at the left edge. `logo`, `LOGO_PX` and `ClickableLogo` are gone. `CardWindow` and `nexus.header()` take no icon. A card is as wide as a full row of places. | `core/` |
| 2 | 04-12 09:39 | every app | The header has no icon. The title and the rows under it start at the left edge. | each app's window code |
| 3 | 04-12 09:39 | check, gpu, upscaler | Their own `widgets.py` drops `ClickableLogo`. | `widgets.py` |
| 4 | 04-12 09:39 | gpu, quickfix | The GPU sweep's window and each quickfix's own window have no icon either. | |
| 5 | 04-12 09:39 | ssd | The window widens to the boxes under the pills when a drive's values are wider than the pills. | |
| 6 | 04-12 09:39 | portal | A play symbol beside the wiki's book plays the Portal Tour. It replaces the click on the suite's icon. | `portal/` |
| 7 | 04-12 09:39 | dev apps | The header has no icon. Nexus Dashboard lost its click on the icon that opened the wiki. | `dev/*` |
| 8 | 04-12 09:39 | tools, wiki | `tools/portal_tour.py` points at the play symbol. The wiki's Portal, Portal Tour, Dashboard and Architecture pages and `DESIGN.md` describe the headers without an icon. | `tools/portal_tour.py`, `docs/`, `DESIGN.md` |
| 9 | 04-12 09:39 | marketing | The article and the dev Marketing app say a click on the play symbol starts the Portal Tour. | `bc250-bazzite-suite`, `dev/marketing` |
| 10 | 04-12 13:24 | core | The Gunmetal and Warm themes have a black window, `#000000`, as CU Unlock. The muted text follows it. `GRAY_WINDOW` in `theme.py` keeps the old gray for apps that keep it. Silver keeps its light window. | `core/theme.py` |
| 11 | 04-12 13:24 | every app | The window is black in Gunmetal and Warm. Apps with a copy of `theme.py` got the same change. | |
| 12 | 04-12 13:24 | quiz | Keeps its look. Its muted text and core's widgets take `GRAY_WINDOW`. | `apps/quiz` |
| 13 | 04-12 13:24 | portal | Starts without a wallpaper, on the theme's window color. The example picture stays in the Wallpaper menu, and the choice is remembered. | `portal/` |
| 14 | 04-12 13:24 | wiki | `DESIGN.md` lists the window and muted colors. The Portal, Architecture and Development chapters describe the black window and the start without a wallpaper. | `docs/`, `DESIGN.md` |
| 15 | 04-12 14:01 | core | `gaming.py` holds the emulator managers' look: the gaming blue, the style sheet, the pills, the buttons, the links and the choice box's arrow. | `core/gaming.py` |
| 16 | 04-12 14:01 | kytyps5, pcsx2, ppsspp, rpcs3, shadps4, vita3k, xenia | Each takes its look from core's `gaming.py`. Its `style.py` only passes it on. Pixel for pixel the same. | `style.py` |
| 17 | 04-12 14:01 | check | The System Score window is black in Gunmetal and Warm. On Silver it keeps its fixed dark background. | `apps/check` |
| 18 | 04-12 14:01 | tools, wiki | `tools/portal_screenshot.py` paints the portal in its own theme, not Breeze Dark. `DESIGN.md` drops the Breeze Dark colors and names `gaming.py`. The shadPS4 installer test looks for the arrow in core. | `tools/`, `DESIGN.md`, `docs/` |

## Every app on core

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 19 | 04-12 14:22 | acpi | Takes `theme.py`, `instance.py` and `exit_keys.py` from core. `install.sh` bundles core beside it. Uses the Inter font. Its own code moved to GPL-3.0-or-later. The ACPI tables stay MIT with `tables/LICENSE`. | `apps/acpi` |
| 20 | 04-12 14:22 | compute, cores | Take `theme.py`, `instance.py` and `exit_keys.py` from core. The installers bundle core. Use the Inter font. | `apps/compute`, `apps/cores` |
| 21 | 04-12 14:22 | gpu | The app and its sweep window take `theme.py`, `exit_keys.py`, the sweep's `instance.py` and Inter from core. The governor's own `instance.py` stays. | `apps/gpu` |
| 22 | 04-12 14:22 | upscaler | Takes `theme.py`, `instance.py`, `exit_keys.py`, `upstream.py` and Inter from core. | `apps/upscaler` |
| 23 | 04-12 14:22 | core | `theme.py`, `instance.py`, `exit_keys.py` and `upstream.py` no longer say apps carry copies. | `core/` |
| 24 | 04-12 14:22 | tools | `tools/tests/test_no_core_copies.py` replaces `test_instance_copies.py`. It fails on an app file that copies a core module. ACPI's installer tests check that core is bundled. | `tools/tests/`, `tools/installer-tests/` |
| 25 | 04-12 19:14 | portal | A portal test checks that ACPI's staged folder bundles core. | `portal/tests/` |
| 26 | 04-12 21:28 | dev/deps | The catalog asks PyQt6 6.11 or newer for ACPI. | `dev/deps` |

## Fixes and tooling

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 27 | 04-12 10:54 | datstation | The window tests load the news from the recorded feed and wait for it. A live fetch stopped a CI run. | `apps/datstation/tests` |
| 28 | 04-12 21:53 | vita3k | Install puts in Vita3K build 4518. | `apps/vita3k` |
| 29 | 04-12 22:04 | tools | `tools/check_upstream.py pypi` compares each required Python package with PyPI's latest release. The weekly upstream check includes it. `tools/move_requirement.py` raises a cap in the requirements, the Deps catalog and the CHANGELOGs. | `tools/` |
| 30 | 04-12 22:11 | dev/deps | A **Move cap** button when PyPI's latest is above an app's cap. It runs `tools/move_requirement.py`. Each check reads the catalog again. | `dev/deps` |
| 31 | 04-12 23:11 | clb, consoles, shadps4 | The requirements accept cryptography 51.0.1, capped at `<52`. The Deps catalog follows. | `requirements.txt` |
| 32 | 04-12 23:15 | dev/deps | Window tests read the cryptography and PyQt6 requirements from the catalog. | `dev/deps/tests` |
| 33 | 04-12 23:21 | tools | `tools/move_requirement.py` runs the tests of what it changed and fails when one fails. It also moves the requirement in `requirements-dev.txt` and on wiki pages. `tools/new_app.py` takes PyQt6's specifier from `core/pyproject.toml`. | `tools/` |

## Round symbols and the Settings rows

Built on 05-12-2026, not released yet.

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 34 | 05-12 00:19 | core | `symbols.py`: `RoundSymbol` (CU Unlock's look, 28 px, a black circle, a #333333 ring, silver under the pointer), `StateSymbol` with `StatusText`'s `set_status()` and two sign colors, `InfoSymbol` (core's `InfoButton` drawn round, its text framed in silver). Drawings `install`, `gamepad`, `globe`, `steam`, the last three copied from the portal's glyphs. | `core/bc250_core/symbols.py` |
| 35 | 05-12 00:19 | core | `gaming.py`: `THEME`, a black design with silver `#c0c0c0` text and `#333333` lines, the gaming blue as accent. `BAD` is orange `#ef6c00` in place of red. `state_symbol()`, `about_symbol()`, `popup_link()`, `surface_style()`. Text on the blue is silver, not white. | `core/bc250_core/gaming.py` |
| 36 | 05-12 00:19 | core | `InfoButton.border()` gives the frame of its text. Core's own look stays the same. `create_app()`'s docstring names the managers' theme. | `core/bc250_core/widgets.py`, `app.py` |
| 37 | 05-12 00:19 | the seven emulator managers | Installed, Controller and Steam are state symbols, blue when fine and orange otherwise. shadNet (shadPS4) and RPCN (RPCS3) have a globe, after Steam. An info symbol at the end has the version and the release notes and Wiki links. The version left the title. The links line under the pills, the states' spacer and `place_states()` are gone. | each `main_window.py` |
| 38 | 05-12 00:19 | the seven emulator managers | `__main__.py` passes `style.THEME` to `create_app()`, so the window is black whatever the theme. Red `#c62828` is `style.BAD` in the windows, saves pages and dialogs. The saves pages take `style.surface_style()`. | `__main__.py`, `*_page.py`, `*_dialog.py` |
| 39 | 05-12 00:19 | the seven emulator managers | The tests' `qapp` sets `style.THEME`. The tests check the symbols, the info text and orange. PCSX2's test of the links line is gone. | `tests/` |
| 40 | 05-12 00:19 | portal | The Settings page: pills 300 by 84 at 1080p (`PILL_W`, `SETTING_H`), five to a row (`SETTING_COLUMNS`), no line beside them. `SETTING_LINES` and `setting_lines` are gone. The Weather tooltip names Open-Meteo with a place too. | `bigpicture.py`, `main_window.py`, `tests/` |
| 41 | 05-12 00:19 | wiki, tools | The managers' chapters describe the symbols and the black window. The Portal chapter describes the rows. Architecture and Development describe `symbols.py` and the black design. `tools/make_design.py` lists the managers' colors. DESIGN.md and ALL-TESTS.md are written again. | `docs/`, `tools/make_design.py` |

## BC-250 LED Manager

Built on 05-12-2026, not released yet.

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 42 | 05-12 02:52 | core | `symbols.py`: `RING` and `ring(theme)`. A round symbol's ring is `#333333` in a dark theme and the theme's edge in a light one. In Gunmetal and Warm the ring could not be seen on the black window. A test checks every theme. | `core/bc250_core/symbols.py`, `core/tests/test_symbols.py` |
| 43 | 05-12 03:02 | led | A new app, BC-250 LED Manager, key `led`, in Sustainable. It sets what the Ethernet port's LEDs show, through the kernel's netdev trigger. `leds.py` reads them, `lights.py` names the board's seven LEDs from left to right, `helper.py` runs as root through pkexec, `drawings.py` has the symbols' signs. | `apps/led/` |
| 44 | 05-12 03:02 | led | The window: the title alone, three round symbols (state, read again, info with the version), two boxes and the Read, Apply and Restore pills, then a row per LED with a dot in its color. An LED that cannot be set has a permanent dot. | `apps/led/led_manager/main_window.py` |
| 45 | 05-12 03:02 | led | Apply saves the setting in `/etc/bc250-led` and turns on `bc250-led.service`, which sets the LEDs again at each start-up. Restore and the installer's `--uninstall` remove it. | `helper.py`, `install.sh`, `tools/installer-tests/led.sh` |
| 46 | 05-12 03:02 | portal | `[apps.led]` in `apps.toml`, marked `changes_board` with its `board_change` text. The wiki chapter opens with the same text. | `portal/apps.toml`, `docs/apps/led.md` |
| 47 | 05-12 03:02 | wiki, tools, dev/deps | The app's chapter, the home page, the apps lists, the README and the bug report's list name the app. The Deps catalog names it for pkexec. The Development chapter names `ring()`. DESIGN.md and ALL-TESTS.md are written again. | `docs/`, `README.md`, `dev/deps`, `.github/ISSUE_TEMPLATE/bug_report.yml` |

The LED names and colors in `lights.py` were read from a BC-250. Another device's suite needs its own list, read
from its board. Without one the app lists the network LEDs as LED 1, LED 2 and so on.

## Nexus Marketing is Nexus Website

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 48 | 05-12 03:10 | dev/website | Nexus Marketing for BC-250 is Nexus Website for BC-250. Folder `dev/website`, package `nexus_website`, ID `nexus-website`, pictures `nexus-website.webp` and `-128.png`, installer test `tools/installer-tests/website.sh`. | `dev/website/`, `tools/installer-tests/` |
| 49 | 05-12 03:10 | dev/dash, wiki, tools | The Dashboard, its tests, the README, `requirements-dev.txt` and `tools/portal_shots.py` name it. The wiki's Dashboard chapter has the section Website, with the anchor `#website`. The tile comes last, by name. | `dev/dash`, `docs/development/dashboard.md`, `README.md` |
| 50 | 05-12 03:10 | workspace | `CLAUDE.md` has a new rule 2, what to check before a release. Every later rule moved up one number. | `CLAUDE.md` |

## The apps' design: silver, CU Unlock's pills and symbols, the version in the info symbol, no red

Built on 05-12-2026, not released yet. The portal keeps its own pills, menus and white i.

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 51 | 05-12 13:08 | core | `theme.py`: the text of Gunmetal and Warm is silver `#c0c0c0`. `THEMES` holds the apps' themes, with CU Unlock's sheen `#1a1a1a` to `#0a0a0a` and a black menu in the dark ones. `PORTAL_THEMES` holds the portal's, with its old pills and Qt's menus. New `Theme` fields `menu`, `red` and `round_symbols`. `ring()` moved here from `symbols.py`. | `core/bc250_core/theme.py` |
| 52 | 05-12 13:08 | core | No red: `RED` is `ORANGE` `#ef6c00`, and `ACTIVE_RED` is orange with `#f57c00` under the pointer. `LED_RED` `#c62828` is a real LED's red. `state_colour()` gives a theme's own red where it has one. | `core/bc250_core/theme.py`, `widgets.py`, `settings_page.py`, `builds_dialog.py` |
| 53 | 05-12 13:08 | core | `widgets.RoundSymbol`: CU Unlock's round symbol, 28 px. `InfoButton`, `RefreshButton` and the new `ShareButton` use it. A theme with `round_symbols=False` keeps the filled 22 px look. `symbols.RoundSymbol` adds the drawings on it. | `core/bc250_core/widgets.py`, `symbols.py` |
| 54 | 05-12 13:08 | core | `AppHeader(name, version, info)`: no version in the title. Its info symbol at the right end shows the version, then `info`. `set_info()`, `about()`. `add_action()` puts an action before the info symbol. `CardWindow` uses the header's info symbol. `gaming.THEME` has the black menu. | `core/bc250_core/widgets.py`, `card.py`, `gaming.py` |
| 55 | 05-12 13:08 | core, dev | `nexus.RED` `#c62828`. `NEXUS` keeps its red and its filled symbols. The development apps import `RED` from `nexus.py`. | `core/bc250_core/nexus.py`, `dev/*/main_window.py` |
| 56 | 05-12 13:08 | portal | It passes `PORTAL_THEMES` to `create_app()` and `switch_theme()`. Its text is silver. Its red is orange. Its `TitleInfo` keeps the white box with its own `paintEvent`. | `portal/bc250_portal/__main__.py`, `main_window.py`, `bigpicture.py` |
| 57 | 05-12 13:08 | every app | The version left the title for the info symbol. Bluetooth Manager, Password Generator, Quickfix, SSD Check and VRAM Manager put their info text in it with `set_info()`. Board Test, GPU Manager and Upscaler have an info symbol now. Persistent ACPI's About button and `AboutDialog` became the info symbol and `ABOUT`. CU Unlock, Core Unlock and the GPU sweep put the version in their info text with `about()`. | the apps' `main_window.py` |
| 58 | 05-12 13:08 | every app | The reds are orange: `#c62828` to `#ef6c00`, `#e57373` to `#ffb74d`, `#8b0000` to `#ef6c00`. LED Manager's LEDs use `LED_RED`. The Turing screen's picture, Board Test's graph lines and Controller's light-bar colors stay. | the apps |
| 59 | 05-12 13:08 | core apps | Core Unlock and the GPU sweep use core's `RoundSymbol`, `RefreshButton` and `ShareButton`. Controller's specifications i is a `RoundSymbol`. DatStation's and Quiz's menus are black. Quiz's button sheen is CU Unlock's. CU Unlock's `design.BLACK` has the black menu. | `apps/cores`, `apps/gpu`, `apps/controller`, `apps/datstation`, `apps/quiz`, `apps/compute` |
| 60 | 05-12 13:08 | wiki, tools | The Architecture and Development chapters, the Portal chapter's reds and the app chapters that named red. `tools/make_design.py` lists the new colors. `tools/portal_screenshot.py` and `tools/portal_tour.py` start the portal with `PORTAL_THEMES`. DESIGN.md and ALL-TESTS.md are written again. | `docs/`, `tools/` |

## The portal's Development tab

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 61 | 05-12 23:14 | portal | A Development tab comes last, with the line "Dashboard for development only." Its one tile, Development Board, has the Nexus icon `portal/images/nexus.webp` and is no app. A press starts the dashboard's launcher `~/.local/bin/<dashboard app ID>`. Without it the icon is gray and a press says to run `dev/dash/install.sh`. `BigPicture._add_page()`, `dashboard`, `dashboard_requested`, `set_dashboard()`, `DEVELOPMENT`. `MainWindow.open_dashboard()`, `show_dashboard()`, `DASHBOARD_LAUNCHER`. | `portal/bc250_portal/bigpicture.py`, `main_window.py`, `__init__.py`, `manifest.py`, `portal/tests/test_window.py` |
| 62 | 05-12 23:14 | wiki, README | The Portal, Apps and Dashboard chapters and the README describe the Development tab. The Apps chapter lists the dashboard's tools as a list. ALL-TESTS.md is written again. | `docs/portal.md`, `docs/apps/index.md`, `docs/development/dashboard.md`, `README.md` |

## The portal's default design: colors, sizes and fonts

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 63 | 05-12 23:32 | portal | `design.py` is the portal's default design: every size and font of the view, with `Size(full, least)` and `.at(scale)`. Its colors stay in core's `PORTAL_THEMES`. `bigpicture.py`, `main_window.py` and `tour.py` import the values from it. Nothing on screen changed (32 pictures, pixel for pixel). `tests/test_design.py` is new. | `portal/bc250_portal/design.py`, `bigpicture.py`, `main_window.py`, `tour.py`, `portal/tests/test_design.py` |
| 64 | 05-12 23:32 | tools, wiki | `tools/make_design.py` writes DESIGN.md's section on the portal's sizes and fonts from `design.py` (`portal_sizes()`). The Architecture chapter and the Development chapter's Colors section name the file. ALL-TESTS.md is written again. | `tools/make_design.py`, `DESIGN.md`, `docs/development/` |
| 65 | 05-12 23:41 | core | `Theme` has a `portal` field, a `PortalColors` with the portal's own colors. `PORTAL_COLORS` holds the values and every theme of `PORTAL_THEMES` carries it. The apps' themes carry it too, unused. A theme the portal never uses has `None`. | `core/bc250_core/theme.py` |
| 66 | 05-12 23:41 | portal | `looks.colors()` returns the shown theme's `PortalColors`. `bigpicture.py` and `tour.py` take every color from it or from the theme. Nothing on screen changed (24 pictures, pixel for pixel). `tests/test_design.py` fails on a color written into the code. | `portal/bc250_portal/looks.py`, `bigpicture.py`, `tour.py` |
| 67 | 05-12 23:41 | tools, wiki | `tools/make_design.py` lists the portal's own colors from `theme.py` (`portal_colors()`), in DESIGN.md's section "The portal's colors, sizes and fonts". The Architecture and Development chapters name `PORTAL_COLORS`. | `tools/make_design.py`, `DESIGN.md`, `docs/development/` |

## Nexus Improvements

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 68 | 06-12 01:50 | dev/improvements | Nexus Improvements for BC-250 is a new development app. It fills in the suite's own improvements table, `IMPROVEMENTS.md` in the root of the checkout. Choose an app, type its improvements, choose its status, Open or Done, and Save writes that app's row only. Folder `dev/improvements`, package `nexus_improvements`, ID `nexus-improvements`, the Nexus icon as `nexus-improvements.webp` and `-128.png`, installer test `tools/installer-tests/improvements.sh`. In another suite the name takes that suite's device name. | `dev/improvements/`, `tools/installer-tests/improvements.sh` |
| 69 | 06-12 01:50 | suite root | `IMPROVEMENTS.md` moved from the workspace into the checkout's root. Each suite keeps a table of its own, with a row for each of its apps. | `IMPROVEMENTS.md` |
| 70 | 06-12 01:50 | dev/dash, wiki, tools | The Dashboard's About text, its tests and README list the app. The tile comes after Nexus Garbage Remover, by name. The wiki's Dashboard chapter has the section Improvements, with the anchor `#improvements`. The Development chapter, the README, `requirements-dev.txt`, `DESIGN.md` and `ALL-TESTS.md` list it. | `dev/dash`, `docs/development/`, `README.md`, `requirements-dev.txt`, `DESIGN.md`, `ALL-TESTS.md` |

## The upstream check moved into Nexus Dependencies

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 71 | 06-12 03:51 | dev/deps | Nexus Dependencies checks the other releases the apps pin. A new **Pinned releases** heading has a card per pin. Webcam firmware is under Firmware, and Emulator downloads under Emulators. The reminder names what moved once. A pin whose app is not in the checkout has no card. | `dev/deps/nexus_deps/pins.py`, `main_window.py`, `__main__.py`, `system.py`, `dev/deps/tests/test_pins.py`, `test_fixes.py` |
| 72 | 06-12 03:51 | tools, workflows | `tools/check_upstream.py`, its test and `.github/workflows/upstream.yml` are removed. `tools/move_pin.py` and `tools/move_requirement.py` hold the code they used from it. The package cap tests moved to `test_move_requirement.py`. | `tools/`, `tools/tests/`, `.github/workflows/` |
| 73 | 06-12 03:51 | wiki | The Development chapter, its GitHub settings page and the Dashboard chapter name Nexus Dependencies where they named the tool and the weekly workflow. | `docs/development/` |
| 74 | 06-12 03:59 | dev/dash | The **Close issues** tile and its dialog no longer name the weekly Upstream review and Backlog review. | `dev/dash/nexus_dashboard/issues.py`, `main_window.py` |
| 75 | 06-12 04:06 | tools, apps/ssd | `tools/text_check.py` no longer skips `MIGRATION.md`, and a comment in SSD Check no longer names it. The file does not exist. | `tools/text_check.py`, `apps/ssd/ssd_check/rated.py` |
| 76 | 06-12 04:08 | disclaimer | The disclaimer names KytyPS5-Native among the emulators, after shadPS4. The KytyPS5 Manager's README got the Disclaimer section. | `tools/mkdocs/disclaimer.py`, every `## Disclaimer` section |
| 77 | 06-12 04:14 | wiki | The Privacy page names the KytyPS5 Manager among the managers that ask GitHub for the newest release. | `docs/privacy.md` |

## The Portal Tour: orange, and in sync

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 78 | 06-12 05:25 | tools | The Portal Tour's picture, caption and voice keep together. What follows a `say()` is that caption's picture. The next `say()` waits for the voice, and a tip or a menu stays until then. `--timeline` prints the tour's events and where the three part, and `--pace` gives it a voice by the word. | `tools/portal_tour.py`, `tools/tour_frames.py`, `tools/tests/test_tour_sync.py` |
| 79 | 06-12 05:25 | tools | A test fails on a color word that core's `theme.py` no longer draws. The tour's fingerprint covers core's `theme.py`. | `tools/tests/test_color_words.py`, `tools/tests/test_portal_tour_stamp.py`, `tools/portal_tour.py` |
| 80 | 06-12 05:25 | portal | The texts and comments say orange where they said red: the updates notice's tip, the Restart button's tip. | `portal/bc250_portal/`, `portal/tests/test_window.py` |
| 81 | 06-12 05:25 | website | The copy and the article say "An orange dot as soon as an update is out". | `dev/website/nexus_website/copy.md`, `bc250-bazzite-suite/index.html` |
| 82 | 06-12 05:25 | wiki | The Development chapter describes the tour's sync, `--timeline`, the color test and the wider fingerprint. `DESIGN.md` and `ALL-TESTS.md` are written again. | `docs/development/index.md`, `DESIGN.md`, `ALL-TESTS.md` |
| 83 | 06-12 05:35 | tools | In the Portal Tour the app with an update is System Overlay, in the first view's top row, so the dot shows while its caption is spoken. | `tools/portal_tour.py` |
| 84 | 06-12 05:35 | tools | The color test also reads the texts the apps and core show and the wiki's user pages. `FACTS` names the files with a red that is a fact. | `tools/tests/test_color_words.py` |
| 85 | 06-12 05:35 | check, gpu | Texts say orange where they said red: Board Test's free space tip and run comparison, and the GPU Manager's Help on the Performance mode toggle. | `apps/check/board_test/sysoverview.py`, `runhistory.py`, `apps/gpu/gpu_governor/help.py` |
| 86 | 06-12 05:53 | core | `ALARM_RED`, `#c62828`, is the one exception to "no red": the second step of a state that has two. | `core/bc250_core/theme.py` |
| 87 | 06-12 05:53 | overlay, controller | A temperature from 90 °C and a battery at 10 % or less are red again, in `ALARM_RED`. The wiki's chapters say so. | `apps/overlay/system_overlay/overlay.py`, `apps/controller/controller/battery.py`, `docs/apps/overlay.md`, `docs/apps/controller.md` |
| 88 | 06-12 05:53 | every app, core | Comments and docstrings say orange where the code draws orange. Nothing on screen changes. | the emulator managers' `main_window.py`, `apps/sftp`, `apps/vram`, `core/bc250_core/widgets.py`, tests |
| 89 | 06-12 05:53 | tools, wiki | `DESIGN.md` and the Architecture page name `ALARM_RED`. The color test lets the two chapters say red. | `tools/make_design.py`, `tools/tests/test_color_words.py`, `docs/development/architecture.md` |
| 90 | 06-12 06:24 | tools, wiki | The Portal Tour's caption on the Wallpaper pill says "the portal's example", as the portal starts without a wallpaper. The voice says the A button as the letter's name and "Settings" for ☰. `SPOKEN` has "A or Enter" and "☰". | `tools/portal_tour.py`, `tools/tour_frames.py`, `tools/tests/test_tour_frames.py`, `docs/development/index.md` |
| 91 | 06-12 06:28 | tools, wiki | The Portal Tour chooses Example wallpaper in the Wallpaper pill's menu before it moves Transparency. A caption says the example fills the screen under the veil. The Portal Tour page says so. | `tools/portal_tour.py`, `docs/portal-tour.md` |
| 92 | 06-12 07:12 | tools, wiki | The Portal Tour's voice says CEC letter by letter: `SPOKEN` has `"CEC"`. The caption on the controller says "the joystick". The Development chapter names CEC. | `tools/tour_frames.py`, `tools/portal_tour.py`, `docs/development/index.md` |
| 93 | 06-12 07:19 | portal, wiki | The Management tab's tip names the Turing Smart Screen in place of "a USB stats screen". The Categories page says the same. The Portal page says "the joystick". | `portal/bc250_portal/main_window.py`, `docs/apps/categories.md`, `docs/portal.md` |

## Nexus Dashboard in the portal's Big Picture design

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 94 | 11-12 13:43 | dev/dash, wiki | The dashboard has the portal's Big Picture layout in Nexus's colors and opens fullscreen. `bigview.py` copies the portal's sizes, and `test_bigview.py` compares them with `design.py`. Minimize and close sit at the top right. Development and Test local apps are tabs. A development app's tile leaves out Nexus and for BC-250. The keys and a controller work the view, the controller through core's `exit_keys`. The Dashboard chapter and `DESIGN.md` describe it. | `dev/dash/nexus_dashboard/bigview.py`, `main_window.py`, `__main__.py`, `dev/dash/tests/`, `docs/development/dashboard.md`, `DESIGN.md`, `tools/make_design.py`, `ALL-TESTS.md` |

## Nexus Dashboard without Close issues

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 95 | 11-12 14:30 | dev/dash, dev/nrt, wiki | The Close issues tile, its dialog and its tests are gone. `MainWindow` takes no `issues_source`. The Dashboard chapter and the README no longer name it. | `dev/dash/nexus_dashboard/issues.py` (deleted), `main_window.py`, `dev/dash/tests/test_issues.py` (deleted), `test_main_window.py`, `dev/dash/README.md`, `docs/development/dashboard.md`, `dev/nrt/nexus_release_tool/main_window.py`, `ALL-TESTS.md` |

## The tests import their PyQt6 modules first, and the local CI installs one job at a time

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 96 | 11-12 16:42 | tools, every tests folder, wiki | Every `tests/conftest.py` imports the PyQt6 modules its folder uses before a widget exists, in a `for module in (...)` line. A first import while widgets exist crashed Python now and then. `test_qt_imports.py` names each module a `conftest.py` misses. `new_app.py` writes the line for a new app. In `ci_local.py` a step that installs has the venv to itself, as jobs with the same requirements share it. | `tools/tests/test_qt_imports.py` (new), each `tests/conftest.py`, `tools/new_app.py`, `tools/ci_local.py`, `tools/tests/test_ci_local.py`, `docs/development/architecture.md`, `docs/development/index.md`, `ALL-TESTS.md` |

## Memory Manager's memory review

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 97 | 12-12 04:36 | vram, wiki, tools | The memory review reads the journal of the last 30 days for the kernel's kills, the guard's kills, crashes and the GPU's errors. It names what each kernel kill was short of. The watcher's `main()` starts it every six hours and it writes `review.json`. `--purge` and the installer test name the file. The window does not show it yet. | `apps/vram/vram_manager/review.py`, `watch.py`, `install.sh`, `tests/test_review.py`, `tools/installer-tests/vram.sh`, `docs/apps/vram.md`, `docs/development/memory-manager.md` |
| 98 | 12-12 04:48 | vram, wiki | The window opens on an Overview tab that names the running profile and shows the review's findings as cards. The header holds only the title and one line, with the symbols at the right end. The boxes and the state word moved to the Overview tab. | `overview.py`, `steps.py` (`Card`), `main_window.py`, `tests/test_overview.py`, `docs/` |
| 99 | 12-12 04:48 | vram, wiki | The learning steps count the review's kernel kills during a game (`learn.with_events`, `learn.pending`). The watcher names a prepared change once (`offer_change`, `State.told`). A game started outside Steam counts as a game (`watch.game_of`, `Session.game`). The sessions keep 200 games beside 50 other programs. | `learn.py`, `watch.py`, `review.py`, tests, `docs/` |
| 100 | 12-12 04:53 | vram | Four text fixes. The learned table says "Changed outside the learning steps". Step 3 says when round 1's sessions left the records. A note about a change shows only in its boot (`set_outcome`, `outcome`). A program's name shows without systemd's escapes and with the home folder as ~ (`watch.shown_name`). The Overview's state word shows only while something waits. | `main_window.py`, `watch.py`, `programs_dialog.py`, tests |
| 101 | 12-12 12:32 | vram, wiki | The Learning, Advanced and Log tabs are built from the Overview's cards (`steps.py`: `Card`, `Rows`, `Setting`, `StepLines`). `StepRow`, the tables and every `QPushButton` and `QGroupBox` of the window are gone. The state card holds the step's pill (`state_card`, `state_title`). Profiles come first on the Advanced tab and the running one says "Runs now". The Log opens on what went wrong (`log_row`, `log_shown`, `log_count`). Labels changed: Apply, Read, Delete and the profiles' names. | `vram_manager/steps.py`, `vram_manager/main_window.py`, `tests/test_main_window.py`, `docs/apps/vram.md`, `docs/development/memory-manager.md`, `DESIGN.md`, `ALL-TESTS.md` |
| 102 | 12-12 12:50 | vram, wiki | The Advanced tab is three tabs: Profiles, GPU memory and System memory (`pages`, `targets`). Each profile is a card with a Write pill (`profile_cards`, `PROFILE_FOR`, `refresh_profiles`, `running_key`). `advanced`, `advanced_scroll` and the Profiles card of row 101 are gone. | `vram_manager/main_window.py`, `vram_manager/steps.py`, `vram_manager/overview.py`, `tests/test_main_window.py`, `docs/apps/vram.md`, `docs/development/memory-manager.md`, `ALL-TESTS.md` |
| 103 | 12-12 12:54 | website | Memory Manager's line says that it shows what the board runs. The article in the suite's website folder is written again. | `dev/website/nexus_website/copy.md`, the website folder's `index.html` |
| 104 | 12-12 13:02 | vram, portal, wiki | Memory Manager's Changes the board text names the Delete pill in place of "Delete swap file". The wiki's line on undoing the swap layout says **Delete**. | `portal/apps.toml`, `docs/apps/vram.md` |
| 105 | 12-12 13:08 | vram, deps | Memory Manager's README no longer says it records with the suite's guard, and names the learning and the memory review. The Deps catalog lists the app under journalctl, as optional. | `apps/vram/README.md`, `dev/deps/nexus_deps/catalogs/<suite>.toml` |
| 106 | 12-12 13:12 | vram, deps | The Log tab's last line is three sentences, without the colon. The Deps catalog lists Memory Manager under systemctl, notify-send and sudo, and under rpm-ostree in bc250-bazzite and pkexec in ps5-bazzite. ps5-bazzite's catalog gained the swap layout's six tools. | `vram_manager/main_window.py`, `tests/test_main_window.py`, `dev/deps/nexus_deps/catalogs/<suite>.toml`, `dev/deps/tests/` |
| 107 | 12-12 13:31 | vram | The questions of step 4 and of Undo say "The board restarts 15 s after the app writes the change." and "... writes the setting." in place of "after the write". | `vram_manager/main_window.py`, `tests/test_main_window.py` |

## Nexus Garbage Remover's five more places

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 108 | 13-12 00:03 | dev/garbage, wiki | Five more places are in the list: uv's download cache, dnf's cache, VS Code's extension downloads, each `~/.cache/*-ci-local` folder and Claude Code's conversations. `Garbage` has `level`, and `measure` takes it, so each project's `memory` folder stays and is not counted. ps5-bazzite has the same change. bc250-windows has four of them in its own code, without dnf's cache. | `dev/garbage/nexus_garbage_remover/garbage.py`, `dev/garbage/tests/test_garbage.py`, `docs/development/dashboard.md` |

## The portal's Start at login

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 109 | 14-12 12:11 | portal, wiki, website | Start at login is the tenth pill on the Settings page. On, it writes the XDG autostart entry `~/.config/autostart/<portal id>.desktop`, which runs the portal's launcher at login. Off removes it, and an entry marked `Hidden=true` counts as off. `install.sh --uninstall` removes the entry. The wiki's Portal chapter and the article's Portal list name it. ps5-bazzite has the same change. | `portal/bc250_portal/autostart.py`, `portal/bc250_portal/main_window.py`, `portal/install.sh`, `portal/tests/test_autostart.py`, `portal/tests/test_bigpicture.py`, `portal/tests/test_window.py`, `tools/installer-tests/portal.sh`, `docs/portal.md`, `dev/website/nexus_website/copy.md` |

## The portal's Wallpaper picker

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 110 | 14-12 15:56 | portal, wiki, tools | Choose a wallpaper… opens a picker on `~/Pictures/Wallpapers`: a 640 x 360 preview, ◀ ▶, Left and Right on the keyboard and the controller, Apply this wallpaper? Yes/No, Open folder. The portal makes the folder at start with the example in it, once. The kept copy is WebP at quality 85, else the file as it is. Choose a picture… and Used before are gone. `wallpaper-source` records where the copy came from. The Portal Tour's caption names the folder. ps5-bazzite has the same change. | `portal/bc250_portal/wallpaper.py`, `portal/bc250_portal/main_window.py`, `portal/bc250_portal/__main__.py`, `portal/bc250_portal/design.py`, `portal/tests/test_window.py`, `tools/portal_tour.py`, `docs/portal.md`, `DESIGN.md`, `ALL-TESTS.md` |
| 111 | 14-12 16:22 | portal, wiki | A second picture ships: `portal/images/wallpaper-braila-christmas.webp`, the owner's own photo, cropped to 3840 x 2160 and saved as WebP at quality 85 without metadata. `wallpaper.SHIPPED` lists both pictures. A new `~/Pictures/Wallpapers` gets both. ps5-bazzite has the same change. | `portal/images/wallpaper-braila-christmas.webp`, `portal/bc250_portal/wallpaper.py`, `portal/tests/test_window.py`, `docs/portal.md`, `ALL-TESTS.md` |
| 112 | 14-12 16:30 | tools, nrt, wiki | `tools/record-tour.sh` and `tools/portal_tour.py` have `--wiki-only`: the wiki's copy, its poster and the stamp, nothing in `~/Videos`. NRT's Record new video now uses it, so a release makes one video. A recording by hand is unchanged. ps5-bazzite has the same change. | `tools/record-tour.sh`, `tools/portal_tour.py`, `tools/tests/test_record_tour.py`, `dev/nrt/nexus_release_tool/flow.py`, `docs/development/index.md`, `docs/development/releases.md`, `ALL-TESTS.md` |

## Gunmetal Waves

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 113 | 14-12 18:03 | core, portal, wiki, tools | The theme `gunmetal-waves`, labeled Gunmetal Waves, follows Gunmetal in `THEMES` and `PORTAL_THEMES`. It is Gunmetal with six slow wave lines in the logo's purple and the suite's orange, each with a wide glow, drawn 90 % transparent. Only the portal's main view draws them, and only without a wallpaper. The apps and the portal's other windows look as in Gunmetal. Its values are `WAVES`, a `WaveLook` in `theme.py`. Core's new `waves.py` has `WaveSurface`, which draws each line's glow once as a strip one column wide and stamps it along the wave, about 5 ms a frame at 1920 x 1080. Frames come 10 times a second, only while the portal has the focus. Otherwise the view keeps its last frame. `DESIGN.md` lists the theme and a new kind, line tint. The website says Four themes. ps5-bazzite has the same change, with its own `ps5_core` and `test_main_window.py`. bc250-windows keeps its own design. | `core/bc250_core/theme.py`, `core/bc250_core/waves.py`, `core/tests/test_waves.py`, `core/tests/test_theme.py`, `portal/bc250_portal/looks.py`, `portal/tests/test_bigpicture.py`, `portal/tests/test_window.py`, `tools/make_design.py`, `DESIGN.md`, `design/colors/`, `docs/portal.md`, `docs/development/architecture.md`, `docs/development/index.md`, `ALL-TESTS.md`, `dev/website/nexus_website/copy.md`, `bc250-bazzite-suite/index.html` |

## Gunmetal's particles

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 114 | 14-12 19:15 | core, portal, wiki, tools | Gunmetal carries `PARTICLES`, a `ParticleLook` in `theme.py`. The other themes have none. Core's new `particles.py` has `ParticleSurface`, which draws small glowing orange particles with a long smoky tail on one widget. Each particle is a picture drawn once. Frames come 20 times a second, only while the portal has the focus. The portal's view has one. A new **Particles** pill on the Settings page, after Wallpaper, turns them on, saved as `portal/particles`. The pill is No and grayed out in another theme and while a wallpaper shows. `DESIGN.md` lists the four colors. ps5-bazzite has the same change, with its own `ps5_core`. bc250-windows keeps its own design. | `core/bc250_core/theme.py`, `core/bc250_core/particles.py`, `core/tests/test_particles.py`, `core/tests/test_theme.py`, `portal/bc250_portal/looks.py`, `portal/bc250_portal/main_window.py`, `portal/tests/test_bigpicture.py`, `portal/tests/test_window.py`, `tools/make_design.py`, `DESIGN.md`, `design/colors/`, `docs/portal.md`, `docs/development/architecture.md`, `docs/development/index.md`, `ALL-TESTS.md` |

## Nexus Release Tool's small banners and its clock

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 115 | 16-12 01:11 | nrt, wiki | Only a command that commits or pushes starts the Current release box (`flow.starts_clock`). The recording of the portal video started it before. bc250-windows has the same change. | `dev/nrt/nexus_release_tool/flow.py`, `release_page.py`, `dev/nrt/tests/test_flow.py`, `docs/development/releases.md` |
| 116 | 16-12 01:11 | nrt, website, deps, wiki | Two orange banners, 28 px high, side by side. **Record new video** has the button **Record**. **Release the website** shows while the suite's website is behind the checkout, with the reason in its tooltip. It holds no release. NRT asks `python -m nexus_website --check` (`flow.website_reason`, `behind` in Nexus Website). bc250-windows has the same change. | `dev/nrt/nexus_release_tool/flow.py`, `release_page.py`, `dev/nrt/tests/`, `dev/website/nexus_website/__main__.py`, `main_window.py`, `dev/website/tests/test_main_window.py`, `dev/deps/nexus_deps/catalogs/<suite>.toml`, `dev/deps/tests/test_window.py`, `docs/development/` |

## Gunmetal's drifting particles

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 117 | 16-12 02:14 | core, portal, website, wiki, tools | Gunmetal carries `DRIFT`, a `DriftLook` in `theme.py`. The other themes have none. Core's new `drift.py` has `DriftSurface`, a `ParticleSurface`. It draws orange particles in eight sizes that drift and follow the controller's motion, 30 frames a second, only while the portal has the focus. A new **Particles II** pill on the Settings page, after Particles, turns them on, saved as `portal/particles_2`. Turning one of the two pills on turns the other off. The portal's `gamepad.py` reads the motion sensor with `turning()`, from the SDL pygame-ce has loaded. The sensor is on only while the particles move. `DESIGN.md` lists the colors. The Portal Tour shows the pill. ps5-bazzite needs the same change, with its own `ps5_core`. | `core/bc250_core/theme.py`, `core/bc250_core/drift.py`, `core/tests/test_drift.py`, `core/tests/test_theme.py`, `portal/bc250_portal/gamepad.py`, `portal/bc250_portal/looks.py`, `portal/bc250_portal/main_window.py`, `portal/tests/test_bigpicture.py`, `portal/tests/test_window.py`, `tools/portal_tour.py`, `tools/make_design.py`, `DESIGN.md`, `dev/website/nexus_website/copy.md`, `docs/portal.md`, `docs/portal-tour.md`, `docs/development/architecture.md`, `docs/development/index.md`, `ALL-TESTS.md` |

## The Portal Tour's captions

| # | When | Where | Change | Files |
|---|---|---|---|---|
| 118 | 16-12 06:11 | portal, tools, website, wiki | The Portal Tour names the battery indicator, with its tip. The weather's place is Brăila in Romania, with a new `forecast.webp` and a new sample clock. `SPOKEN` says the II of Particles II as "two", and BIOS as "byoss". The portal's `CATEGORY_HINTS` has a new text for System, which the tour reads out. The wiki's home page picture shows Brăila too. The captions of Particles II, the wallpaper picker, the controller and the theme switcher are written again. The video is about six minutes long. ps5-bazzite's tour still has the old captions for Particles II and the controller, and the old `SPOKEN`. | `portal/bc250_portal/main_window.py`, `docs/apps/categories.md`, `tools/portal_screenshot.py`, `docs/images/home/portal.webp`, `tools/portal_tour.py`, `tools/tour_frames.py`, `tools/tour/forecast.webp`, `tools/tests/test_tour_frames.py`, `dev/website/nexus_website/copy.md`, `docs/portal-tour.md`, `docs/portal.md`, `docs/development/` |

## Copied to ps5-bazzite

On 06-12-2026, rows 1 to 93 are in the working tree of ps5-bazzite, with the PS5 names and keys. They wait for the
owner's commit.

- Rows 43 to 47 are left out, since the PS5 has no LED Manager. Core's `ring()` and `LED_RED` came along.
- The rows on ACPI, ACE Queues, BIOS, DirectMesh and the VRM module are left out, since ps5-bazzite has none of
  them.
- The article in `ps5-bazzite-suite` is written again with the new stills, and waits for the owner's commit.
- The wiki's Portal Tour video is out of date until the owner records it again.
- `dev/marketing` is deleted and `dev/website` is new, which needs the owner's `git rm` and `git add`.

On 11-12-2026, rows 94 and 95 are in the working tree of ps5-bazzite.

- Nexus Dashboard for PS5 has the same Big Picture design. Its tiles leave out Nexus and for PS5.
- Its hints and tooltips keep the console's own wording, which is older than bc250-bazzite's.
- `bigview.py` and `test_bigview.py` are new, which needs the owner's `git add`.

On 11-12-2026, row 96 is in the working tree of ps5-bazzite, where it was made first.

- `tools/tests/test_qt_imports.py` is new, which needs the owner's `git add`.

On 12-12-2026, rows 97 to 102 are in the working tree of ps5-bazzite, as PS5 Memory Manager.

- The split and the limit keep the PS5's own code: the loader's `vram.txt` and `cmdline.txt`, with **Read** for
  the loader's files.
- The window has no "Writing…" state, because the loader's files are written at once.
- ps5-bazzite has no Memory Manager internals chapter, so only the app's chapter changed.
- `overview.py`, `review.py`, `test_overview.py` and `test_review.py` are new, which needs the owner's `git add`.
- Row 103 is there too. The article in `ps5-bazzite-suite` is written again, with `images/tour.webp`, which was older than the article's.
- Rows 104 to 107 are there too.
- Rows 110 and 111 are there too. ps5-bazzite keeps its own example picture and its own wording of the rules in `wallpaper.RULES`.
- Row 112 is there too.

## Copied to bc250-windows

On 06-12-2026, the rows that apply are in the working tree of bc250-windows, with Windows' names and amber. They wait
for the owner's review of the pictures and commit.

- The game managers take the suite's amber where the Bazzite managers have the gaming blue. Their state
  symbols are green when all is well and orange otherwise (owner, 06-12-2026: amber and orange were too close).
- The two managers' identical `style.py` files moved into core's `gaming.py`, pixel for pixel, before the new design.
- Portable got the black window and silver text too, with Gunmetal and Warm.
- The Development tab opens Nexus Dashboard for Windows through its Start-menu entry, which `dev\dash\install.ps1`
  writes. There is no `~/.local/bin` launcher on Windows.
- `pins.py` checks only the files the managers download: Xenia's pinned file and shadPS4's Windows SDL zip.
- The "In active development" box and the black tile menu came along, though no row lists them.
- Rows 3 to 5, 31's clb and consoles, 43 to 47, 93's Turing text and the rows on ACPI, ACE Queues, BIOS, DirectMesh,
  the VRM module, the restart button and `move_pin.py` are left out, since bc250-windows has none of them.
- The wiki's Portal Tour video is out of date until the owner records it again.
- `dev/marketing` is deleted and `dev/website` is new, which needs the owner's `git rm` and `git add`.

On 11-12-2026, row 94 is in the working tree of bc250-windows too.

- Nexus Dashboard for Windows has the same Big Picture design. Its tiles leave out Nexus and for Windows.
- Its About text no longer names a click on a header icon, as bc250-bazzite's did on 06-12-2026.
- `bigview.py` and `test_bigview.py` are new, which needs the owner's `git add`.

On 11-12-2026, row 95 is in the working tree of bc250-windows too.

- Close issues is gone from Nexus Dashboard for Windows, with `issues.py` and `test_issues.py`, which need the
  owner's `git rm`.
- `COMPARISON.md` drops row T1-27. `ACTIONS.md` row 27 no longer asks to try Close issues.
