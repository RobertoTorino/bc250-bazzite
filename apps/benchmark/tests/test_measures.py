# SPDX-License-Identifier: GPL-3.0-or-later
"""The drive a game is on, its work between two readings, and the readings that belong to a run."""

from __future__ import annotations

from pathlib import Path

from bc250_core.sensors import Sensors
from game_benchmark import measures

MOUNTS = """52 1 0:43 / / ro - overlay composefs ro
77 69 0:38 /home /var/home rw - btrfs /dev/nvme0n1p3 rw
80 69 8:1 / /run/media/user/My\\040Drive rw - ext4 /dev/mapper/games rw
81 69 0:60 / /mnt/net rw - nfs server:/games rw
"""


def put(path: Path, text: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def stat(read: int, written: int, busy: int) -> str:
    return f"  10 0 {read} 5 20 0 {written} 5 0 {busy} 10 0 0 0 0 0 0\n"


def board(root: Path) -> Path:
    """Two drives as the kernel shows them: an NVMe one with a partition, and a SATA one under an encrypted drive."""
    put(root / "proc/self/mountinfo", MOUNTS)
    devices, blocks = root / "sys/devices", root / "sys/class/block"
    put(devices / "nvme0n1/stat", stat(1000, 2000, 100))
    put(devices / "nvme0n1/device/hwmon0/temp1_input", "54850")
    put(devices / "nvme0n1/nvme0n1p3/partition", "3")
    put(devices / "sda/stat", stat(0, 0, 0))
    put(devices / "sda/device/hwmon/hwmon3/temp1_input", "31000")
    put(devices / "dm-0/slaves/sda")
    blocks.mkdir(parents=True)
    for name, target in (("nvme0n1", "nvme0n1"), ("nvme0n1p3", "nvme0n1/nvme0n1p3"), ("sda", "sda"), ("dm-0", "dm-0")):
        (blocks / name).symlink_to(devices / target)
    put(root / "dev/dm-0")
    (root / "dev/mapper").mkdir()
    (root / "dev/mapper/games").symlink_to(root / "dev/dm-0")
    return root


def test_the_drive_of_a_place(tmp_path):
    root = board(tmp_path)
    assert measures.drive(Path("/var/home/user/Games"), root).name == "nvme0n1"
    assert measures.drive(Path("/run/media/user/My Drive/Games"), root).name == "sda"
    assert measures.drive(Path("/mnt/net/Games"), root) is None and measures.drive(Path("/usr"), root) is None


def test_the_drive_s_work_is_the_difference_between_two_readings(tmp_path):
    root = board(tmp_path)
    disk = measures.drive(Path("/var/home/user/Games"), root)
    reader = measures.Reader(Sensors(root, governor=lambda: None), disk)
    assert reader.read(100.0)[-4:] == (None, None, None, 54.85)
    put(disk / "stat", stat(1000 + 200_000, 2000 + 2000, 100 + 500))
    assert reader.read(102.0)[-4:] == (51.2, 0.512, 25.0, 54.85)          # 102.4 MB, 1 MB and 500 ms in 2 s
    none = measures.Reader(Sensors(root, governor=lambda: None), None)
    assert none.read(1.0)[-4:] == none.read(2.0)[-4:] == (None,) * 4


def test_the_loading_before_a_run_does_not_count():
    samples = [(float(second), 10.0 if second < 5 else 30.0, *[None] * (len(measures.COLUMNS) - 1)) for second in range(10)]
    assert measures.means(measures.during(samples, 9.0, 4.0))["GPU load"] == "30 %"
    assert measures.during(samples, 500.0, 4.0) == samples


def test_the_groups_have_every_column_once():
    assert sorted(name for _group, names in measures.GROUPS for name in names) == sorted(measures.COLUMNS)
