# SPDX-License-Identifier: GPL-3.0-or-later
"""What the board runs with, read before every run of a series: a run counts only on the board the series started on.
Everything is read without admin rights. The CUs are the masks BC-250 CU Unlock turns on at boot. The live masks need
admin rights and umr, so they are not read before each run."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

CU_MASKS = Path("/etc/bc250-cu-bisect/masks")                     # BC-250 CU Unlock's boot service
GOVERNOR = Path("/etc/cyan-skillfish-governor-smu/config.toml")     # BC-250 GPU Governor's
RECORDER = "nexus-flight-recorder.service"                         # BC-250 Flight Recorder: off during a series
_MASKS = re.compile(r"^0x[0-9a-fA-F]{1,2}(,0x[0-9a-fA-F]{1,2}){3}$")
_MAX = re.compile(r"^\s*max\s*=\s*(\d+)", re.M)
_MESA = re.compile(r"driverInfo\s*=\s*(Mesa [^\s]+)")
NONE = "—"


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _numbers(spec: str) -> list[int]:
    """0-3,8-11 as its numbers."""
    found = []
    for part in spec.split(","):
        first, _dash, last = part.strip().partition("-")
        if first.isdigit():
            found += range(int(first), int(last or first) + 1) if (last or first).isdigit() else []
    return found


def cpu(sys_root: Path) -> str:
    online = _numbers(_text(sys_root / "devices/system/cpu/online"))
    cores = {_text(sys_root / f"devices/system/cpu/cpu{n}/topology/core_id") for n in online}
    return f"{len(cores)} cores, {len(online)} threads" if online else NONE


def cpu_clock(sys_root: Path) -> str:
    value = _text(sys_root / "devices/system/cpu/cpu0/cpufreq/scaling_max_freq")
    return f"{int(value) // 1000} MHz" if value.isdigit() else NONE


def cus(masks: Path = CU_MASKS) -> str:
    text = _text(masks)
    if not _MASKS.match(text):
        return "Not set at boot"
    wgps = sum(bin(int(mask, 16) & 0x1F).count("1") for mask in text.split(","))     # a bit is a WGP of 2 CUs
    return f"{2 * wgps} ({text})"


def gpu_device(sys_root: Path) -> Path | None:
    return next((dev for dev in sorted((sys_root / "class/drm").glob("card*/device"))
                 if (dev / "mem_info_vram_total").is_file()), None)


def gpu_clock(sys_root: Path, governor: Path = GOVERNOR) -> str:
    """The governor's highest clock, or else the top of the driver's range."""
    section = _text(governor).split("[frequency-range]", 1)
    if len(section) == 2 and (found := _MAX.search(section[1].split("[", 1)[0])) and int(found[1]):
        return f"{found[1]} MHz"
    dev = gpu_device(sys_root)
    levels = re.findall(r"(\d+)Mhz", _text(dev / "pp_dpm_sclk")) if dev else []
    return f"{max(map(int, levels))} MHz" if levels else NONE


def memory_split(sys_root: Path) -> str:
    dev = gpu_device(sys_root)
    value = _text(dev / "mem_info_vram_total") if dev else ""
    return f"{int(value) // 2**20} MB" if value.isdigit() else NONE


def mesa(run=subprocess.run) -> str:
    try:
        out = run(["vulkaninfo", "--summary"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return NONE
    found = _MESA.search(out or "")
    return found[1] if found else NONE


def system(run=subprocess.run) -> tuple[str, str]:
    """The running system image's version, and the version of one that waits for a restart ("No" when none does),
    from rpm-ostree (owner, 17-12-2026: an update came in unseen between two series)."""
    try:
        out = run(["rpm-ostree", "status", "--json"], capture_output=True, text=True, timeout=60).stdout
        deployments = json.loads(out or "")["deployments"]
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return NONE, NONE
    booted = next((d for d in deployments if d.get("booted")), None)
    if booted is None:
        return NONE, NONE
    first = deployments[0]                 # the one the next boot starts
    waiting = "No" if first is booted else str(first.get("version") or "Yes")
    return str(booted.get("version") or NONE), waiting


def recorder(run=subprocess.run) -> str:
    """BC-250 Flight Recorder's service: On, Off, or Not installed."""
    try:
        out = run(["systemctl", "show", RECORDER, "--property=LoadState,ActiveState"], capture_output=True, text=True,
                  timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return NONE
    values = dict(line.split("=", 1) for line in (out or "").splitlines() if "=" in line)
    if values.get("LoadState") != "loaded":
        return "Not installed"
    return "On" if values.get("ActiveState") in ("active", "activating", "reloading") else "Off"


def read(sys_root: Path = Path("/sys"), proc: Path = Path("/proc"), masks: Path = CU_MASKS,
         governor: Path = GOVERNOR, run=subprocess.run) -> dict[str, str]:
    """The board's values, by their names in the window."""
    image, waiting = system(run)
    return {
        "Cores": cpu(sys_root),
        "CUs": cus(masks),
        "GPU clock limit": gpu_clock(sys_root, governor),
        "Memory split": memory_split(sys_root),
        "CPU clock limit": cpu_clock(sys_root),
        "Kernel": _text(proc / "sys/kernel/osrelease") or NONE,
        "Mesa": mesa(run),
        "Flight Recorder": recorder(run),
        "System": image,
        "Update waiting": waiting,
    }


UNCHANGING = ("Update waiting",)          # an update that arrives during a series changes nothing until a restart


def changed(start: dict[str, str], now: dict[str, str]) -> list[str]:
    return [name for name, value in start.items() if name not in UNCHANGING and now.get(name) != value]
