<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Analysis: BC-250 and PS5 Linux

One document with every analysis we have, so nothing is scattered. It is outside every repository.

| Part | What it is | From |
|---|---|---|
| 1 | Questions that wait for the owner | 21-11-2026 |
| 2 | The video unit on the BC-250: our own facts, the PS5 patch, others' results, a test plan | 21-11-2026 |
| 3 | BC-250 standings | 21-11-2026 |
| 4 | PS5 Linux standings, with the four open PS5 rows of the action list | 21-11-2026 |
| 5 | The first analysis, recovered word for word from the chat session | 18-11-2026 |

**How to read it (owner, 21-11-2026).** What other projects report is a lead with its own conditions, not a proven
fact. "Not worth it", "parked" and "does not work" in parts 3 to 5 are those projects' results, or a look-up's
reading of them. None of it was tested by us, except where part 2 says "measured on our board". A topic is closed
for us only after our own test on our boards. Work that is not suite work becomes a derived project.

Parts 3 to 5 were read from the projects' pages with the GitHub tools. Nothing was installed or run for them.

---

# Part 1: Questions that wait for the owner

1. **Video unit project (part 2).** Which board it runs on, and the go for the read-only first step. It lives in
   `/var/home/admin/Projects/bc250-video-unit`.
2. **`ps5-hwcon-gui`, `ps5-linux-tools` and `ps5-report` (action list, PS5 rows 26 to 28).** The comparisons are
   done, in part 4. Which of the differences to build.
3. **Leads that touch what we have.** Each is a code path to check, not a known failure:
   - Mesa 26.3 on Bazzite testing, for ACE Queues and Mesh Shaders (part 3)
   - two faults reported with the VRM driver that Quickfix now installs (part 3)
   - the fan pattern service beside the kernel's fan curve, for the guard and Board Test 57 (part 4)
   - the emulator builds of 28-11-2026, read in their source (`BC250-ANALYSIS.md`, Code paths to check)

---

# Part 2: The video unit on the BC-250

The question: can the BC-250 decode and encode video in hardware, as the PS5 board does?

## Measured on our board

Read on 21-11-2026 on the development BC-250, without root. Bazzite 45.20261117.1, kernel 7.3.4-ogc8.1, stock
P5.00 BIOS. Nothing was changed.

| Fact | Value | What it means |
|---|---|---|
| GPU | PCI device `13fe` | The PS5's is `13fb` |
| Unit in the hardware's own table | UVD 2.0.3, hardware ID 12 | The board reports the unit |
| Its base addresses | `0x7800`, `0x7E00`, `0x02403000` | The same three the PS5 has, by others' account |
| Harvest mark | `0x0`, as for the GPU, SDMA and display units | The table does not mark the unit as removed |
| Kernel log | nothing about VCN | The kernel starts no video unit |
| `vainfo` | fails: the system driver cannot start | No VA-API in hardware today |
| Firmware files | `navi10_vcn.bin` is there. None is named for this chip. | |
| GPU driver | a loadable module, `amdgpu.ko` | It can be swapped without replacing the kernel |
| Module signatures | checked, not enforced | A module we build ourselves loads |
| Kernel source | the source package of this exact kernel exists | A patched module can be built for it |
| Crash capture | netconsole and pstore are available | A freeze can be logged to a second machine |

## What the PS5 kernel patch does

Read in the source: `ps5-linux/ps5-linux-patches`, commit `8081cd8`, "Add VCN for PS5 (#38)", 08-10-2026.

- The mainline kernel has `case IP_VERSION(2, 0, 3): break;`. It starts nothing for this unit version.
- The patch adds the `vcn_v2_0` block there, only for PCI device `13fb` and only in a kernel built for the PS5.
- It loads a firmware file of its own, `amdgpu/ps5_vcn.bin` (404,544 bytes), built into the kernel. Its license
  allows redistribution in binary form.
- It adds PS5-specific code: no doorbell for the rings, the power gate opened by hand at start, a reset sequence
  of its own, and a check that the firmware became ready.
