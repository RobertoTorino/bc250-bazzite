<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-shape-outline:</span>

# App categories

An app's icon tells you what kind of app it is. Every app in the suite belongs to one of five categories. Every app
in a category has the same icon. The five categories are for these kinds of app:

- An app that keeps the board running well
- An app for graphics in games
- A system tool
- An app that manages a device, a connection, files or passwords
- An app for playing

## Why categories

- **You see at a glance what an app is for.** In the portal, the menu, on the Desktop and in Steam, the icon shows
  its kind before you read the name.
- **The suite looks like one suite.** Thirty-odd apps with thirty-odd styles would look like a pile of separate
  tools. Five icons look like one family.
- **One place to change them.** The suite keeps each category's icon once, in `icons/<category>/`. A new app picks a
  category and gets its icon. A new icon for a category reaches every app in it. How that works is in
  [Architecture and consistency](../development/architecture.md#icons).

The categories are also the [portal's](../portal.md) categories. In the portal, an app's tile is under its category's
name.

## Legend

| Icon | Category | What it stands for |
|---|---|---|
| ![](../assets/categories/sustainable.webp){ .app-icon } | **Sustainable** | The board itself: test it, watch it, tune it, unlock it, cool it, and keep it running well for a long time. Most of these apps change how the board runs. They also include an overlay and an SSD check. |
| ![](../assets/categories/graphics.webp){ .app-icon } | **Graphics** | Upscaling, async compute and mesh shaders for games on the board's GPU. |
| ![](../assets/categories/system.webp){ .app-icon } | **System** | Handy tools for the board, such as the BIOS settings and small quickfixes. |
| ![](../assets/categories/management.webp){ .app-icon } | **Management** | Manage what goes with the board. They include the Turing Smart Screen, the PS5 HD Camera as a webcam and the DualSense's firmware. Others cover the TV over HDMI-CEC, file transfer, Bluetooth pairing at boot and passwords. |
| ![](../assets/categories/gaming.webp){ .app-icon } | **Gaming** | Apps for playing games. They include the emulators, Remote Play with your console and PlayStation trivia. |

## Apps by category

Every app with its icon and its category.

| App | Category |
|---|---|
| ![](../assets/apps/check.webp){ .app-icon } [BC-250 Board Test](check.md) | Sustainable |
| ![](../assets/apps/gpu.webp){ .app-icon } [BC-250 GPU Manager](gpu.md) | Sustainable |
| ![](../assets/apps/compute.webp){ .app-icon } [BC-250 CU Unlock](compute.md) | Sustainable |
| ![](../assets/apps/cores.webp){ .app-icon } [BC-250 Core Unlock](cores.md) | Sustainable |
| ![](../assets/apps/acpi.webp){ .app-icon } [BC-250 Persistent ACPI](acpi.md) | Sustainable |
| ![](../assets/apps/vram.webp){ .app-icon } [BC-250 Memory Manager](vram.md) | Sustainable |
| ![](../assets/apps/fan.webp){ .app-icon } [BC-250 Fan Control](fan.md) | Sustainable |
| ![](../assets/apps/ssd.webp){ .app-icon } [BC-250 SSD Check](ssd.md) | Sustainable |
| ![](../assets/apps/overlay.webp){ .app-icon } [BC-250 System Overlay](overlay.md) | Sustainable |
| ![](../assets/apps/led.webp){ .app-icon } [BC-250 LED Manager](led.md) | Sustainable |
| ![](../assets/apps/flight.webp){ .app-icon } [BC-250 Flight Recorder](flight.md) | Sustainable |
| ![](../assets/apps/upscaler.webp){ .app-icon } [BC-250 Upscaler Manager](upscaler.md) | Graphics |
| ![](../assets/apps/ace.webp){ .app-icon } [BC-250 ACE Queues](ace.md) | Graphics |
| ![](../assets/apps/mesh.webp){ .app-icon } [BC-250 Mesh Shaders](mesh.md) | Graphics |
| ![](../assets/apps/benchmark.webp){ .app-icon } [BC-250 Game Benchmark](benchmark.md) | Graphics |
| ![](../assets/apps/bios.webp){ .app-icon } [BC-250 BIOS Reader](bios.md) | System |
| ![](../assets/apps/quickfix.webp){ .app-icon } [BC-250 Quickfix](quickfix.md) | System |
| ![](../assets/apps/garbage.webp){ .app-icon } [BC-250 Garbage Remover](garbage.md) | System |
| ![](../assets/apps/turing.webp){ .app-icon } [BC-250 Screen Manager](turing.md) | Management |
| ![](../assets/apps/webcam.webp){ .app-icon } [BC-250 Webcam Manager](webcam.md) | Management |
| ![](../assets/apps/controller.webp){ .app-icon } [BC-250 Controller Manager](controller.md) | Management |
| ![](../assets/apps/cec.webp){ .app-icon } [BC-250 CEC Manager](cec.md) | Management |
| ![](../assets/apps/sftp.webp){ .app-icon } [BC-250 SFTP Manager](sftp.md) | Management |
| ![](../assets/apps/btpair.webp){ .app-icon } [BC-250 Bluetooth Manager](btpair.md) | Management |
| ![](../assets/apps/password.webp){ .app-icon } [BC-250 Password Manager](password.md) | Management |
| ![](../assets/apps/consoles.webp){ .app-icon } [BC-250 PS Remote Play](consoles.md) | Gaming |
| ![](../assets/apps/clb.webp){ .app-icon } [BC-250 XB Remote Play](clb.md) | Gaming |
| ![](../assets/apps/shadps4.webp){ .app-icon } [BC-250 shadPS4 Manager](shadps4.md) | Gaming |
| ![](../assets/apps/rpcs3.webp){ .app-icon } [BC-250 RPCS3 Manager](rpcs3.md) | Gaming |
| ![](../assets/apps/ppsspp.webp){ .app-icon } [BC-250 PPSSPP Manager](ppsspp.md) | Gaming |
| ![](../assets/apps/pcsx2.webp){ .app-icon } [BC-250 PCSX2 Manager](pcsx2.md) | Gaming |
| ![](../assets/apps/vita3k.webp){ .app-icon } [BC-250 Vita3K Manager](vita3k.md) | Gaming |
| ![](../assets/apps/xenia.webp){ .app-icon } [BC-250 Xenia Manager](xenia.md) | Gaming |
| ![](../assets/apps/datstation.webp){ .app-icon } [Bazzite DatStation](datstation.md) | Gaming |
| ![](../assets/apps/kytyps5.webp){ .app-icon } [BC-250 KytyPS5 Manager](kytyps5.md) | Gaming |
| ![](../assets/apps/quiz.webp){ .app-icon } [BC-250 PlayStation Quiz](quiz.md) | Gaming |
| ![](../assets/apps/loader.webp){ .app-icon } [BC-250 Game Loader](loader.md) | Gaming |
