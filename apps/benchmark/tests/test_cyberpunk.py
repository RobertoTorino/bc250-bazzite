# SPDX-License-Identifier: GPL-3.0-or-later
"""Cyberpunk 2077 from GOG: its start with umu-run, its prefix in Heroic's settings, its settings file, its folder
per run and its frames.csv, and a series with nobody at the keys."""

from __future__ import annotations

import json
import re

import pytest
from fake_game import FakeCyberpunk, FakeMachine, cyberpunk_settings

from game_benchmark import frames, games, runner
from game_benchmark.profiles import CYBERPUNK, POINTER, SOTTR, See

HEROIC_CONFIG = ".var/app/com.heroicgameslauncher.hgl/config/heroic/GamesConfig"


def install(home, arguments: str = "", profile=CYBERPUNK, program: str = "bin\\x64\\Cyberpunk2077.exe") -> None:
    """Heroic's files with the game, as Heroic wrote them on a BC-250."""
    heroic, folder = home / HEROIC_CONFIG.removesuffix("/GamesConfig"), home / "Games/Heroic" / profile.title
    files = {
        heroic / "store_cache/gog_library.json": {"games": [{"app_name": profile.heroic, "title": profile.title}]},
        heroic / "store_cache/umu.json": {f"gog_{profile.heroic}": "umu-test"},
        heroic / "gog_store/installed.json": {"installed": [
            {"platform": "windows", "install_path": str(folder), "is_dlc": False, "appName": profile.heroic}]},
        heroic / f"GamesConfig/{profile.heroic}.json": {profile.heroic: {
            "launcherArgs": arguments, "winePrefix": str(home / "Games/Heroic/Prefixes" / profile.title)}},
        folder / f"goggame-{profile.heroic}.info": {"playTasks": [
            {"category": "game", "path": program, "type": "FileTask"}]},
        folder / program.replace("\\", "/"): {}}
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


def test_shadow_of_the_tomb_raider_runs_from_gog_or_else_from_steam(tmp_path, monkeypatch):
    opened, started = [], []
    monkeypatch.setattr(runner.umu, "available", lambda: True)
    monkeypatch.setattr(runner.umu, "start", lambda game, app_id: started.append(game))
    monkeypatch.setattr(runner, "xdg_open", opened.append)
    steam = games.installed(tmp_path, SOTTR)
    assert steam.heroic == "" and runner.Machine(tmp_path).launch(steam) == ""
    assert opened == ["steam://rungameid/750920"] and started == []
    install(tmp_path, profile=SOTTR, program="SOTTR.exe")
    gog = games.installed(tmp_path, SOTTR)
    assert gog is SOTTR and runner.Machine(tmp_path).launch(gog) == "" and len(opened) == 1
    assert started[0].program.name == "SOTTR.exe" and started[0].variables == {"MANGOHUD": "0"}
    assert games.installed(tmp_path, CYBERPUNK) is CYBERPUNK            # Steam's does not run here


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
    assert done == [(False, "The run had other settings: FSR2Enabled. The game was ended.")] and not found.copied


def test_the_pointer_step_presses_no_key():
    names = [step[0] for step in CYBERPUNK.to_benchmark if not isinstance(step, See)]
    assert POINTER in names and all(name != POINTER for name, _wait in CYBERPUNK.launcher)


@pytest.mark.parametrize("intro, late", [(40.0, 0.0), (0.0, 12.0), (90.0, 3.0)])
def test_each_key_waits_for_its_screen_and_none_is_lost(tmp_path, qapp, intro, late):
    """21-12-2026: on timers the first Space came 40 s after the title screen could take it, and the keys for Settings
    came while the main menu was still building. The video skipped, a video that is over with a slow title screen, a
    long video skipped."""
    machine = FakeCyberpunk(tmp_path / "board")
    machine.intro, machine.late = intro, late
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    machine.launch(CYBERPUNK)
    started = machine.clock
    assert found._keys(CYBERPUNK.to_benchmark) and machine.runs == 1
    first = ["space", "space", "left", "left", "up", "up", "up", "up", "enter", "3", "3", "3", "b", "enter"]
    skipped = intro > 0                                 # Space skips the video; without one there is nothing to skip
    assert machine.pressed == (first if skipped else first[1:])
    title_key = machine.keys_at[1 if skipped else 0][1]
    assert 0 <= title_key - (started + late) <= 2.0     # Space as soon as the title screen takes it
    assert machine.first_key_at("left") - title_key >= 5.0      # the menu's keys only once it is built


def test_the_keys_stop_where_a_screen_does_not_come(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    machine.hidden = True
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    machine.launch(CYBERPUNK)
    started = machine.clock
    assert not found._keys(CYBERPUNK.to_benchmark)
    assert machine.pressed == [] and machine.clock - started >= 180


def test_a_run_that_starts_by_the_last_of_the_keys_pressed_again_counts(tmp_path, qapp):
    """21-12-2026: the keys pressed once more took 39 s, and the 30 s for the start ended while they were pressed."""
    machine = FakeMachine(tmp_path / "board")
    machine.on, machine.page = True, "display"
    found = runner.Series(SOTTR, machine, tmp_path / "runs")
    keys = (("enter", 20.0), ("r", 3.0))                # enter starts nothing in the fake game, R starts a run
    assert found._started(machine.folder, machine.log, 0, keys)
    assert machine.pressed == ["enter", "r"]
