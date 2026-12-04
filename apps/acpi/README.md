<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-8b4fd8)
[![CI](https://github.com/RobertoTorino/bc250-bazzite/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-bazzite/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: BC-250 · Bazzite](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Bazzite-8b4fd8)

# BC-250 Persistent ACPI

Gives the CPU of the **AMD BC-250** its idle states (C-states) and frequency scaling on Linux. The frequency scales
from 800 MHz to 3.2 GHz in 8 steps. The fix is **persistent**, so it stays across restarts and updates. It is a safe
alternative to BIOS flashing. You don't need the P3.00 MeiMeiDXE v3 modded BIOS.

How to install and use it: [BC-250 Persistent ACPI in the wiki](https://robertotorino.github.io/bc250-bazzite/apps/acpi/).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE). The ACPI tables in `tables/` are e-tho's, under MIT, see
[tables/LICENSE](tables/LICENSE).
