# SPDX-License-Identifier: GPL-3.0-or-later
"""Cyberpunk 2077 from Heroic: Steam's shortcut to it, its prefix in Heroic's settings, its settings file, its folder
per run and its frames.csv, and a series with nobody at the keys."""

from __future__ import annotations

import json
import struct

import pytest
from fake_game import FakeCyberpunk, cyberpunk_settings

from game_benchmark import frames, games, runner
from game_benchmark.profiles import CYBERPUNK, POINTER

HEROIC_CONFIG = ".var/app/com.heroicgameslauncher.hgl/config/heroic/GamesConfig"


def shortcuts(*entries: tuple[int, str, str]) -> bytes:
    """Steam's binary shortcuts.vdf with an entry per (appid, Exe, LaunchOptions)."""
    def text(name: str, value: str) -> bytes:
        return b"\x01" + name.encode() + b"\0" + value.encode() + b"\0"
    body = b""
    for n, (appid, exe, options) in enumerate(entries):
        body += (b"\x00" + str(n).encode() + b"\0" + b"\x02appid\0" + struct.pack("<I", appid)
                 + text("AppName", "A game") + text("Exe", exe) + text("LaunchOptions", options)
                 + b"\x00tags\0\x08" + b"\x08")
    return b"\x00shortcuts\0" + body + b"\x08\x08"


def test_steam_starts_it_through_heroic_s_shortcut(tmp_path):
    config = tmp_path / ".local/share/Steam/userdata/1/config"
    config.mkdir(parents=True)
    config.joinpath("shortcuts.vdf").write_bytes(shortcuts(
        (1, '"flatpak"', "run com.heroicgameslauncher.hgl --no-gui heroic://launch?appName=1207664663&runner=gog"),
        (4052902241, '"flatpak"', "run com.heroicgameslauncher.hgl --no-gui --no-sandbox "
                                  '"heroic://launch?appName=1423049311&runner=gog"')))
    assert games.launch_address(tmp_path, CYBERPUNK) == "steam://rungameid/17407082579013664768"


def test_without_the_shortcut_there_is_no_way_to_start_it(tmp_path):
    assert games.launch_address(tmp_path, CYBERPUNK) is None


def test_the_prefix_is_where_heroic_keeps_it(tmp_path):
    pfx = tmp_path / "Games/Heroic/Prefixes/Cyberpunk 2077"
    assert games.prefix(tmp_path, CYBERPUNK) is None
    config = tmp_path / HEROIC_CONFIG
    config.mkdir(parents=True)
    config.joinpath("1423049311.json").write_text(json.dumps({"1423049311": {"winePrefix": str(pfx)}}),
                                                  encoding="utf-8")
    assert games.prefix(tmp_path, CYBERPUNK) is None            # before its first start
    pfx.mkdir(parents=True)
    pfx.joinpath("user.reg").write_text("WINE REGISTRY Version 2\n", encoding="utf-8")
    assert games.prefix(tmp_path, CYBERPUNK) == pfx


def test_the_agreed_settings_are_written_with_their_place_in_a_list(tmp_path):
    path = tmp_path / "UserSettings.json"
    path.write_text(json.dumps(cyberpunk_settings(**{"/graphics/presets/ResolutionScaling": "FSR2",
                                                    "/graphics/advanced/LODPreset": "Low"})), encoding="utf-8")
    assert games.write_settings(path, CYBERPUNK) == 2
    options = {f"{g['group_name']}/{o['name']}": o for g in json.loads(path.read_text())["data"] for o in g["options"]}
    assert options["/graphics/presets/ResolutionScaling"]["value"] == "Off"
    assert options["/graphics/advanced/LODPreset"] == {"name": "LODPreset", "type": "string_list", "value": "High",
                                                        "index": 2, "values": ["Low", "Medium", "High"]}
    assert games.write_settings(path, CYBERPUNK) == 0


def test_settings_without_an_agreed_value_are_refused(tmp_path):
    path = tmp_path / "UserSettings.json"
    data = cyberpunk_settings()
    data["data"][0]["options"].pop(0)
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(games.GameError, match="lack /graphics/presets/QuickPresets"):
        games.write_settings(path, CYBERPUNK)
    with pytest.raises(games.GameError, match="Start the game once"):
        games.write_settings(tmp_path / "missing.json", CYBERPUNK)


def test_a_run_folder_is_counted_when_it_comes_and_when_it_ends(tmp_path):
    assert games.run_folders(tmp_path / "none") == (0, 0)
    (tmp_path / "benchmark_1").mkdir()
    assert games.run_folders(tmp_path) == (1, 0)
    (tmp_path / "benchmark_1" / games.SUMMARY).write_text("{}", encoding="utf-8")
    assert games.run_folders(tmp_path) == (1, 1)


def test_a_series_runs_five_times_and_four_count(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    done = []
    found.done.connect(lambda *args: done.append(args))
    found.start(threaded=False)
    assert done == [(True, "4 runs count. Compare shows them.")]
    assert len(found.copied) == 4 and all(games.FRAMETIMES in path.name for path in found.copied)
    log = frames.read(found.copied[0])
    assert log.game == "Cyberpunk2077" and len(log.times) == 400
    first = ["space", "space", "left", "left", "up", "up", "up", "up", "enter", "3", "3", "3", "b", "enter"]
    assert machine.pressed[:len(first)] == first and machine.pressed.count("b") == 5 and not machine.on
    assert machine.pointer >= 6                 # before every way through the main menu
    options = {f"{g['group_name']}/{o['name']}": o["value"]
               for g in json.loads(machine.settings_file.read_text())["data"] for o in g["options"]}
    assert options["/graphics/presets/ResolutionScaling"] == "Off"


def test_a_run_with_upscaling_stops_the_series(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    machine.wrong = {"FSR2Enabled": True}
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    done = []
    found.done.connect(lambda *args: done.append(args))
    found.start(threaded=False)
    assert done == [(False, "The run had other settings: FSR2Enabled.")] and not found.copied


def test_heroic_without_mangohud_stops_before_the_first_run(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    machine.logged = False                      # 18-12-2026: Heroic started it without MangoHud
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    done = []
    found.done.connect(lambda *args: done.append(args))
    found.start(threaded=False)
    assert done == [(False, "MangoHud writes no log of Cyberpunk 2077. Turn MangoHud on with MANGOHUD=1 in the "
                            "game's environment variables in Heroic.")]
    assert machine.runs == 0


def test_the_pointer_step_presses_no_key():
    assert POINTER in dict(CYBERPUNK.to_benchmark) and all(name != POINTER for name, _wait in CYBERPUNK.launcher)
