<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-8b4fd8)
[![CI](https://github.com/RobertoTorino/bc250-bazzite/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-bazzite/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: BC-250 · Bazzite](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Bazzite-8b4fd8)

# BC-250 PCSX2 Manager

BC-250 PCSX2 Manager plays PS2 games on the **AMD BC-250** on **Bazzite** with [PCSX2](https://pcsx2.net). It installs the
PCSX2 release it was tried with and sets it up. It takes your PS2 BIOS, finds your games and adds them to Steam. A
game then starts straight away, on the desktop or from Steam's Big Picture Mode. PCSX2's own window holds its
settings. You do these things in the app:

- each game's screen
- the memory cards, with import, export, copy, delete, new cards, format, check and the slot each card is in

A log keeps what the app did.

How to install and use it: [BC-250 PCSX2 Manager in the wiki](https://robertotorino.github.io/bc250-bazzite/apps/pcsx2/).

## Disclaimer

The BC250 Bazzite Suite is an independent community project, not affiliated with or endorsed by AMD, ASRock, the Bazzite /
Universal Blue project, Sony, Microsoft, Valve, or the makers of the emulators and the other programs the apps work with.
BC-250 is AMD's product name and Bazzite the Universal Blue project's. PlayStation, PS4, PS5, PS3, PS2, PSP, PS Vita, PSN,
DualSense and Remote Play are Sony's; XBOX, XBOX 360, XBOX Cloud Gaming, Game Pass and Windows are Microsoft's; Steam, Steam
Deck and Big Picture are Valve's; the names of the emulators (shadPS4, KytyPS5-Native, RPCS3, PPSSPP, PCSX2, Vita3K, Xenia)
and of HelixSR and DirectMesh belong to their owners. The suite uses them only to say what its apps work with.

## License

GPL-3.0-or-later, see [LICENSE](LICENSE). PCSX2 is a separate program (GPL-3.0), downloaded from its own release.
The memory card code in `pcsx2_manager/mymc` is from [mymc++](https://github.com/Adubbz/mymcplusplus)
(GPL-3.0-or-later) by Adubbz, based on mymc+ by Florian Märkl and mymc by Ross Ridge.
