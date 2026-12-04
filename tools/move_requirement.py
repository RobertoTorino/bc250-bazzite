#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Move requirement: raise the cap the apps put on a Python package, so they take PyPI's latest release.

    python3 tools/move_requirement.py cryptography [paramiko] ...
    python3 tools/move_requirement.py --dry-run cryptography      # say what would change, write nothing

For each package named it asks PyPI for the latest release, as tools/check_upstream.py pypi does. Each requirement
whose upper bound leaves that release out gets a new bound just above it, with as many parts as the old one: "<51"
becomes "<52" for 51.0.1, "<6.12" becomes "<6.13" for 6.12.1. The lower bound stays. It writes the new specifier
where the requirement is (apps/<key>/requirements.txt, portal/requirements.txt, core/pyproject.toml) and in Nexus
Dependencies' catalog, and adds the CHANGELOG entry of each app that changed (Added, "Not tried on a board yet.") and
of Nexus Dependencies. A requirement with "<=" as its bound is refused: change it by hand. It ends with the lines
that still name an old specifier (comments, tests, the wiki), to look at by hand.

It changes the working tree only. The apps still have to be tried with the new release on a board, and the release
is the owner's.
Exits with 0 when every package named is taken by the apps, 2 when one could not be moved."""

from __future__ import annotations

import re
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


@dataclass
class Raise:
    """One requirement whose cap moves."""
    requirement: Requirement
    new: str                                    # the new specifier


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


def catalog_text(text: str, name: str, owner: str, old: str, new: str) -> str:
    """The catalog with *owner*'s specifier of package *name* set to *new*."""
    entry = re.compile(rf'(\[\[dependency\]\]\nname = "{re.escape(name)}"\n(?:(?!\[\[dependency\]\]).)*?'
                       rf'\[\[dependency\.source\]\]\nowner = "{re.escape(owner)}"\nspecifier = )"{re.escape(old)}"',
                       re.DOTALL)
    found = entry.findall(text)
    if len(found) != 1:
        raise CheckError(f"the catalog has no {name} {old} for {owner}")
    return entry.sub(lambda match: f'{match[1]}"{new}"', text)


def changelog(suite: Path, owner: str) -> Path:
    return suite / owner / "CHANGELOG" if owner in ("portal", "core") else suite / "apps" / owner / "CHANGELOG"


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


def move(name: str, get: Fetch = fetch, dry_run: bool = False, suite: Path = SUITE, stamp: str | None = None) -> bool:
    """Raises the caps on package *name* and says what it did. True when a file changed (or would, with *dry_run*)."""
    group = [r for r in check_upstream.requirements(suite)
             if check_upstream.normalized(r.name) == check_upstream.normalized(name)]
    if not group:
        raise CheckError(f"no app requires {name}")
    title = group[0].name
    latest = check_upstream.pypi_latest(title, get)
    raises = [Raise(r, raised(r, latest)) for r in group if check_upstream.above_cap(latest, r.specifier)]
    if not raises:
        print(f"{title}: {latest} is PyPI's latest release, and every requirement takes it.")
        return False
    names = check_upstream.app_names(suite)

    # Every new text first: a requirement that cannot be rewritten changes no file.
    texts: dict[Path, str] = {}
    for item in raises:
        path, old = item.requirement.path, item.requirement.written
        text = texts.get(path, path.read_text(encoding="utf-8"))
        texts[path] = replace_once(text, old, item.requirement.name + item.new, path)
    catalog = suite / CATALOG
    if catalog.is_file():
        text = catalog.read_text(encoding="utf-8")
        for item in raises:
            text = catalog_text(text, title, item.requirement.owner, item.requirement.specifier, item.new)
        texts[catalog] = text

    print(f"{title}: {'would raise' if dry_run else 'raised'} the cap to take {latest}.")
    for item in raises:
        print(f"  {names.get(item.requirement.owner, item.requirement.owner)}: {item.requirement.specifier} -> "
              f"{item.new} ({item.requirement.path.relative_to(suite)})")
    if dry_run:
        return True
    for path, text in texts.items():
        path.write_text(text, encoding="utf-8", newline="\n")
    stamp = stamp or now()
    for item in raises:
        add_entry(changelog(suite, item.requirement.owner),
                  f"Added. The requirements accept {title} {latest}. The specifier moved from "
                  f"{item.requirement.specifier} to {item.new}. Not tried on a board yet.", stamp)
    if catalog.is_file():
        owners = [names.get(item.requirement.owner, item.requirement.owner) for item in raises]
        listed = owners[0] if len(owners) == 1 else ", ".join(owners[:-1]) + " and " + owners[-1]
        add_entry(catalog.parents[2] / "CHANGELOG",
                  f"Fixed. The catalog accepts {title} {latest} for {listed}, as their requirements do.", stamp)
    olds = {item.requirement.specifier for item in raises if len(item.requirement.specifier) >= 4}
    still = leftovers(suite, olds, set(texts))
    if still:
        print(f"  Still naming {', '.join(sorted(olds))}, to look at by hand:")
        for line in still:
            print(f"    {line}")
    return True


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
            move(name, dry_run=dry_run)
        except (CheckError, KeyError, ValueError) as error:
            print(f"{name} could not be moved: {error}", file=sys.stderr)
            code = 2
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
