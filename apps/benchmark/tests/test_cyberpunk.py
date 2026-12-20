# SPDX-License-Identifier: GPL-3.0-or-later
"""Cyberpunk 2077 from GOG: its start with umu-run, its prefix in Heroic's settings, its settings file, its folder
per run and its frames.csv, and a series with nobody at the keys."""

from __future__ import annotations

import json
import re

import pytest
from fake_game import FakeCyberpunk, cyberpunk_settings

from game_benchmark import frames, games, runner
from game_benchmark.profiles import CYBERPUNK, LOADED, POINTER

HEROIC_CONFIG = ".var/app/com.heroicgameslauncher.hgl/config/heroic/GamesConfig"


def install(home, arguments: str = "") -> None:
    """Heroic's files with the game, as Heroic wrote them on a BC-250."""
    heroic, folder = home / HEROIC_CONFIG.removesuffix("/GamesConfig"), home / "Games/Heroic/Cyberpunk 2077"
    files = {
        heroic / "store_cache/gog_library.json": {"games": [{"app_name": CYBERPUNK.heroic, "title": "Cyberpunk 2077"}]},
        heroic / "store_cache/umu.json": {f"gog_{CYBERPUNK.heroic}": "umu-1091500"},
        heroic / "gog_store/installed.json": {"installed": [
            {"platform": "windows", "install_path": str(folder), "is_dlc": False, "appName": CYBERPUNK.heroic}]},
        heroic / f"GamesConfig/{CYBERPUNK.heroic}.json": {CYBERPUNK.heroic: {
            "launcherArgs": arguments, "winePrefix": str(home / "Games/Heroic/Prefixes/Cyberpunk 2077")}},
        folder / f"goggame-{CYBERPUNK.heroic}.info": {"playTasks": [
            {"category": "game", "path": "bin\\x64\\Cyberpunk2077.exe", "type": "FileTask"}]},
        folder / "bin/x64/Cyberpunk2077.exe": {}}
    for path, data in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize("arguments", ["", "--launcher-skip"])
def test_umu_run_starts_it_without_steam_or_heroic(tmp_path, monkeypatch, arguments):
    install(tmp_path, arguments)
    started = []
    monkeypatch.setattr(runner.umu, "available", lambda: True)
    monkeypatch.setattr(runner.umu, "start", lambda game, app_id: started.append((game, app_id)))
    monkeypatch.setattr(runner, "xdg_open", lambda address: pytest.fail(address))
    assert runner.Machine(tmp_path).launch(CYBERPUNK) == ""
    (game, app_id), = started
    assert app_id == "bc250-game-benchmark" and game.program.name == "Cyberpunk2077.exe"
    assert game.arguments == ["--launcher-skip"] and game.variables == {"MANGOHUD": "0"}


def test_why_it_cannot_start(tmp_path, monkeypatch):
    machine = runner.Machine(tmp_path)
    assert machine.launch(CYBERPUNK) == "Cyberpunk 2077 from GOG is not installed. Install it with Heroic first."
    install(tmp_path)
    monkeypatch.setattr(runner.umu, "available", lambda: False)
    assert machine.launch(CYBERPUNK) == "Not installed: umu-run"
    (tmp_path / "Games/Heroic/Cyberpunk 2077/bin/x64/Cyberpunk2077.exe").unlink()
    assert machine.launch(CYBERPUNK) == "Cyberpunk 2077 cannot start. Its program is not there."


def test_the_window_is_the_game_s_and_not_its_error_reporter_s():
    """The two titles, read on the Bazzite board on 19-12-2026: the keys went to the reporter's hidden window."""
    assert re.search(CYBERPUNK.window, "Cyberpunk 2077 (C) 2020 by CD Projekt RED")
    assert not re.search(CYBERPUNK.window, r"X:\Games\Heroic\Cyberpunk 2077\bin\x64\REDEngineErrorReporter.exe")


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


def test_the_pointer_step_presses_no_key():
    assert POINTER in dict(CYBERPUNK.to_benchmark) and all(name != POINTER for name, _wait in CYBERPUNK.launcher)


@pytest.mark.parametrize("loads, least, most", [(14.0, 14, 17), (45.0, 45, 48), (None, 20, 21), (2.0, 20, 21)])
def test_the_way_back_waits_for_the_loading_screen(tmp_path, qapp, loads, least, most):
    machine = FakeCyberpunk(tmp_path / "board")
    machine.loads = loads                               # a short and a long one, no GPU load, and one nobody saw
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    found._keys((("enter", 0), (LOADED, 20.0)))
    assert least <= machine.clock - machine.keys_at[-1][1] <= most
