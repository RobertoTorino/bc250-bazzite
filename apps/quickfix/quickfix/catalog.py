# SPDX-License-Identifier: GPL-3.0-or-later
"""The quickfixes: one small window each, for one job. The portal shows each as a tile of its own in System, from
the [[apps.quickfix.quickfixes]] tables of its apps.toml, which name the same keys, names and summaries
(tests/test_catalog.py keeps the two the same)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Quickfix:
    key: str                    # "tools": bc250-quickfix tools opens it
    name: str                   # "Quickfix"
    summary: str                # one line, on its tile and in the list
    changes_board: bool = False


QUICKFIXES: tuple[Quickfix, ...] = (
    Quickfix("tools", "Quickfix",
           "Shows the optional tools Board Test's tests use and which of them are there. "
           "It installs the missing ones."),
    Quickfix("mangohud", "MangoHud Config",
           "Open or create MangoHud's config, edit and save it. Turn on the FPS log Board Test reads."),
    Quickfix("metrics", "Fix GPU Metrics",
           "Let the GPU governor write the real GPU load into gpu_metrics, for the overlays.", changes_board=True),
    Quickfix("sensors", "Sensors Module",
           "Load a driver for the board's SuperIO chip at every boot, for its temperatures and fans.",
           changes_board=True),
    Quickfix("vrm", "VRM Sensors",
           "Build and load the module that reads the voltage, current and temperature of the CPU and GPU supply.",
           changes_board=True),
    Quickfix("mapcount", "Game Memory Map",
           "Raise vm.max_map_count, the number of memory areas a game may map.", changes_board=True),
    Quickfix("journal", "Persistent Journal",
           "Keep the system journal on the disk, so the logs of a boot that crashed can be read after it.",
           changes_board=True),
    Quickfix("iommu", "IOMMU Off",
           "Keep the kernel from using the board's IOMMU, which is broken on the BC-250 (amd_iommu=off).",
           changes_board=True),
    Quickfix("mitigations", "CPU Mitigations Off",
           "Turn off the kernel's CPU mitigations, which cost speed in games (mitigations=off).", changes_board=True),
    Quickfix("ertm", "Bluetooth ERTM On",
           "Turn on Bluetooth's ERTM mode, which sending files over Bluetooth needs (bluetooth.disable_ertm=0).",
           changes_board=True),
    Quickfix("rescue", "Rescue",
           "Hold PS and Create to end a frozen game or restart the board. A watchdog restarts a frozen kernel.",
           changes_board=True),
    Quickfix("kernel", "Kernel Errors",
           "Count the kernel's errors and show a notification when they come, so none go by unseen."),
)

BY_KEY = {quickfix.key: quickfix for quickfix in QUICKFIXES}
