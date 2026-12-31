<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-view-grid-outline:</span>

# The apps

The portal installs, opens, updates and removes these apps. BC-250 Board Test and BC-250 Quickfix are always
installed, every other app is optional. They are listed by category, as the portal's tabs list them; what the icons stand for is in
[App categories](categories.md).

**Closing an app.** In every app's window **Escape** closes the window, as its close button does, and so does **B**
on a controller (Circle on a PlayStation controller): first an open menu, then a question or a dialog, then the
window itself. Where Escape already has a meaning in an app (back to the tiles in Bazzite DatStation, a level up in
BC-250 BIOS Reader), that comes first. An app that is busy asks before it closes, as always. The controller's B
needs the app to have the focus, and is left out where the controller belongs to something else: in the two Remote
Play apps (a stream's window keeps all its keys too, Escape among them), in BC-250 Controller Manager and in System Overlay. A
controller Steam Input owns sends what its desktop layout says, by default Escape for B.

**The controller in an app.** You can work every app with a controller, as you work the portal:

- The d-pad and the left stick move the focus to the nearest control in that direction. Hold a direction to repeat
  it. In a list they move through its rows first, and in an open menu through its entries.
- **A** presses what has the focus. It presses a button or a pill, checks a box, opens a list or picks the entry of
  an open menu.
- **LB** and **RB** open the tab before or after. They pass over a tab that acts at once, such as **Clear logs**.
- **B** closes an open menu, then a question or a dialog, then the window.
- The touchpad of a DualShock 4, a DualSense or a DualSense Edge moves the mouse pointer. Press the pad to click,
  and press it with two fingers on it for a right click. **Touchpad** on the portal's Settings page sets the speed.

The controller only works in the app that has the focus, and only after a moment. So the press that opened an app
never acts in it. The same apps as above leave the controller to what they do.

**Sustainable**: the board itself: test it, tune it, unlock it, cool it, and keep it running well.

| App | What it does |
|---|---|
| ![](../assets/apps/check.webp){ .app-icon } [BC-250 Board Test](check.md) | Read-only diagnostics, stress test and benchmarks. Always installed. |
| ![](../assets/apps/gpu.webp){ .app-icon } [BC-250 GPU Manager](gpu.md) | Manage the cyan-skillfish GPU governor: tuning, safe points, profiles, backups. **Changes the board.** |
| ![](../assets/apps/compute.webp){ .app-icon } [BC-250 CU Unlock](compute.md) | Tell bad CUs apart from an unstable CU unlock, and apply a tested unlock. **Changes the board.** |
| ![](../assets/apps/cores.webp){ .app-icon } [BC-250 Core Unlock](cores.md) | Tell bad CPU cores apart from an unstable core unlock, before you persist the 8C/16T unlock. **Changes the board.** |
| ![](../assets/apps/acpi.webp){ .app-icon } [BC-250 Persistent ACPI](acpi.md) | CPU C-states and frequency scaling through a persistent ACPI override (GRUB early initrd). **Changes the board.** |
| ![](../assets/apps/vram.webp){ .app-icon } [BC-250 Memory Manager](vram.md) | The VRAM split in CMOS, with the GTT, TTM limit and swap layout that go with it. **Changes the board.** |
| ![](../assets/apps/fan.webp){ .app-icon } [BC-250 Fan Control](fan.md) | A thermal guard that warns, cools and shuts down cleanly at a critical temperature, and the fans. **Changes the board.** |
| ![](../assets/apps/ssd.webp){ .app-icon } [BC-250 SSD Check](ssd.md) | The health, power cycles and power-on hours of the board's SSDs. |
| ![](../assets/apps/overlay.webp){ .app-icon } [BC-250 System Overlay](overlay.md) | CPU, GPU, refresh rate, fan and temperatures in a small window that stays on top. |
| ![](../assets/apps/led.webp){ .app-icon } [BC-250 LED Manager](led.md) | Sets what the Ethernet port's LEDs show. |
| ![](../assets/apps/flight.webp){ .app-icon } [BC-250 Flight Recorder](flight.md) | What the board does, one line per second, kept for the minutes before a crash or a freeze. **Changes the board.** |

**Graphics**: graphics features for games.

| App | What it does |
|---|---|
| ![](../assets/apps/upscaler.webp){ .app-icon } [BC-250 Upscaler Manager](upscaler.md) | Deploy HelixSR (FSR 3.1 drop-in upscaler with DLSS-style networks) into games. |
| ![](../assets/apps/ace.webp){ .app-icon } [BC-250 ACE Queues](ace.md) | Async compute for games: a patched RADV beside the system Mesa, built on the board and tested before use. **Changes the board.** |
| ![](../assets/apps/mesh.webp){ .app-icon } [BC-250 Mesh Shaders](mesh.md) | Mesh shaders for games: RADV with DirectMesh beside the system Mesa, built on the board and tested before use. **Changes the board.** |
| ![](../assets/apps/benchmark.webp){ .app-icon } [BC-250 Game Benchmark](benchmark.md) | Compares a game's frame rate on Bazzite and Windows, from a log of every frame. |

**System**: handy tools around the board.

| App | What it does |
|---|---|
| ![](../assets/apps/bios.webp){ .app-icon } [BC-250 BIOS Reader](bios.md) | The BIOS settings as the setup screen shows them, hidden menus included. Stock or modded BIOS. Read-only. |
| ![](../assets/apps/quickfix.webp){ .app-icon } [BC-250 Quickfix](quickfix.md) | Small quickfixes for one job each: Board Test's optional tools, MangoHud's config, GPU metrics, the sensors driver, the regulator's sensors, the memory map, the journal, the IOMMU, the CPU mitigations and Bluetooth's ERTM. Always installed. |
| ![](../assets/apps/garbage.webp){ .app-icon } [BC-250 Garbage Remover](garbage.md) | Finds crash dumps, the Trash and caches that fill up, and deletes what you check. |

**Management**: managing what goes with the board.

| App | What it does |
|---|---|
| ![](../assets/apps/turing.webp){ .app-icon } [BC-250 Screen Manager](turing.md) | CPU, GPU, memory, fan and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"), with the time, the date and the weather, in your own theme and colors. |
| ![](../assets/apps/webcam.webp){ .app-icon } [BC-250 Webcam Manager](webcam.md) | The PS5 HD Camera (CFI-ZEY1) as a webcam: loads its firmware at every plug-in and shows its picture, one camera or both side by side. |
| ![](../assets/apps/controller.webp){ .app-icon } [BC-250 Controller Manager](controller.md) | The DualSense and DualSense Edge: battery, firmware updates from the official server over USB, and the Edge's profiles with a backup. |
| ![](../assets/apps/cec.webp){ .app-icon } [BC-250 CEC Manager](cec.md) | Turn the TV on and off with the board, switch its input and use its remote, over HDMI-CEC. |
| ![](../assets/apps/sftp.webp){ .app-icon } [BC-250 SFTP Manager](sftp.md) | Move files between computers over SFTP, and manage the SSH server of a Bazzite host. |
| ![](../assets/apps/btpair.webp){ .app-icon } [BC-250 Bluetooth Manager](btpair.md) | Pair your Bluetooth keyboard, mouse and controllers at boot, with no USB keyboard or mouse needed. |
| ![](../assets/apps/password.webp){ .app-icon } [BC-250 Password Manager](password.md) | Makes a random password of 8 or 15 characters with a capital letter, a small letter, a number and a special character, and keeps it nowhere. |

**Gaming**: apps for playing.

| App | What it does |
|---|---|
| ![](../assets/apps/consoles.webp){ .app-icon } [BC-250 PS Remote Play](consoles.md) | Find, wake and register PS4 and PS5 consoles on the network, and start a Remote Play session. |
| ![](../assets/apps/clb.webp){ .app-icon } [BC-250 XB Remote Play](clb.md) | Stream your XBOX (Remote Play) or games from XBOX Cloud Gaming to the board, signed in with your Microsoft account. |
| ![](../assets/apps/shadps4.webp){ .app-icon } [BC-250 shadPS4 Manager](shadps4.md) | PS4 games with the shadPS4 emulator: a tested shadPS4 release, your games found (or unpacked from .pkg files) and added to Steam. |
| ![](../assets/apps/rpcs3.webp){ .app-icon } [BC-250 RPCS3 Manager](rpcs3.md) | PS3 games with the RPCS3 emulator: a tested RPCS3 build, the firmware, your games found and added to Steam. |
| ![](../assets/apps/ppsspp.webp){ .app-icon } [BC-250 PPSSPP Manager](ppsspp.md) | PSP games with the PPSSPP emulator: a tested PPSSPP release, your games found and added to Steam. |
| ![](../assets/apps/pcsx2.webp){ .app-icon } [BC-250 PCSX2 Manager](pcsx2.md) | PS2 games with the PCSX2 emulator: a tested PCSX2 release, your PS2 BIOS, your games found and added to Steam. |
| ![](../assets/apps/vita3k.webp){ .app-icon } [BC-250 Vita3K Manager](vita3k.md) | PS Vita games with the Vita3K emulator: a tested Vita3K build, the firmware and your games installed through it, added to Steam. |
| ![](../assets/apps/xenia.webp){ .app-icon } [BC-250 Xenia Manager](xenia.md) | XBOX 360 games with the Xenia emulator (experimental on Linux): a tested Xenia build, your games found and added to Steam. |
| ![](../assets/apps/datstation.webp){ .app-icon } [Bazzite DatStation](datstation.md) | PlayStation console history, system versions, region codes, user guides and news. |
| ![](../assets/apps/kytyps5.webp){ .app-icon } [BC-250 KytyPS5 Manager](kytyps5.md) | PS5 games with the KytyPS5-Native emulator. It sets up a tested KytyPS5-Native release, checks what the emulator needs from the board, finds your games and adds them to Steam. |
| ![](../assets/apps/quiz.webp){ .app-icon } [BC-250 PlayStation Quiz](quiz.md) | Play a PlayStation quiz against the clock, and keep your scores and trophies. |
| ![](../assets/apps/loader.webp){ .app-icon } [BC-250 Game Loader](loader.md) | Starts your GOG and other Windows games directly, without Steam or Heroic open. |

The tools for working on the suite run from a checkout of the repository and are not portal tiles. The portal's
Development tab opens [Nexus Dashboard for BC-250](../development/dashboard.md). The dashboard opens them all:

- Nexus Release Tool
- Nexus Dependencies for BC-250
- Nexus Installer Tests
- Nexus Sound Lab
- Nexus TTS
- Nexus Remix Studio
- the video tours
- the icons

Apps that **change the board** (unlocks, the GPU governor, GPU overclocking, the ACPI override, the VRAM split,
a patched GPU driver) change how the BC-250 runs. They are software-only and can be undone; the portal asks before it installs or opens them. Read an
app's chapter before you use it.
