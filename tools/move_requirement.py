#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Move requirement: raise the cap the apps put on a Python package, so they take PyPI's latest release.

    python3 tools/move_requirement.py cryptography [paramiko] ...
    python3 tools/move_requirement.py --dry-run cryptography      # say what would change, write nothing

For each package named it asks PyPI for the latest release, as tools/check_upstream.py pypi does. Each requirement
whose upper bound leaves that release out gets a new bound just above it, with as many parts as the old one: "<51"
becomes "<52" for 51.0.1, "<6.12" becomes "<6.13" for 6.12.1. The lower bound stays. It writes the new specifier
where the requirement is (apps/<key>/requirements.txt, portal/requirements.txt, core/pyproject.toml) and in Nexus
Dependencies' catalog. The same requirement written out elsewhere ("PyQt6>=6.11,<7" in a requirements-dev.txt or a
wiki page) moves with it. Each folder that changed gets its CHANGELOG entry: Added for the requirements ("Not tried
on a board yet."), Fixed for the copies. A requirement with "<=" as its bound is refused: change it by hand.

Then it runs the tests of what changed, as ./test.sh does: Nexus Dependencies', each changed app's, core's and the
portal's, and tools/ for a change to core or the wiki. A failing test may still name the old specifier: read it from
the catalog or the requirements, never a copy. It ends with the lines that still name an old specifier (comments,
sample data), to look at by hand.

It changes the working tree only. The apps still have to be tried with the new release on a board, and the release
is the owner's.
Exits with 0 when every package named is taken by the apps and the tests pass, 2 when one could not be moved or a
test failed."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_upstream  # noqa: E402
from check_upstream import SUITE, CheckError, Fetch, Requirement, fetch  # noqa: E402
from move_pin import add_entry, now  # noqa: E402

CATALOG = Path("dev") / "deps" / "nexus_deps" / "catalogs" / "bc250-bazzite.toml"
LOOK_IN = ("apps", "core", "portal", "dev", "docs", "tools")    # where a line may still name an old specifier
SKIP_DIRS = {"__pycache__", "site-packages", "node_modules", ".git"}
VENVS = (".venv-linux/bin/python", ".venv/bin/python")           # as ./test.sh picks it


@dataclass
class Raise:
    """One requirement whose cap moves."""
    requirement: Requirement
    new: str                                    # the new specifier

    @property
    def written(self) -> str:
        return self.requirement.name + self.new


@dataclass
class Moved:
    """What a move did: whether a file changed, and whether the tests of what changed passed."""
    changed: bool
    passed: bool = True


def new_cap(bound: str, latest: str) -> str:
    """The cap just above *latest*, with as many parts as *bound*: ("51", "51.0.1") is "52"."""
    width = len(bound.split("."))
    parts = (list(check_upstream._version(latest)) + [0] * width)[:width]
    parts[-1] += 1
    return ".".join(str(p) for p in parts)


def raised(requirement: Requirement, latest: str) -> str:
    """The requirement's specifier with its cap moved above *latest*."""
    bound = check_upstream.cap(requirement.specifier)
    if bound is None or bound[0] != "<":
        raise CheckError(f"{requirement.written} in {requirement.path.name} has no plain < cap to raise: change it by "
                         "hand")
    parts = requirement.specifier.split(",")
    for at, part in enumerate(parts):
        if check_upstream.CAP.fullmatch(part):
            parts[at] = part.replace(bound[1], new_cap(bound[1], latest), 1)
    return ",".join(parts)


def replace_once(text: str, old: str, new: str, where: Path) -> str:
    if text.count(old) != 1:
        raise CheckError(f"{where} names {old} {text.count(old)} times, not once")
    return text.replace(old, new, 1)


def written_as(old: str) -> re.Pattern:
    """A requirement written out whole: "PyQt6>=6.11,<7", not part of "PyQt6-Charts>=6.11,<7" or "<70"."""
    return re.compile(rf"(?<![\w.-]){re.escape(old)}(?![\w.])")


def catalog_text(text: str, name: str, owner: str, old: str, new: str) -> str:
    """The catalog with *owner*'s specifier of package *name* set to *new*."""
    entry = re.compile(rf'(\[\[dependency\]\]\nname = "{re.escape(name)}"\n(?:(?!\[\[dependency\]\]).)*?'
                       rf'\[\[dependency\.source\]\]\nowner = "{re.escape(owner)}"\nspecifier = )"{re.escape(old)}"',
                       re.DOTALL)
    found = entry.findall(text)
    if len(found) != 1:
        raise CheckError(f"the catalog has no {name} {old} for {owner}")
    return entry.sub(lambda match: f'{match[1]}"{new}"', text)


def unit(suite: Path, path: Path) -> Path:
    """The folder a file belongs to, with its own CHANGELOG and tests: apps/<key>, dev/<key>, core, portal; the
    suite itself for the wiki and tools/."""
    parts = path.relative_to(suite).parts
    if parts[0] in ("apps", "dev") and len(parts) > 2:
        return suite / parts[0] / parts[1]
    if parts[0] in ("core", "portal"):
        return suite / parts[0]
    return suite


def copies(suite: Path) -> list[Path]:
    """Where a requirement is written out again: the requirements-dev.txt files and the wiki."""
    found = [path for folder in ("core", "portal", "tools", "apps", "dev") for path in
             sorted((suite / folder).rglob("requirements-dev.txt")) if not SKIP_DIRS & set(path.parts)]
    return found + sorted((suite / "docs").rglob("*.md"))


def test_folders(suite: Path, changed: set[Path]) -> list[Path]:
    """The test folders of what changed: Nexus Dependencies' (its catalog), each changed unit's, and tools/ when core
    (new_app.py reads its PyQt6) or the wiki (tools/tests reads it) changed."""
    units = {unit(suite, path) for path in changed}
    folders = {suite / CATALOG.parts[0] / CATALOG.parts[1]} | {u for u in units if u != suite}
    if suite in units or suite / "core" in units:
        folders.add(suite / "tools")
    return sorted(folder for folder in folders if (folder / "tests").is_dir())


def run_tests(suite: Path, folders: list[Path]) -> list[str]:
    """Runs each folder's tests as ./test.sh does. The folders whose tests failed, or why none could run."""
    python = next((suite / venv for venv in VENVS if (suite / venv).is_file()), None)
    if python is None:
        return ["the tests did not run: no venv in the checkout (see ./test.sh)"]
    environment = os.environ | {"QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1"}
    failed = []
    for folder in folders:
        print(f"  Testing {folder.relative_to(suite)} ...", flush=True)
        done = subprocess.run([str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider",
                               "-o", "tmp_path_retention_policy=failed", "tests"], cwd=folder, env=environment,
                              capture_output=True, text=True, check=False)
        if done.returncode != 0:
            failed.append(str(folder.relative_to(suite)))
            for line in done.stdout.splitlines():
                if line.startswith(("FAILED", "ERROR")):
                    print(f"    {line[:200]}")
    return failed


def leftovers(suite: Path, olds: set[str], skip: set[Path]) -> list[str]:
    """The lines that still name an old specifier, as "file:line: text". The CHANGELOGs are history and keep it."""
    lines = []
    for folder in LOOK_IN:
        for path in sorted((suite / folder).rglob("*")):
            if (path.suffix not in (".py", ".sh", ".md", ".toml", ".json", ".txt") or path.name == "CHANGELOG"
                    or path in skip or SKIP_DIRS & set(path.parts) or any("venv" in p for p in path.parts)):
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            lines += [f"{path.relative_to(suite)}:{number}: {line.strip()[:110]}"
                      for number, line in enumerate(text.splitlines(), 1) if any(old in line for old in olds)]
    return lines


def entry(sentences: list[str]) -> str:
    """One CHANGELOG entry of several sentences: the first kind leads, the others lose theirs."""
    return " ".join([sentences[0]] + [re.sub(r"^(Added|Fixed)\. ", "", s) for s in sentences[1:]])


def move(name: str, get: Fetch = fetch, dry_run: bool = False, suite: Path = SUITE, stamp: str | None = None,
         test: bool = True) -> Moved:
    """Raises the caps on package *name*, says what it did, and runs the tests of what changed."""
    group = [r for r in check_upstream.requirements(suite)
             if check_upstream.normalized(r.name) == check_upstream.normalized(name)]
    if not group:
        raise CheckError(f"no app requires {name}")
    title = group[0].name
    latest = check_upstream.pypi_latest(title, get)
    raises = [Raise(r, raised(r, latest)) for r in group if check_upstream.above_cap(latest, r.specifier)]
    if not raises:
        print(f"{title}: {latest} is PyPI's latest release, and every requirement takes it.")
        return Moved(False)
    names = check_upstream.app_names(suite)

    # Every new text first: a requirement that cannot be rewritten changes no file.
    texts: dict[Path, str] = {}
    for item in raises:
        path, old = item.requirement.path, item.requirement.written
        text = texts.get(path, path.read_text(encoding="utf-8"))
        texts[path] = replace_once(text, old, item.written, path)
    catalog = suite / CATALOG
    if catalog.is_file():
        text = catalog.read_text(encoding="utf-8")
        for item in raises:
            text = catalog_text(text, title, item.requirement.owner, item.requirement.specifier, item.new)
        texts[catalog] = text
    moves = {item.requirement.written: item.written for item in raises}
    copied: list[Path] = []
    for path in copies(suite):
        text = texts.get(path, path.read_text(encoding="utf-8"))
        new = text
        for old, written in moves.items():
            new = written_as(old).sub(written, new)
        if new != text:
            texts[path] = new
            copied.append(path)

    print(f"{title}: {'would raise' if dry_run else 'raised'} the cap to take {latest}.")
    for item in raises:
        print(f"  {names.get(item.requirement.owner, item.requirement.owner)}: {item.requirement.specifier} -> "
              f"{item.new} ({item.requirement.path.relative_to(suite)})")
    for path in copied:
        print(f"  the same requirement in {path.relative_to(suite)}")
    if dry_run:
        return Moved(True)
    for path, text in texts.items():
        path.write_text(text, encoding="utf-8", newline="\n")

    sentences: dict[Path, list[str]] = {}
    for item in raises:
        sentences.setdefault(unit(suite, item.requirement.path), []).append(
            f"Added. The requirements accept {title} {latest}. The specifier moved from {item.requirement.specifier} "
            f"to {item.new}. Not tried on a board yet.")
    if catalog.is_file():
        owners = [names.get(item.requirement.owner, item.requirement.owner) for item in raises]
        listed = owners[0] if len(owners) == 1 else ", ".join(owners[:-1]) + " and " + owners[-1]
        sentences.setdefault(unit(suite, catalog), []).append(
            f"Fixed. The catalog accepts {title} {latest} for {listed}, as their requirements do.")
    for path in copied:
        what = "The wiki names" if path.suffix == ".md" else "The development requirements accept"
        sentence = f"Fixed. {what} {title}'s new requirement, as the apps do."
        if sentence not in sentences.setdefault(unit(suite, path), []):
            sentences[unit(suite, path)].append(sentence)
    stamp = stamp or now()
    for folder, said in sentences.items():
        add_entry(folder / "CHANGELOG", entry(said), stamp)

    olds = {item.requirement.specifier for item in raises if len(item.requirement.specifier) >= 4}
    still = leftovers(suite, olds, set(texts))
    if still:
        print(f"  Still naming {', '.join(sorted(olds))}, to look at by hand:")
        for line in still:
            print(f"    {line}")
    if not test:
        return Moved(True)
    failed = run_tests(suite, test_folders(suite, set(texts)))
    if failed:
        print(f"  The tests of {', '.join(failed)} fail. A test may still name an old specifier: read it from the "
              "catalog or the requirements instead.")
    else:
        print("  The tests of what changed pass.")
    return Moved(True, not failed)


def main(argv: list[str] | None = None) -> int:
    argv = list(argv or [])
    dry_run = "--dry-run" in argv
    names = [a for a in argv if a != "--dry-run"]
    if not names:
        print("Name the Python packages to move, with --dry-run to only look.", file=sys.stderr)
        return 2
    code = 0
    for name in names:
        try:
            if not move(name, dry_run=dry_run).passed:
                code = 2
        except (CheckError, KeyError, ValueError) as error:
            print(f"{name} could not be moved: {error}", file=sys.stderr)
            code = 2
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
