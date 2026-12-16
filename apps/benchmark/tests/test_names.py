# SPDX-License-Identifier: GPL-3.0-or-later
"""One name for a game whose program has another name on each system."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from game_benchmark import logs, names
from samples import mangohud, presentmon

TOMB = "Shadow of the Tomb Raider"


def program(path: Path, mode: int = 0o755) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    path.chmod(mode)


def steam_game(library: Path, number: int, title: str, folder: str, *programs: str) -> None:
    apps = library / "steamapps"
    apps.mkdir(parents=True, exist_ok=True)
    escaped = title.replace('"', '\\"')
    (apps / f"appmanifest_{number}.acf").write_text(
        f'"AppState"\n{{\n\t"name"\t\t"{escaped}"\n\t"installdir"\t\t"{folder}"\n}}\n', encoding="utf-8")
    for name in programs:
        program(apps / "common" / folder / name)


@pytest.mark.parametrize("name, key", [
    ("Polaris-Win64-Shipping", "polaris"), ("TEKKEN 8", "tekken8"), ("game_dx12", "game"), ("Win64", "win64"),
    ("Cyberpunk 2077", "cyberpunk2077")])
def test_key(name, key):
    assert names.key(name) == key


@pytest.mark.parametrize("title, initials", [
    (TOMB, "sottr"), ("ShadowOfTheTombRaider", "sottr"), ("Red Dead Redemption 2", "rdr2"), ("TEKKEN 8", "")])
def test_initials(title, initials):
    assert names.initials(title) == initials


def test_steams_games_in_every_library(tmp_path):
    steam, other = tmp_path / ".local/share/Steam", tmp_path / "disk"
    steam_game(steam, 1, TOMB, "Tomb", "bin/ShadowOfTheTombRaider")
    steam_game(other, 2, 'The "Best" 8', "Best", "Polaris/Binaries/Win64/Polaris-Win64-Shipping.exe")
    (steam / "steamapps/libraryfolders.vdf").write_text(f'"0" {{ "path" "{other}" }}', encoding="utf-8")
    known = names.installed(tmp_path)
    assert known.titles == [TOMB, 'The "Best" 8']
    assert names.games(["SOTTR", "ShadowOfTheTombRaider", "Polaris-Win64-Shipping"], known) == {
        "SOTTR": TOMB, "ShadowOfTheTombRaider": TOMB, "Polaris-Win64-Shipping": 'The "Best" 8'}


def test_heroics_games(tmp_path):
    heroic = tmp_path / names.HEROIC[0]
    for path, data in (
            ("legendaryConfig/legendary/installed.json",
             {"Heather": {"title": "Red Dead Redemption 2", "install_path": str(tmp_path / "rdr")}}),
            ("gog_store/installed.json",
             {"installed": [{"appName": "7", "install_path": str(tmp_path / "cyber")}, {"appName": "8"}]}),
            ("store_cache/gog_library.json", {"games": [{"app_name": "7", "title": "Cyberpunk 2077"}]})):
        (heroic / path).parent.mkdir(parents=True, exist_ok=True)
        (heroic / path).write_text(json.dumps(data), encoding="utf-8")
    program(tmp_path / "rdr/RDR2.exe")
    program(tmp_path / "cyber/bin/x64/Cyberpunk2077.exe")
    assert names.games(["RDR2", "Cyberpunk2077"], names.installed(tmp_path)) == {
        "RDR2": "Red Dead Redemption 2", "Cyberpunk2077": "Cyberpunk 2077"}


def test_broken_files_give_no_games(tmp_path):
    heroic = tmp_path / names.HEROIC[1]
    (heroic / "gog_store").mkdir(parents=True)
    (heroic / "gog_store/installed.json").write_text("[", encoding="utf-8")
    assert names.installed(tmp_path) == names.Titles()


def test_nothing_is_joined_when_two_games_fit(tmp_path):
    steam = tmp_path / ".local/share/Steam"
    steam_game(steam, 1, "Son of the Test Run", "One", "game.exe")
    steam_game(steam, 2, TOMB, "Two", "game.exe")
    assert names.games(["SOTTR", "game"], names.installed(tmp_path)) == {"SOTTR": "SOTTR", "game": "game"}


def test_a_game_that_is_not_installed():
    """The two names of the logs come together, and the capitals do not matter."""
    found = names.games(["SOTTR", "ShadowOfTheTombRaider", "vkcube", "VKCube"], names.Titles())
    assert found == {"SOTTR": "ShadowOfTheTombRaider", "ShadowOfTheTombRaider": "ShadowOfTheTombRaider",
                     "vkcube": "vkcube", "VKCube": "vkcube"}


def test_the_logs_of_both_systems_are_one_game(tmp_path):
    steam_game(tmp_path / ".local/share/Steam", 1, TOMB, "Tomb", "bin/ShadowOfTheTombRaider")
    paths = [mangohud(tmp_path / "ShadowOfTheTombRaider_2026-12-16_16-20-30.csv", [10.0] * 200),
             presentmon(tmp_path / "run.csv", [12.0] * 200, "SOTTR.exe")]
    assert [entry.game for entry in logs.read(paths, names.installed(tmp_path))] == [TOMB, TOMB]
