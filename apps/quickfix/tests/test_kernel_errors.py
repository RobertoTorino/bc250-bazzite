# SPDX-License-Identifier: GPL-3.0-or-later
"""Kernel Errors: the kinds, the counts per day and boot, and the notifications (owner, 17-12-2026)."""

from __future__ import annotations

import datetime

from quickfix import kernel_errors, state
from quickfix.windows import KernelErrorsWindow

PIN = "[drm:amdgpu_dm_plane_helper_prepare_fb [amdgpu]] *ERROR* Failed to pin framebuffer: -ENOMEM"
WHEN = datetime.datetime(2026, 12, 17, 13, 41, 50)


def test_a_kind_drops_what_changes():
    assert kernel_errors.kind(PIN) == "amdgpu: Failed to pin framebuffer: -ENOMEM"
    assert kernel_errors.kind("amdgpu 0000:03:00.0: 4 pin failed") == "amdgpu: # pin failed"
    assert kernel_errors.kind("kswapd0: page allocation failure: order:0, mode:0x820") == "Page allocation failure"
    assert kernel_errors.counts(3, PIN) and not kernel_errors.counts(4, "Bluetooth: hci0: Unexpected continuation")
    assert kernel_errors.counts(4, "audio_client_ma: page allocation failure: order:0")
    assert not kernel_errors.counts(3, "VFS: Mount too revealing")      # a container's start, not the board


def test_counts_per_day_and_boot_and_notifications(tmp_path):
    told = []
    counter = kernel_errors.Counter(tmp_path, "boot1", lambda title, text: told.append((title, text)))
    for n in range(5):
        counter.add(WHEN, 3, PIN, now=float(n))
    assert told == [("Kernel error: amdgpu: Failed to pin framebuffer: -ENOMEM",
                     "It came at 13:41:50. Quickfix's Kernel Errors counts them.")]
    counter.tick(kernel_errors.EVERY)
    assert told[-1] == ("Kernel error: amdgpu: Failed to pin framebuffer: -ENOMEM", "4 times in the last 10 minutes.")
    counter.tick(kernel_errors.EVERY * 3)
    assert len(told) == 2                                       # nothing new: no notification
    counter.save("cursor-1")
    found = state.kernel_errors(tmp_path.parent / "home", active=lambda _unit: False, today=WHEN.date(), boot="boot1")
    assert found.today == 0                                     # another folder: nothing
    day = kernel_errors.read_day(kernel_errors.day_file(tmp_path, WHEN.date()))
    assert day["kinds"]["amdgpu: Failed to pin framebuffer: -ENOMEM"]["boots"] == {"boot1": 5}
    assert kernel_errors.journal_args(tmp_path, "boot1")[-1] == "--after-cursor=cursor-1"
    assert "--after-cursor=cursor-1" not in kernel_errors.journal_args(tmp_path, "boot2")


def test_the_window_shows_the_counts_and_the_bell(qapp, tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    folder = home / ".local" / "share" / kernel_errors.FOLDER
    counter = kernel_errors.Counter(folder, "boot1", lambda *_a: None)
    for _ in range(3):
        counter.add(datetime.datetime.combine(datetime.date.today(), WHEN.time()), 3, PIN, now=0.0)
    counter.save()
    monkeypatch.setattr(kernel_errors, "boot_id", lambda: "boot1")
    started = []
    window = KernelErrorsWindow(service_on=lambda h: started.append(h) or True, service_off=lambda _h: None,
                                active=lambda _unit: False, home=home)
    assert window.boxes["This boot"].value.text() == "3" and window.boxes["Today"].value.text() == "3"
    assert [c.name.text() for c in window.cards] == ["amdgpu: Failed to pin framebuffer: -ENOMEM"]
    assert window.cards[0].line.text() == "3 times, last at 13:41:50"
    assert window.bell.text() == "Off" and not window.state.isVisible()
    window.on_button.click()
    assert started == [home]


def test_the_service_reads_every_line_at_once(tmp_path, monkeypatch):
    """17-12-2026: select() on a buffered pipe gave one line per 5 s. A burst of 50 errors counts at once."""
    import json as _json
    import sys as _sys
    record = {"MESSAGE": PIN, "PRIORITY": "3", "__MONOTONIC_TIMESTAMP": str(300 * 10**6),
              "__REALTIME_TIMESTAMP": str(int(WHEN.timestamp() * 10**6)), "__CURSOR": "c"}
    script = tmp_path / "journal.py"
    script.write_text("import sys\n" + "".join(f"print({_json.dumps(_json.dumps(record))})\n" for _ in range(50)))
    monkeypatch.setattr(kernel_errors, "journal_args", lambda _f, _b: [_sys.executable, str(script)])
    monkeypatch.setattr(kernel_errors, "boot_id", lambda: "boot1")
    monkeypatch.setattr(kernel_errors, "notify_send", lambda *_a: None)
    assert kernel_errors.main(tmp_path / "data") == 1                # the fake journal ends
    day = kernel_errors.read_day(kernel_errors.day_file(tmp_path / "data", WHEN.date()))
    assert day["kinds"]["amdgpu: Failed to pin framebuffer: -ENOMEM"]["count"] == 50