- A later commit, `20a9607` (#44), adds a patcher for that firmware.

On the PS5 board this works: the owner's image notes record `vcn_v2_0` with firmware ENC 1.24 and DEC 8, and
`vainfo` listing decode and encode. No playback test is recorded yet.

## What others report for the BC-250

Not tested by us. Each line is that project's own account.

- **A port of the PS5 patch to device `13fe`**, by the maintainer of a BC-250 kernel for CachyOS, October 2026,
  "tested on two boards". The security processor refuses the firmware with status `0xFFFF0008`. With the
  firmware loaded directly, every block starts, and the first read of the unit's power status never returns. The
  machine freezes. Parked on 09-10-2026.
- **Two other kernels** carry a similar patch, switched off. One records the same refusal by the security
  processor.
- **A research project** ran about 350 rounds and paused on 01-11-2026 without the unit executing. It names a
  power gate as its open question.
- **Another set of notes** says the unit's power domain switches on from the SMU and is then "held by a second
  gate".

Their conditions differ from ours or are not stated: other kernels (CachyOS, SteamOS), BIOS versions, and the
unit's power state at the test. Nobody published this test on Bazzite's kernel with the stock P5.00 BIOS.

## Proposed test plan

A derived project, outside both suites. Each step follows the result of the one before.

1. **Read-only map.** The security processor's and the SMU's firmware versions, the GPU's power-gating flags,
   and the unit's power state as the kernel sees it. It needs root and writes nothing.
2. **Build.** A patched `amdgpu.ko` for the running kernel from its source package, with the PS5 patch ported to
   device `13fe` behind a switch that is off by default.
3. **Safe test boot.** One boot with the GPU driver held back, entered by hand at the boot menu. The patched
   module is loaded by hand over SSH, with netconsole logging to a second machine. Nothing is installed to load
   at boot, so a power cycle brings the normal system back.
4. **Narrow down.** If it freezes where others say, log register by register up to that point. The power gate
   is the first suspect.

Open for the owner: the board, the project's place and rules, and the go for step 1.

---

# Part 3: BC-250 standings, 21-11-2026

**How this was made.** Everything was read on 21-11-2026 with `gh api`, `gh search` and plain HTTP reads. Nothing was installed, built or run on the board. No suite file was changed. One scratch file of search output sat in the session scratchpad and is deleted.

**Reading the claims.** "Own claim" means the project's README or release notes say so. "Read in code" means I read the script or source on GitHub. "Metadata" means the GitHub API (dates, stars, license, releases).

**Not checked.** `tools/check_upstream.py` was not run, so the emulator pins (shadPS4, PCSX2, RPCS3, PPSSPP, Vita3K, Xenia) are not in this report.

**Three findings that matter most:**

1. The PS5 VCN patch and its `ps5_vcn.bin` firmware were tried on the BC-250 (device 0x13fe) in October. The machine freezes. Details are under "Hardware video unit: state".
2. The VA-API driver has no new release since v0.5.6. The owner dropped it on 28-11-2026, so no app comes for it. A user reported on 18-11 that HEVC playback still fails after the fix. On Bazzite its Sunshine redirect and its 32-bit path are both problematic, by its own code.
3. Bazzite testing moved Mesa from 26.2.7 to 26.3.1 on 21-11. Stable is unchanged. This is a code path to check for ACE Queues, which builds from the system's Mesa version.

---

## Changed since 18-11-2026

### Baseline section 1: upstreams of existing apps

| Item | Now (metadata) | Change |
|---|---|---|
| upscaler: [lonewolf0622/HelixSR](https://github.com/lonewolf0622/HelixSR/releases) | v3.4.1 (17-11), last push 17-11, 1181 stars, 166 open issues | No change. HelixSR Scaler is still v2.3.1 (17-11). |
| mesh: [DirectMesh](https://github.com/lonewolf0622/Mesh-Shaders-for-Rdna-1-) | v1.4 (08-11) current, v1.4.1 still a pre-release, GPL-3.0, 14 stars, last push 16-11 | No release change. New issue #7 (18-11, a question). Still open: #4 "v1.4: Mesh-only pipeline fails closed on BC-250" (10-11) and PR #5 (15-11). |
| gpu: [filippor/cyan-skillfish-governor](https://github.com/filippor/cyan-skillfish-governor) | v0.4.15 (04-11), 75 stars, MIT | No change. Open PRs #35, #37, #38 are unmerged. The bc250-collective fork is still at 20-03-2026. |
| ace: [tri3gubki-ops/bc250-async-compute-bazzite](https://github.com/tri3gubki-ops/bc250-async-compute-bazzite) | v0.3.1 (27-10), 11 stars, MIT | No change. Open issue #2 "VRAM issue in RDR2 after installing the patch" (29-10) is a single report. |
| acpi: [e-tho/bc250-acpi-fix](https://github.com/e-tho/bc250-acpi-fix) | v1.1.1 (05-10) | No change. |
| wifi: [shenmintao/aic8800d80](https://github.com/shenmintao/aic8800d80) | Last push 20-11, 432 stars, GPL-2.0, no releases | **Changed.** PR #148 (19-11) reports the real interface mode over WEXT. PR #150 (20-11) falls back to `request_firmware()` when `filp_open()` fails. Both are merged. A pinned commit is now behind. |
| fan / quickfix Sensors Module: [ublue-os/bazzite](https://github.com/ublue-os/bazzite/releases) | Stable is still 45.20261117.1 (17-11) | No stable release since. Testing and unstable builds came on 18, 19, 20 and 21-11. Kernel 7.3.4-ogc8.1 and firmware 20261019 are the same in all. **Testing 45.20261121 moves Mesa 26.2.7 to 26.3.1** (release notes). |
| cores: [MastaG/linux-cachyos-bc250](https://github.com/MastaG/linux-cachyos-bc250) | Last push 21-11, 71 stars, GPL-2.0, kernels 7.3.5 stable and 7.4-rc3 | Changed in packaging only. Three commits (17, 19, 21-11) rebase its Mesa patch, the last one onto a Mesa main that split RADV's files. The 8-core text is unchanged. |
| cores: [e-tho/bc250-smu-patch](https://github.com/e-tho/bc250-smu-patch), [rw-r-r-0644/bc250-smu-unlock](https://github.com/rw-r-r-0644/bc250-smu-unlock), [GabriWar/bc250-smu-unlock-bios5](https://github.com/GabriWar/bc250-smu-unlock-bios5), [evilpotato/bc250-partial-core-unlock](https://github.com/evilpotato/bc250-partial-core-unlock) | Last pushes 23-10, 18-09, 19-08, 25-10 | No change. |
| turing: [raphaeltournafond/bc250-themes](https://github.com/raphaeltournafond/bc250-themes) | Last commit 18-11, 2 stars, GPL-3.0 | No change after the baseline's day. |

### Baseline section 2: candidates

| Item | Now (metadata) | Change |
|---|---|---|
| VRM sensors: [Hexxeh/bc250-vrm-dkms](https://github.com/Hexxeh/bc250-vrm-dkms) | Tags v1.1.0 and v1.0.0, last push 03-11, 5 stars, GPL-2.0 | No change in the repository. PR #2 (04-11) is still open. Its author says the driver does not restore the PMBus PAGE and EC SMBus settings after a read. New findings from a third party are in the note below this table. |
| GDDR6 temperatures: [pan-Rijovich](https://github.com/pan-Rijovich/bc250-memory-temperature), [Hexxeh/bc250-memory-dkms](https://github.com/Hexxeh/bc250-memory-dkms) | Last pushes 14-10 and 02-10 | No change. pan-Rijovich issue #1 is still open ("the two unbounded waits hang the whole SMU"). |
| VA-API driver: [simpmix](https://github.com/simpmix/bc250-encoding-decoding-fix) | v0.5.6 (11-11), last push 11-11, 61 stars (was 59) | No new release or commit. Issue #64 got a new comment on 18-11. See its own section. |
| Audio clock fix (same repo) | Unchanged files | No change. Still skipped by default in `setup_bazzite.sh` (read in code). |
| Dolby Digital: [MastaG/bc250-dual-audio](https://github.com/MastaG/bc250-dual-audio) | Last commit 30-10 (v0.17), latest release object v0.13, no license | No change. License issue #1 is still open. |
| Frame generation: [daniel-h-0/freefg](https://github.com/daniel-h-0/freefg) | v1.4.0 (12-11), 7 stars, MIT | No change. |
| Per-game presets: [Necrosiak/bc250-toolkit-decky](https://github.com/Necrosiak/bc250-toolkit-decky) | v0.6.4 (03-11), last push 16-11, 13 stars | No change. |
| PS5 emulator: [RedMadKnight/BC5](https://github.com/RedMadKnight/BC5) | Last push 21-11, 18 stars (was 16), GPL-2.0, no releases | **Changed.** See "BC5" below. |
| Suspend block: [zvgelo/bc250-tool-kit](https://github.com/zvgelo/bc250-tool-kit) | 24-10 | No change. |
| Home Assistant: [phiiaz/bc250-ha-bridge](https://github.com/phiiaz/bc250-ha-bridge) | v0.1.0, 16-10 | No change. |
| Reference: [movacx/bc250-control-center](https://github.com/movacx/bc250-control-center) | v1.22.9 (14-11) is still the latest release, 261 stars (was 254), MIT | **No new release, but 1.22.10 is prepared** on its development branch (12 commits, 15-11 to 21-11). See below. |

**VRM driver findings from control-center's development branch** (its commit messages of 20-11 and 21-11, not tested by me):

- The driver can fail with "failed to request EC port 0x0a20" when the fan driver holds that port. Its build now picks the free EC port from `/proc/ioports`.
- A wedged SMBus master makes `bc250_vrm` repeat one stale word for every register, for example 797 °C everywhere. It drops such readings.
- It adds a **Repair sensor** action that reloads the module, and advises a power cycle if that fails.

These touch the two questions the baseline left open for the suite's new Quickfix item (port clash, bad readings). They are code paths to check, not known failures.

**control-center 1.22.10, as prepared** (commit messages on branch `desarrollo/bc250-control-center`):

- Board sensors cards that build Hexxeh's two drivers with DKMS on Arch, CachyOS and Manjaro, pinned and SHA-256 checked. The memory driver is marked BIOS P3.00 only.
- A CPU core-mask list (0x77, 0xB7, 0x7E) in place of the force checkbox, using `--accept-mask` of its boot service 0.3.0.
- HelixSR 3.4.0 and 3.4.1, with a `SHA256SUMS.txt` fallback.
- A searchable error handbook, and known errors ordered by report count.
- A `bc250_memory` boot option, a Telemetry page and an I2C guide.

**control-center feature the baseline missed.** It has built the simpmix VA-API driver since 09-10 (`src/bc250cc/infrastructure/vaapi_video.py`). Details are in the VA-API section.

### Baseline section 3: not worth it

| Item | Change |
|---|---|
| VCN hardware video | No change in state. New facts found. See its section. |
| [Burntgogi/bc250-selective-wgp-unlock](https://github.com/Burntgogi/bc250-selective-wgp-unlock) | No change (13-11). |
| [sgauge-ops/bc250-framecap](https://github.com/sgauge-ops/bc250-framecap) | No change. v0.2.0 is from 17-11, still 0 stars and no license. |
| luckiskind low-latency, storage-defaults | No change (26-10, 28-10). |
| [onlinermm/BC250-Telemetry](https://github.com/onlinermm/BC250-Telemetry), [katzzero/250mon](https://github.com/katzzero/250mon) | No change (v0.4.4-beta of 04-11; 27-09). |
| ESP32 and Pico power controllers, bc250-oled | No change in the listed ones. Three new ones appeared and are listed under "Not worth it". |
| LLM repos, other distributions' toolkits, patched images | Many pushes, all out of scope. |
| saurabh9651 FF7 Rebirth driver | No change (06-11). |
| [Naster17/bc250fc](https://github.com/Naster17/bc250fc) | No change (10-11). |
| [movacx/core_unlock_bc250_boot_service](https://github.com/movacx/core_unlock_bc250_boot_service) | **Changed.** Version 0.3.0 (19-11) adds `--accept-mask`, which accepts one named 6-core harvest mask. Still a duplicate of Cores Bisect. |
| Docs: mothenjoyer69, elektricM, duggasco | No change (01-03, 27-09, archived). |
| RescueMei DXEv3 | No change (24-10). |

### Report 4 items

- **xbased** ([repo](https://github.com/crazyriddler/xbased)): v1.2.0 came on 21-11. There were 2 releases since 18-11 (v1.1.15 and v1.2.0), against 16 in the week before. It has 275 stars (was 254) and 146 open issues (was 129). The pace is now quiet, which was the baseline's condition for a new look.
- **HelixSR frame generation, freefg, ha-bridge, dual-audio, audio-fix:** no change.

### BC5 (special attention 3)

All from its [README](https://github.com/RedMadKnight/BC5) and commit log. These are the project's own claims.

- **Activity:** more than 100 commits between 20-11 and 21-11 alone. Still no releases, no tags and no user issues.
- **Titles:** ASTRO BOT is "fully playable" at about 60 fps in its first level. Marvel's Wolverine plays from the menus into gameplay, at 25 to 26 fps on the scripted route with ray tracing on (13-11). A **third title** was installed and had its first runs on 21-11 (experiment 0439). Its name is not given, and the first runs ended in faults.
- **Fixed since the baseline:** the second title's GPU hangs of 17-11 and 18-11. The README says the shared builds since 18-11 23:52 had 0 hangs in 6 scripted runs and in a 57-minute play.
- **Still broken, per README:** rare dropped draws after a given-up wait, and a CPU crash in the second title's job system, mostly in one fight scene.
- **New since 15-11:** a one-script install (`tools/scripts/bc5-install.sh`), with a `check` mode that changes nothing. The emulator menu installs, lists and removes games.
- **Needs, unchanged:** Bazzite KDE, an Ubuntu 26.04 distrobox, about 15 GB, two kernel arguments (`ttm.pages_limit=3407872`, `udmabuf.size_limit_mb=1024`) and a 512 MiB VRAM split. It also asks for the CPU and GPU unlocks (16 threads, 40 CUs).
- **Warning in its README:** a bad command buffer can hang the GPU or restart the machine.

---

## New since the baseline

"New" means not in the baseline. Some are older than 18-11 but were missed.

| Candidate | What it is and its interface | Maturity | License | Effort / risk for a userspace PyQt6 app |
|---|---|---|---|---|
| [superkeka/KytyPS5-Native](https://github.com/superkeka/KytyPS5-Native) | A second PS5 emulator that runs the game's GPU work natively on gfx1013. Ships a Linux x86_64 tarball and a Decky zip per build. | 138 stars, created 23-10, several builds a day (three on 18-11), 10 open issues | GPL-2.0 | Fits the emulator manager pattern better than BC5, because it has release assets. Daily builds make pinning hard. An earlier KytyPS5 try was killed for memory, so it needs a board try first. |
| [dmorazasanchez/KytyPS5-Native-beta](https://github.com/dmorazasanchez/KytyPS5-Native-beta) | BC-250 fork of the above with frame generation, title profiles and automatic HDR. Ships an **AppImage**, a source tarball and a build manifest. | 41 stars, created 04-11, beta10 on 19-11 | GPL-2.0 | An AppImage is the format the suite's managers already handle. Still a beta with a release every day or two. [MastaG/bc250-emulators](https://github.com/MastaG/bc250-emulators) packages it for pacman as `kytyps5-native-git`. |
| [superkeka/bc250-sleep](https://github.com/superkeka/bc250-sleep) | Real sleep: hibernation or ACPI S3, and a power-off that a USB gamepad can undo. Two kernel modules built on the board, an SSDT added at boot, and a replaced `systemd-suspend.service`. CLI plus Decky plugin. | 1 star, created 20-11, v1.2.0. Own claim: "tested only on SteamOS with the CPU unlock done in the BIOS". | "Other" on GitHub | **High risk, owner decision.** S3 needs a P3.00-based BIOS and writes a BIOS setup option ("CPU DC BTC") from Linux, per its docs. On other BIOS versions only hibernation works, and Bazzite has no swap file by default. It is the opposite of the planned suspend-block quickfix. Its docs confirm that s2idle does not resume, as Board Test 28 says. |
| [zxcvbinz/bc250-gaming-control-center](https://github.com/zxcvbinz/bc250-gaming-control-center) | FPS limiter, in-game overlay, per-game profiles and session history, for Bazzite and KDE Wayland. A **PyQt6** app, an implicit Vulkan layer, an OpenGL `LD_PRELOAD` shim, a `bc250-run %command%` launcher and a root service for the GPU clock readout. | 5 stars, created 15-11, v0.1.0 | GPL-3.0 | A direct rival to the suite's overlay app, in the same toolkit and with the same license. Worth reading for its per-game profile idea. Low risk to read, nothing to adopt as is. |
| control-center's VA-API integration ([file](https://github.com/movacx/bc250-control-center/blob/main/src/bc250cc/infrastructure/vaapi_video.py)) | A worked design for an app around the simpmix driver: pinned commit with SHA-256, container build, a probe before switching on, and a per-user Flatpak override. | In releases since 09-10, marked beta | MIT, and it copies no upstream code | Low risk as a reference. It answers the Flatpak question the baseline left open. |
| [Snk-B/BC250-Cockpit-Pro](https://github.com/Snk-B/BC250-Cockpit-Pro) | Telemetry daemon, web dashboard for the phone and KDE Plasma 6 widgets. Reads VRM, NCT6687 and SMU data. | 8 stars, created 05-11, v1.1.3-1 (16-11), CachyOS only | MIT | Duplicates the overlay and turing apps. The Plasma widgets are the only new idea. |
| [Naster17/bc250-mesa](https://github.com/Naster17/bc250-mesa) | Research notes, not a driver. Own claim: gfx1013's integer dot-product instructions return zero or wrong values without a fault, so Mesa's exclusion of `CHIP_GFX1013` must stay. | 0 stars, created 18-11 | "Other" | Nothing to build. A warning to keep in mind if any app ever offers a patched RADV with that exclusion removed. HelixSR's author says the same in [hlx-fsr4-int8](https://github.com/lonewolf0622/hlx-fsr4-int8): "The BC-250 has no int8 dot product". |
| [borwtf/bc250-tuner](https://github.com/borwtf/bc250-tuner) | One-button tune-up for Bazzite: core unlock service, governor, undervolt, 32 GB swap file, kernel arguments, CU test. | 1 star, v0.1.0 (16-10), "tested on one BC-250" | MIT | Missed by the baseline. Duplicates cores, gpu, oc and Memory Manager. Its "one backup, one password prompt" flow is the only idea. |
| [MastaG `bc250-game-presets`](https://github.com/MastaG/linux-cachyos-bc250/releases/tag/bc250-game-presets) | A release asset with per-game presets, updated 18-11. | Part of a 71-star repository | GPL-2.0 for the repository | A second source for the "best settings for a game" backlog idea, beside Necrosiak's catalog. Format not read. |
| Mesa 26.3 on Bazzite testing | System Mesa moves to 26.3.1 (testing 45.20261121). Mesa 26.3.0 is dated 09-11-2026. | Testing only | n/a | ACE Queues builds from the system's Mesa version with the suite's patches. Mesh Shaders pins `MESA_VER=26.2.1`. Whether the patches apply to 26.3 is a code path to check before that image reaches stable. |
| Mesa main task-shader work | [!46471](https://gitlab.freedesktop.org/mesa/mesa/-/merge_requests/46471) merged 19-11 ("Make sure task payload and dimensions are stored before ready bit"). [!46553](https://gitlab.freedesktop.org/mesa/mesa/-/merge_requests/46553) and [!43946](https://gitlab.freedesktop.org/mesa/mesa/-/merge_requests/43946) are open. MastaG's 21-11 commit says Mesa main split RADV's files. | Upstream main, not in a release | n/a | Informative only. It touches the area DirectMesh patches, so a future DirectMesh for a later Mesa will be a rebase. |

**Kernel, Mesa and firmware for Cyan Skillfish:**

- **Mainline kernel** (GitHub mirror of torvalds/linux, at v7.4-rc3). No commit names Cyan Skillfish since 06-08-2026 ("Disable DP audio spread spectrum for Cyan Skillfish"). One commit of 07-10-2026 names the BC-250: "drm/amd/display: only clear the hotplug sources the ASIC has" (`e38159437a`). It removes a warning at every boot on DCN 2.0.1. `amdgpu_discovery.c` still has `case IP_VERSION(2, 0, 3): break;` (read at line 3258).
- **Mesa** (GitLab API). No merge request with "skillfish", "BC-250", "gfx1013" or "GFX10_3" in title or description was updated since 01-10-2026. The first 100,000 characters of the 26.3.0 release notes do not name the chip. The rest was not read.
- **linux-firmware** (kernel.org log). The newest tag is 20261019. The last commit naming Cyan Skillfish is from 18-02-2022. The newest amdgpu commit is from 30-10-2026 (DMCUB updates). There is no VCN firmware for the BC-250.

---

## The VA-API driver in detail

Dropped by the owner on 28-11-2026: the suite gets no app for this driver. What follows is the reading of 21-11-2026.

Repository: [simpmix/bc250-encoding-decoding-fix](https://github.com/simpmix/bc250-encoding-decoding-fix). 61 stars, one branch (`main`), last commit 11-11-2026.

### Releases

**There is no release after v0.5.6.** For the lost document, the two releases of 11-11 from their notes (own claims):

| Release | Date | What changed |
|---|---|---|
| v0.5.6 | 11-11-2026 17:51 UTC | Saturating arithmetic for 10-bit residuals, which fixes pixel artifacts from an overflow. AVX2 and SSE2 for 10-bit integer-pel motion compensation. Vectorized chroma de-interleaving in the encoder. Rate-control frame pacing in the VA-API path. A unit test suite for 10-bit motion compensation. |
| v0.5.5 | 11-11-2026 17:05 UTC | AVX2 for 10-bit HEVC decode (motion compensation, SAO, residuals), written to close issue #64. 16-thread surface upload. AVX2 P010 packing. Adaptive frame pacing with burst limiting for Sunshine. First release with `.deb` assets. |
| v0.5.4 | 17-10-2026 | `dlopen()` for libx264 and libx265, 32-bit library paths, leak fixes. Already in the baseline. |

**Assets** (metadata): `bc250-driver-linux-x86_64.tar.gz` (1.17 MB, 85 downloads), `bc250-driver-linux-i386.tar.gz` (0.46 MB, 67 downloads), and two `.deb` files. There is **no checksum file** in any release. v0.5.4 has 349 downloads, the most of any.

### Issues

- **#64** ("Mpv dropping a lot of frames when playing hdr video") was closed on 11-11 as resolved in v0.5.5. On **18-11 the reporter wrote** that it still fails "with any hevc blueray file", with the config wiped and `--no-audio`, while H.264 plays fine. The issue stays closed with no answer. This is a single report.
- **#1** "Need contributors" is the only open issue.
- No new issues or pull requests since 02-11.

### License

`LICENSE` reads `SPDX-License-Identifier: GPL-3.0-only` for the driver, shaders and tools. GitHub shows "Other". The audio module is GPL-2.0. The README says the normative tables come from FFmpeg n8.1.2 under LGPL-2.1-or-later.

### `tools/setup_bazzite.sh` (read in code, header says v0.5.6)

Run as `sudo tools/setup_bazzite.sh`. It:

1. Detects rpm-ostree and uses `/usr/local`.
2. Looks for a prebuilt `bc250_drv_video.so` in the repository root or `tools/`, else a local build, else builds with cmake. Without cmake it stops and points to the releases.
3. Copies the driver to `/usr/local/lib64/dri` and `/usr/local/lib/dri`, and `*.spv` shaders to `/usr/local/share/bc250/shaders`. It stops with an error when no `.spv` file was installed.
4. Copies `bc250_stats` to `/usr/local/bin` when present, and runs `restorecon` on those paths.
5. Writes `/etc/environment.d/99-bc250.conf` and `/etc/profile.d/bc250.sh`. Both set, **system-wide**:
   - `LIBVA_DRIVER_NAME=bc250` and a `LIBVA_DRIVERS_PATH` that lists `/usr/local/lib64/dri`, `/usr/local/lib/dri`, `/usr/lib64/dri`, `/usr/lib/dri`, `/usr/lib32/dri` and `/usr/lib/i386-linux-gnu/dri`;
   - `BC250_FAST_MODE=1`, `BC250_SLICES_PER_FRAME=4`, `BC250_SHADER_DIR`;
   - `OMP_WAIT_POLICY=PASSIVE`, `GOMP_SPINCOUNT=0`, `OMP_NUM_THREADS=2`, `OMP_DYNAMIC=FALSE`, which then apply to **every program** on the system.
6. Adds the user to the `video` and `render` groups.
7. Skips the audio module unless `--with-audio-fix` is given.
8. Prints the uninstall commands, and says the driver was set system-wide and how to scope it per application.

### `tools/bc250_uninstall.sh` (read in code)

- `--dry-run` lists and changes nothing. Otherwise it needs root.
- It searches for what is present, with no manifest. It removes `bc250_drv_video.so` from eight DRI directories, the shader directories (a symlink is removed as a link only), the two environment files, and its own lines from `/etc/environment` with a backup.
- It stops, disables and removes the boot-redirect unit and its two files in `/etc`.
- It restores `/usr/lib64/dri/radeonsi_drv_video.so` only when that link points at this driver. It links to the first `/usr/lib64/libgallium*.so` it finds, after `rpm-ostree usroverlay`.
- It does not remove `/opt/bc250-driver`, the audio module or the group membership.
- One inconsistency: a comment in it says "this driver advertises encode only", while the README lists decode profiles.

### Sunshine redirect (read in code)

- **Why:** Sunshine's binary has a file capability, so glibc's secure mode hides `LIBVA_DRIVER_NAME` from libva. The environment files cannot work for it.
- **What `tools/install_vaapi_boot_redirect.sh` does:** installs `/etc/bc250-vaapi-redirect-apply.sh` and `/etc/systemd/system/bc250-vaapi-boot-redirect.service`. It runs `systemd-analyze verify`, test-starts the unit, and only then enables it.
- **What the unit does at every boot:** runs `rpm-ostree usroverlay` (30 s timeout), then replaces the symlink `/usr/lib64/dri/radeonsi_drv_video.so` with a link to this driver. The unit has a 45 s limit and runs before the display manager.
- **Consequences on Bazzite:** `/usr` is writable for that boot, and every VA-API client that asks for radeonsi gets this driver.
- **Its own history:** the unit's comments say an earlier version had a boot-hang pattern, and that a sibling unit on the developer's board "eventually needed a live USB to recover".
- **control-center's choice:** it leaves this unit out on purpose and names that boot hang as the reason (read in its code).

### Steam Link 32-bit (read in code)

- The README says Steam Link needs the i386 driver in `/usr/lib32/dri` (or the Debian multiarch path).
- `setup_bazzite.sh` installs 64-bit only and points to `tools/build_32bit.sh`.
- `build_32bit.sh` installs i686 development packages with `dnf install` when `dnf` exists, builds with cmake, and installs with `cmake --install` into `/usr/lib32/dri`.
- **On Bazzite `/usr` is read-only and packages are layered.** The script has no rpm-ostree branch and no `/usr/local` target for the 32-bit driver. The `LIBVA_DRIVERS_PATH` it writes lists only `/usr/lib32/dri` for 32-bit. So the 32-bit path on Bazzite is a code path to check, and I see no working route in the scripts.
- control-center offers its 32-bit companion only on SteamOS, Arch, CachyOS and Manjaro, not on Bazzite (read in its code).

### Flatpak, OBS

- The upstream README lists OBS among the 64-bit clients. It has **no Flatpak instructions**. The only Flatpak words in the repository are in the MangoHud helper and a diagnose comment (code search).
- control-center's module says Flatpak apps (GPU Screen Recorder, OBS, Steam) cannot open the driver folder and carry only radeonsi, so they show H.264 as not available. It writes a **per-user Flatpak override** in `~/.local/share/flatpak/overrides/global`: read-only access to the driver folder plus the two libva variables. That is the mechanism an app of ours would need. I did not test it.

### What control-center does differently (read in its code)

- Pins upstream commit `b8de980` (03-10-2026, between v0.5.2 and v0.5.3) with an archive SHA-256.
- Builds in a Fedora container **without libx264**. Its docstring says upstream's release binary "only loads on Ubuntu 24.04". That claim predates upstream's `dlopen()` change in v0.5.4.
- Runs a probe through libva before switching on.
- Installs to `/var/lib/bc250-control-center/vaapi`, and writes `/etc/environment.d/90-bc250-control-center-vaapi.conf` with only the two libva variables.
- Refuses to install beside upstream's own install ("two copies would fight over LIBVA_DRIVER_NAME").

### Other points

- [MTSistemi/bc250-vaapi](https://github.com/MTSistemi/bc250-vaapi) is the repository of the author of the decoders (3 stars, release v26.09.2 of 22-09, last commit 01-10). Its work is merged into simpmix through pull requests. It is not a separate product to track.
- The baseline's design for our own app still holds: pinned tarballs with our own hash, files copied with pkexec, and the environment set per app. Two additions follow from the above. Leave the boot redirect out or make it a separate, clearly marked choice. Treat Steam Link on Bazzite as not supported until a 32-bit route is shown to work.

---

## Hardware video unit: state

**Short answer to the question asked:** yes, the PS5 patch and firmware were tried on the BC-250, and it does not work. Nobody has shown VCN decoding or encoding on a BC-250.

### The PS5 patch on device 0x13fe: evidence

Source: [MastaG/linux-cachyos-bc250](https://github.com/MastaG/linux-cachyos-bc250). I read its README section "Hardware video (VCN), parked", `patches/linux-cachyos/disabled/README.md` and `packages/bc250-vcn-fw/`. All of this is the project's own account.

- **What was done:** a port of ps5-linux-patches PR #38 to device 0x13fe, behind `amdgpu.bc250_vcn=1`. Commits: enabled in the RC kernel on 08-10-2026, made opt-in the same day, **parked on 09-10-2026** (`0fc58a8`).
- **Firmware:** the same `ps5_vcn.bin` as ps5-linux ships. Its size is 404544 bytes and its SHA-256 is `bbd15ab6…e596`, which matches the hash in ps5-linux's own `firmware/README.md`. ps5-linux describes it as AMD's `navi10_vcn.bin` rev 9 with two patches that skip a wait for the SMU.
- **Result:**
  - The BC-250's PSP refuses the file with status `0xFFFF0008`.
  - With the firmware loaded directly, as the PS5 patch does, every IP block initializes.
  - The first register read of the VCN block (`UVD_POWER_STATUS`) then never returns, and the machine freezes.
  - The discovery bases (0x7800, 0x7E00, 0x02403000) are the same as the PS5's, so the addresses are right.
- **Scope:** the README says it was "tested on two boards". No shipped kernel carries the patch. The package `bc250-vcn-fw` is kept, opt-in, for anyone who continues.
- **MastaG's summary:** "nothing in the driver powers it up", and others report the block "appears to be disabled on purpose".

Two more kernels carry a similar opt-in patch, both off and without firmware:

- [MTSistemi/SkillFishOS](https://github.com/MTSistemi/SkillFishOS) has `0005-bc250-vcn.mypatch` in a folder of suspended patches. Its README says "there is no firmware for it".
- [rpf16rj/bc250-steamos-real-toolkit](https://github.com/rpf16rj/bc250-steamos-real-toolkit) has `.kb/vcn.md`: "experimental, NOT working. Hidden from the toolkit menu". It uses `navi10_vcn`, not `ps5_vcn.bin`. It records that PSP `LOAD_IP_FW` type 13 returns `0xffff0008`, and that its kernel-side ungate wedged a boot once. Investigation closed 24-09.

I found no issue or pull request in ps5-linux/ps5-linux-patches about running its VCN patch on a BC-250 (issue search for "bc250", "bc-250", "13fe").

### The research repositories

| Repository | State (metadata and README) | Change since baseline |
|---|---|---|
| [m2jgh8tg7r-bot/bc250-vcn-linux-research](https://github.com/m2jgh8tg7r-bot/bc250-vcn-linux-research) | "PROJECT PAUSED INDEFINITELY (2026-11-01)". Last commit 01-11. 3 stars, GPL-3.0. Its last checkpoint (R351) was prepared and never run. Open issue #1 records a reset with "a parity error occurred". | No change. |
| [marcocancarini/bc250-vcn-public](https://github.com/marcocancarini/bc250-vcn-public) | Empty repository (size 0), created 09-11. Its description calls it a "public sanitized mirror of thelamer/bc250-vcn findings". | No change. |
| [thelamer/bc250-vcn](https://github.com/thelamer/bc250-vcn) | **It exists.** 9 stars, no license, one commit of 18-08-2026 ("initial notes"). Status in its README: VCN power domain 6 switched on from the SMU, then "held by a second gate". The first ring operation hangs the board. Direct MMIO through BAR5, UMR or debugfs hangs the board. | Issue #2 was opened and closed on 18-11 with the text "Withdrawn". Issue #1 (02-09, a PSP recipe with a flash-image ladder) is still open with no comments. |
| [Shalasere/bc250-vcn-research](https://github.com/Shalasere/bc250-vcn-research) | Not in the baseline. 3 stars, last commit 02-10. Own claims: a `amdgpu.vcn_direct` direct-load path gets amdgpu to load with VCN enumerated; SMU messages 0x2A and 0x2B answer "rejected, prerequisite"; all runtime software paths are "DEAD". The author halted work on 30-09. | New to us, not new work. |
| [kalpakprod/bc250-vcn-psp-findings](https://github.com/kalpakprod/bc250-vcn-psp-findings) | Not in the baseline. 0 stars, no license, 09-10. "We have not demonstrated a working BC250 VCN codec". | New to us. |
| [hciengr/bc250-vcn-community](https://github.com/hciengr/bc250-vcn-community) | Not in the baseline. 0 stars, no license, 02-10. A claim map. "Hardware execution has not been established". | New to us. |

### Reading

- Three independent accounts (MastaG, rpf16rj, Shalasere) agree that the PSP refuses VCN firmware with `0xFFFF0008`.
- Loading the firmware directly gets past that, and the first VCN register access then freezes the board.
- Every remaining idea in these repositories needs changes below the operating system. That is outside what this suite does.
- Mainline is unchanged, and linux-firmware has no file for it.

The software VA-API driver stays the only working route to VA-API on this board.

---

## Not worth it

- **VCN hardware video:** tried with the PS5 patch and firmware, and it freezes the board. All projects are parked or paused.
- **[superkeka/bc250-sleep](https://github.com/superkeka/bc250-sleep) as something to ship:** S3 needs a P3.00-based BIOS and writes a BIOS option from Linux. One star, one day old, tested on SteamOS only. Worth watching, not adopting.
- **[rjstanford-it/bc250-mem-tuner](https://github.com/rjstanford-it/bc250-mem-tuner) and [Dream-Cypher/bc250-memory-timing-boot-fix](https://github.com/Dream-Cypher/bc250-memory-timing-boot-fix):** they write GDDR6 timings into CMOS. Bad values need several power cycles or a CMOS clear, per their own text.
- **[chainchopper/BC250-X](https://github.com/chainchopper/BC250-X):** a bootable USB front end whose main feature is BIOS backup and flashing. Not for us.
- **[Kingdaliii/BC250HV](https://github.com/Kingdaliii/BC250HV):** kernel packages with no README and no license.
- **[EnPgl/AMD_BC-250_custom_kernel](https://github.com/EnPgl/AMD_BC-250_custom_kernel), [Naster17/bc250-linux](https://github.com/Naster17/bc250-linux), [Snk-B/bc250-packages](https://github.com/Snk-B/bc250-packages):** Arch and CachyOS kernels and packages, out of scope.
- **[62fixolab patched Bazzite images](https://github.com/62fixolab/Latest-Bazzite-AMD-BC-250-Patched-Images) (31 stars, pushed 20-11) and [bglopez/bazzite-bc250-stealth-ultra](https://github.com/bglopez/bazzite-bc250-stealth-ultra):** patched images, out of scope as before.
- **[keyboardspecialist/bc250-steamos](https://github.com/keyboardspecialist/bc250-steamos) (v0.40.1, 19-11) and rpf16rj's toolkit:** SteamOS only.
- **[D-Ogi/amdgpu-wddm](https://github.com/D-Ogi/amdgpu-wddm) (106 stars), vstus7395-afk/nagi-bc250-driver, DanielLimaFN's driver:** Windows drivers, a different system.
- **[AnonyMap/bc250-fixer](https://github.com/AnonyMap/bc250-fixer):** a `curl | sudo bash` maintenance script for LLM use. Duplicates Board Test and Quickfix.
- **[bandlayash/bc250-autotune](https://github.com/bandlayash/bc250-autotune):** an MCP server that tunes the board automatically. No push since 16-09.
- **[ThumosMalorus/statsbar](https://github.com/ThumosMalorus/statsbar):** a Plasma panel monitor, not BC-250 specific.
- **[IM0001GT/bc250-btop](https://github.com/IM0001GT/bc250-btop):** a temporary patched btop for Arch.
- **[nekirc/BC-250-CPU-Core-Map](https://github.com/nekirc/BC-250-CPU-Core-Map):** a read-only note that cores 3 and 7 are the disabled ones. Informative only, and Cores Bisect already works from what the board reports.
- **[luckiskind/bc250-radv-r2](https://github.com/luckiskind/bc250-radv-r2):** a per-game RADV with a reported board hang in one mode. No push since 26-09, superseded by DirectMesh v1.4.
- **[dsbaha/wivrn-alyx-bc250](https://github.com/dsbaha/wivrn-alyx-bc250):** one container recipe for one VR game, no license.
- **New power controllers ([marcinx64/bc-250-power](https://github.com/marcinx64/bc-250-power), [Uzyol/BC250-ESP32-Controller-Power-ON](https://github.com/Uzyol/BC250-ESP32-Controller-Power-ON), [ds1120/bc250-esp32-monitor](https://github.com/ds1120/bc250-esp32-monitor)):** extra hardware.
- **LLM, ROCm and inference repositories (about 20 pushed this month):** out of scope.
- **Everything in the baseline's section 3:** still not worth it, for the same reasons.
- **GDDR6 temperatures:** unchanged, still P3.00 SMU only and sharing the SMU mailbox.
- **Audio clock fix and Dolby Digital:** unchanged, same reasons as the baseline.

---

## Not reached

- **Phoronix:** HTTP 403 on its search page. A web search returned no Cyan Skillfish article from October or November 2026, only older ones.
- **lore.kernel.org (amd-gfx):** HTTP 403. Patches that are posted but not merged could not be read. Merged work was checked through the torvalds/linux mirror.
- **Reddit (r/BC250):** HTTP 403.
- **Discord:** not reachable. Several of the VCN repositories name it as their source.
- **Mesa 26.3.0 release notes:** only the first 100,000 of about 400,000 characters were read. The Mesa merge-request search covered title and description only, not commit messages.
- **amd-staging-drm-next:** not searched. The GitLab commit API has no message search.
- **Codeberg:** EnPgl's kernel names Codeberg as its main home. Only the GitHub mirror was read.
- **GitHub search limits:** each search returns at most 100 results per sort. Repositories without "bc250", "bc-250" or "cyan skillfish" in name or description can be missed, as the two KytyPS5 repositories were by the baseline.
- **Not read in full:** the catalog format of Necrosiak's and MastaG's game presets, the installer code of bc250-sleep and of zxcvbinz's app, and BC5's HANDOFF document beyond the README.
- **Emulator pins of the suite:** `tools/check_upstream.py` was not run.

---

# Part 4: PS5 Linux standings, 21-11-2026

Read-only. Nothing was installed, run on the board, cloned or edited. Everything was read with `gh api`, `gh search` and local file reads.

Source tags used below:

- **[code]** I read it in the source
- **[notes]** release notes or a commit title
- **[claim]** the project's own README or wiki statement, not checked in code
- **[issue]** an issue report, with the number of reporters

Baseline: Report 1 and Report 3 of `/var/home/admin/Projects/ANALYSIS-2026-11-18.md`.

The three changes that matter most:

- `ps5-hwcon-gui` and its plugin went to v2.0.0 on 20-11.
- ps5-bazzite-deck went to v3.0 on 19-11, with Linux 7.3.5.
- `sebastiannemec911-ai/ps5-linux-utility` no longer exists.

The upstream `ps5-linux` organization has no commit after 18-11-2026 17:12 UTC.

---

## Changed since 18-11-2026

### Report 1, per row

- **Linux boot foundation** – no change in the official repositories. Loader is still v2.5 (05-09), last commit `badfe48` of 14-11 (#104). Patches' latest release is still `kernel-7.3.3-c8fe83a` (18-11 05:36 UTC). New on a fork: soniciso1/ps5-linux-loader merged official `main` on 20-11 and added "bluetooth: keep the readable pairings when a registry slot can't be read" [notes]. https://github.com/soniciso1/ps5-linux-loader
- **PS5 Bazzite image (ps5-bazzite-deck)** – changed. v2.16.2 (19-11 12:32) and v3.0 (19-11 19:07). The API marks both as prerelease, although v3.0's notes describe it as the release after v2.13, "the last Stable". v3.0 has Linux 7.3.5, Mesa 26.2.7, DirectMesh as the default Vulkan driver on original and Slim, VERDE HDR and 4K120 on by default, and Pro CPU boost on by default [notes]. https://github.com/VivaLaVent/ps5-bazzite-deck/releases/tag/v3.0
- **Kernel and display patches** – no change. #84 and #86 were already in the baseline; no commit since `c8fe83a`. One detail the baseline did not have: #86 added four parameters that the README's VERDE table does not list (`verde_hdcp`, `verde_hotplug_guard`, `verde_hide_hdr`, `verde_vrr_msa`) [code, `linux.patch`].
- **HDMI 4K120, VRR, 100 Hz, HDR** – changed on the community image only. Deck v3.0 ships `hdmi.verde_infoframes=1 hdmi.verde_deep_colour=1 hdmi.verde_frl=1` in its kernel arguments [code, `bootc/system_files/usr/lib/bootc/kargs.d/10-ps5.toml`]; deck PR #74 was merged 19-11. Upstream issue #85 got the maintainer's answer on 18-11 with a test order for the #86 switches; no result is posted yet. https://github.com/ps5-linux/ps5-linux-patches/issues/85
- **PS5 Pro GPU and firmware** – changed on the community image. v2.16.2 adds `ps5-perf pro-boost on|off`, and v3.0 turns it on by default. The notes say it was "confirmed by two Pro owners" [notes, their claim]. It sends the `/dev/mp1` boost ioctl [code, `ps5-perf`]. Upstream issue #82 (Pro front USB-C) has no change.
- **PS5 Pro FSR4 INT8** (Borchev/mesa_viola_support) – no change, last push 05-11, no releases.
- **Fan curves and temperature** – changed in userspace only. hwcon v2.0.0 has "gentler fan presets" [notes]. PR #60 still returns 404 as a pull request, but its commit is there: `730b80e` "ps5: fan: add hwmon curve control (#60)", 28-10 [verified]. Issues #70 (fan probe -16, one reporter, CFI-1215A) and #76 (lm-sensors power-off, one reporter, original PS5 on 7.2.3) are both open with no new comments.
- **CPU/GPU clocks, governors, LEDs** – changed. hwcon plugin v2.0.0 (20-11) adds a CPU boost toggle, a "micro-stutter fix", swap options, a warm reboot button and a Display/Boot page [notes]. Details are in the first open row below.
- **Base/Slim CU unlock** – no change.
- **IW620 Wi-Fi** – no change in ps5-linux-mwifiex (last commit `6e87c85`, 13-11). Deck v3.0 carries a second bounded-wait patch (`patches/mwifiex/ps5-iw620-txpower-bounded-wait.patch`) and says PS5-CachyOS found that second place [notes]. Deck issue #60 (remain-on-channel hang) is open with 5 comments, updated 20-11.
- **MediaTek Bluetooth, suspend, reconnect** – changed on the community image. v2.16.2 brings the shared DualSense pairing back on the original PS5; only the Pro keeps a Linux-only address. Deck #73 is open (one reporter, Pro on 13.60). The Salina xHCI fix from official #83 is ported [notes]. Patches #69 (mt7921e power-off about 20 s into boot) got a second reporter on 17-11: a Slim CFI-2015 on 7.3.3, besides the original CFI-1215A. That is two reports on two models, neither with our IW620 hardware.
- **VCN** – no change. PR #44 and PR #38 still return 404 as pull requests, but both commits exist: `8081cd8` "Add VCN for PS5 (#38)" of 08-10 and `20a9607` "firmware: add patcher for VCN firmware. (#44)" of 23-10. The HEVC P-frame chroma issue is **not fixed**: the loader README line 327 and the wiki's GPU page both still list it [claim]. An issue search for "hevc" in patches, loader and deck found nothing relevant.
- **VRAM allocation** – no change since v2.16.1. v3.0 keeps 6 GB as the default and suggests Steam's Force Composite for `Failed to pin framebuffer` [notes].
- **M.2 and USB-free boot** – no upstream change; issue #73 has no new comment. ps5-linux-image merged #57 "Add --boot-part-size argument" on 18-11 17:12 [notes]. Deck v3.0 still calls USB-free start experimental.
- **USB storage and SMART** – no change (toolbox still v1.16.1 of 16-11).
- **Diagnostics and display recovery** – toolbox: no change. `ps5-report` itself changed on 19-11: it no longer hangs while an update downloads and it shows whether Wi-Fi is switched off [notes]. Correction to the baseline: `ps5-report` is not the toolbox's. It lives in ps5-bazzite-deck (see the third open row).
- **Emulator setup** – no change (toolbox).
- **PortProton** – no change (toolbox).
- **Frame generation** – not a PS5 item; no PS5 repository found under that name. `daniel-h-0/freefg` (v1.4.0, 12-11) is BC-250 work. No change for ps5-bazzite.
- **Kodi homebrew** – no change (VivaLaVent/kodi-ps5 last push 05-10, PS5MC 09-10).
- **Generic Bazzite tools** – not rechecked.

### Report 1, candidates

- **NotHavocc/ps5-hwcon-gui** – changed: v2.0.0 on 20-11 (was v1.4.1). https://github.com/NotHavocc/ps5-hwcon-gui/releases/tag/v2.0.0
- **NotHavocc/ps5-hwcon-plugin** – changed: v2.0.0 on 20-11 (was v1.6.1).
- **sebastiannemec911-ai/ps5-linux-utility** – gone. The repository and the user account both return 404. Nothing to compare.
- **honkhonk-mi/ps5-quiet** – no change (v1.0.3, 10-11).
- **ps5-linux/ps5-linux-tools** – no change (last push 04-07).
- **Kernel #78 sensors, #81 RTC, `ps5_cec`, `hdmi` parameters** – no change.
- **TheRealRexo/PS5-Linux-Loader** – changed: first release v1.0.0 on 19-11, a payload with a WebUI on port 8080 [notes]. Boot only.
- **abrocoma/PS5-Linux-Flasher** – changed: v1.6.4 on 21-11. Boot only.
- **abrocoma/PS5-CachyOS** – changed: `image-2026-11-20` (21-11) with kernel 7.3.5 and patches `c8fe83a`, Pro internal Bluetooth "tested on two PS5 Pros", and a quiet fan curve from boot [notes].
- **VivaLaVent/ps5-linux-patches-rmux** – no change (12-11).
- **Mohabbadi11/ps5-wifi-driver-fix** – no change (13-11). Its loader PR #102 is closed unmerged.
- **nexgen999/PS5-Linux-After.Setup.Guide** – changed: v0.2 on 19-11 and a video tutorial on 20-11. Documentation.

### Report 3

- **The image (RobertoTorino/ps5-bazzite-image)** – changed after the baseline, last push 19-11 02:45 UTC. This is only informative, because the image is the owner's project. From the commit titles: `ps5-gpufreq-settle` (sleep hook and timer), local patch `0008-ps5-gpufreq-request-the-clock-again-when-the-SMU-runs-another.patch`, `ps5-health`, `ps5-m2-move`, and topic pages under `docs/`. Still pinned: `PATCHES_REF="kernel-7.3.1-1496086"`, and `cmdline.txt` still has `hdmi.hdcp_mode=2 hdmi.frl_4k120=0 video=DP-1:1920x1080@60`. One outside lead matches `docs/gpu-clock-after-wake.md`: deck issue #76 "High power draw in Standby" (one reporter, 150 W, opened 20-11, hardware not stated). https://github.com/VivaLaVent/ps5-bazzite-deck/issues/76
- **lm-sensors (#76)** – no change: open, 0 comments, still one reporter. One new lead: Hooandee/panel-de-control's PS5 code refuses overlapping firmware reads and caches the fan duty for 10 s (see "New since the baseline"). That fits the "ICC traffic in flight" suspicion, but it is their design, not a confirmation.
- **GPU sensors (#78)** – no change. One contradiction to know: the wiki's "Browser video" page still says the base PS5 "has no load sensor in the kernel" [claim], while #78's `gpu_busy_percent` is in the patch [code]. The baseline says the owner's DEV.md saw the sensors live, so the wiki page reads as stale.
- **Bluetooth** – the loader's #97 and patches' #75 are unchanged. The deck's own importer changed as described above. The possible loop from the baseline is unchanged and untested.
- **VCN** – no change. See the VCN row above.

---

## New since the baseline

| Candidate | What it is and its interface | Maturity | License | Relevance for a userspace PyQt6 app |
|---|---|---|---|---|
| [ps5-hwcon-gui v2.0.0](https://github.com/NotHavocc/ps5-hwcon-gui) | PyQt6 window that runs as root. New: Display page, CPU boost, `idle=halt` toggle, swap file, swappiness, warm reboot, live dashboard with CSV, updater. sysfs, `cmdline.txt`, `/etc` files [code]. | 7 releases since 25-10; 13 stars; 0 open issues | GPL-3.0 | High. Same toolkit and same license family as ours. See the first open row. |
| [fitamix/ps5-bazzite-toolbox](https://github.com/fitamix/ps5-bazzite-toolbox) | One bash script of 433 KB, Spanish and English. Menu blocks for cmdline, VRAM, zram, fan target, HDMI, NAS, PortProton, and a phone web monitor. This is the baseline's "toolbox", now identified. | v1.16.1 (16-11); 1 star; one author | MIT | Medium. Its `monitor-web.py` and diagnostics show which files a monitor reads. Made for ps5-bazzite-deck. |
| ps5-bazzite-deck `ps5-perf` ([file](https://github.com/VivaLaVent/ps5-bazzite-deck/blob/main/bootc/system_files/usr/bin/ps5-perf)) | Shell tool. CPU boost through `cpufreq/boost`; Pro boost through `/dev/mp1` ioctls 0x4d01/0x4d02; shows fan mode [code]. | In the image since v1.5.0 [toolbox claim] | No license file in the repository | Medium. Shows the boost ioctl works from Python `fcntl` with no C helper. |
| ps5-bazzite-deck kernel additions ([patches](https://github.com/VivaLaVent/ps5-bazzite-deck/tree/main/patches)) | `pwm1_enable=3` (firmware control), `ps5_fan.target`, `ps5_fan.curve`, `hdmi.rgb_range`, test switches, `wake_beep`, `sleep_led` [code]. | Shipped in v3.0 | Kernel patches | Medium. An app must not assume these exist. Our image has the upstream driver, modes 0 to 2 only. |
| [siddharthsaini/ps5-linux-fan-manager](https://github.com/siddharthsaini/ps5-linux-fan-manager) | GTK 3 top-bar app plus a root helper service. Auto mode is a closed loop on one target (40–90 °C) that writes `pwm1` in manual mode; PWM floor 26; forced 255 at 90 °C; helper puts the fan back to auto when the GUI goes away [claim, paths confirmed in `core.py`]. | One push (02-11); 1 star; no release; made for Ubuntu on 7.2.3 | GPL-3.0 | Medium. A second design for fan control: userspace loop instead of the kernel curve. |
| [Hooandee/panel-de-control](https://github.com/Hooandee/panel-de-control) | Decky plugin for handheld PCs with a `playstation_5` device profile. Reads `ps5_fan` duty through a wrapper that allows one firmware read at a time and caches it for 10 s; labels k10temp as "APU" [code, `py_modules/fans/ps5_duty.py`, `hwmon.py`]. | v0.94.1 (19-11); 183 stars | GPL-3.0 | Medium as a lead for safe reading. It is a Decky plugin, not a desktop app. |
| [nexgen999/ps5-fedora-manager](https://github.com/nexgen999/ps5-fedora-manager) | GTK4/Libadwaita manager for Fedora on a PS5, runs as root through pkexec. Installs kernels from ps5-linux-patches releases, drives `ps5fan`/`ps5boost`, installs ps5-linux-tools and ps5-hwcon-gui [claim]. Paths in code include `ps5-fan/target_temp`, `ps5-gpufreq`, `ps5_buzzer/beep`, and `ps5:rgb:multi_intensity`. That LED name is not in the kernel patch I read. | Created 15-11, pushed 21-11; 0 stars; no release | README badge says MIT; no license file detected | Low to medium. It overlaps a portal more than an app. French and English. |
| [fragtion/ps5-llama-cluster](https://github.com/fragtion/ps5-llama-cluster) `system/bin/ps5-fan` | Shell script for both fan drivers. On the hwmon driver it shifts the whole default curve so the top point sits at a target; `max`, `auto`, `pwm N` [code]. | Pushed 18-11; 11 stars | No recognized license | Low. A compact example of "target as a shifted curve". |
| abrocoma/PS5-CachyOS [`scripts/quiet-fan.sh`](https://github.com/abrocoma/PS5-CachyOS/blob/main/scripts/quiet-fan.sh) | Installs a boot service with a quieter curve (55/60/65/70/75/80/85/88 °C → 5/16/31/48/67/120/190/255) and a KDE panel "SoC Temp" widget [code header]. | In the image release of 21-11; 87 stars | No license | Low. One more curve preset to compare. |
| [QuartConz/ps5-pro-viola-bluetooth](https://github.com/QuartConz/ps5-pro-viola-bluetooth) | Pro internal Bluetooth work that PS5-CachyOS credits. | Pushed 30-10; 3 stars | GPL-2.0 | None for apps. Kernel side. I did not read it. |
| [Wigglez-sudo/rmux-ps5-linux](https://github.com/Wigglez-sudo/rmux-ps5-linux) | Archive of rmux's removed work: patches tree, pages, loader binaries. | Created 18-11 | GPL-2.0 | None. Reference only. |
| [cmartinespinosa/decky-ps5-bazzite-updater](https://github.com/cmartinespinosa/decky-ps5-bazzite-updater) | Decky plugin that checks ps5-bazzite-deck releases and installs an update. | v1.0.0 (28-10); 1 star | Unrecognized | None. Tied to the community image. |
| [fs0ciety404/ps5-linux-tuning](https://github.com/fs0ciety404/ps5-linux-tuning) | sysctl, systemd units, Bluetooth workarounds, Mesa cache, boot trims [description only]. | v0.1.0 (25-10); 4 stars | MIT | Low. Possible Quickfix ideas. I did not read it. |
| [WizGery/ps5-mediatek-fixes](https://github.com/WizGery/ps5-mediatek-fixes) | Wi-Fi and DualSense fixes for boards with the MT7921 [description only]. | One push (19-10); 17 stars | None | Low. Our Board Test already names MediaTek boards. I did not read it. |
| [NotHavocc/ps5-linux-quickstart](https://github.com/NotHavocc/ps5-linux-quickstart) | Setup wizard for Ubuntu and Debian [description only]. | Pushed 20-10; 4 stars | GPL-3.0 | None on Bazzite. |

---

## Kernel interfaces a userspace app can use

"Upstream" means `ps5-linux/ps5-linux-patches` `linux.patch` at `c8fe83a` [code]. "Deck" means ps5-bazzite-deck's patches [code]. Our image is at upstream `1496086` (kernel 7.3.1), so rows from #81 and #86 are not in it yet.

| File or parameter | What it does | Since | Read or write |
|---|---|---|---|
| hwmon `ps5_fan`: `temp1_input`…`temp5_input`, `temp*_label`, `temp*_fault` | MainSoC, Local1–3, and Local4 (the ICC's sensor 18, only when it answers) | Fan driver #25 (04-07); hwmon form #60 (28-10, 7.2.3) | Read |
| hwmon `ps5_fan`: `pwm1` | Fan duty 0–255. There is no `fan1_input`: no RPM. | #60 | Read; write only in manual mode (else EBUSY) |
| hwmon `ps5_fan`: `pwm1_enable` | 0 full speed, 1 manual, 2 kernel curve. Returns EBUSY for manual during the 90 °C emergency. | #60 | Read and write (root) |
| hwmon `ps5_fan`: `pwm1_enable` = 3 | The firmware's own control on Sony's table | Deck only (default from v2.8.1 [claim]) | Read and write |
| hwmon `ps5_fan`: `pwm1_auto_point1..8_temp`, `_pwm`, `pwm1_auto_point1_temp_hyst` | The curve: millidegrees and 0–255; hyst is the stop temperature. Each write is validated: points rise, at most 90 °C, last point 255 [claim, wiki, plus the validation call in code]. | #60 | Read and write (0644) |
| hwmon `ps5_fan`: `curve_reset` | Write `1` to restore the board's default curve | #60 | Write only |
| `fan.restore_table` | Puts the firmware fan table back at suspend and shutdown | #78 (10-11) | Read (0444); set in `cmdline.txt` |
| `/sys/module/ps5_fan/parameters/target`, `curve` | Firmware control target (40 up to Sony's, 0 = Sony's) and start on the curve | Deck only | Read (0444); set in `cmdline.txt` |
| `/sys/bus/platform/devices/ps5-fan/target_temp` | Target temperature of the firmware control | Older kernels (`cb839ab`, 05-07). Not in the current upstream patch. | Read and write where present |
| `/dev/icc`, ioctl `_IOW('I', 1, u8)` | Fan servo pattern: 0 off, 1 on, 3 max | Present in the current patch | Write (root) |
| `/dev/mp1`, ioctls `_IO('M', 1)` and `_IO('M', 2)` | CPU boost enter and exit | Present in the current patch | Write (root) |
| `/sys/devices/system/cpu/cpufreq/boost`, `policy*/boost` | CPU boost to 3.5 GHz | rmux kernel and deck only (`ps5-cpufreq`). Upstream has no cpufreq driver [wiki claim]. | Read and write |
| `/sys/devices/system/cpu/cpufreq/policy*/scaling_*`, `cpuinfo_*` | Governor, clock limits, available steps | Only where a cpufreq driver exists (not upstream) | Read and write |
| `/sys/class/devfreq/ps5-gpufreq/`: `governor`, `available_governors`, `available_frequencies`, `cur_freq`, `target_freq`, `min_freq`, `max_freq`, `trans_stat` | GPU clock governor, 500–2230 MHz (2350 on a Pro [claim]). `cur_freq` is the requested clock [the owner's own finding in the image docs]. | In the current upstream patch (`drivers/ps5/gpufreq.c`). I did not identify the PR. | Read; write for governor, min and max (root) |
| `ps5_gpufreq.temp_limit` | Hottest SoC temperature before the GPU clock drops, 50–95, default 85 | Same driver | Read and write live (0644) |
| `<gpu pci device>/gpu_busy_percent` | GPU load | #78 | Read |
| hwmon `amdgpu`: `temp1_input`, `temp1_label`, `freq1_input`, `freq1_label` | GPU temperature and clock | #78; off with `amdgpu.ps5_sensors=0` | Read |
| `<gpu pci device>/mem_info_vram_total`, `mem_info_vram_used` | VRAM | Stock amdgpu | Read |
| `<gpu pci device>/devcoredump/data` | GPU crash dump, removed by the kernel after about 5 minutes [hwcon claim] | Stock | Read |
| `/sys/class/leds/ps5:<preset>:indicator/brightness` | Light bar: write 1 to select a preset. 31 presets listed in the wiki; `zoneb_*` drive the power-button LED [claim]. | #21 (28-06) | Write (root) |
| `/sys/class/misc/ps5_buzzer/beep`, `stop` | Beep: 1 short, 2 error, 3 long, 0 silent; `stop` ends a pattern. Device ioctls BEEP, PLAY, STOP also exist. | #12 (30-05) | Write only |
| CEC adapter `ps5-cec` (a `/dev/cecN` device) | Standard kernel CEC adapter, default capabilities without remote-control passthrough | #53 (24-10) | Read and write through the CEC API |
| `ps5_cec.one_touch_play` | Turn the TV on and switch input at boot | #53 | Read (0444); set in `cmdline.txt` |
| `ps5_rtc.enable`, `ps5_rtc.write` | RTC driver, and whether setting the time is saved | #81 (14-11) | Read (0444); set in `cmdline.txt` |
| `hdmi.frl_4k120`, `frl_yuv420`, `frl_recovery`, `frl_drop_ms`, `allm`, `allm_avi`, `hdcp_mode` | FRL, 4:2:0, recovery, ALLM, HDCP mode | #63/#67 (29-10, 02-11) | Read and write live (0644) |
| `hdmi.frl_failed` | `Y` after FRL failed; write `N` to try again | #67 | Read and write live |
| `hdmi.extended_modes`, `extended_tmds`, `vrr` | Extra modes; FreeSync VRR on FLAVA3 (default 0) | `vrr`: #81 | Read (0444); set in `cmdline.txt` |
| `hdmi.frl_rate`, `frl_rate_max`, `allm_sink`, `allm_valid`, `allm_active`, `recovery_status` | Link status | #67 | Read only |
| `hdmi.verde_infoframes`, `verde_hdcp`, `verde_hotplug_guard`, `verde_hide_hdr` | VERDE switches, all default off | #81, #86 (18-11) | Read and write live (0644) |
| `hdmi.verde_deep_colour`, `verde_frl`, `verde_vrr`, `verde_allm`, `verde_vrr_msa` | VERDE switches, all default off | #81, #86 | Read (0444); set in `cmdline.txt` |
| `hdmi.rearm`, `edid_keep`, `scdc_writes`, `sleep_mute`, `rgb_range`, `verde_avi_game` | Test switches and RGB range | Deck only | Read and write live (0644) |
| `amdgpu.force_1080p`, `gpu_recovery`, `ps5_sensors`, `ps5_cu_unlock`, `disable_cu` | 1080p only; recovery policy; sensors; CU unlock and mask | `force_1080p`, `ps5_sensors`, `ps5_cu_unlock` are 0444 in the patch | Read; set in `cmdline.txt` |
| `amdgpu.ps5_viola_fw`, `amdgpu.ps5_smu`, `mp1.ps5_bapm_set` | Pro: firmware choice, SMU sensors, BAPM set | Present in the current patch | Read (0444); set in `cmdline.txt` |
| `usbc_dp.enable`, `extra_device`, `extra_flags`, `probe_vendors`, `dp_lanes`, `pdcon_mode`, `probe_without_hpd`, `aux`, `hpd` | Front USB-C DisplayPort | #72 (06-11) | Read (0444); set in `cmdline.txt` |
| `usbc_dp.learn`, `usbc_dp.learned` | Learn a display's vendor; what was found this boot | #72 | `learn` live (0644); `learned` read only |
| `btusb.ps5_iw620_le`, `btusb.ps5_iw620_linkkey` | IW620 Bluetooth behavior | #75 (09-11) | Read (0444); set in `cmdline.txt` |
| `btusb.ps5_ep_resync` | Pro MT7925 Bluetooth fix | rmux kernel only [hwcon claim] | Set in `cmdline.txt` |
| `wake_beep`, `sleep_led` | Beep on wake; orange light while asleep | Deck's s2idle patch. I did not check the module name. | Read and write live (0644) |
| `/sys/kernel/debug/dri/0/state` | Active CRTC mode and `vrr_enabled` | Stock DRM debugfs | Read (root) |
| `/sys/class/drm/card*-*/status`, `modes`, `edid` | Connector state, mode list, EDID | Stock | Read |
| `/sys/block/zram0/comp_algorithm`, `mm_stat`, `disksize`; `/sys/module/zswap/parameters/*`; `/proc/sys/vm/swappiness` | zram, zswap, swappiness | Stock | Read; zswap `enabled` and swappiness write live |
| `ttm.pages_limit` | GTT limit in pages | Stock | Set in `cmdline.txt` |
| `cmdline.txt`, `vram.txt` on the FAT `boot` partition | Kernel options and VRAM size in hex, read by the loader | Loader | Read and write as files |
| `/run/ps5/` | Files the loader handed over through the initrd | Deck's loader from v2.13 [code comment in `ps5-report`] | Read |

Notes on the table:

- `/dev/icc` fan patterns: ps5-linux-tools issue #7 reports them as a silent no-op on one Slim (CFI-2015, kernel 7.1.3), one reporter. https://github.com/ps5-linux/ps5-linux-tools/issues/7
- `/dev/mp1` boost fails with EBUSY on a Pro in two reports from the same Pro generation: tools #8 (CFI-7119, closed 26-10) and patches #47 (open, 4 comments). Deck v2.16.2 claims the same ioctl works on the Pro on its kernel, once the GPU driver is up [notes plus code].
- RTC: patches #80's comment of 18-11 reports "RTC not registered: registry format not recognised" on one board with GPU `1002:13FC`. One report.

---

## The four open rows in detail

### 1. ps5-hwcon-gui against PS5 Fan Controller

Sources: `ps5hwcon/backend.py` (136 KB), `telemetry.py`, `common.py` and the README of https://github.com/NotHavocc/ps5-hwcon-gui at v2.0.0. Ours: `/var/home/admin/Projects/ps5-bazzite/apps/fan/fan_controller/guard.py`, `main_window.py`, `privileged.py`. I did not read the plugin's `main.py`; its README says the GUI is a port of it.

**Files and parameters it uses, per feature [code]**

- **Fan curve**
  - Finds the hwmon whose `name` is `ps5_fan`.
  - Reads `pwm1_auto_point1..8_temp`, `pwm1_auto_point1..8_pwm`, `pwm1_auto_point1_temp_hyst`, `pwm1_enable`, `pwm1`, `temp1_input`.
  - Writes the same curve files, hyst first. A write that returns EINVAL is retried after the others, so the order of points does not matter.
  - Writes `curve_reset` = 1 for the default curve.
  - Writes `pwm1_enable`: 0 full speed, 2 curve, 3 console firmware. It never writes mode 1 or `pwm1`. Mode 3 fails on the upstream driver; the code logs "This kernel may not have the console firmware fan mode".
- **Fan target (older kernels)**
  - Reads and writes `/sys/bus/platform/devices/ps5-fan/target_temp`, range 40–90, and reads it back to verify.
  - On a curve kernel a target becomes a curve: offsets −12, −8, −5, −2, 0, +2, +4, +6 °C at 10, 15, 22, 32, 45, 60, 80, 100 %, with stop 5 °C below the first point.
- **Presets**
  - Curve: Quiet (kernel default 50/60/65/70/75/80/85/87 °C), Balanced (stop 45; 50→15 % … 85→100 %), Cool (stop 40; 45→15 % … 80→100 %), Full Speed.
  - Target: 85, 80, 72, 65, 50 °C.
- **Temperatures**
  - Every `temp*_input` and `temp*_label` of every hwmon. It keeps values between −20 and 150 °C.
  - Labels: k10temp Tctl and Tdie, amdgpu edge, junction and mem, nvme Composite, ps5_fan MainSoC and Local1–4.
- **Thermal guard**
  - Polls every 3 s; uses the hottest `k10temp` reading only.
  - Threshold 80–100 °C, default 95; releases 10 °C lower.
  - Engages by writing `pwm1_enable` = 0, or target 50 on old kernels. Restores the earlier mode or target.
  - It runs inside the app, so it stops when the app quits.
- **Overheat alarm**
  - Writes `/sys/class/misc/ps5_buzzer/beep` = 2, then 0 to silence.
- **CPU governor and clock**
  - `/sys/devices/system/cpu/cpufreq/policy*/`: `scaling_available_governors`, `scaling_governor`, `scaling_driver`, `scaling_cur_freq`, `cpuinfo_min_freq`, `cpuinfo_max_freq`, `scaling_min_freq`, `scaling_max_freq`, `scaling_available_frequencies`.
  - A clock lock sets min = max.
  - Boost: `/sys/devices/system/cpu/cpufreq/boost`. The README says only rmuxnet's kernel has it.
- **GPU governor and clock**
  - `/sys/class/devfreq/ps5-gpufreq/`: `available_governors`, `available_frequencies`, `governor`, `cur_freq`, `target_freq`, `min_freq`, `max_freq`.
  - A lock writes min 0, max, then min. It hides the `passive` governor.
  - Thermal limit: reads `/sys/module/ps5_gpufreq/parameters/temp_limit` and saves `ps5_gpufreq.temp_limit=` in `cmdline.txt`.
- **Compute units**
  - Reads `/sys/module/amdgpu/parameters/ps5_cu_unlock` and `disable_cu`, and `active_cu_number` from `dmesg`.
  - Writes `amdgpu.ps5_cu_unlock=3` and `amdgpu.disable_cu=` to `cmdline.txt`.
  - "Apply Now" stops the display manager and reloads amdgpu through a transient unit `ps5-hwcon-cu-reload`.
- **VRAM and memory**
  - Reads `mem_info_vram_total`, `mem_info_vram_used`, `gpu_busy_percent`, `/proc/meminfo`, `/proc/swaps`.
  - Writes `vram.txt` (256 MB to 12 GB) and `ttm.pages_limit=` in `cmdline.txt` (10 or 12 GB).
- **zram, zswap, swap**
  - Reads `/sys/block/zram0/comp_algorithm`, `mm_stat`, `disksize` and `/sys/module/zswap/parameters/enabled`, `compressor`, `max_pool_percent`.
  - Writes `/etc/systemd/zram-generator.conf`, `zswap.enabled=` in `cmdline.txt` and live, `/swapfile` with an `/etc/fstab` line, `/proc/sys/vm/swappiness` and `/etc/sysctl.d/90-ps5-hwcon-swappiness.conf`.
- **LEDs**
  - Lists `/sys/class/leds/ps5:*:indicator`; writes `brightness` = 1 to select, 0 for off.
  - "Loop" re-triggers an animated preset by writing 0, waiting 50 ms, then writing 1, every 2–30 s.
- **Display page (new in 2.0.0)**
  - Reads `/sys/module/hdmi/parameters/frl_rate`, `frl_rate_max`, `frl_failed`, `allm_active`, `recovery_status`.
  - Writes `N` to `frl_failed` ("Retry 4K 120 Hz").
  - Boot options in `cmdline.txt`: `amdgpu.force_1080p=1`, `hdmi.frl_4k120=0`, `hdmi.vrr=0`, `ps5_cec.one_touch_play=0`, `usbc_dp.enable=1`, and removing `idle=halt` (the "micro-stutter fix").
  - An option is offered only when its file under `/sys/module/` exists.
- **Warm reboot (new)**
  - `kexec -l` with `bzImage`, `initrd.img` and `cmdline.txt` from the boot partition, then `systemctl kexec -i`. On the deck image it calls `ps5-kexec`.
- **Dashboard (new)**
  - Samples every 2 s and keeps 10 minutes while hidden in the tray.
  - CPU clock and load per core (`/proc/stat`), GPU clock, GPU busy, fan %, RAM, swap, VRAM, every temperature.
  - Exports CSV.
- **Model**
  - A Pro by GPU PCI ID `1002:13da` or `13dc`, else "Viola" in `dmesg`.
- **Other**
  - `/etc/environment.d/90-ps5-viola.conf` and `90-ps5-compute-queue.conf`.
  - `btusb.ps5_ep_resync=1` in `cmdline.txt`.
  - Saves `devcoredump/data` to the home folder.
  - Settings in `/var/lib/ps5-hwcon/settings.json`.
  - "Restore on Startup" for fan, governors, clocks, boost and LED, once per boot by `boot_id`.

**What theirs does that ours does not**

Ours shows the fan's duty, mode and curve, and installs a guard service. It changes nothing else. Theirs adds:

1. Editing the fan curve, with presets and a reset to the default.
2. Choosing the fan mode by hand: full speed, curve, and firmware control on the deck kernel.
3. A target temperature, as a file on old kernels or as a generated curve.
4. Restoring the fan setting at every start.
5. A beep on overheat.
6. A 10-minute history with charts and CSV export.
7. All sensors listed, including NVMe and Local4.
8. Everything outside the fan: governors, clock locks, CPU boost, GPU thermal limit, CU unlock, VRAM, GTT, zram, zswap, swap file, swappiness, LEDs, HDMI link status and boot options, warm reboot.

**What ours does that theirs does not** (only informative)

- Our guard is a system service, so it works with no window open and before login. Theirs runs inside the app.
- Ours watches the hottest of SoC, CPU and GPU. Theirs watches k10temp only.
- Ours has three limits, including a clean shutdown after a hold time, and turns the boost off through `ps5_control`.
- Ours runs only a small helper as root through pkexec. Theirs runs the whole window as root, and `--passwordless` adds a sudoers rule.
- Ours sends a desktop notification.

**Points for the owner's decision** (rule 72 applies: curve editing, modes and `cmdline.txt` edits all change how the board runs)

- Items 1 to 3 touch only `ps5_fan` files, last until the next start, and have the kernel's 90 °C emergency above them [code].
- Item 8 is mostly Quickfix or Boot Command Line territory, not the fan app.
- Their README states the CPU boost file exists only on rmuxnet's kernel, and that `ps5-gpufreq` "isn't part of ps5-linux-patches". The second statement is out of date: the driver is in the current upstream patch [code].

### 2. ps5-linux/ps5-linux-tools

https://github.com/ps5-linux/ps5-linux-tools – 8 commits, last 04-07-2026, no releases, no license file, 1 open issue.

- **`ps5_control.c`** [code]
  - `--fan on|off|max` opens `/dev/icc` and calls `ICC_FAN_CHANGE_SERVO_PATTERN` = `_IOW('I', 1, uint8_t)` with 1, 0 or 3. `max` came with commit `f1fa98a` (#6); the usage text does not mention it.
  - `--boost on|off` opens `/dev/mp1` and calls `MP1_BOOST_ENTER` = `_IO('M', 1)` or `MP1_BOOST_EXIT` = `_IO('M', 2)`.
  - It reads nothing back, so it cannot tell whether the fan or the boost changed.
- **`ps5fan.service`, `ps5boost.service`** [code]
  - Oneshot units with `ConditionPathExists=/dev/icc` or `/dev/mp1`. `ExecStart` is `on`, `ExecStop` is `off`. `install.sh` builds the binary, installs it at `/usr/local/sbin/ps5_control` and enables both.
- **`ps5-linux-warm-reboot.sh`** [code]
  - `kexec -l /boot/efi/bzImage --initrd=/boot/efi/initrd.img --append="$(cat /boot/efi/cmdline.txt)"`, then `systemctl kexec -i`.
- **`m2_init.c`, `m2_install.sh`, `m2_exec.sh`**
  - M.2 preparation and a kexec into `/dev/nvme0n1p1`. Installer side, not for an app.

What this means for the fan app:

- Both device nodes and both ioctls are in the current kernel patch [code], so the boost needs no sysfs file. Python can send it with `fcntl.ioctl`; deck's `ps5-perf` does exactly that with 0x4d01 and 0x4d02 [code].
- The fan pattern ioctl and the hwmon curve are two controls of the same fan. The wiki says not to use `ps5_control --boost` on rmuxnet's kernel, and `ps5-report` lists the two services as "a second fan and CPU control" [claim, code]. A code path to check: our guard calls `ps5_control --boost off`, which is fine, but `ps5fan.service` next to the hwmon curve is worth a line in Board Test 57.
- Issue #7 (one reporter, Slim CFI-2015, kernel 7.1.3): `--fan` had no effect and `target_temp` did. Issue #8 (one reporter, Pro CFI-7119): boost returns EBUSY. Neither is our hardware and kernel.

### 3. `ps5-report` against Board Test

Its repository is **VivaLaVent/ps5-bazzite-deck**, file `tools/ps5-report.sh` (15.5 KB), installed in the image as `/usr/local/bin/ps5-report`. The toolbox only backs that file up; its own diagnostics are a separate function (`run_checks`). https://github.com/VivaLaVent/ps5-bazzite-deck/blob/main/tools/ps5-report.sh

**What it collects, section by section [code]**

- **Header block** (drawn with fastfetch when present)
  - Install: bootc image reference and version, or "legacy".
  - Release; kernel.
  - Boot: cold start or warm reboot, taken from the `ps5-wifi-repair` journal, plus uptime.
  - Model: Pro, Slim or original, from PCI and USB IDs (`1002:13da/13dc`; `0e8d:3603` or `14c3:`; `1286:2059` or `1b4b:2b56`).
  - GPU PCI ID.
  - HDMI chip, from `HDMI IC Type [..]` in the kernel log.
  - Display name from the EDID, connector, active mode and `vrr_enabled` from `/sys/kernel/debug/dri/0/state`.
  - VRAM in use from the kernel log, against `vram.txt`.
  - What the system disk is on (`lsblk` transport).
  - Wireless chip; Wi-Fi state.
  - Bluetooth address and whether the Linux-only address is applied.
  - Fan mode, with `ps5_fan.target` in mode 3, and the SoC temperature.
  - HDMI switches that differ from the default.
- **SUMMARY** – one line to paste into a report.
- **Bluetooth** – `btmgmt info`; state and last lines of `ps5-bt-pro-addr`, `ps5-bt-import`, `ps5-bt-revive`; count of `tx timeout`; last 10 error lines.
- **Wi-Fi** – `nmcli` devices; driver; `iw … get power_save`; radio and rfkill; firmware files; what is in `/run/ps5`; last lines of `ps5-stage-firmware` and `ps5-wifi-repair`; last 10 error lines.
- **USB** – `lsusb` without root hubs; last 10 USB error, reset or disconnect lines.
- **Display** – all switch values; every connector with status and mode list; last 25 HDMI, VRR, FRL, EDID and ALLM lines; counts of EDID announcements and re-arms; the EDID as base64.
- **GPU** – ring timeouts, page faults, resets; on a Pro: compute units, Viola firmware loaded, SMU up, `ps5-gpufreq` and `mp1fw_sendmsg` lines; VRAM and GTT lines; `ps5-first-boot` journal; `ps5-perf status`; `ps5-directmesh status`.
- **bootc** – `bootc status`; masked greenboot unit; version file; versions of gamescope, Mesa, NetworkManager, wpa_supplicant, linux-firmware, steamos-manager; sync and grow-root journals.
- **Changed on this console** – kernel options that are not the image's own; modules loaded from outside the image, with the taint value; whether `ps5fan` or `ps5boost` are enabled; packages layered with rpm-ostree; `/etc/modprobe.d` and NetworkManager files that differ from `/usr/etc`.
- **System** – `/proc/cmdline`; session process; `systemd-analyze`; failed units.
- Output: `~/ps5-report-<date>.txt`, with colors and icons stripped.

**What it has that Board Test lacks**

Checked against `apps/board/test-board.sh` and `board_test/catalog.py`. Each item is "not found in our script".

1. A one-line summary to paste into a report.
2. The display's name from the EDID, the full mode list per connector, and the EDID itself.
3. The active mode with `vrr_enabled` from the DRM state file. We read `/sys/kernel/debug/dri` only for the CU count and firmware info.
4. Cold start or warm reboot.
5. Bluetooth: the adapter address, `btmgmt` settings and a count of command timeouts. Test 56 shows the controller and its power state.
6. Wi-Fi: rfkill state, the radio switch and power saving. Test 53 has the driver and firmware staging.
7. What the loader handed over in `/run/ps5`.
8. Every USB device with its recent errors. Test 59 covers storage only.
9. Pro checks: Viola firmware loaded, SMU up, `mp1fw_sendmsg` lines. Test 21 reports 60 CUs. Our model line comes from DMI (`CFI-7*`), theirs from the GPU's PCI ID.
10. "Changed on this board": the kernel taint value, modules from outside the image, kernel options beyond the image's own, and changed driver files in `/etc`. We list layered packages (tests 32 and 45), not the rest.
11. Fan mode 3 and `ps5_fan.target`. This applies only on the deck kernel; our image has modes 0 to 2.
12. The `/dev/icc` services named as a second fan control. Test 57 reports them, without that warning.

**What Board Test has that `ps5-report` lacks** (only informative): tests with a verdict, NVMe and SMART, stress and benchmarks, crash forensics across boots, CEC, VCN, Vulkan, audio, the installed-package count, and the loader partition check.

Items tied to the deck image and not portable as they are: the bootc section, `ps5-perf`, `ps5-directmesh`, the `ps5-bt-*` units, and the deck-only HDMI switches.

### 4. Reading board state for a small USB status screen

I found **no project that drives a USB status screen from a PS5 running Linux**. Searches for "ps5 turing screen", "ps5 smart screen", "ps5 linux lcd", "ps5 linux stats/telemetry/dashboard/sensors/hwmon" returned nothing, and turing-smart-screen-python has no PS5 issue.

What exists that reads the same values:

- **Our own core.** `/var/home/admin/Projects/ps5-bazzite/core/ps5_core/sensors.py` already returns a `Reading` without root: CPU load, CPU MHz (from `/proc/cpuinfo`, as upstream has no cpufreq), CPU, SoC and board temperatures, GPU load, clock and temperature, the GPU temperature limit, VRAM, RAM, NVMe temperature, network and disk rates, and the fan's duty and mode. The BC-250 Turing app (`/var/home/admin/Projects/bc250-bazzite/apps/turing/turing_screen/main_window.py`, `render.py`) takes exactly a core `Sensors` and `Reading`. So the port has its data source already.
- **hwcon's `telemetry.py`** [code]: the same set every 2 s, plus per-core load and swap. Nothing we lack except swap use.
- **The toolbox's `monitor-web.py`** [code]: an HTTP server for a phone, sampled every 2 s. It adds two things ours does not read: the top programs by VRAM from `/proc/<pid>/fdinfo` (amdgpu's per-client counters) and zram's used memory from `mm_stat`. It treats k10temp and amdgpu as one chip temperature.
- **panel-de-control's `ps5_duty.py`** [code]: reads the duty at most every 10 s and never starts a second firmware read while one is in flight.

Facts that shape the port:

- The fan has **no RPM**, only a duty in percent [code, `fan.c` has no fan channel]. A "fan speed" field on the screen is a percentage on this board.
- `ps5_fan` temperatures and the duty are firmware (ICC) requests [code]. The BC-250 app reads every second. Issue #76 (one report) and panel-de-control's caching both point at ICC reads as a place to be careful. A code path to check, not a known failure: the screen would be the suite's first reader that polls `ps5_fan` every second for hours.
- There is no power reading in Linux. The PS5 OS payload `Marice/ps5-exporter` reports eight power rails, but it runs in the PS5's own system, not in Linux.
- GPU load, clock and temperature exist only from kernel 7.3.1 with `amdgpu.ps5_sensors` on. `cur_freq` of `ps5-gpufreq` is the requested clock (the owner's own finding in the image docs).
- The screen itself needs nothing from the board: the BC-250 app's access helper matches USB ID `1a86:5722`.

---

## Not interesting for userspace apps

- **ps5-linux-loader, soniciso1's fork, TheRealRexo's loader, ps5-linux-menuloader, ps5-m2unmount** – boot payloads that run before Linux.
- **ps5-linux-image, PS5-CachyOS, ps5-linux-fr, PS5-Fedora, PS5-Linux-Fedora45** – OS images.
- **PS5-Linux-Flasher, soniciso1/ps5-linux-gui, kirathenotebook/ps5-linux-toolbox** – flashing and image tools, two of them for Windows.
- **ps5-linux-patches-rmux, Wigglez-sudo/rmux-ps5-linux, soniciso1/ps5-linux-archive** – archives of kernel sources.
- **Borchev/mesa_viola_support** – a Mesa patch for the Pro.
- **QuartConz/ps5-pro-viola-bluetooth, WizGery/ps5-mediatek-fixes, Mohabbadi11/ps5-wifi-driver-fix, ghaem51's Ubuntu fixes** – driver work for chips our IW620 boards do not have.
- **dangerouslaser/linux-ps5** – a kernel fork for Dolby Vision, one push on 25-10.
- **BreadJS/ps5-psp-linux-kernel-module** – a kernel module for the security processor, no license.
- **pLabs5/pLinux5-NG** – archived on GitHub.
- **mihawk-99/PS5_MihawkOS** – another system for the PS5, not Linux apps.
- **Marice/ps5-exporter, JunMoXiaoQiu/ps5-heatline, strongt1me/ps5-cooling-system-center-pro, drakmor/fan_target** – payloads for the PS5's own system.
- **cabri89/PS5-Fan-Speed** – an ESP32 that reads the fan's PWM wire; hardware.
- **cobanov/PS5LM, abhi245y/PS5LM-Plus** – run language models in the PS5's own system.
- **decky-ps5-bazzite-updater, ps5-quiet** – Decky plugins tied to Game Mode and the community image.
- **nexgen999/PS5-Linux-After.Setup.Guide, cZdrikjdm/ps5-cachyos-setup, NotHavocc/ps5-linux-quickstart** – setup guides and scripts for other distributions.
- **VivaLaVent/kodi-ps5, PS5MC** – homebrew for the PS5's own system.
- **daniel-h-0/freefg, RedMadKnight/BC5** – BC-250 work.

---

## Not reached

- **Pull requests #60, #44 and #38 of ps5-linux-patches** – the pull-request and issue endpoints return 404. I verified the three merge commits by title only.
- **sebastiannemec911-ai/ps5-linux-utility** – repository and account return 404. No source to read.
- **rmuxnet's repositories** (`ps5-linux-patches-1`, `ps5ctl`) – 404. Statements about "rmuxnet's kernel" come from the wiki and hwcon's README.
- **ps5-hwcon-plugin** `main.py` and `src/index.tsx` – not read. In hwcon-gui I read `backend.py` in sections (constants, fan, guard, LED, clocks, boot options, restore, telemetry), not every line, and of `pages/` only the fan presets.
- **`linux.patch`** (771 KB) – searched for attributes, parameters and device names, and read the fan and buzzer attribute code. Not read in full. I did not identify the PR that added `ps5-gpufreq`.
- **ps5-bazzite-deck patches** – searched for parameters only. `ps5-bluetooth.patch`, `ps5-display.patch` and `ps5-s2idle.patch` bodies not read.
- **The toolbox script** – function list, the fan block's description, the web monitor and the diagnostics headings only.
- **nexgen999/ps5-fedora-manager** – README and a path search of `ps5_manager.py`.
- **The wiki** – read from its repository: fan, hardware, PS5 Pro, browser video, parts of GPU, peripherals and kernel. Not read: display, Bluetooth, Wi-Fi, storage, boot options.
- **The owner's image** – commit titles since 18-11, `build_image.sh` pins, `cmdline.txt` and the start of `docs/gpu-clock-after-wake.md`. Not read: `docs/boot-partition.md` and the other new topic pages, `ps5-health`, local patch 0008.
- **Release notes of soniciso1's loader and the full PS5-CachyOS notes** – titles and the first part only.
- **Discord** (`discord.gg/ps5linux`), where ps5-bazzite-deck takes its reports – not reachable with these tools.
- **GitHub code search** returns at most a sample, so "nothing found" for a status-screen project means nothing in the indexed results.

---

# Part 5: The first analysis, 18-11-2026

Recovered on 21-11-2026 from the chat session of 18-11-2026: the look-up reports that the action list's rows
came from, word for word, with the summaries given at the time. Row numbers in it are those of that day.

### Summary given to the owner (16:27)

The generic CLAUDE.md, the backlog and issue review, and the cross-reference are done. Two parts still wait on the research passes that are running: the new look at the decision table and what is new for the BC-250. Here is what is ready now; nothing is committed.

### Generic CLAUDE.md

- `CLAUDE.md` is now the same file, byte for byte, in bc250-bazzite and ps5-bazzite. It names no suite, board or single-suite app.
- Each suite's own facts moved to `.claude/suite.md`, which `CLAUDE.md` reads: name, repository, packages, folders, apps, licenses, the apps that change the board, and the rules for that suite alone.
- No rule was dropped. ps5-bazzite now also carries the rules that only bc250-bazzite had written down, such as "Ask", "Advice, not reboots" and "Consistent architecture".
- New in it: "board" is always the word in "changes the board", and an app's actions are pills.
- `tools/all_tests.py` took the suite's name from the old title, so it now reads it from `.claude/suite.md`.
- The tools tests and the strict wiki build pass in both repositories.
- Nexus keeps its own, different `CLAUDE.md`. I left it alone.

### Backlog: 13 items on hold

My suggestion per item, for you to decide:

| Item | On hold since | Suggestion |
|---|---|---|
| Rewrite of all text | 12-11 | Keep on hold, as you said today. |
| What step 2 left for Windows Portable | 13-11 | Keep on hold with that suite. |
| Windows Portable Suite development | 10-11 | Keep on hold. |
| HelixSR 3 for the Upscaler Manager | 05-11 | **Pick up.** You waited for a stable 3.2.0, and 3.4.0 is stable since 16-11. |
| Best settings for a game, found automatically | 06-11 | Keep on hold. It waits on the look at other upscaling options. |
| Remote Play: Remove offers the Game Mode shortcut | 13-10 | Keep on hold until your second PS4 Pro is there. |
| XBOX emulator manager on xbased | 03-11 | Keep on hold. Last look on 09-11 showed about fifteen releases a day. |
| Rename of `bc250_core` | 26-10 | **Drop, or rewrite.** Each suite now has its own core, and ps5-bazzite's already has its own name. |
| Gamescope scaling in the Upscaler Manager | 21-10 | Your call. It could go with the HelixSR 3 work. |
| One design per suite | 25-10 | Keep on hold. |
| Profile export and import in the controller app | 23-10 | Your call. It waited for a test with a PS5. |
| Cut-down Windows portal on Nagi | 15-10 | Keep on hold. |
| New SSD models for SSD Check | 05-11 | Keep on hold, as you decided. |

### GitHub issues

There are no issues or pull requests from people. All six open issues are the weekly ones the workflows open.

- **bc250-bazzite #1 and ps5-bazzite #1 (Upstream review, 16-11):**
  - **Both suites:** HelixSR 3.4.0, Vita3K build 4358, a newer Xenia build, FFmpeg 7.1.5 and libva 2.24.1.
  - **bc250-bazzite only:** DirectMesh 1.4, Mesa 26.3.0 and the USB Wi-Fi driver, 34 commits past the pin.
  - Each needs a try on the hardware, so they are yours to schedule. I can prepare the pin moves.
- **The Wi-Fi driver mirror** `RobertoTorino/aic8800d80` is missing or private. If the upstream vanishes, a fresh install of the Wi-Fi app stops working.
- **nexus #8 and #9 (Upstream review, 09-11)** are from before the suites moved out. They can be closed.
- **nexus #10 (Backlog review)** is the list above. Close it once you have decided.
- **windows-portable #1** stays with that suite, on hold.

I closed nothing.

### CROSS-REFERENCE.md

The table now holds only the differences, with an empty "Port?" column for you.

- **Apps only in bc250-bazzite (11):** gpu, oc, compute, cores, acpi, vram, bios, ace, mesh, wifi and turing. Each row says what the app does and what it relies on.
- **Wi-Fi Adapter and Turing Screen** rely on a USB device and nothing of the BC-250 itself.
- **Quickfixes that differ:**
  - **bc250-bazzite only:** Fix GPU Metrics, Sensors Module, IOMMU Off and CPU Mitigations Off.
  - **ps5-bazzite only:** Boot Command Line.
- Nothing else in ps5-bazzite is missing from bc250-bazzite. Three shared apps only have another key.

### Still running

- The new analysis of `DECISION-TABLE.md`: what changed since 07-11, and which rows are definitely not interesting.
- What is new for the BC-250 that we could use or build.

I will edit the decision table and report on both when the research comes back.


---

### Report 1 (16:28 on 18-11-2026)

### What changed since 07-11-2026 (checked 18-11-2026)

Verified with `gh` unless noted. Reached by one web fetch only: wiki hardware page. Not reached: wiki GPU and Pro pages, full release-note bodies between v2.7 and v2.16 (I read v2.13's body and the commit subjects).

#### 1. Per row

- **Linux boot foundation** – changed, (a) more ready. Loader: no new release (still v2.5, 05-09); merged #97 export Bluetooth pairings (09-11), #99 fix 10.xx (09-11), #104 Pro 13.00 (14-11). Patches: kernel moved 7.2.3 → 7.3.1 (#75, 09-11) → 7.3.3 (#81, 14-11); latest release `kernel-7.3.3-c8fe83a` (18-11). https://github.com/ps5-linux/ps5-linux-patches/releases
- **PS5 Bazzite image** – changed a lot, (a). Table saw v2.6.3; now v2.16.1 (17-11, prerelease). Stable releases: v2.7, v2.7.3, v2.10, v2.13 (12-11). Legacy installs dropped (v2.13); a new loader file is required. Kernel source now from the maintainer's mirror of rmux's removed repository (v2.14).
- **Kernel and display patches** – changed, (a). #53, #57, #67, #72 all merged before 07-11. New: #81 (14-11: FreeSync `hdmi.vrr=1`, 1080p100, Verde opt-ins, RTC, no full GPU reset), #83 (14-11: hang/panic fixes), #84 (17-11), #86 (18-11: more Verde switches, not hardware-tested). The README now lists every cmdline option, including `/sys/module/hdmi/parameters/*` and `ps5_cec.one_touch_play`.
- **HDMI 4K120, VRR, 100 Hz, HDR** – changed, (a) but still conditional. Wiki: 4K120 experimental, VRR FreeSync-only on FLAVA3, Verde without HDR/VRR by default. Open issue #85 (Verde Slim + LG C6 loop).
- **PS5 Pro GPU and firmware** – changed, (a). Image v2.13: 60 CUs from the first start; v2.16: Pro GPU limit 85 °C. Loader #104. Open issue #82 (Pro front USB-C dies after boot).
- **PS5 Pro FSR4 INT8** – no change (last push 05-11, no releases). (b).
- **Fan curves and temperature** – changed, (a). **PR #60 returns 404 in ps5-linux-patches; could not verify it** (issue #70, open, refers to it as a fan-probe regression). #78 (10-11) adds read-only GPU sensors (`gpu_busy_percent`, amdgpu hwmon) and fixes the fan table hand-over (`fan.restore_table`). Plugin v1.6.1 (11-11): firmware fan mode 3, restore on boot. **Warning for a fan app:** open issue #76, running `sensors` (lm-sensors) powers the PS5 off about 20 s into boot.
- **CPU/GPU clocks, governors, LEDs** – changed, (a). Plugin v1.6.0 (07-11) adds a Memory tab (VRAM, zram, zswap). #83 fixes the GPU clock stuck after boost.
- **Base/Slim CU unlock** – no change; wiki still experimental. (b).
- **IW620 Wi-Fi** – changed, (a). mwifiex #11 kernel 7.3 (09-11), #12 AP country (10-11), #13 no TDLS (13-11). #40 was merged 30-10.
- **MediaTek Bluetooth, suspend, reconnect** – changed, (a). #71 merged 06-11; #75 IW620 Bluetooth fixes and a PS5-OS pairing importer; #78 Salina runtime-PM fix. Image v2.16: one DualSense pairing for both systems.
- **VCN** – **PR #44 returns 404; could not verify.** Wiki: working, HEVC encode I-frames only. (b).
- **VRAM allocation** – changed, (b). v2.14.1 scanout fallback added, removed again in v2.16.1.
- **M.2 and USB-free boot** – changed, (a). v2.12/v2.13 fix M.2 updates; USB-free start described as working in v2.13. Open issue #73 (DRAM-less NVMe).
- **USB storage and SMART** – toolbox v1.16.0 (16-11) mentions a Lexar ES3 entry; (b).
- **Diagnostics and display recovery** – toolbox now v1.16.1 (16-11), bilingual; `ps5-report` extended. (a).
- **Emulator setup** – toolbox v1.15.0 adds an RPCS3 controller block. (b).
- **PortProton** – toolbox v1.12–1.13 add Windows libraries per prefix. (b).
- **Frame generation** – no change since 08-10. (c).
- **Kodi homebrew** – not rechecked. (c).
- **Generic Bazzite tools** – not rechecked. (b).

#### 2. New candidates

- **NotHavocc/ps5-hwcon-gui** (v1.4.1, 11-11) https://github.com/NotHavocc/ps5-hwcon-gui – PyQt6 desktop port of the Decky plugin: fan curve, temperatures, governors, clocks, VRAM, zram, LEDs, thermal guard. Userspace, sysfs only, needs root. Direct overlap with the suite's Fan Controller.
- **sebastiannemec911-ai/ps5-linux-utility** (created 16-11, alpha) – desktop panel: fan, boost, HDMI, Wi-Fi, DualSense lights. Userspace.
- **honkhonk-mi/ps5-quiet** (10-11) – Decky button, GPU minimum-clock nudge against hot idle. Userspace sysfs; tested on one Slim.
- **ps5-linux/ps5-linux-tools** – org repo (boost, fan tools), last push 04-07. Userspace.
- **Kernel #78 sensors and #81 RTC, `ps5_cec`, `hdmi` module parameters** – kernel features with userspace interfaces for overlay, CEC and display apps.
- **TheRealRexo/PS5-Linux-Loader**, **abrocoma/PS5-Linux-Flasher**, **abrocoma/PS5-CachyOS**, **VivaLaVent/ps5-linux-patches-rmux**, **Mohabbadi11/ps5-wifi-driver-fix** – boot, image or kernel only.
- **nexgen999/PS5-Linux-After.Setup.Guide** – Fedora post-install guide; documentation.

#### 3. Definitely not interesting for userspace apps

- Linux boot foundation: loader and kernel, not an app.
- PS5 Bazzite image: a separate OS image.
- Kernel and display patches: kernel; only their sysfs switches matter.
- Pro GPU and firmware: loader and firmware.
- Pro FSR4 INT8: custom Mesa build.
- Base/Slim CU unlock: kernel option, artifacts.
- VCN: kernel and firmware.
- M.2 / USB-free boot: installer and loader.
- Frame generation, Kodi: homebrew for the PS5's own OS.
- Generic Bazzite tools: nothing PS5-specific.


---

### Summary given to the owner (16:29)

The decision table is updated in ps5-bazzite; the BC-250 research is still running, and I will report on it when it comes back. Nothing is committed.

### DECISION-TABLE.md

The table went from 21 rows to 14. Each kept row has a new column with what changed since 07-11. No row is decided.

**Removed (9), listed in the file with the reason:**
- Linux boot foundation, the PS5 Bazzite image, and M.2 with USB-free boot: loader, kernel or system image, not an app.
- PS5 Pro GPU and firmware, FSR4 INT8 for the Pro, and VCN: firmware, kernel or a custom Mesa build.
- Frame generation and Kodi: homebrew for the PS5's own system, not Linux.
- Generic Bazzite tools: nothing specific to the PS5 was found.

**Kept for you to decide:** the compute-unit unlock for the base PS5 and the Slim. It is a kernel matter too, but bc250-bazzite has an app for the same idea, so I did not call it "definitely not interesting".

**What is new and matters for our apps:**
- **A direct overlap with PS5 Fan Controller:** `ps5-hwcon-gui`, a PyQt6 desktop app from the maker of the Decky plugin (v1.4.1, 11-11). It has a fan curve, a thermal guard, governors, clocks, VRAM and LEDs.
- **A warning for the fan app and Board Test:** an open kernel issue says that running `sensors` (lm-sensors) powers the PS5 off about 20 seconds into boot. I have not checked whether our apps call it.
- **New GPU sensors in the kernel** (10-11): GPU load and an amdgpu hwmon, which the overlay and the fan app could read.
- **New display options** (14-11 and 18-11): FreeSync, 1080p at 100 Hz and switches for the Verde HDMI chip. The Boot Command Line quickfix could offer them by name.
- **Bluetooth:** the kernel can now import the pairings of the PS5's own system, which touches PS5 Bluetooth.
- **The Bazzite image** moved from v2.6.3 to v2.16.1 and dropped its legacy installs in v2.13.

**Not verified:**
- Two pull requests the old table named (fan #60 and VCN #44) now give a 404.
- The wiki's GPU and Pro pages were not reached.
- The Kodi and generic Bazzite tools rows were removed without a second look. They were out of scope already.

The tools tests pass in ps5-bazzite after these edits.


---

### Report 2 (16:31 on 18-11-2026)

### BC-250 community scan, 18-11-2026

**Verified:** everything below comes from `gh` (repo metadata, releases, commits, READMEs) and greps of the suite. Nothing was run or tested; README claims are the authors' own.
**Not reached:** Phoronix (HTTP 403), Discord, Reddit. I found no upstream kernel or Mesa change for Cyan Skillfish since October. The only hit was a search summary of a Phoronix piece on PSP/CCP patches (21-09-2026), which I could not open.

#### 1. Upstream changes for existing apps

- **upscaler:** HelixSR is at v3.4.1 (17-11), but `apps/upscaler/upscaler/acquire.py` has `SUPPORTED_MAJOR = 2`, so the app stops at 2.x. 3.1.0 (28-10) made HLX FSR 4 its own upscaler and added Vulkan games; 3.3.0 came 08-11; 3.4.0 (16-11) added HelixSR's own frame generation, 2x to 6x, through HelixSR Scaler (v2.3.1). https://github.com/lonewolf0622/HelixSR/releases
- **mesh:** DirectMesh v1.4 (08-11) is current. v1.4.1 (same day, flagged pre-release) was withdrawn for GPU hangs on the BC-250, so the update check must not offer it. Relicensed GPL-3.0-or-later on 16-11. https://github.com/lonewolf0622/Mesh-Shaders-for-Rdna-1-
- **gpu:** filippor/cyan-skillfish-governor v0.4.15 (04-11) starts only after amdgpu registers the GPU and turns performance mode off when a wrapped command exits. The bc250-collective fork has not moved since 20-03-2026.
- **ace:** tri3gubki-ops async compute 0.3.1 (27-10) is a docs-only bump, tested on Bazzite 44.20261023.
- **acpi:** e-tho/bc250-acpi-fix v1.1.1 (05-10) reverted the C3 idle state.
- **wifi:** shenmintao/aic8800d80 got fixes on 13-11 (Bluetooth ZLP VID, uninstall initramfs refresh).
- **fan / quickfix Sensors Module:** Bazzite stable 45.20261117 moved `kmod-nct6687d` to its common layer, after bazzite-deck 45.20261115 shipped without it (ublue-os/bazzite#6347). The image now carries the driver itself.
- **cores:** MastaG's kernel README says 8 cores on stock SMU firmware give garbage per-core telemetry in its patch set, and points to e-tho/bc250-smu-patch (23-10, 0 stars, BIOS P3.00 only; a failed run can leave the SMU dead until a cold power cycle). The suite mentions neither this nor rw-r-r-0644/bc250-smu-unlock. evilpotato/bc250-partial-core-unlock (25-10, 2 stars, MIT) does 7c/14t by parking one bad core with `maxcpus=1` plus a systemd unit, on Bazzite.
- **turing:** raphaeltournafond/bc250-themes (GPL-3.0, pushed 18-11) has themes for turing-smart-screen-python; format compatibility with our app is unchecked.

#### 2. Candidates not in the suite

| Candidate | What and interface | Maturity | Effort / risk |
|---|---|---|---|
| **VRM sensors**, [Hexxeh/bc250-vrm-dkms](https://github.com/Hexxeh/bc250-vrm-dkms) | hwmon kernel module: CPU/GPU rail voltage, current, power, VRM temperature and 12 V input, over PMBus through the NCT6687 SMBus. No wiring since v1.1.0 (02-11). | 5 stars, GPL-2.0, no releases; MastaG's kernel ships it on by default | Medium: reuse the wifi app's build-per-kernel path, then feed overlay, turing and Board Test. Low risk (read-only). Best pick. |
| **GDDR6 temperatures**, [pan-Rijovich](https://github.com/pan-Rijovich/bc250-memory-temperature) / [Hexxeh/bc250-memory-dkms](https://github.com/Hexxeh/bc250-memory-dkms) | Loads a 176-byte payload into the SMU at each load and reads JEDEC MR3 per chip. Needs SMU debug access. | 15 stars (14-10) / 2 stars (02-10); MastaG ships it off by default | High risk: firmware-specific, and it shares the SMU mailbox with the SMU governor and OC tools. Wait. |
| **VA-API driver**, [simpmix/bc250-encoding-decoding-fix](https://github.com/simpmix/bc250-encoding-decoding-fix) | Userspace `bc250_drv_video.so`: H.264/HEVC encode on Vulkan compute, decode on CPU; for Sunshine, Steam Link, WiVRn. | 59 stars, v0.5.6 (11-11), prebuilt releases | Medium effort, userspace so reversible. The benchmark claims are large and untested by me. |
| **DP/HDMI audio clock fix** (same repo, `audio-fix/`) | DKMS module that corrects the audio clock divisor in amdgpu's display code ("stuttering" audio). | Same repo, GPL-2.0 | Quickfix-sized if the board shows the fault; kernel module. |
| **Dolby Digital 5.1**, [MastaG/bc250-dual-audio](https://github.com/MastaG/bc250-dual-audio) | PipeWire/WirePlumber AC-3 sink beside the native one. | 3 stars, v0.13 (07-09), no licence, CachyOS only | Would have to be our own build; medium. |
| **Frame generation** (HelixSR-FG above; [daniel-h-0/freefg](https://github.com/daniel-h-0/freefg)) | FreeFG speeds up Intel XeSS frame generation under Proton through OptiScaler. | 7 stars, v1.4.0 (12-11), MIT | Fits the upscaler app; fills the gap left by the dropped lsfg-vk. |
| **Per-game presets**, [Necrosiak/bc250-toolkit-decky](https://github.com/Necrosiak/bc250-toolkit-decky) | Community database of launch options, Proton build and `~/.drirc` per game. | 13 stars, v0.6.4 (03-11) | A Decky plugin (Decky was dropped), but the database idea could be a small app. Licence unclear. |
| **PS5 emulator**, [RedMadKnight/BC5](https://github.com/RedMadKnight/BC5) | Runs PS5 game GPU commands natively on gfx1013; distrobox on Bazzite KDE. | 16 stars, GPL-2.0, pushed 18-11, no releases | Fits the manager pattern later; very early. |
| **Suspend block quickfix**, [zvgelo/bc250-tool-kit](https://github.com/zvgelo/bc250-tool-kit) | systemd-level block on suspend and hibernation. | 0 stars, MIT, 24-10 | Trivial to write ourselves. |
| **Home Assistant bridge**, [phiiaz/bc250-ha-bridge](https://github.com/phiiaz/bc250-ha-bridge) | MQTT sensors and controls; one stdlib Python script. | 5 stars, v0.1.0 (15-10), MIT | Low effort, niche. |

For reference: [movacx/bc250-control-center](https://github.com/movacx/bc250-control-center) (254 stars, v1.22.9 on 14-11, MIT, PyQt6 + TUI + web) is the closest rival. It has things the suite lacks: verified BIOS-update USB creation, a phone web UI, ZRAM/ZSWAP, and GDDR6 temperatures.

#### 3. Not worth it

- VCN hardware video: m2jgh8tg7r-bot paused indefinitely 01-11; marcocancarini's repo is empty; MastaG calls it parked.
- Burntgogi selective WGP unlock: CU Bisect already covers it.
- sgauge-ops/bc250-framecap (FPS cap by VRM temperature or fan): 0 stars, no licence; gamescope already limits.
- luckiskind low-latency and storage-defaults: gains unmeasured, or tied to one SSD model.
- onlinermm/BC250-Telemetry, katzzero/250mon: the PMBus path needs a hardware mod, overtaken by vrm-dkms 1.1.0.
- ESP32/Pico power controllers, bc250-oled: extra hardware.
- ROCm, llama.cpp and other LLM repos; NixOS, CachyOS, Gentoo and SteamOS toolkits; patched Bazzite images: out of scope.
- saurabh9651 FF7 Rebirth driver: superseded by DirectMesh v1.4.
- Naster17/bc250fc, movacx core-unlock boot service: duplicate fan and cores.
- Docs: mothenjoyer69 last pushed 01-03-2026, elektricM 27-09-2026; nothing new. duggasco/bc250-40cu-unlock is archived.
- RescueMei DXEv3 BIOS mod: last push 24-10, no releases, already referenced by the suite.


---

### Summary given to the owner (16:31)

The BC-250 scan is back. This is a list for you to judge; I changed no file for it. Everything comes from the projects' pages on GitHub, and nothing was built or run. No kernel or Mesa change for the BC-250's chip turned up since October, but Phoronix, Discord and Reddit could not be read.

### New for apps we already have

- **Upscaler Manager:** HelixSR is at 3.4.1 (17-11). Version 3.4.0 added its own frame generation, 2x to 6x. Our app still stops at 2.x, so this is the backlog item I suggested picking up.
- **Mesh Shaders:** DirectMesh 1.4 is current. A 1.4.1 pre-release was withdrawn the same day for GPU hangs on the BC-250, so a pin must not go past 1.4.
- **Quickfix, Sensors Module:** Bazzite's stable image of 17-11 now carries the board's sensor driver (`kmod-nct6687d`) itself. Our quickfix may no longer be needed on that image. Worth a check on the board.
- **Cores Bisect:** two things our app does not mention.
  - A kernel maker reports garbage per-core telemetry with 8 cores on the stock SMU firmware. A patch exists, but only for BIOS P3.00, and a failed run can leave the SMU dead until a cold power cycle.
  - A small project runs 7 cores by parking one bad core. That is an idea for boards where one core fails the bisect.
- **GPU Manager:** the governor is at 0.4.15 (04-11). It now waits for the GPU driver before it starts.
- **Wi-Fi Adapter:** the driver got fixes on 13-11, as the upstream issue already shows.
- **Turing Screen:** a new set of BC-250 themes for the screen exists. Whether our app can read their format is not checked.

### Candidates we could use or build

| Candidate | What it does | State | My read |
|---|---|---|---|
| VRM sensors (`bc250-vrm-dkms`) | A kernel module that reads the CPU and GPU rail voltage, current, power and VRM temperature. No wiring needed since 02-11. | 5 stars, GPL-2.0, no releases | **The best pick.** Read-only, and it could feed the overlay, the Turing screen and Board Test. It would be built per kernel, as the Wi-Fi driver is. |
| Suspend block | Blocks suspend and hibernation through systemd. | A tiny script elsewhere | A quickfix we can write ourselves in little time. |
| Audio clock fix | A kernel module that fixes stuttering audio over DisplayPort and HDMI. | Part of a 59-star project, GPL-2.0 | A quickfix, if your board shows the fault. |
| VA-API driver | H.264 and HEVC encoding for Sunshine and Steam Link, on Vulkan compute. | 59 stars, v0.5.6 (11-11), prebuilt | Medium work, and it is undone by removing it. Its speed claims are untested. |
| Frame generation | HelixSR's own, or FreeFG for XeSS frame generation under Proton. | HelixSR 3.4; FreeFG 7 stars, MIT | Fits the Upscaler Manager and goes with the HelixSR 3 work. |
| Per-game presets | A community database of launch options and Proton builds per game. | A Decky plugin, 13 stars, license unclear | The idea is close to the "best settings for a game" backlog item. |
| GDDR6 memory temperatures | Reads each memory chip's temperature through the SMU. | 15 stars | **Wait.** It loads a payload into the SMU and shares its mailbox with the governor and the overclock tools. |
| Dolby Digital 5.1 | An AC-3 sink for PipeWire. | 3 stars, no license, CachyOS only | We would have to build our own. |
| PS5 emulator (BC5) | Runs PS5 games' GPU commands natively on the board's chip. | 16 stars, no releases | Very early. It would fit the manager pattern later. |
| Home Assistant bridge | Sensors and controls over MQTT. | 5 stars, MIT | Little work, small audience. |

### Worth knowing

The closest rival is `bc250-control-center` (254 stars, v1.22.9 on 14-11, PyQt6). It has things our suite lacks: a checked BIOS-update USB stick, a web page for the phone, zram and zswap settings, and the memory temperatures.

### Looked at and not worth it

- Hardware video decoding (VCN): its makers paused or parked it.
- Things that need extra hardware: power controllers and small displays.
- LLM setups, other distributions' toolkits and patched Bazzite images: out of scope.
- Several small tools that repeat what CU Bisect, Fan Control and Cores Bisect already do.

All six points of your list are now done, and nothing is committed in any repository. Open for your decision: the 13 backlog items, the "Port?" column in `CROSS-REFERENCE.md`, the rows of `DECISION-TABLE.md`, and which of these candidates to take up.


---

### Summary given to the owner (17:14)

The direct actions are done; the five look-ups are still running, and I will report on each as it comes back. Nothing is committed.

### Done now

- **nexus #8 and #9 are closed**, each with a line saying the review is from before the suites moved.
- **nexus #10** is the weekly "Backlog review" issue. Its body is the list of 13 items you just answered. It can be closed once the open points below are settled; a new one opens next week with what is still on hold.
- **Your backlog decisions:** HelixSR 3 is picked up, and the `bc250_core` rename, the Nagi portal and the new SSD models are dropped. The list went from 13 to 9 items.
- **Saved for later sessions:** nothing Nintendo-related anywhere, the stock P5.00 BIOS as the only advice, and your own PS5 image as the suite's base.

### Answers to your questions

- **Memory temperatures** are the temperatures of the board's GDDR6 memory chips, read from each chip itself. The tools load a small program into the SMU, the chip's power controller, to read them. More on the risk follows with the look-up.
- **zram and zswap:** you are right. BC-250 Memory Manager already shows what zram and zswap take and handles the swap layout. Whether the other tool sets something ours does not is part of the look-up.
- **Mesh Shaders, "no changes then?":** there is a change to consider. We pin DirectMesh 1.3.1, and 1.4 is the newer stable one. Only 1.4.1 was withdrawn. What moving to 1.4 involves is part of the look-up.
- **The BIOS feature and the phone page** of the other tool: I had not read how they work. Both are in the look-up.
- **VCN on the PS5:** I removed that row as "kernel and firmware, not an app", not because it does not work. The look-up checks the loader's wording you quoted.

### Two things I need from you

1. **One answer landed on the wrong line, I think.** "DROP WE GO FOR HELIXSR" stands behind "One design per suite", and "Gamescope scaling in the Upscaler Manager" has no answer. My reading is that you drop Gamescope scaling in favor of HelixSR. Is that right, and what about One design per suite? I left both on hold until you say.
2. **Nintendo is still named in two places** in both suites:
   - DatStation's quiz data has 19 mentions, in questions about console history.
   - Two old CHANGELOG entries say that a disclaimer "no longer names Nintendo".

   Should the quiz questions go? CHANGELOGs are history, so I would leave those unless you say otherwise.

Also unanswered, so still on hold: the Remote Play "Remove" item and the controller's profile export and import.

### Running now

- BC-250: the other tool's BIOS, phone and zram features, memory temperatures, the VRM sensors, the Sensors Module quickfix checked on this board, Cores Bisect, the governor, the suspend block and the links to the small tools.
- BC-250: the VA-API driver, the audio fix, Dolby 5.1, frame generation, the PS5 emulator, the Home Assistant bridge and a new look at xbased.
- HelixSR 3: what our Upscaler Manager assumes about 2.x, what changed, and a change plan for both suites.
- Emulator updates inside the apps, the DirectMesh, Mesa and Wi-Fi pins, and alternatives to the missing Wi-Fi mirror.
- PS5: your image's `DEV.md` and `SETUP.md`, whether our apps call `sensors`, the new GPU sensors, and Bluetooth pairing imports against PS5 Bluetooth.


---

### Report 3 (17:16 on 18-11-2026)

Read-only analysis; nothing was changed. One thing I could not read: `docs/boot-partition.md` in the image repo (39 KB); DEV.md I read by keyword search and in the relevant sections, not in full.

### 1. The image (`RobertoTorino/ps5-bazzite-image`)

- **What it is.** It is a fork of `ps5-linux/ps5-linux-image` with a local patch layer, not a Containerfile build. `distros/bazzite/build-rootfs.sh` pulls `ghcr.io/ublue-os/bazzite:stable`, flattens it (rpm-ostree masked, updates with `dnf`) and installs a self-built `linux-ps5` rpm.
- **Kernel.** `build_image.sh:12` sets `PATCHES_REF="kernel-7.3.1-1496086"`, so kernel 7.3.1 with the ps5-linux-patches at commit `1496086`. On top come `local-patches/0001`–`0007` and `ps5-suspend.config`. A 7.3.3 rpm (patches `1472828`, branch `test-7.3.3`) is built but untested.
- **Difference from ps5-bazzite-deck.** The community image is bootc (rpm-ostree works), on kernel 7.3.3, with Game Mode, a 6 GB `vram.txt`, extra drivers (xone, xpadneo and others) and its own loader build. The owner's is flat, on 7.3.1, with a 512 MB `vram.txt`, and adds working suspend-to-idle.
- **Display (the black-screen solution).** Four pieces:
  - `hdmi.hdcp_mode=2` in `distros/bazzite/cmdline.txt`; upstream's default 3 gave signal but a black picture.
  - `hdmi.frl_4k120=0` and `video=DP-1:1920x1080@60` on the same line.
  - Patch 0001, which caps max bpc at 8 for the FLAVA3 bridge.
  - Patch 0002, which replays the boot EDID to CEC.
  - Also in `build-rootfs.sh`: the udev rule `70-ps5-amdgpu-reprobe.rules` (re-detects connectors 3 s after amdgpu binds) and a first-boot `ps5-gamescope-recovery.service`.
  - DEV.md notes that `/etc/modprobe.d/ps5-amdgpu.conf` (`dpm=0`) is not in the initramfs, so it has no effect.
- **Bluetooth.**
  - `ps5-bt-quiet.service` powers the working adapter on.
  - The sleep hook `/usr/lib/systemd/system-sleep/ps5-bt-sleep` unbinds and rebinds the Salina xHCI around a suspend; off switch `/etc/ps5-bt-sleep.disable`.
  - Patches 0005 and 0007 keep that controller alive across suspend.
  - `ps5-bt-sync.service` is the pairing importer (see 4).
- **Wi-Fi.**
  - The out-of-tree `moal`/`mlan` driver is built with ten ps5-linux-mwifiex patches (`docker/kernel-builder/build.sh:37-63`).
  - NetworkManager is forced to wpa_supplicant (`/etc/NetworkManager/conf.d/00-no-iwd.conf`).
  - `ps5-stage-firmware.service` copies the firmware from `/boot/efi/lib/nxp/`.
  - `ps5-prefer-ethernet` turns Wi-Fi off while a cable is in; off switch `/etc/ps5-prefer-ethernet.disable`.
- **Fan.** Nothing is baked in beyond the kernel's `ps5_fan` hwmon curve. ps5-linux-tools (`ps5fan`, `ps5boost`, `/usr/local/sbin/ps5_control`) is installed by hand (SETUP.md step 4).
- **Boot.** ps5-linux-loader reads `bzImage`, `initrd.img`, `cmdline.txt` and `vram.txt` from an MBR FAT partition labeled `boot`, mounted at `/boot/efi` (`nofail`). Fallback lines are `cmdline.txt.usb` and `cmdline.txt.m2`; `ps5-kexec-reboot` restarts by kexec.
- **For the apps.**
  - The user is `ps5`; sshd is off.
  - The image still bakes the old nexus-console copy with an "Install PS5 apps" icon, which SETUP.md says not to use.
  - `ps5-cec-tv` (a user unit) owns the power button, which is an open ownership question against the CEC app.
  - `customizations.md` still names the Bluetooth app `apps/btpair` with `ps5-bluetooth-pairing.service`; the suite's unit is `ps5-bluetooth.service`.
  - The build does not install lm_sensors explicitly.

### 2. lm-sensors (patches issue #76, open, no comments)

- **Trigger as reported.** Ubuntu 26.04, kernel 7.2.3: after installing lm-sensors, every boot powered off about 20 s in. `lm-sensors.service` runs `sensors -s` and then `sensors`; masking it cured the problem.
- **What is not isolated.** The reporter suspects the extra reads of plain `sensors` (NVMe `temp*_min/max/crit/alarm`, or `ps5_fan` label/fault), or the timing early in boot. Reading only `temp*_input` by hand later did not power off. Only kernel 7.2.3 was tested.
- **Suite hits.**
  - `apps/board/test-board.sh:1292-1293`: test 22 runs plain `sensors` when it is installed. This is the same command as the suspect, though in a running session; it is the one direct call and a code path to check.
  - `apps/board/development/tools/install-requirements.sh:16` (and `:135`) installs `lm_sensors`.
  - `apps/quickfix/quickfix/state.py:38` offers that install. On Fedora the package's unit is enabled by preset: on this development machine `90-default.preset:230` has `enable lm_sensors.service`. Its wrapper runs only `sensors -s`, not plain `sensors`, so it is half the Ubuntu trigger. Whether this alone triggers the power-off is unknown.
  - `docs/apps/board.md:588,599` documents the package.
  - No `sensors-detect` anywhere.
  - `core/ps5_core/sensors.py`, `apps/fan/fan_controller/guard.py:180-195`, `apps/overlay` and test 22 itself read only `name`, `temp*_input`, `temp*_label`, `pwm1*` and `freq1_input`. `ps5_fan`'s `temp*_label` is read (`sensors.py:109`, `test-board.sh:1241`); no NVMe thresholds are.
- **The image.** It does nothing in the build (no mask). DEV.md only records a pending check that `lm_sensors.service` is not enabled. I could not verify whether stock Bazzite ships lm_sensors with the unit enabled on the PS5; the development machine has it installed and enabled.

### 3. GPU sensors (patches PR #78, merge commit `1496086`)

- **What it adds.** `gpu_busy_percent` on the GPU's PCI device, and an hwmon named `amdgpu` with `temp1_input`/`temp1_label` and `freq1_input`/`freq1_label`. The off switch is `amdgpu.ps5_sensors=0`; `fan.restore_table` is a read-only bool, default on.
- **The suite already reads exactly these.**
  - `core/ps5_core/sensors.py:113-119` and `:168-179`.
  - `apps/fan/fan_controller/guard.py:193-194` (`temp1_input`).
  - `apps/board/test-board.sh:1132-1134` and `:1285-1289`.
  - The overlay goes through core (`overlay.py:123`).
- **Change needed.** None; without the sensors the apps show nothing for those fields.
- **The owner's image.** Yes: its patches ref is #78's merge commit itself. DEV.md records the sensors seen live on 7.3.1 on 11-11.

### 4. Bluetooth

- **Loader PR #97.** It writes `ps5-bt-sync.json` (classic link keys, unencrypted) beside the initrd on the boot partition at every boot.
- **Patches PR #75.** It adds `bluetooth/ps5-bt-sync` and a oneshot `ps5-bt-sync.service` (`Before=bluetooth.service`, `ConditionPathExists=/etc/ps5-bt-sync.conf`). The importer merges the keys into `/var/lib/bluetooth/<adapter>/<peer>/info` while bluetoothd is stopped. It backs the old file up as `info.before-ps5-sync-*`, keeps Linux-only bonds, sets Trusted, then deletes the JSON. A differing key for the same device is replaced by the PS5 OS key.
- **The owner's image has it.** `docker/kernel-builder/build.sh:362-367` stages it and links it into `bluetooth.service.wants`; the spec lists it at lines 47-49. DEV.md saw it enabled on 7.3.1.
- **The app.** It has no pairing store of its own, only names in `/etc/ps5-bluetooth/boot.json`. `ps5-bluetooth.service` runs after `bluetooth.service`, so there is no ordering conflict.
- **Possible interference.** `apps/bluetooth/ps5_bluetooth/boot.py:380-394` removes a listed, advertising device that refuses its pairing twice, then pairs it again. In that case:
  - An imported pairing that does not connect gets removed and re-paired by the app. The community image withdrew sharing in v2.16.1 for the original PS5 and the Pro for exactly that failure.
  - Since Linux uses the console's own adapter address, the controller's PS5 OS pairing is then replaced.
  - While the PS5 OS still holds the stale key, the next boot's import overwrites the Linux key again.
  - This is a possible loop for listed controllers that are also paired in the PS5 OS. It is inferred from the code, not tested.
- Keyboards and mice paired only in Linux are not touched.

### 5. VCN

The quoted wording is not in the loader README. What is there:

- Line 13: "Hardware video decode, encode and transcode (VCN) via VAAPI".
- Line 302 (FAQ): supported since ps5-linux-patches #38, with decode for H.264, HEVC Main/Main 10, VP9 Profile 0/2, VC-1 and MPEG-2, and encode for H.264 and for HEVC with I-frames only.
- Line 327 (known issue): HEVC encode with P-frames has corrupt chroma.

Commit `8081cd8` exists, titled "Add VCN for PS5 (#38)" and dated 08-10-2026. The README names no firmware or kernel option. I did not check the kernel `.config` or which VCN firmware file is used. The owner's image needs no switch: its kernel is later than that commit, and DEV.md records `vainfo` listing those profiles (Mesa 26.2.6, `vcn_v2_0`), with no playback test yet.


---

### Summary given to the owner (17:16)

The PS5 look-up is back. It was read-only, and nothing was changed. The other four are still running.

### Your image

- It builds kernel 7.3.1 with the ps5-linux patches at the very commit that added the new GPU sensors. A 7.3.3 kernel is built but untested.
- **Black screen:** your solution is in place and goes further than the new kernel options: the HDCP mode and 4K120 settings on the command line, your two patches for the HDMI bridge and the EDID, a rule that re-detects the connectors, and a recovery service at first boot. I agree the new display options add nothing for us.
- **Three leftovers I noticed in the image's files**, for when you next touch it:
  - It still bakes the old nexus-console copy with an "Install PS5 apps" icon, which `SETUP.md` says not to use.
  - `customizations.md` names the Bluetooth app by its old folder and service name.
  - `ps5-cec-tv` owns the power button, which may clash with PS5 CEC Manager.

Not read: `docs/boot-partition.md`, and `DEV.md` only in the relevant sections.

### The `sensors` risk

The kernel issue has one reporter, on Ubuntu with kernel 7.2.3, and nobody has isolated the cause. There, the lm-sensors service ran `sensors` at boot and the console powered off about 20 seconds in.

- **One direct call in our suite:** PS5 Board Test's test 22 runs plain `sensors` when it is installed. That is the suspect command, though in a running session and not at boot.
- **One indirect path:** the Quickfix app offers to install `lm_sensors`, and Fedora turns its service on by default. That service runs `sensors -s` at boot, which is half of what the reporter's system ran.
- **Everything else is clear:** the fan guard, the overlay and core read only single temperature and fan files, which the reporter did by hand without a power-off.
- **Your image** does not install or mask lm-sensors. `DEV.md` has a pending check on it.

My suggestion: until it is tried on a PS5, have test 22 skip the `sensors` command, and have Quickfix leave `lm_sensors` out. Say the word and I will make both changes.

### The new GPU sensors

No change is needed. Core, the fan guard, the overlay and Board Test already read exactly these files, and your image's kernel has them. `DEV.md` records them seen live on 11-11.

### Bluetooth

Your image includes the importer. At each boot it merges the pairings of the PS5's own system into Linux's, and where a key differs it takes the PS5 system's.

There is a possible loop with PS5 Bluetooth, read from the code and not tested:

1. A controller is paired in both systems and is on our app's boot list.
2. The imported pairing fails to connect twice, so our app removes it and pairs again.
3. That replaces the controller's pairing with the PS5's own system.
4. At the next boot the importer writes the old key over the new one.

The community image withdrew this sharing in v2.16.1 for the original PS5 and the Pro, for that same connect failure. Keyboards and mice paired only in Linux are not touched. This needs a try on the console with a DualSense that is paired in both systems.

### VCN

You are right that it works. The loader's README says video decode and encode through VA-API are supported since patch #38, with two limits: HEVC encoding works with I-frames only, and P-frames give corrupt color. The exact sentence you quoted is not in the README, but the content matches. Your image needs no switch for it, and `DEV.md` records `vainfo` listing the profiles, with no playback test yet.

It stays out of the decision table as "not an app", but I will correct the removed row's wording to say it works.


---

### Report 4 (17:16 on 18-11-2026)

Read on 18-11-2026 through `gh`; nothing was installed or run on the board beyond read-only version checks.

**1. VA-API driver** ([repo](https://github.com/simpmix/bc250-encoding-decoding-fix), 59 stars)
- **What it does:** the README codec matrix lists H.264 and HEVC (Main, Main10) encode and decode up to 4K, plus VideoProc scaling. Decode runs on the CPU.
- **Encode is not all compute:** H.264 defaults to libx264 on the CPU (`BC250_H264_BACKEND=x264`), with Vulkan compute as fallback. HEVC uses compute motion estimation plus host slices.
- **Install on Bazzite:** `sudo tools/setup_bazzite.sh` needs no layering. It writes:
  - the driver to `/usr/local/lib64/dri` and `/usr/local/lib/dri`, shaders to `/usr/local/share/bc250/shaders`;
  - `/etc/environment.d/99-bc250.conf` and `/etc/profile.d/bc250.sh`, which set `LIBVA_DRIVER_NAME=bc250` and `LIBVA_DRIVERS_PATH` system-wide;
  - SELinux labels with `restorecon`, and the user into the `video` and `render` groups.
- **Extra steps:** Sunshine needs `tools/install_vaapi_boot_redirect.sh`, because its KMS capability strips the environment. Steam Link needs the 32-bit tarball.
- **Needs:** libx264 and libx265, loaded with dlopen since v0.5.3; this board has `libx264.so.165` and `libx265.so.217`.
- **Removal:** `sudo tools/bc250_uninstall.sh` (with `--dry-run`).
- **License:** GPL-3.0-only.
- **Releases:** 13 from v0.2.0 (05-09) to v0.5.6 (11-11); two in the last month.
- **Issues:** one open ("Need contributors"). Closed ones show Bazzite install failure (#62, fixed in v0.5.3), green screen in Gaming Mode (#49, #55) and HDR frame drops in mpv (#64).
- **Beneficiaries per README:** Sunshine, Steam Link, OBS, WiVRn, Kodi, Chromium. Flatpak apps were not verified.
- **Our app would:** download the pinned tarballs and check their hash (releases publish no checksum file), copy the files with pkexec, write the environment per app rather than system-wide, offer the Sunshine redirect, and remove it all.

**2. `audio-fix/`**
- **Fault:** "drunk", stuttering or pitched-down DP/HDMI audio from a wrong audio clock.
- **Module:** `bc250_audio_fix.ko` writes the DCN audio DTO phase and modulo registers and exposes `/proc/bc250_audio_status`. GPL-2.0-only.
- **Build and load:** DKMS (`install_dkms.sh`) plus `/etc/modules-load.d`; on Bazzite that means layering `dkms` and kernel headers.
- **Now legacy:** the project's installer skips it by default ("modern kernels support audio natively").
- **Detection:** its diagnostic only counts HDMI/DP lines in `aplay -l`; this board shows two, so the tool would report it as not needed. Hearing the fault is the only real test.
- **Upstream:** not verified. The two bundled patches are placeholders (author `dev@example.com`, "Example fix").

**3. MastaG/bc250-dual-audio** ([repo](https://github.com/MastaG/bc250-dual-audio))
- **Files written:**
  - `/etc/alsa/conf.d/61-bc250-a52.conf` (a52 PCM, 640 kbps);
  - `/etc/pipewire/pipewire.conf.d/60-bc250-ac3-output.conf` (six-channel null sink `bc250_ac3`);
  - `/etc/wireplumber/wireplumber.conf.d/50-bc250-audio.conf`;
  - two Lua scripts in `/usr/local/share/wireplumber/scripts`, one a full replacement of the stock `alsa.lua`.
- **Distribution:** tested on CachyOS, packaged for pacman. `install.sh` is generic but refuses anything except WirePlumber 0.5.18 with a known `alsa.lua` hash. This Bazzite has 0.5.18 and the same hash.
- **Missing here:** the ALSA a52 plugin is not installed, so it would need layering.
- **Config only?** A plain sink is possible from `~/.config`: the a52 PCM in `~/.asoundrc` plus a PipeWire ALSA sink. The safe switch between native and AC-3 on the one HDMI device is what the Lua does; that part is not straightforward.
- **No license:** all rights reserved, so we may not copy or ship its files (license issue #1 is open). Writing our own from the PipeWire and ALSA documentation is allowed.

**4. Frame generation**
- **(a) HelixSR** ([v3.4.0](https://github.com/lonewolf0622/HelixSR/releases/tag/v3.4.0), 16-11; v3.4.1, 17-11):
  - 2x to 6x, shipped in HelixSR Scaler's `OptiScaler/custom/HelixSR-FG`.
  - It works only in games with DLSS Frame Generation: set `FGInput=nvngxfg` in `OptiScaler.ini`.
  - Needs HelixSR 3.0 or newer; Scaler is GPL-3.0, HelixSR is freeware (redistribute unmodified only).
  - Fit: our Upscaler Manager skips frame generation (`--no-fg`) and does not deploy HelixSR Scaler, so it would need a Scaler deploy mode.
- **(b) freefg** ([repo](https://github.com/daniel-h-0/freefg), MIT, v1.4.0 of 12-11):
  - Speeds up Intel XeSS Frame Generation for DirectX 12 games under Proton, with its own shaders and pacing for gamescope and VRR.
  - Its own GTK setup installs a pinned OptiScaler nightly per game, with FSR 4 or HelixSR upscalers.
  - Needs Python 3.11+, `bsdtar` and a kernel fix its System Check reports.
  - Fit: it manages the same game files as our app, so link to it or launch it rather than merge. One open issue (artifacts).

**5. BC5** ([repo](https://github.com/RedMadKnight/BC5), GPL-2.0, 16 stars, about 2,000 commits, no releases, no user issues)
- **State per README:** ASTRO BOT "fully playable" at about 60 fps. Marvel's Wolverine plays at 25 to 48 fps, with GPU hangs every 8 to 30 minutes that can restart the machine, and a CPU crash. Every other game is untested.
- **Install:** a script builds patched KytyPlus in an Ubuntu 26.04 distrobox.
- **Needs:** two kernel arguments (`rpm-ostree kargs`), a 512 MiB VRAM split, and your own dumps.
- **Difference from before:** AnyPS5 and KytyPS5 were killed for memory in SILENT HILL. BC5 sends the game's own command streams and shaders straight to amdgpu and raises the GPU memory limit. That game is not among its two tested titles.

**6. bc250-ha-bridge** ([repo](https://github.com/phiiaz/bc250-ha-bridge), MIT, v0.1.0)
- **Publishes every 30 s:** temperatures, GPU clock and load, pump RPM, RAM, swap, disk, uptime, the current Steam game, CU count, and voltage (read-only).
- **Controls:** sleep, reboot, shut down, restart Steam, Desktop/Game mode, close game, GPU clock range through `cyan-skillfish-governor-smu`.
- **Runs as:** a system unit in `/etc/systemd/system` with `User=`, not a user service, plus an optional polkit rule.

**7. xbased** ([repo](https://github.com/crazyriddler/xbased))
- **Releases:** 16 in the last seven days (15-11: 2, 16-11: 8, 17-11: 5, 18-11: 1), none on 12 to 14-11; 121 in total. Latest is v1.1.15.
- **Numbers:** 254 stars, 129 open issues, 23 open pull requests.
- **License:** GitHub detects "Other"; the LICENSE file reads GPL-3.0-or-later, with the full text in COPYING.
- **Assets:** still an x86_64 AppImage and `SHA256SUMS.txt`.
- **Compatibility list:** none found.
- **Against xemu:** xemu has 4,277 stars and its last stable is v0.8.139 (21-10); xbased needs no BIOS.
- **Conclusion:** the pace fell from 10 to 22 a day to about 5, but it is still several a day and the app updates itself. The license is now clear. Pinning is workable only if its update check is turned off; I would wait for a quieter week.


---

### Summary given to the owner (17:16)

The media and emulator look-up is back. Everything was read from the projects' pages; nothing was installed or run. Three look-ups are still running. I also corrected the VCN line in the decision table to say it works.

### Worth a closer look

| Candidate | What I found | My read |
|---|---|---|
| VA-API driver | Encodes and decodes H.264 and HEVC up to 4K for Sunshine, Steam Link, OBS and others. Decoding runs on the CPU. H.264 encoding uses the CPU by default (libx264), with Vulkan compute as fallback. GPL-3.0-only, 13 releases since September. | **Feasible as an app.** It installs on Bazzite without layering, and it has its own uninstaller. Its installer sets the driver for the whole system; ours should set it per app. The releases publish no checksums, so we would pin our own. |
| HelixSR frame generation | 2x to 6x, shipped inside HelixSR Scaler. It works only in games that have DLSS Frame Generation. | Goes with the HelixSR 3 work. Our app skips frame generation today and does not deploy the Scaler, so it needs a new deploy mode. |
| PS5 emulator (BC5) | Its README says ASTRO BOT is fully playable at about 60 fps. A second game runs at 25 to 48 fps with GPU hangs every 8 to 30 minutes that can restart the machine. Nothing else is tested. | **Different from what you tried.** The earlier ones were killed for memory. This one sends the game's own GPU commands straight to the driver. Still very early: two kernel arguments, a 512 MiB VRAM split, a build in a distrobox, and no releases. |

### Probably not

| Candidate | What I found | My read |
|---|---|---|
| Audio clock fix | A kernel module for stuttering or pitched-down audio over DisplayPort and HDMI. The project's own installer now skips it, saying modern kernels handle audio natively. Its two bundled patches are placeholders. | **Skip**, unless your board has the fault. Hearing it is the only real test. |
| Dolby Digital 5.1 | An AC-3 sink for PipeWire. It replaces a stock WirePlumber script, and it needs an ALSA plugin that Bazzite lacks, so that means layering. It has no license, so we may not copy its files. | We could write our own from the documentation. A plain sink is simple. Switching safely between normal and AC-3 output on the one HDMI device is the hard part. |
| FreeFG | Speeds up Intel XeSS frame generation for DirectX 12 games under Proton. MIT. | It manages the same game files as our Upscaler Manager and has its own setup window. Link to it rather than merge it. |
| Home Assistant bridge | Publishes temperatures, GPU clock and load, memory and the running Steam game every 30 seconds. It can also sleep, reboot, shut down and switch modes. MIT. | Small audience. Its reboot and shutdown controls go against "Advice, not reboots", so ours would be read-only. |

### xbased, the new look

- **Release pace:** 16 releases in the last seven days, down from 10 to 22 a day. It is still several a day.
- **License:** now clear. The LICENSE file reads GPL-3.0-or-later, though GitHub still shows "Other".
- **Assets:** still an AppImage with a checksum file.
- **Size:** 254 stars, 129 open issues, no compatibility list.
- **Catch:** the emulator updates itself, so a pinned build only holds if that check can be turned off.

My read: better than on 09-11, but I would wait for a quieter week. It stays on hold unless you say otherwise.


---

### Report 5 (17:17 on 18-11-2026)

Read-only analysis, 18-11-2026. Nothing in either repo was changed; temporary downloads are only in the session scratchpad. Paths are relative to `/var/home/admin/Projects/bc250-bazzite` unless stated.

### Part 1: emulator updates

**Today** (`apps/<name>/<name>_manager/emulator.py`, identical logic in the twin's `apps/<name>/`):
- `install()` downloads one hard-coded URL, compares SHA-256 with the `SHA256` constant, and deletes every other build folder.
- `newer_release()` asks GitHub for the newest build; the window shows it only in the emulator line's tooltip and the log. That is "the app already tells its users".
- All six wiki chapters promise: "the app does not install it. A newer X comes with a newer version of the app, once it has been tried".
- PCSX2 and shadPS4 had a nightly channel that was removed on the owner's decision of 24-10-2026 (docstrings in both `emulator.py`). Alternatives (a) and (c) reverse that decision.
- `core/bc250_core/upstream.py` still has the "Outside the suite" portal notice for non-pinned programs.
- Precedent: BC-250 Wi-Fi Adapter already offers "Newest sources (untested)" beside the pin.

**Upstreams** (GitHub API; every asset now carries a `digest` sha256):

| Emulator | Pin | Newest | Asset name |
|---|---|---|---|
| Vita3K | 4269 | 4377 (17-11) | fixed `Vita3K-x86_64.AppImage` |
| Xenia | 838850f | 27d11a2 (17-11), at least 30 releases later | fixed `xenia_canary_linux.AppImage` |
| RPCS3 | 0.0.43-20395 | build 20623; landmark still v0.0.43 | changes per build (`rpcs3-v…-<sha>_linux64.AppImage`); release body also holds the sha256 |
| shadPS4 | 0.21.0 | 0.21.0 stable; nightlies as pre-releases | zip, name carries version or date+commit |
| PPSSPP | 1.20.4 | 1.20.4 | carries version |
| PCSX2 | 2.8.2 | 2.8.2 stable; v2.9.183 pre-release | carries version |

Only Vita3K and Xenia are behind; the stable-release emulators have nothing newer to offer.

**Alternatives**

- **(a) "Install newest (untested)" beside the tested build.** Add a `newest()` that returns URL and `digest` from the release API, make `install()` take url/sha/version, keep the tested folder, and mark the build in the window. `replaced()` uses the `SIZE` constant and needs a per-install size file (PCSX2 already writes `.size`).
  - Security: the hash comes from the same origin as the file, so it guards against corruption but not a compromised upstream; the pinned hash stays for the tested build.
  - Support: the settings the app writes and the launch line are only tried with the pin; show "untested" in the window and the log.
  - Work: about 1–2 days per manager, twice for the twin, plus wiki text.
- **(b) Pins file on the suite's GitHub** (build, sha256, published). The tested build moves without an app release, and the hash is still the owner's. It still needs the board test, the trust root moves to a fetched file, and each twin needs its own file. Work: medium, plus a fallback to the built-in pin.
- **(c) Pick any build from the release list, with rollback.** This is (a) plus a list dialog. It has the largest support surface and the most work.
- **(d) Keep as is.** No work; Vita3K and Xenia keep drifting.

**Recommendation:** (a), for Vita3K and Xenia only, with the tested build as default and one-click return. Leave the four stable-release managers on (d). Add (b) later only if release overhead, not board testing, proves to be the bottleneck.

### Part 2: three pins

**(a) DirectMesh v1.3.1 to v1.4** (tags are `directmesh-v1.4`; 25 commits since v1.3.1)
- v1.4 adds the Task index route, on by default (`RADV_BC250_MESH_TASK_IDX=0` turns it off): Task+Mesh pipelines that were refused now render.
- Also: shared atomics in the split, no more environment writes, Navi 14 dropped, unsupported generated commands skipped.
- Upstream tested it on the BC-250 GPU gate (24/24) but not in game sessions.
- v1.4.1 (Mesh-only route, 1 GiB budget) is withdrawn for GPU hangs; `tools/check_upstream.py` already skips pre-releases.
- Both releases ship only a Mesa 26.2.1 patch.
- Licence: commit 997c8c6 (16-11) makes DirectMesh's additions GPL-3.0-or-later and says releases up to v1.4.1 stay MIT. So v1.4 changes nothing, and later ones are compatible with the app's GPL-3.0-or-later.
- What the move involves:
  - Replace `apps/mesh/mesa/bc250-directmesh-mesa-26.2.1.patch` (new file is 1.59 MB).
  - Set `DIRECTMESH=v1.4` and `PATCH_SHA256=a51b430e7465b9de37d2cc88778c8970676c301c1f77d4b330edca28caff7418` (matches upstream SHA256SUMS and my download) in `apps/mesh/bc250-mesh-shaders.sh`.
  - Rebase `bc250-bazzite-suite-mesa-26.2.1.patch`: a dry run on the v1.4 tag's tree failed 5 of 8 hunks (`radv_bc250.c` 3 of 6, `radv_device.c`, `radv_shader.h`).
  - Check whether `RADV_BC250_MESH_SPLIT_WRITES` is still needed, since v1.4 handles storage writes on the new route.
  - Add the new switch to `mesh_shaders/switches.py`, update tests, test on the board.

**(b) Mesa 26.3.0** (released 09-11; 26.3.1 appeared today, and 26.2.7 on 11-11)
- DirectMesh has no 26.3 patch. A dry run of its v1.4 patch on 26.3.0 files fails in 13 of 76 files (for example `radv_shader_object.c`, `radv_device.c`, `radv_physical_device.c`, and one file with 24 of 102 hunks).
- The suite patch sits on DirectMesh, so Mesh Shaders must wait for upstream.
- `apps/ace/mesa/gfx1013-ace-queue.patch` applies to 26.3.0 (offsets 15 and 20 lines). ACE builds from the system's Mesa anyway.
- From the 26.3.0 notes, relevant to this GPU family:
  - "[Navi10] NGG culling causes nondeterministic GPU hangs" (fixed)
  - "GPU timeouts in Final Fantasy XVI on RDNA1" (fixed)
  - "radv/gfx10: work around broken descriptor type check"
  - VK_AMD_anti_lag
- Not verified: whether those fixes are also in 26.2.x, and whether they touch GFX1013 specifically.

**(c) aic8800d80**
- The app builds only `aic_load_fw` and `aic8800_fdrv`, so most of the 34 and 15 commits (install.sh, new uninstall.sh, diagnostics, tests) do not reach it.
- What matters:
  - Linux 7.4 cfg80211 key-type fix, on both branches. The pins say "kernels up to 7.3" and the board runs 7.3.4, so the pinned build will presumably not compile on 7.4.
  - Firmware directory lookup no longer depends on `CONFIG_PLATFORM_UBUNTU`. It tries `aic8800D80/<file>` and falls back to flat only on ENOENT. I did not verify that our build uses that path (the app passes `aic_fw_path`), so it needs a stick test.
  - Main only: netns fix on interface add, and an atomic 4addr drop counter (fixes a race).
  - Bluetooth ZLP quirk now accepts a69c:8d81, but that is a third module the app does not build.
  - New mode-switch rule for a69c:5732 is in upstream's `aic.rules`; the app writes its own rule.
- Nothing risky seen in the driver code, which changed by only a few dozen lines.

### Part 3: the missing mirror

- `apps/wifi/wifi_adapter/builder.py` runs `git fetch --depth 1 mirror <commit>` with `upstream` as fallback.
- The mirror does not exist: the API returns 404 while `gh` is logged in as the owner, so it is not merely private (assuming the token can see private repos).
- A fresh install therefore prints "The mirror … did not answer" and depends on shenmintao alone.
- `docs/apps/wifi.md` (lines 44 and 168) and `apps/wifi/README.md` promise the mirror.
- Driver facts: GPL-2.0, tree about 9.6 MB (drivers 2.65 MB, firmware 6.6 MB, of which `aic8800D80` 2.2 MB). The firmware is AICSemi's; I found no redistribution terms.

| Option | Work | Licence | Fresh install when upstream is gone |
|---|---|---|---|
| 1. Create the public fork and push both branches | Minutes, no code | Same as upstream | Works; `check_upstream.py` already verifies the pins there |
| 2. Tarball per pin on the app's GitHub release, SHA-256 in `PINS` | New fetch steps (curl, sha256, tar) replacing git, tests, release tooling | GPL-2.0 source redistribution is fine; firmware as in a fork | Works; "Newest sources" still needs upstream |
| 3. Vendor in the app tarball | Adds megabytes to each release (two branches) | GPL-2.0-only code inside a GPL-3.0-or-later app needs clear separation | Works offline |
| 4. Software Heritage | — | — | Not usable today: neither the origin nor either pinned commit is archived (API 404) |

**Recommendation:** option 1 now, since code, docs and the weekly check already assume it. Option 2 only if the owner wants no extra repository.


---

### Summary given to the owner (17:17)

The look-up on emulator updates and the pins is back. It was read-only. Two look-ups are still running: the BC-250 sensors and tools, and the HelixSR 3 plan.

### Updating an emulator inside the app

**How it is today:** each manager installs one tested build, checked against a hash in the code. A newer build shows only in a tooltip and the log, and reaches users through a new app release.

**Only two are behind:** Vita3K (pin 4269, newest 4377) and Xenia (at least 30 releases later). RPCS3 also has newer builds, but its landmark version is unchanged. PPSSPP, PCSX2 and shadPS4 are on their newest stable release.

| Option | What it means | Catch |
|---|---|---|
| A. "Install newest (untested)" beside the tested build | The app takes the newest build and its hash from the upstream's release data. The tested build stays the default, with one click back. | The hash comes from the same place as the file. It guards against a broken download, not a compromised upstream. |
| B. A pins file on our GitHub | The tested build can move without an app release, and the hash is still ours. | It still needs your board test each time, and each suite needs its own file. |
| C. Pick any build from a list, with rollback | Option A with a list dialog. | The most work, and the most to support. |
| D. Keep as is | No work. | Vita3K and Xenia keep drifting. |

**My recommendation is A, for Vita3K and Xenia only.** Two things you should know first:

- You removed a nightly channel from PCSX2 and shadPS4 on 24-10-2026. Option A brings that idea back for two other emulators, so it is your call.
- BC-250 Wi-Fi Adapter already works this way, with "Newest sources (untested)" beside the pin.

It is about one to two days of work per manager, done in both suites, plus the wiki text.

### The three pins

**DirectMesh 1.3.1 to 1.4: possible, but real work.**
- Version 1.4 makes games render that were refused before (pipelines with both Task and Mesh shaders).
- Its maker passed the GPU tests on a BC-250 but ran no game sessions.
- Our own patch on top of it no longer applies: 5 of 8 parts fail and need rebasing.
- The license does not change for 1.4. Later releases become GPL-3.0-or-later, which fits ours.
- It needs a board test after the rebase.

**Mesa 26.3.0: wait.**
- DirectMesh has no patch for 26.3 yet, and its 1.4 patch fails in 13 of 76 files there. Mesh Shaders has to wait for its maker.
- ACE Queues is fine: its patch applies to 26.3.0, and it builds from the system's Mesa anyway.
- The 26.3.0 notes list fixes for GPU hangs on this GPU family. Whether they reach the BC-250's chip is not verified.

**Wi-Fi driver: one change will soon be needed.**
- The newer commits fix the build for Linux 7.4. Our pins say "kernels up to 7.3" and the board runs 7.3.4, so the pinned driver will most likely fail to build once Bazzite moves to 7.4.
- Most of the other commits touch files our app does not use.
- A change in how the driver finds its firmware folder needs a test with the stick.

### The missing Wi-Fi mirror

The mirror was never created: GitHub answers "not found" even when logged in as you. Our code, the wiki and the weekly check all assume it exists, so a fresh install depends on the upstream alone.

- **Simplest: create the public fork** `RobertoTorino/aic8800d80` and push both branches. It takes minutes and needs no code change. This is my recommendation, and it is yours to do, since it creates a repository under your account.
- **Alternative: a source tarball per pin** on the app's own GitHub release, checked by hash. No extra repository, but new fetch code, tests and release tooling.
- **Not usable:** Software Heritage has not archived the driver. Shipping the source inside the app adds megabytes and mixes a GPL-2.0-only driver into a GPL-3.0-or-later app.


---

### Report 6 (17:17 on 18-11-2026)

### HelixSR 3 move for the Upscaler Manager: analysis (read-only, nothing changed)

Inspected `HelixSR-3.4.1.zip` (stable, 17-11-2026; SHA-256 matches `SHA256SUMS.txt` and GitHub's digest), unpacked in `/tmp/claude-1000/-var-home-admin-Projects/7d26652d-bc30-4243-89fc-a3426379bfae/scratchpad/helixsr/x/HelixSR-3.4.1`. Nothing was run from it.

**Core finding:** 3.x has no HelixSR FidelityFX DLL any more. The DLSS network ("HLX DLSS") is `HelixSR/helixsr.dll`, an NGX DLL that only HelixSR Scaler loads. The FSR 3.1 drop-in is now "HLX FSR 4" (`HLX-FSR4/amd_fidelityfx_upscaler_dx12.dll`), which ships built and needs no setup.

#### A. The app's 2.x assumptions
1. Asset `HelixSR-<version>.zip`, stable releases only, GitHub `digest` check: **holds**. New: upstream replaces zips "in place" under the same version (3.1.0, 3.3.0, 3.4.0).
2. `SUPPORTED_MAJOR = 2`, `KNOWN_VERSION = "2.0.0"`: **changed** to 3 / 3.4.1.
3. `FALLBACK_VERSION = "1.8.1"`: **gone**; no 3.x notes name a fallback.
4. Zip unpacks to `HelixSR-x.y.z/` with `helixsr-setup.sh`: **holds**.
5. Pins `DLSS_URL`/`DLSS_SHA256` in `setup/helixsr_setup.py` and `PY_URL`/`PY_SHA`, `DXCWIN_URL`/`DXCWIN_SHA` in the script: **hold** (DLSS 310.7.0, same SHA). New `DXC9_*` is only fetched when `setup/hlxfsr4` exists; 3.4.1 has none.
6. Payload is `HelixSR-fsrfg/amd_fidelityfx_dx12.dll` (`FSRFG`, `HELIXSR_DLL`): **gone**. It is `HelixSR/helixsr.dll`; today's code stops at "The release has no amd_fidelityfx_dx12.dll".
7. Builder `setup/helixsr_setup.py <dir> --dxc <wrapper> --yes --no-fg [--dlss]`, `--status` with `network=1`: **holds**, on `HelixSR`. Status adds `hlx=`, `k=`. New options: `--preset-k`, `--vulkan`, `--no-cache`. It keeps a cache in `~/.local/share/HelixSR/build-cache`.
8. Footer `HXSRNET1`, "HelixSR x.y.z" in the DLL's first 4 MB: **holds** for `helixsr.dll`. The HLX FSR 4 DLL has neither: its marks are `HLX FSR 4 (4.1.2)` and a `HLXFSR4D` trailer.
9. `payload_version()` reads `**Version x` from README.md: **gone**; the README opens with `# HelixSR 3.4.1`.
10. `UNUSED_OUTPUT`, `INSTALLER_START`: **gone** for 3.x.
11. Replace mode puts the DLSS network in place of the game's FSR DLL, backup `*.original.dll`, next to it `helixsr.ini`/`helixsr.log`: **changed**. The drop-in is HLX FSR 4, with no network and no `helixsr.ini`; it logs to `HLX_FSR.log` and may write `HLX_FSR_skip.txt`. Upstream's setup keeps `*.original.dll` and writes `helixsr-install.json`; the README's by-hand way names the backup `amd_fidelityfx_upscaler_dx12.amd.dll`.
12. Stand-alone folder for the official OptiScaler (`Dx12Upscaler=fsr31`, `FfxDx12Path`, `FfxDx12SRPath`, `bc250-optiscaler.json`, fakenvapi, `[Forwarding] UpscalerDll`): **gone**. Its place is taken by HelixSR Scaler (`helixsr-scaler/`, GPL-3.0, an OptiScaler fork; 2.3.1).
13. helixsr.ini schema (`[Sharpening] Mode/Motion*`, `[ModelE]`, `[Forwarding]`): **gone**. 3.4.1 has `[Upscaling] Int8, NetworkResolution, DeepReuse`, `[Sharpening] Sharpener, Sharpness` (default 0.5), `[Compatibility] WaveSize`, `[Log] Enabled`. With the Scaler, `[HelixSR]` in `OptiScaler.ini` is the place to set them.
14. Launch options `WINEDLLOVERRIDES="dxgi=n,b"` always: **changed**. Upstream says `dxgi.dll` needs none under Proton; only another proxy name needs `<name>=n,b`.
15. Scan depth 12: upstream uses 16 (its issue #41).
16. Help says "Vulkan games are not supported": **changed** (3.1.0 on, through the Scaler).

#### B. Change plan
- `acquire.py`: constants; drop the fallback or keep it as "last 2.x", the owner's call; `_build` on `HelixSR`; optional `--preset-k`/`--vulkan`; DLL check on `helixsr.dll`.
- `backend.py`: payload becomes `HelixSR/helixsr.dll` (+ `k/`), `HLX-FSR4/…`, `helixsr-scaler/` whole; version from the DLL. New Scaler install and remove following `setup/helixsr_bridge.py`: `OptiScaler.dll` as `dxgi.dll`, `OptiScaler.ini`, `OptiScaler/`, `HelixSR/`; record `HelixSR-Scaler.files` with `# layout=ngx`, backup `HelixSR-Scaler-backup`; then `[Upscalers] Dx12Upscaler=dlss`, `[DLSS] HelixSR=true`, `[Plugins] LoadAsiPlugins=true`. Using upstream's record lets its uninstaller remove ours. New ini schema, plus a section editor for `OptiScaler.ini`.
- **2.x deployments must stay recognized and removable.** Keep `remove`, `remove_folder`, `uninstall_optiscaler` and `launch_restores` as they are. A 2.x to 3.x update changes what the game runs (DLSS network to FSR 4 network), so it must not happen silently in `update_deployment` or Run. `inspect_dll` needs the HLX marks, otherwise it reads HLX FSR 4 as "Game's own DLL again".
- `pages.py`, `games_page.py`, `main_window.py`, `setup_page.py`, `help.py`: the two ways (Scaler or drop-in), games without FSR 3.1 become usable, the fallback combo, all texts.
- `tools/check_upstream.py` (`FALLBACK_RE`, wording), `docs/apps/upscaler.md`, CHANGELOG (`Breaking.`).
- Tests needing new fixtures: `conftest.py` `make_release` (3.x layout); `test_acquire.py` (`prepared_2x`, supported major, fallback, pins); `test_payload.py`; `test_deploy.py`; `test_games.py`; `test_ini.py`; `test_optiscaler.py`; `test_main_window.py`. Keep one 2.x fixture for removal.

#### C. New features
Small:
- `DeepReuse` (`exact|1:2|1:4`), `Int8`, `WaveSize`, `PauseFGInMenu` under `[HelixSR]` in `OptiScaler.ini`.
- HLX FSR 4 Full: `[HLX] DeepReuse` in `OptiScaler/custom/HLX FSR 4 Full/ffx/hlx_fsr4.ini`.
- `NetworkResolution = full|fast` in `HelixSR/helixsr.ini`.

Needs the owner's decision:
- Which way is the default per game: Scaler or drop-in.
- Frame generation: `[FrameGen] FGInput=nvngxfg` (shipped `FGNvngxReplacement=HelixSR-FG`); `[DLSSG] OverrideInterpolationCount`, `OverrideForceDMFG`, `FramerateTargetDMFG`; `MaxGeneratedFrames`, `SceneChange`, `LatencyPacing` in `OptiScaler/custom/HelixSR-FG/dlssg/helixsr.ini`. Only for DirectX 12 games with DLSS Frame Generation.
- Preset K (`--preset-k`, `HelixSR/k/helixsr.ini`): long build, known hang and freeze issues.
- Native Vulkan kernels (`--vulkan`, about 11 minutes in total on a BC-250); `VulkanUpscaler`.

#### D. Risks, and what to try on the board
- Whether `dxgi.dll` really loads without `WINEDLLOVERRIDES` on the board's Proton, in Desktop and Game Mode. This contradicts the app's current premise.
- Build time and disk: the zip is 295 MB (2.0.0: 137 MB), so check `REQUIRED_DISK_MB`.
- Proton version: upstream reports HLX FSR 4 ending games under Proton 11.0 before 3.2.1.
- Frame generation in one DLSS-FG game; remove afterwards and compare the game folder.
- Remove a real 2.x deployment with the new app.
- Upstream's own files disagree: the README says both "This release has no HelixSR frame generation" and that 3.4.0 added it; the bridge writes `FGNvngxReplacement=HelixFG` and names `OptiScaler/HelixFG.dll`, which the zip does not have. Copy observed behavior, not docstrings.
- The twin's board is untested by upstream (it tests on a BC-250 only).

#### E. The two repositories
Names only, no logic. All `.py` files and `tests/conftest.py` differ only in app name and id, core package, suite paths and BC-250 wording (the build-time and help texts are generic in ps5-bazzite; the marker is `ps5-optiscaler.json`). Test files are otherwise identical. `install.sh` in bc250-bazzite also has the `OLD_ID="bc250-bazzite-helixsr-gui"` takeover (`move_old`), which the twin lacks. Also different: icons, `.desktop`, README, VERSION (4.2.0 against 0.4.0), CHANGELOG. Both have `SUPPORTED_MAJOR = 2`.


---

### Summary given to the owner (17:17)

The HelixSR 3 analysis is back. It was read-only: the 3.4.1 release was downloaded to the scratchpad and inspected, and nothing was run. One look-up is still running (the BC-250 sensors and tools).

### HelixSR 3: this is a redesign, not a version bump

**The core change:** HelixSR 3 no longer has the file our app deploys. Today the app puts HelixSR's DLSS network in place of the game's FSR 3.1 file. In 3.x that is split in two:

- **HLX FSR 4** is now the drop-in for a game's FSR 3.1 file. It ships ready-built and needs no setup.
- **HLX DLSS**, the DLSS network, is loaded only by **HelixSR Scaler**, HelixSR's own fork of OptiScaler. That replaces our "stand-alone folder for the official OptiScaler" mode.

With today's code, a 3.x release stops at "The release has no amd_fidelityfx_dx12.dll".

**What still holds:** the download and its hash check, the zip's layout, the setup script and its pinned downloads, and the builder's main options.

**What changes or goes:**
- The settings file has a new layout. With the Scaler, the settings live in `OptiScaler.ini`.
- Upstream says `dxgi.dll` needs no `WINEDLLOVERRIDES` under Proton. Our app always writes that launch option, so this needs a try on the board.
- Vulkan games are supported from 3.1.0 on, through the Scaler. Our help text says they are not.
- The fallback to 1.8.1 has no meaning in 3.x.

**Existing deployments:** games that have HelixSR 2.x in them must stay recognized and removable. A move from 2.x to 3.x changes what the game runs, so the app must not do it silently on update or Run.

**Size of the work:** nearly every file of the app, most of its tests with new fixtures, the wiki chapter, the upstream check, and a `Breaking.` CHANGELOG entry. Then the same in ps5-bazzite, where the app differs only in names.

### Decisions I need before I start

1. **The default way per game:** HLX FSR 4 as a drop-in, or HelixSR Scaler with the DLSS network? My suggestion: the drop-in where the game has FSR 3.1, since it needs no build, and the Scaler for the rest.
2. **HelixSR 2.x:** keep it as a "last 2.x" choice for new deployments, or only keep removing it? My suggestion: removal only.
3. **Frame generation (2x to 6x):** in the first version, or later? It works only in DirectX 12 games that have DLSS Frame Generation. My suggestion: later, as its own step.
4. **Preset K:** offer it? It is a long build and upstream lists hangs and freezes with it. My suggestion: leave it out.
5. **Native Vulkan kernels:** offer the build? It takes about 11 minutes on a BC-250. My suggestion: an option that is off by default.

### To try on the board before a release

- Whether a game loads `dxgi.dll` without the launch option, in Desktop and in Game Mode.
- Removing a real 2.x deployment with the new app.
- The Proton version: upstream reports HLX FSR 4 ending games under Proton 11.0 before its 3.2.1.
- Disk space: the 3.4.1 zip is 295 MB, against 137 MB for 2.0.0.

Two cautions from the release itself. Upstream replaces a zip under the same version number at times, so a pinned hash can go stale. And its own files disagree in places: the README both denies and announces frame generation, and one script names a file the zip does not have. I would follow what the files do, not what their comments say.

Upstream tests on a BC-250 only, so the PS5 is untested ground for HelixSR 3.


---

### Report 7 (17:18 on 18-11-2026)

Read-only research; nothing was changed. This board: Bazzite 45.20261117.1, kernel 7.3.4-ogc8.1.fc45, BIOS P5.00, 12 threads.

**1. movacx/bc250-control-center** (https://github.com/movacx/bc250-control-center, MIT)
- (a) It builds a FAT USB that boots a UEFI shell; the user types `flash`, `backup` or `restore`, and AMI AFU flashes after a forced backup. The catalog (`src/bc250cc/domain/firmware/catalog.py`) offers five images, downloaded from pinned commits and SHA-256 checked: modded P3.00 Chipset Menu (the one marked `recommended=True`), modded P3.00 MeiMeiDXE v3 (8 cores), and stock P5.00, P3.00, P2.00. So it does flash, and its default is a modded BIOS.
- (b) The phone UI is an HTTPS web server on the board (cheroot, own local CA), LAN only. Its README says it opens no router ports and no tunnel; I found no cloud relay. Pairing is by one-time QR or a fixed "Remote access key", then session cookie plus CSRF. It shows dashboard, performance and black box, and it can change CPU, compute units, GPU, voltage and fans. Anyone on the LAN with the key gets hardware control.
- (c) On Bazzite it offers: keep the zram default; zswap in front of a 16 or 32 GiB swapfile (kargs `zswap.compressor=lz4`, `zswap.max_pool_percent=25`, zram disabled next boot); a zram plus 16 GiB swapfile policy; and `ttm.pages_limit` of 8, 10 or 12 GiB. Our `apps/vram` only displays zram, zswap, swap and swappiness (`system.py`, `memory_map.py`, `docs/apps/vram.md`). I found no code that sets zram, zswap or a swapfile.
- (d) GDDR6 temperatures come from pan-Rijovich's SMU patch run through a pkexec helper, or from Hexxeh's `bc250_memory` module if loaded. The helper allows BIOS `p3.0`/`p3.00` only.

**2. GDDR6 temperatures** (https://github.com/pan-Rijovich/bc250-memory-temperature MIT, https://github.com/Hexxeh/bc250-memory-dkms GPL-2.0)
- What is measured: each of the 8 GDDR6 chips reports its own junction temperature through JEDEC mode register 3 "temperature readout"; °C = code × 2 − 40.
- How: Linux cannot reach the chips, so a 176-byte code payload is written into SMU RAM at 0x3AA9C and the SMU's Queue 3 / Message 5 handler is redirected to it. It lasts until power off.
- Needs: SMU debug access unlocked (an exploit in `unlock.py`, or a BIOS that does it) and the P3.00 SMU firmware; `patch_smu.py` expects SMU version 0x00580600. Hexxeh's module refuses to load when the SMU is locked. So it does not fit P5.00 boards as published.
- Risks, per the authors: memory corruption, crashes, unbootable system; wrong addresses on other firmware.
- Governor conflict: yes. The governor uses the same PCI 0xB8/0xBC index/data pair and Queue 3. control-center's helper comments describe board hangs from interleaved access while the governor starts.
- Our `apps/gpu` and `apps/oc` never touch the SMU; they edit `config.toml` and drive the service. Only `apps/cores` does (setpci, governor stopped first).

**3. Hexxeh/bc250-vrm-dkms** (https://github.com/Hexxeh/bc250-vrm-dkms, GPL-2.0, v1.1.0)
- Creates hwmon `bc250_vrm`: VIN, CPU and GPU voltage, current (`curr1_crit`, `curr2_crit`), VRM temperatures (`temp1_max`, `temp1_crit`, same for temp2) and power. It also registers an I2C adapter "nct6687 SMBus master 0".
- It does not need the nct6687 driver; it carries its own SuperIO SMBus code. It reserves the chip's EC I/O port, and nct6687 holds a region here too; I could not verify whether they clash on this image. MastaG's README says each uses its own port.
- Build: plain kbuild, DKMS optional, no akmods. Its Makefile passes `LLVM=1`; this kernel is gcc-built and clang is absent, so that flag would have to go (untested).
- Not on this image: `modinfo bc250_vrm` and `bc250_memory` fail, and `find` shows nothing. `kernel-devel`, gcc and make are present; dkms and akmods are not.
- Reuse: `apps/wifi/wifi_adapter/builder.py` fetches a pinned commit (mirror, then upstream), runs `make -C <build tree> M=<src> modules` as the user, and stores output per kernel. `driver.py` loads with insmod via pkexec after labelling the `.ko` for SELinux. The same path fits; Secure Boot is unsupported here.

**4. Quickfix Sensors Module: not needed on this image.**
- The image has `kmod-nct6687d-1.0^20261115`, with `nct6687.ko.xz` under `extra/nct6687d`.
- The image loads it through `/usr/lib/modules-load.d/nct6687d.conf` (owned by the `nct6687d` rpm). Our file `/etc/modprobe.d/bc250-quickfix-nct6683.conf` is absent.
- hwmon1 reports as `nct6686` with fans and voltages.
- The image also ships `/usr/lib/modprobe.d/nct6683_blacklist.conf`.
- With a driver loaded, the quickfix shows On and disables "Turn on", so it writes nothing.
- It is still needed on images older than 45.20261117; I could not check those.

**5. Cores**
- MastaG (https://github.com/MastaG/linux-cachyos-bc250): 8 cores on unpatched SMU firmware is unsupported; the kernel decodes the 8-core table as patched, so clocks, power, temperatures and `gpu_busy_percent` "read as garbage". The fix is a BIOS with the patch, or rw-r-r-0644's tool.
- https://github.com/e-tho/bc250-smu-patch and https://github.com/rw-r-r-0644/bc250-smu-unlock are both P3.00 only. A P5 port exists, untested by me: https://github.com/GabriWar/bc250-smu-unlock-bios5.
- Ours: Queue 3 message 0x98 writes 0xFF to the mask at SMN 0x5A870, effective after a warm reboot; a service re-applies it after cold boots. It does not patch the SMU, so the telemetry problem applies. Our docs already mention `fix-freq` for it. How Bazzite's kernel decodes the table I did not verify.
- https://github.com/evilpotato/bc250-partial-core-unlock: mask 0xFF, karg `maxcpus=1`, then an early service onlines every CPU except the bad core's two threads. This fits as an option, because our docs call the unlock all-or-nothing. Its persistence uses an EFI shim chainloaded from GRUB (ours uses a service). It cannot help when core 0 is bad.

**6. cyan-skillfish-governor**
- `apps/gpu` pins no version; `update_check.py` compares the rpm with the latest release. Installed here: v0.4.15 (service inactive).
- v0.4.15 (04-11-2026): new udev rule `70-cyan-skillfish-governor.rules`, and the unit gains `BindsTo=`/`After=dev-cyan_skillfish_gpu.device`; the performance-mode wrapper now turns off when the wrapped command exits.
- v0.4.14: descriptive errors, graceful shutdown. v0.4.13: `temp-read`. v0.4.12: `fix-freq`.
- No config keys changed in 0.4.15. One thing to check: with `BindsTo`, a start fails once instead of looping when the GPU device is missing, so our "failed" alert and help text may need a line.

**7. Suspend block** (https://github.com/zvgelo/bc250-tool-kit, MIT)
- It masks `sleep`, `suspend`, `hibernate`, `hybrid-sleep` and `suspend-then-hibernate` targets, writes `/etc/systemd/logind.conf.d/10-bc250-nosuspend.conf` (`IdleAction=ignore`), and records earlier masks in `/var/lib/bc250-nosuspend/previous-mask-state`.
- Its stated reason is lost long jobs and desktop settings not holding in Gaming Mode. Our Board Test 28 says s2idle resume is broken. Here the targets are unmasked and `mem_sleep` is `[s2idle]`.
- It fits as a quickfix. A quickfix is a `Quickfix(key, name, summary, changes_board)` entry in `catalog.py` plus a `SwitchWindow` subclass in `windows.py`. The root part is an on/off change in `system.py` run through pkexec, with reading in `state.py`.

**8. Links**
- https://github.com/Burntgogi/bc250-selective-wgp-unlock: selective WGP testing and masking.
- https://github.com/sgauge-ops/bc250-framecap: no description.
- https://github.com/luckiskind/bc250-low-latency: reversible wakeup-latency settings.
- https://github.com/luckiskind/bc250-storage-defaults: NVMe power profile, Btrfs repacking.
- https://github.com/onlinermm/BC250-Telemetry: telemetry daemon and web dashboard.
- https://github.com/katzzero/250mon: hardware monitor.
- https://github.com/Naster17/bc250fc: fan control.
- https://github.com/movacx/core_unlock_bc250_boot_service: core unlock persisted at boot.
- https://github.com/sungnanda/bc250-power-controller and https://github.com/ChokunPlayZ/BC-250-Ctrl: ESP32 power controllers (several more exist).
- https://github.com/loddi-o/bc250-pico-power-bridge and https://github.com/Dkhanas/bc250-power-controller: Pico 2 W power and controller wake.
- https://github.com/raphaeltournafond/bc250-oled: stats on an I2C OLED.
- https://github.com/phiiaz/bc250-ha-bridge: Home Assistant MQTT bridge.
- https://github.com/zvgelo/bc250-tool-kit: sensor monitor, suspend block, controller tools.
- https://github.com/Necrosiak/bc250-toolkit-decky: Decky plugin.

I listed these from search results and did not read them, apart from zvgelo's.


---

### Summary given to the owner (17:18)

The last look-up is back, so everything you asked to look at has been looked at. It was read-only. This board runs Bazzite 45.20261117.1 with kernel 7.3.4 and BIOS P5.00, so the checks on the machine are from the current image.

### Your questions about the other tool

- **The BIOS feature does flash.** It builds a USB stick that boots a shell and flashes with AMI's tool after a forced backup. It offers five images, and the one it marks as recommended is a modded P3.00. So it is as you thought, and it is not for us.
- **The phone page is a web server on the board, in your home network only.** There is no VPN, no tunnel and no cloud relay. A phone pairs with a QR code or a fixed key. It shows the dashboard, and it can also change CPU, compute units, GPU, voltage and fans. Anyone on the network with the key controls the hardware.
- **zram and zswap: here I was wrong to agree so quickly.** BC-250 Memory Manager only shows zram, zswap, swap and swappiness. No code of ours sets them. The other tool can set them:
  - zswap in front of a 16 or 32 GiB swap file;
  - zram with a 16 GiB swap file;
  - the TTM limit at 8, 10 or 12 GiB.

  Setting them is a candidate for Memory Manager, if you want it.
- **Memory temperatures** are the temperatures of the eight GDDR6 memory chips. Each chip reports its own.

### Memory temperatures: not for us as published

- Linux cannot reach the chips, so the tools write a small program into the SMU's memory and redirect one of its handlers.
- It needs the SMU unlocked and the P3.00 SMU firmware, so it does not fit boards on P5.00.
- The authors name memory corruption, crashes and an unbootable system as risks.
- It shares the SMU's mailbox with the GPU governor. The other tool's own comments describe board hangs when both talk at once.

### VRM sensors: still the best pick

- The module gives a sensor device with input voltage, CPU and GPU voltage, current, power and two VRM temperatures.
- It is not on this image. Compiler, make and kernel headers are here, so it can be built the way Wi-Fi Adapter builds its driver.
- Two things to try on the board before building an app around it:
  - whether it clashes with the board's sensor driver, since both use the same chip;
  - whether it builds with gcc, since its Makefile asks for clang, which this image lacks.
- License GPL-2.0. Secure Boot is not supported with it.

### Sensors Module quickfix: not needed on the current image

- Checked on this board: the image carries the driver and loads it itself, and the board's fans and voltages show.
- With a driver loaded, the quickfix shows On and turns its button off, so it writes nothing. It does no harm.
- It is still needed on images older than 45.20261117, which I could not check.

My suggestion: keep it, and add a line to its text that Bazzite brings the driver since that image.

### Cores Bisect

- **The telemetry problem applies to our unlock.** We set the core mask and do not patch the SMU, so with 8 cores the clocks, power and temperatures can read as garbage. Our wiki already points to the governor's `fix-freq` for it. How Bazzite's kernel reads the table is not verified.
- The SMU patches are for P3.00. A port to P5 exists that I did not test.
- **Parking one bad core fits as an option.** Our wiki calls the unlock all-or-nothing. The other project unlocks all cores, boots with one, and then brings up every core except the bad one's two threads. It cannot help when core 0 is the bad one.

### GPU governor 0.4.15

Our app pins no version and compares with the latest release. This board has 0.4.15 installed. No setting changed. One thing to check: the service now starts only once the GPU device exists, so a missing device makes it fail once and no longer loop. Our "failed" alert and help text may need a line for that.

### Suspend block: fits as a quickfix

The other tool masks the five sleep targets and tells the login manager to ignore idling. Board Test's test 28 already says that resume from sleep is broken on the board, and on this board the targets are not masked. A quickfix of our own would be an on and off switch with its undo.

### Links to the small tools

I did not read these, apart from the tool kit.

- Selective compute-unit testing: https://github.com/Burntgogi/bc250-selective-wgp-unlock
- Frame cap: https://github.com/sgauge-ops/bc250-framecap
- Low latency settings: https://github.com/luckiskind/bc250-low-latency
- Storage defaults: https://github.com/luckiskind/bc250-storage-defaults
- Telemetry with a web dashboard: https://github.com/onlinermm/BC250-Telemetry
- Hardware monitor: https://github.com/katzzero/250mon
- Fan control: https://github.com/Naster17/bc250fc
- Core unlock at boot: https://github.com/movacx/core_unlock_bc250_boot_service
- ESP32 power controllers: https://github.com/sungnanda/bc250-power-controller and https://github.com/ChokunPlayZ/BC-250-Ctrl
- Pico power and wake: https://github.com/loddi-o/bc250-pico-power-bridge and https://github.com/Dkhanas/bc250-power-controller
- Stats on a small OLED: https://github.com/raphaeltournafond/bc250-oled
- Home Assistant bridge: https://github.com/phiiaz/bc250-ha-bridge
- Tool kit with the suspend block: https://github.com/zvgelo/bc250-tool-kit
- Decky plugin with per-game presets: https://github.com/Necrosiak/bc250-toolkit-decky

### What waits for your word

Nothing below is started. Each is your decision, and most need a try on the hardware.

1. **HelixSR 3:** the five decisions from my last message.
2. **Backlog:** whether "DROP WE GO FOR HELIXSR" was meant for Gamescope scaling, and what happens with One design per suite.
3. **Nintendo:** whether the 19 quiz questions in DatStation go.
4. **PS5 `sensors` risk:** whether Board Test's test 22 skips `sensors` and Quickfix leaves `lm_sensors` out until it is tried on a PS5.
5. **Emulator updates:** whether Vita3K and Xenia get "Install newest (untested)".
6. **Wi-Fi mirror:** whether you create the public fork.
7. **New work to take up, in the order I would do it:**
   1. the suspend block quickfix;
   2. the VRM sensors;
   3. parking one bad core;
   4. zram and zswap settings in Memory Manager;
   5. the VA-API driver.
