# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/move_requirement.py on a fake PyPI and a small copy of the suite, no network: the new cap, a "<=" cap
refused, a move that writes the requirements, the catalog and the CHANGELOGs and names what is left, and a dry run
that writes nothing."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_upstream  # noqa: E402
import move_requirement  # noqa: E402

FILE = [{"filename": "x.whl", "yanked": False}]
START = "Changelog: 01-12-2026 10:00:00\n\nRelease 0.1.0.\n"
CATALOG = """# SPDX-License-Identifier: GPL-3.0-or-later
[[dependency]]
name = "PyQt6"
description = "Qt."

[[dependency.source]]
owner = "portal"
specifier = ">=6.11,<7"

[[dependency]]
name = "cryptography"
description = "Ciphers."

[[dependency.source]]
owner = "alpha"
specifier = ">=44,<51"

[[dependency.source]]
owner = "beta"
specifier = ">=42,<51"

[[dependency.source]]
owner = "gamma"
specifier = ">=42,<52"
"""


def pypi(*versions: str):
    def get(url: str) -> bytes:
        return json.dumps({"releases": {version: FILE for version in versions}}).encode()
    return get


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def suite(tmp_path: Path) -> Path:
    """The portal, core, three apps with cryptography (gamma already takes 51), Nexus Dependencies and a wiki page."""
    write(tmp_path / "portal" / "requirements.txt", "# SPDX-License-Identifier: GPL-3.0-or-later\nPyQt6>=6.11,<7\n")
    write(tmp_path / "portal" / "apps.toml", '[apps.alpha]\nname = "BC-250 Alpha"\n\n[apps.beta]\nname = "BC-250 Beta"'
                                             '\n\n[apps.gamma]\nname = "BC-250 Gamma"\n')
    write(tmp_path / "core" / "pyproject.toml", '[project]\ndependencies = ["PyQt6>=6.11,<7"]\n')
    for key, specifier in (("alpha", ">=44,<51"), ("beta", ">=42,<51"), ("gamma", ">=42,<52")):
        write(tmp_path / "apps" / key / "requirements.txt", f"PyQt6>=6.11,<7\ncryptography{specifier}\n")
        write(tmp_path / "apps" / key / "CHANGELOG", START)
    write(tmp_path / move_requirement.CATALOG, CATALOG)
    write(tmp_path / "dev" / "deps" / "CHANGELOG", START)
    write(tmp_path / "docs" / "apps" / "beta.md", "Beta needs `cryptography>=42,<51`.\n")
    return tmp_path


@pytest.mark.parametrize("bound, latest, new", [
    ("51", "51.0.1", "52"), ("7", "7.0", "8"), ("6.12", "6.12.1", "6.13"), ("2", "3.1", "4"), ("1.4", "2", "2.1")])
def test_the_new_cap_is_just_above_the_release(bound, latest, new):
    assert move_requirement.new_cap(bound, latest) == new


def test_a_less_or_equal_cap_is_refused():
    requirement = check_upstream.Requirement("alpha", "cryptography", ">=42,<=51.0", Path("requirements.txt"))
    with pytest.raises(check_upstream.CheckError, match="no plain < cap"):
        move_requirement.raised(requirement, "51.1")


def test_move_raises_the_caps_that_leave_the_release_out(tmp_path, capsys):
    root = suite(tmp_path)
    before = {path: path.read_text(encoding="utf-8") for path in root.rglob("*") if path.is_file()}
    assert move_requirement.move("cryptography", pypi("50.0.2", "51.0.1"), dry_run=True, suite=root) is True
    assert {path: path.read_text(encoding="utf-8") for path in before} == before      # a dry run writes nothing
    out = capsys.readouterr().out
    assert "would raise the cap to take 51.0.1" in out and "BC-250 Alpha: >=44,<51 -> >=44,<52" in out
    assert "Gamma" not in out

    assert move_requirement.move("cryptography", pypi("51.0.1"), suite=root, stamp="09-12-2026 12:00:00") is True
    assert (root / "apps" / "alpha" / "requirements.txt").read_text() == "PyQt6>=6.11,<7\ncryptography>=44,<52\n"
    assert (root / "apps" / "beta" / "requirements.txt").read_text() == "PyQt6>=6.11,<7\ncryptography>=42,<52\n"
    catalog = (root / move_requirement.CATALOG).read_text()
    assert catalog == CATALOG.replace('"alpha"\nspecifier = ">=44,<51"', '"alpha"\nspecifier = ">=44,<52"').replace(
        '"beta"\nspecifier = ">=42,<51"', '"beta"\nspecifier = ">=42,<52"')
    assert (root / "apps" / "beta" / "CHANGELOG").read_text() == (
        "Changelog: 09-12-2026 12:00:00\n\nAdded. The requirements accept cryptography 51.0.1. The specifier moved "
        "from >=42,<51 to >=42,<52. Not tried on a board yet.\n\n" + START)
    assert (root / "apps" / "gamma" / "CHANGELOG").read_text() == START
    assert (root / "dev" / "deps" / "CHANGELOG").read_text().startswith(
        "Changelog: 09-12-2026 12:00:00\n\nFixed. The catalog accepts cryptography 51.0.1 for BC-250 Alpha and "
        "BC-250 Beta, as their requirements do.\n\n")
    out = capsys.readouterr().out
    assert "docs/apps/beta.md:1:" in out and "requirements.txt" not in out.split("to look at by hand")[1]

    assert move_requirement.move("cryptography", pypi("51.0.1"), suite=root) is False      # taken now
    assert "every requirement takes it" in capsys.readouterr().out


def test_a_cap_that_cannot_be_rewritten_changes_no_file(tmp_path):
    root = suite(tmp_path)
    write(root / move_requirement.CATALOG, CATALOG.replace('"beta"\nspecifier = ">=42,<51"', '"beta"\nspecifier = "x"'))
    with pytest.raises(check_upstream.CheckError, match="the catalog has no cryptography >=42,<51 for beta"):
        move_requirement.move("cryptography", pypi("51.0.1"), suite=root)
    assert (root / "apps" / "alpha" / "requirements.txt").read_text() == "PyQt6>=6.11,<7\ncryptography>=44,<51\n"


def test_main_needs_a_package_the_apps_require(monkeypatch, capsys):
    assert move_requirement.main([]) == 2 and "Name the Python packages" in capsys.readouterr().err
    monkeypatch.setattr(move_requirement, "move", lambda name, dry_run: (_ for _ in ()).throw(
        check_upstream.CheckError(f"no app requires {name}")))
    assert move_requirement.main(["leftpad"]) == 2
    assert "leftpad could not be moved: no app requires leftpad" in capsys.readouterr().err
