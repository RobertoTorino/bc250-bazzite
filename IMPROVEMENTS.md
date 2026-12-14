<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Improvements per app

| Number | App name | Description | Improvements needed | Status |
|---|---|---|---|---|
| 0 | BC250 Bazzite Suite | The suite itself: the tools for the AMD BC-250 running Bazzite, and the portal that installs, opens, updates and removes them. | Add the GPU info to the system overview.<br>Add a new theme with glowing waves.<br>Add an option to store wallpapers in a wallpapers folder.<br>Add a second default wallpaper included in the app.<br>Add an option to turn on glowing particles on the background.<br>Add an option to fill the background with small orange particles that react on moving the controller. | |
| 1 | BC-250 Board Test | Read-only diagnostics, stress test and benchmarks. Always installed. | Backgrounds black.<br>Output windows same color as the pills.<br>In Overview the buttons Show graph and Open CSV become a pill design identical to "Stop" and move to that row. So the row will look like this: Run all tests, Stop, Show graph, Open CSV.<br>The text "Hints" becomes a placeholder text in that output window like "Text output appears here."<br>Text size and weight  in the test boxes become the same as the ones in the CU unlock boxes.<br>The colors, green. blue, orange, become the same as used in CU unlock.<br>In the Help section the first page we remove the icon there.<br>In about and print results we remove the icon there. | Open |
| 2 | BC-250 GPU Manager | Manage the cyan-skillfish GPU governor, with tuning, safe points, profiles and backups. | | |
| 3 | BC-250 Upscaler Manager | Deploy HelixSR into games. HelixSR is a drop-in upscaler for FSR 3.1 with DLSS-style networks. | | |
| 4 | BC-250 CU Unlock | Tell bad CUs apart from an unstable CU unlock, and apply a tested unlock. | | |
| 5 | BC-250 Core Unlock | Tell bad CPU cores apart from an unstable core unlock, before you persist the 8C/16T unlock. | | |
| 6 | BC-250 Persistent ACPI | CPU C-states and frequency scaling through a persistent ACPI override (GRUB early initrd). | | |
| 7 | BC-250 System Overlay | CPU, GPU, refresh rate, fan and temperatures in a small window that stays on top. | | |
| 8 | BC-250 BIOS Reader | The BIOS settings as the setup screen shows them, hidden menus included. Stock or modded BIOS. Read-only. | | |
| 9 | BC-250 ACE Queues | Async compute for games with a patched RADV beside the system Mesa. The driver is built on the board and tested before use. | | |
| 10 | BC-250 Mesh Shaders | Mesh shaders for games with RADV and DirectMesh beside the system Mesa. The driver is built on the board and tested before use. | | |
| 11 | BC-250 Memory Manager | The VRAM split in CMOS, with the GTT, TTM limit and swap layout that go with it. | The logic; the UI is still not noob friendly.<br>I think I have now one profile active: PS5 Emulator profile. But I'm not sure about that. The UI does not tell me that.<br>Also the swap is not clearv, it explains what it does but what is the best setting?<br>I have a 2TB SSD with DRAM cache now, can I use it for swap, does it give me any benfit, can I use it for something else memory related?<br>Same for VRAM split, GTT limit.<br>Also we have to analyze the logs for unexpected program ends or other crashes. Same goes for the watcher we are running, results from the watcher should be analyzed. Preferred way is to automate that.<br>Also are there any other methods, fixes, changes, whatever, memory related that we can implement here to improve memory management?<br>And the goal of this app was to automate it, like a self learning service.<br>We have to improve the app more to achive our goal | Done |
| 12 | BC-250 Fan Control | The fans, and a thermal guard that warns, cools and shuts down cleanly at a critical temperature. | | |
| 13 | BC-250 CEC Manager | Turn the TV on and off with the board, switch its input and use its remote, over HDMI-CEC. | | |
| 14 | BC-250 SFTP Manager | Move files between computers over SFTP, and manage the SSH server of a Bazzite host. | | |
| 15 | BC-250 Screen Manager | CPU, GPU, memory, fan and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"). | | |
| 16 | BC-250 Webcam Manager | The PS5 HD Camera (CFI-ZEY1) as a webcam. It loads its firmware at every plug-in and shows its picture. | | |
| 17 | BC-250 Controller Manager | The DualSense and DualSense Edge on the board, with battery, firmware updates from the official server and the Edge's profiles. | | |
| 18 | BC-250 RPCS3 Manager | PS3 games with the RPCS3 emulator. It sets up a tested RPCS3 build and the firmware, finds your games and adds them to Steam. | | |
| 19 | BC-250 PS Remote Play | Find, wake and register PS4 and PS5 consoles on the network, and start a Remote Play session. | | |
| 20 | BC-250 XB Remote Play | Stream your XBOX (Remote Play) or games from XBOX Cloud Gaming to the board, signed in with your Microsoft account. | | |
| 21 | BC-250 shadPS4 Manager | PS4 games with the shadPS4 emulator. It sets up a tested shadPS4 release, finds your games or unpacks them from .pkg files, and adds them to Steam. | | |
| 22 | Bazzite DatStation | PlayStation console history, system versions, region codes, user guides and news. | Update the firmware history.<br>Add the search database. | |
| 23 | BC-250 PlayStation Quiz | Play a PlayStation quiz against the clock, and keep your scores and trophies. | Add new questions for the quiz for PlayStation 5 with the latest developments since the last question. | |
| 24 | BC-250 PPSSPP Manager | PSP games with the PPSSPP emulator. It sets up a tested PPSSPP release, finds your games and adds them to Steam. | | |
| 25 | BC-250 PCSX2 Manager | PS2 games with the PCSX2 emulator. It sets up a tested PCSX2 release and your PS2 BIOS, finds your games and adds them to Steam. | | |
| 26 | BC-250 Vita3K Manager | PS Vita games with the Vita3K emulator. It sets up a tested Vita3K build and the firmware, installs your games through it and adds them to Steam. | | |
| 27 | BC-250 Xenia Manager | XBOX 360 games with the Xenia emulator, which is experimental on Linux. It sets up a tested Xenia build, finds your games and adds them to Steam. | | |
| 28 | BC-250 SSD Check | The health, power cycles and power-on hours of the board's SSDs. | | |
| 29 | BC-250 Bluetooth Manager | Pair your Bluetooth keyboard, mouse and controllers at boot, with no USB keyboard or mouse needed. | | |
| 30 | BC-250 Quickfix | Small quickfixes for one job each. They cover Board Test's optional tools, MangoHud's config, GPU metrics, the sensors driver, the regulator's sensors, the memory map, the journal, the IOMMU and the CPU mitigations. Always installed. | | |
| 31 | BC-250 Quickfix: Quickfix | Shows the optional tools Board Test's tests use and which of them are there. It installs the missing ones. | | |
| 32 | BC-250 Quickfix: MangoHud Config | Open or create MangoHud's config, edit and save it. Turn on the FPS log Board Test reads. | | |
| 33 | BC-250 Quickfix: Fix GPU Metrics | Let the GPU governor write the real GPU load into gpu_metrics, for the overlays. | | |
| 34 | BC-250 Quickfix: Sensors Module | Load a driver for the board's SuperIO chip at every boot, for its temperatures and fans. | | |
| 35 | BC-250 Quickfix: VRM Sensors | Build and load the module that reads the voltage, current and temperature of the CPU and GPU supply. | | |
| 36 | BC-250 Quickfix: Game Memory Map | Raise vm.max_map_count, the number of memory areas a game may map. | | |
| 37 | BC-250 Quickfix: Persistent Journal | Keep the system journal on the disk, so the logs of a boot that crashed can be read after it. | | |
| 38 | BC-250 Quickfix: IOMMU Off | Keep the kernel from using the board's IOMMU, which is broken on the BC-250 (amd_iommu=off). | | |
| 39 | BC-250 Quickfix: CPU Mitigations Off | Turn off the kernel's CPU mitigations, which cost speed in games (mitigations=off). | | |
| 40 | BC-250 Quickfix: Bluetooth ERTM On | Turn on Bluetooth's ERTM mode, which sending files over Bluetooth needs (bluetooth.disable_ertm=0). | | |
| 41 | BC-250 Password Manager | Makes a random password of 8 or 15 characters, with a capital letter, a small letter, a number and a special character. It keeps the password nowhere. | | |
| 42 | BC-250 KytyPS5 Manager | PS5 games with the KytyPS5-Native emulator. It sets up a tested KytyPS5-Native release, checks what the emulator needs from the board, finds your games and adds them to Steam. | | |
| 43 | BC-250 LED Manager | Sets what the Ethernet port's LEDs show. | | |
| 44 | Nexus Dashboard for BC-250 | One door to the tools for working on the suite. Its tiles start the development apps of the checkout. | The dashboard gets the same design structure as the main portal, Big Picture Mode.<br>Test local apps get a separate tab<br>The app icons get the same size as the ones on the main dashboard.<br>The header title's font size gets the same size as the font size of the main portal.<br>The header gets  a minimize and close button like the main portal. | Done |
| 45 | Nexus Dashboard for BC-250: Portal video tour | Records the portal's video tour from the checkout. It runs about four minutes, with a voice and music, at 1080p or 4K. | Only save the video in one place when recording for a release. Do not save an extra copy in the users video's folder.<br>Create a similar portal video for Nexus dashboard. | |
| 46 | Nexus Dashboard for BC-250: Apps video tour | Records a short video tour of each app you check, from the checkout. Each runs about 40 seconds, with music, at 1080p or 4K. | Create a similar video tour for Nexus apps. | |
| 47 | Nexus Dashboard for BC-250: Convert icons | Makes a category's icons from new images, and their copies in the suite's apps. | | |
| 48 | Nexus Dashboard for BC-250: Close issues | Shows the open issues on GitHub and closes the ones you check. | This can be dropped. | Done |
| 49 | Nexus Dependencies for BC-250 | Shows the Python packages and external tools of the suite's apps installed on this machine, which apps use them, and what is missing or must be updated. | Check if we can speed up the results when starting the app, there is now a delay of 1 - 2 minutes before it shows if something needs an update.<br>Autorefresh after an update. | Open |
| 50 | Nexus Flight Recorder | Writes down what the board does, one line per second, so the minutes before a fault are there afterward. | | |
| 51 | Nexus Garbage Remover | Finds the garbage on this machine and deletes the places you check. | | |
| 52 | Nexus Improvements for BC-250 | Fills in this table: choose an app, type its improvements and status, and save them into its row. | | |
| 53 | Nexus Installer Tests | Runs the suite's installer tests one at a time, with their live output and each one's result. | | |
| 54 | Nexus Release Tool | The suite's release front end. It writes the versions, CHANGELOG entries, pins and portal bump of a release. | NRT simplified, Just pills for the steps:<br>1 Git pull<br>2 Commit (no changelog text anymore)<br>3 Push<br>4 Run CI again<br>5 Start new release<br>6 Stop run<br>7 Resume run<br>8 Device test<br>9 Publish<br>10 Not ok<br>11 Pull<br>12 Open the run<br>Rows with 4 or 5 pills each, depends on how it looks in the UI.<br>If text is missing now it goes into the popup on hover.<br>Github build info moves to the bottom in a bigger window.<br>Commands stay.<br>We should end up with a much more compact design. | Done |
| 55 | Nexus Sound Lab | Makes and tries short sound effects for the suite's windows. | | |
| 56 | Nexus Remix Studio | Mixes a voice with a synthesized background and saves the result as a sound file. | Save preset.<br>Make sound wave, so it goes from volume up to volume down, to volume up like a wave. | |
| 57 | Nexus TTS | Speaks an English text in a natural voice and saves the speech as a sound file. | | |
| 58 | Nexus Text Check for BC-250 | Shows what the suite's text check finds, with the files worst first and their problems per check. | | |
| 59 | Nexus Website for BC-250 | Writes an article that presents the portal and every app in it. | | |
