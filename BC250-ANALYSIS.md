<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Analysis: BC-250

Every analysis for bc250-bazzite, so nothing is scattered. It is outside every repository. Work that is done
or settled is left out. Work to do is in `ACTION-LIST.md`.

**How to read it (owner, 21-11-2026).** What other projects report is a lead with its own conditions, not a proven
fact. "Not worth it", "parked" and "does not work" are those projects' results, or a look-up's reading of them. None
of it was tested by us, except where it says "measured on our board". A topic is closed for us only after our own
test on our boards. Work that is not suite work becomes a derived project.

Everything from other projects was read on 18-11, 21-11 and 06-12-2026 from their pages with the GitHub tools.
Nothing was installed or run for it. What the scan of 06-12-2026 covered is at the end.
On 06-12-2026 the owner moved the video unit and eleven other items to the action list, rows 14 to 25.

---

## Open for the owner

1. **Memory values only while a game runs.** Whether Memory Manager should get it. See Candidates.
2. **An overclock on trial.** Whether GPU Manager should get the two parts it lacks. See Candidates.

## Candidates, not started

Each project line is that project's own account.

- **Memory values only while a game runs.** Seen in a Decky plugin: it sets swappiness, compaction and the
  watermark at a game's start and puts the earlier values back at its end.
  - Memory Manager does not have it. Its watcher reads which profile a game wants and only notifies.
  - A profile's split, GTT limit and swap layout take effect at the next boot, so they cannot follow a game.
  - Only values the kernel takes at once could. Of those three we set `vm.swappiness`, with the swap layout, for
    every program. We set no compaction or watermark value.
- **An overclock on trial.** [ZenAppTeam/ZenControlCenter](https://github.com/ZenAppTeam/ZenControlCenter), MIT,
  v1.0.6, for Bazzite with the governor. A new GPU curve is a trial that rolls back by itself. It can be saved only
  after 5 minutes of running and a restart that stays up 3 minutes.
  - GPU Manager has part of it. Its test mode is forgotten at the governor's next restart.
  - It checks points against hard limits before a write and keeps a backup of every `config.toml` it replaces.
  - Its sweep tests points across restarts.
  - It lacks two parts: a saved curve does not roll back by itself after a crash, and nothing has to pass before
    a save.

## Notes

Each line is the project's own account. None is work.

- **IOMMU.** [lorek123/bc250-notes](https://github.com/lorek123/bc250-notes) says the IOMMU works with **SVM Mode**
  and **IOMMU** turned on in the BIOS. Its test was kernel 6.19.14 in June 2026. Our IOMMU Off quickfix and its wiki
  section call the IOMMU broken. A single report, so a note until a second board shows it.
- **A display plugged in after boot.** MastaG's issue #20: on kernel 7.3.6 it shows a pink, frozen screen, with
  "Unsupported screen format RA24". The fix is in mainline 7.4, marked for stable. One report, not tried on
  Bazzite's kernel.
- **A mask per core.** [RescueMei/BC250-DXEv3-Core-Unlock](https://github.com/RescueMei/BC250-DXEv3-Core-Unlock), MIT.
  A BIOS driver for P3.00 that writes any core mask to SMN `0x0115A870` through SMU queue 3. It is a BIOS flash, so
  not an app of ours.
- **A patched amdgpu for one boot.** [loddi-o/bc250-gpu-driver](https://github.com/loddi-o/bc250-gpu-driver), v0.2.0,
  GPL-2.0, SteamOS only. The suite has nothing like it: no app loads another amdgpu. It is a design to read for
  the video unit's safe test boot, row 14.
- **ROCm on Fedora.** [tom91136/bc250-fedora](https://github.com/tom91136/bc250-fedora), MIT. RPM packages with a
  patched amdgpu through DKMS. Bazzite has no DKMS route. A reference for BC-250 Compute only.
- **Per-game presets.** Necrosiak's plugin is at v0.6.5 (23-11), with a catalog of 2,000 games.
- **BC5.** [RedMadKnight/BC5](https://github.com/RedMadKnight/BC5) says three tested titles are "playable" (03-12).
  It has no release. AnyPS5 and BC5 come back when they show a stable record of running on BC-250 boards.

Settled on 06-12-2026: GPU Manager already sets the GPU clock range live, through the governor's D-Bus service
(`set_range` in `backends/dbus.py`, and a clock range per game in its launch options). The Decky plugin that does
the same brings nothing new.

## The scan of 06-12-2026

- **The 79 repositories the analyses name.** Each one's last push, and the commits and releases since 21-11 of the
  21 that moved.
- **New repositories.** GitHub searches on eight terms and four topics, created after 17-11 or pushed after 20-11.
- **Mainline, linux-firmware and Bazzite.** The discovery file, the firmware tags and amdgpu commits, and Bazzite's
  releases and issues that name the board.

Seen in the search and not for the suite, by their descriptions only:

- Windows drivers and BIOS modules
- local-AI setups, cases, cables and power controllers
- NixOS and other distributions
- KytyPS5 forks for Windows or for one game

Not reached:

- GitHub's commit search gave nothing for the chip's names in mainline since 01-11. It may not index that repository.
- Mesa's merge-request search gave nothing updated since 21-11 for four terms. It reads titles and descriptions only.
- Two web searches found no article from November or December 2026. Phoronix, Reddit, lore.kernel.org and Discord
  were not read directly.
- The code of the new projects was not read, only their READMEs, release notes and commit titles.
