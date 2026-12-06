<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Improvements per app

| App name | Description | Improvements needed | Status |
|---|---|---|---|
| BC-250 Board Test | Read-only diagnostics, stress test and benchmarks. Always installed. | | |
| BC-250 GPU Manager | Manage the cyan-skillfish GPU governor, with tuning, safe points, profiles and backups. | | |
| BC-250 Upscaler Manager | Deploy HelixSR into games. HelixSR is a drop-in upscaler for FSR 3.1 with DLSS-style networks. | | |
| BC-250 CU Unlock | Tell bad CUs apart from an unstable CU unlock, and apply a tested unlock. | | |
| BC-250 Core Unlock | Tell bad CPU cores apart from an unstable core unlock, before you persist the 8C/16T unlock. | | |
| BC-250 Persistent ACPI | CPU C-states and frequency scaling through a persistent ACPI override (GRUB early initrd). | | |
| BC-250 System Overlay | CPU, GPU, refresh rate, fan and temperatures in a small window that stays on top. | | |
| BC-250 BIOS Reader | The BIOS settings as the setup screen shows them, hidden menus included. Stock or modded BIOS. Read-only. | | |
| BC-250 ACE Queues | Async compute for games with a patched RADV beside the system Mesa. The driver is built on the board and tested before use. | | |
| BC-250 Mesh Shaders | Mesh shaders for games with RADV and DirectMesh beside the system Mesa. The driver is built on the board and tested before use. | | |
| BC-250 Memory Manager | The VRAM split in CMOS, with the GTT, TTM limit and swap layout that go with it. | | |
| BC-250 Fan Control | The fans, and a thermal guard that warns, cools and shuts down cleanly at a critical temperature. | | |
| BC-250 CEC Manager | Turn the TV on and off with the board, switch its input and use its remote, over HDMI-CEC. | | |
| BC-250 SFTP Manager | Move files between computers over SFTP, and manage the SSH server of a Bazzite host. | | |
| BC-250 Screen Manager | CPU, GPU, memory, fan and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"). | | |
| BC-250 Webcam Manager | The PS5 HD Camera (CFI-ZEY1) as a webcam. It loads its firmware at every plug-in and shows its picture. | | |
| BC-250 Controller Manager | The DualSense and DualSense Edge on the board, with battery, firmware updates from the official server and the Edge's profiles. | | |
| BC-250 RPCS3 Manager | PS3 games with the RPCS3 emulator. It sets up a tested RPCS3 build and the firmware, finds your games and adds them to Steam. | | |
| BC-250 PS Remote Play | Find, wake and register PS4 and PS5 consoles on the network, and start a Remote Play session. | | |
| BC-250 XB Remote Play | Stream your XBOX (Remote Play) or games from XBOX Cloud Gaming to the board, signed in with your Microsoft account. | | |
| BC-250 shadPS4 Manager | PS4 games with the shadPS4 emulator. It sets up a tested shadPS4 release, finds your games or unpacks them from .pkg files, and adds them to Steam. | | |
| Bazzite DatStation | PlayStation console history, system versions, region codes, user guides and news. | | |
| BC-250 PlayStation Quiz | Play a PlayStation quiz against the clock, and keep your scores and trophies. | | |
| BC-250 PPSSPP Manager | PSP games with the PPSSPP emulator. It sets up a tested PPSSPP release, finds your games and adds them to Steam. | | |
| BC-250 PCSX2 Manager | PS2 games with the PCSX2 emulator. It sets up a tested PCSX2 release and your PS2 BIOS, finds your games and adds them to Steam. | | |
| BC-250 Vita3K Manager | PS Vita games with the Vita3K emulator. It sets up a tested Vita3K build and the firmware, installs your games through it and adds them to Steam. | | |
| BC-250 Xenia Manager | XBOX 360 games with the Xenia emulator, which is experimental on Linux. It sets up a tested Xenia build, finds your games and adds them to Steam. | | |
| BC-250 SSD Check | The health, power cycles and power-on hours of the board's SSDs. | | |
| BC-250 Bluetooth Manager | Pair your Bluetooth keyboard, mouse and controllers at boot, with no USB keyboard or mouse needed. | | |
| BC-250 Quickfix | Small quickfixes for one job each. They cover Board Test's optional tools, MangoHud's config, GPU metrics, the sensors driver, the regulator's sensors, the memory map, the journal, the IOMMU and the CPU mitigations. Always installed. | | |
| BC-250 Quickfix: Quickfix | Shows the optional tools Board Test's tests use and which of them are there. It installs the missing ones. | | |
| BC-250 Quickfix: MangoHud Config | Open or create MangoHud's config, edit and save it. Turn on the FPS log Board Test reads. | | |
| BC-250 Quickfix: Fix GPU Metrics | Let the GPU governor write the real GPU load into gpu_metrics, for the overlays. | | |
| BC-250 Quickfix: Sensors Module | Load a driver for the board's SuperIO chip at every boot, for its temperatures and fans. | | |
| BC-250 Quickfix: VRM Sensors | Build and load the module that reads the voltage, current and temperature of the CPU and GPU supply. | | |
| BC-250 Quickfix: Game Memory Map | Raise vm.max_map_count, the number of memory areas a game may map. | | |
| BC-250 Quickfix: Persistent Journal | Keep the system journal on the disk, so the logs of a boot that crashed can be read after it. | | |
| BC-250 Quickfix: IOMMU Off | Keep the kernel from using the board's IOMMU, which is broken on the BC-250 (amd_iommu=off). | | |
| BC-250 Quickfix: CPU Mitigations Off | Turn off the kernel's CPU mitigations, which cost speed in games (mitigations=off). | | |
| BC-250 Quickfix: Bluetooth ERTM On | Turn on Bluetooth's ERTM mode, which sending files over Bluetooth needs (bluetooth.disable_ertm=0). | | |
| BC-250 Password Manager | Makes a random password of 8 or 15 characters, with a capital letter, a small letter, a number and a special character. It keeps the password nowhere. | | |
| BC-250 KytyPS5 Manager | PS5 games with the KytyPS5-Native emulator. It sets up a tested KytyPS5-Native release, checks what the emulator needs from the board, finds your games and adds them to Steam. | | |
| BC-250 LED Manager | Sets what the Ethernet port's LEDs show. | | |
| Nexus Dashboard for BC-250 | One door to the tools for working on the suite. Its tiles start the development apps of the checkout. | | |
| Nexus Dependencies for BC-250 | Shows the Python packages and external tools of the suite's apps installed on this machine, which apps use them, and what is missing or must be updated. | | |
| Nexus Flight Recorder | Writes down what the board does, one line per second, so the minutes before a fault are there afterward. | | |
| Nexus Garbage Remover | Finds the garbage on this machine and deletes the places you check. | | |
| Nexus Improvements for BC-250 | Fills in this table: choose an app, type its improvements and status, and save them into its row. | | |
| Nexus Installer Tests | Runs the suite's installer tests one at a time, with their live output and each one's result. | | |
| Nexus Release Tool | The suite's release front end. It writes the versions, CHANGELOG entries, pins and portal bump of a release. | | |
| Nexus Sound Lab | Makes and tries short sound effects for the suite's windows. | | |
| Nexus Remix Studio | Mixes a voice with a synthesized background and saves the result as a sound file. | | |
| Nexus TTS | Speaks an English text in a natural voice and saves the speech as a sound file. | | |
| Nexus Text Check for BC-250 | Shows what the suite's text check finds, with the files worst first and their problems per check. | | |
| Nexus Website for BC-250 | Writes an article that presents the portal and every app in it. | | |
