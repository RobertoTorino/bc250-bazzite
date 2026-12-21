# SPDX-License-Identifier: GPL-3.0-or-later
"""The look at the board's settings before a series, and what the question pauses."""

from __future__ import annotations

import json

from game_benchmark import baseline, ready
from game_benchmark.profiles import CYBERPUNK, SOTTR

BOARD = {"CUs": "38 (0x1f,0x1f,0x1f,0x1b)", "Mesa": "Mesa 26.3.2", "Update waiting": "No", "Flight Recorder": "On"}
EXTRA = {"CPU policy": "schedutil, tuned balanced-bazzite", "Mitigations": "off", "Screen": "1920x1080 at 60 Hz",
         "Display scale": "100%"}


def made(tmp_path, read=None, on=None, speed=8270.0, extra=None):
    return baseline.Baseline(tmp_path / "runs", tmp_path, read=read or (lambda: dict(BOARD)),
                             on=on or (lambda unit: False), speed=lambda: speed, extra=lambda: {**EXTRA, **(extra or {})})


def test_a_first_series_has_nothing_to_compare(tmp_path):
    found = made(tmp_path)
    assert found.check(SOTTR, "boot-1") == []
    found.remember()
    kept = json.loads((tmp_path / "runs" / baseline.STATE).read_text())
    assert kept["Mesa"] == "Mesa 26.3.2" and kept["GPU speed"] == "8270" and "Flight Recorder" not in kept


def test_what_changed_since_the_last_series_is_named(tmp_path):
    found = made(tmp_path)
    found.check(SOTTR, "boot-1")
    found.remember()
    later = made(tmp_path, read=lambda: {**BOARD, "Mesa": "Mesa 26.3.3"}, speed=7810.0)
    assert later.check(SOTTR, "boot-2") == ["Mesa is Mesa 26.3.3. In the last series: Mesa 26.3.2.",
                                            "The GPU's speed is 7810 GFLOPS. In the last series: 8270."]


def test_the_speed_is_measured_once_a_start_and_small_steps_never_add_up(tmp_path):
    speeds = iter([8270.0, 8300.0])
    found = baseline.Baseline(tmp_path / "runs", tmp_path, read=lambda: dict(BOARD), on=lambda unit: False,
                              speed=lambda: next(speeds), extra=dict)
    assert found.check(SOTTR, "boot-1") == [] and found.check(SOTTR, "boot-1") == []      # measured once
    found.remember()
    assert found.check(SOTTR, "boot-2") == [] and found.now["GPU speed"] == "8270"
    none = baseline.Baseline(tmp_path / "other", tmp_path, read=dict, on=lambda unit: False, speed=lambda: None, extra=dict)
    assert none.check(SOTTR, "boot-1") == [baseline.NO_VKPEAK]


def test_an_update_waiting_or_running_stops_it(tmp_path):
    found = made(tmp_path, read=lambda: {**BOARD, "Update waiting": "45.20261220"}, on=lambda unit: unit == ready.UPDATING)
    assert found.check(SOTTR, "boot-1") == ["An update of Bazzite waits for a restart.",
                                            "Bazzite is updating now. Wait until it is done."]


def test_the_games_language_must_be_english(tmp_path):
    settings = tmp_path / "UserSettings.json"
    options = [{"name": "VoiceOver", "value": "en-us"}, {"name": "Subtitles", "value": "tr-tr"},
               {"name": "OnScreen", "value": "en-us"}]
    settings.write_text(json.dumps({"data": [{"group_name": "/language", "options": options}]}), encoding="utf-8")
    assert baseline.languages(CYBERPUNK, settings) == ["Cyberpunk 2077's subtitles are tr-tr. They must be English."]
    assert baseline.languages(SOTTR, settings) == [] and baseline.languages(CYBERPUNK, tmp_path / "none") == []


def test_the_desktop_must_be_1920_x_1080_at_100(tmp_path):
    wrong = {"Screen": "3840x2160 at 120 Hz", "Display scale": "200%"}
    lines = ["Screen is 3840x2160 at 120 Hz. It must be 1920x1080.", "Display scale is 200%. It must be 100%."]
    assert made(tmp_path, extra=wrong).check(SOTTR, "boot-1") == lines             # a first series too
    good = made(tmp_path)
    good.check(SOTTR, "boot-1")
    good.remember()
    assert made(tmp_path, extra=wrong).check(SOTTR, "boot-1") == lines             # one line each, not two
    assert made(tmp_path, extra={"Screen": "1920x1080 at 120 Hz"}).check(SOTTR, "boot-1") == [
        "Screen is 1920x1080 at 120 Hz. In the last series: 1920x1080 at 60 Hz."]
    assert baseline.desktop("1920x1080 at 60 Hz, 2560x1440 at 60 Hz", "100%, 100%") == {
        "Screen": "Screen is 1920x1080 at 60 Hz, 2560x1440 at 60 Hz. It must be 1920x1080."}
    assert baseline.desktop("—", "—") == {}


def test_what_the_board_runs_with(tmp_path):
    (tmp_path / "cmdline").write_text("BOOT_IMAGE=x rhgb mitigations=off zswap.enabled=0\n")
    assert baseline.mitigations(tmp_path) == "off"
    (tmp_path / "cmdline").write_text("BOOT_IMAGE=x rhgb\n")
    assert baseline.mitigations(tmp_path) == "default"
    screens = {"outputs": [{"enabled": True, "currentModeId": "23", "scale": 1,
                            "modes": [{"id": "23", "size": {"width": 1920, "height": 1080}, "refreshRate": 60.0}]},
                           {"enabled": False, "currentModeId": "1", "scale": 2, "modes": []}]}
    assert baseline.screen(lambda *_a, **_k: json.dumps(screens)) == ("1920x1080 at 60 Hz", "100%")
    assert baseline.screen(lambda *_a, **_k: "") == ("—", "—")
    out = "device       = AMD BC-250 (RADV GFX1013)\n\nfp32-scalar  = 8245.34 GFLOPS\n"
    assert baseline.re.search(r"fp32-scalar\s*=\s*([\d.]+)", out)[1] == "8245.34"


def test_the_question_pauses_what_runs():
    rows = ready.rows(lambda unit: True, lambda: None)
    assert [(row.key, row.closes, row.units) for row in rows] == [(ready.RECORDER, True, []), (ready.UPDATES, True, [])]
    assert rows[1].note == "Asks for your password. Back after the series"
    assert ready.rows(lambda unit: False, lambda: None) == []


def test_the_open_portal_is_asked_to_close_unless_it_is_busy():
    idle, busy = ready.rows(lambda unit: False, lambda: False), ready.rows(lambda unit: False, lambda: True)
    assert [(row.key, row.name, row.closes, row.units) for row in idle] == [
        (ready.PORTAL, "Close BC250 Bazzite Suite", True, [])]
    assert busy[0].closes is False and busy[0].note == "Busy with an install or a download"
    asked = []
    assert ready.portal_busy(lambda app, message: asked.append((app, message)) or "no") is False
    assert ready.portal_busy(lambda app, message: "") is None and ready.portal_busy(lambda app, message: None) is None
    assert ready.quit_portal(lambda app, message: "yes") and not ready.quit_portal(lambda app, message: "no")
    assert asked == [("bc250-bazzite-suite", "busy")]
