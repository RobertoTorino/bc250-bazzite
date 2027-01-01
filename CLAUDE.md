<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

## Working

1. Put new rules in the root `CLAUDE.md` in `/var/home/admin/Projects`.
2. Never assume what a name, hardware, owner, or code means or does. Verify it in code, files, or hardware output, or ask the owner. Never plan or propose based on an assumption.
3. Treat other projects' reports as leads, not facts. Test their claims under our conditions before adding them to the wiki or an app, or to Nexus Improvements. Never infer that something is impossible or out of scope from a write-up.
4. Verify reported issues against our hardware, firmware, kernel revision, and OS. An unreproduced report is at most a note; only issues reproduced on several boards warrant testing.
5. For work across Suites, finish one Suite first so it can be released, then start the next; don't wait for the release to finish. Non-Suite work becomes a derived project with its own rules.
6. Play a pleasant sound when work finishes or you must stop to ask a question.
7. Install missing tools immediately and continue (`brew install` on Bazzite or use a distrobox). Never ask first or work around missing tools. Permanently install tools used more than once and document them under The development machine in each Bazzite Suite's Development chapter (`docs/development/index.md`) and in Nexus's `nexus/docs/machine.md`.
8. Delete scratch files when no longer needed. Store large files under `/var/tmp` and remove them afterward; never leave large files under `/tmp/claude-<uid>`.

## Git, releases and versions

9. Only the owner performs Git write actions: commit, tag, push, clone, add, mv, or rm. Read-only commands (status, diff, log) are allowed. Edit with file tools, leave changes in the working tree, report what is ready, and don't offer to commit.
10. Releases belong to the owner. Never bump `VERSION` or its copies (including `portal/VERSION`), tag, build or publish release assets, pin releases in `portal/apps.toml`, or add release entries to CHANGELOGs. The root `VERSION` is Nexus's and is owner-managed. Claude may edit release tools and tests.
    - `tools/tag-release.sh <prefix><app>-v<x.y.z>` tags only a pushed commit that passed CI; bc250-windows tags use the `win-` prefix.
    - Nexus Dependencies records when an upstream app moves beyond its pinned version.
    - GitHub's Latest release is the newest portal. The Windows Suite's `release.yml` does not create it; Nexus's `docs.yml` publishes its wiki.
11. `VERSION` is the single source of truth for an app. Code copies (`__version__`, shell `VERSION=`, pyproject, Cargo) must match; `tools/check_versions.py` checks them. NRT derives versions from CHANGELOG kinds since the last tag. Apps in `dev/` are never released.
12. Every change needs a CHANGELOG entry: root for Suite-wide changes; otherwise the relevant app, core, portal, or dev app.
    - Start with `Changelog: DD-MM-YYYY HH:MM:SS`, then a blank line and plain sentences, newest first.
    - Start each entry with `Breaking.` (major), `Added.` (minor), or `Fixed.` (patch), including 0.x apps.
    - Use Europe/Amsterdam time: `python3 -c "import datetime, zoneinfo; print(datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Amsterdam')).strftime('%d-%m-%Y %H:%M:%S'))"`; on Windows use `.venv-windows/Scripts/python.exe`. Never use `TZ=Europe/Amsterdam date`.
    - Changelog entries are historical and may describe steps; they are exempt from the text check.

## Release checks and tests

14. Before a release, check every item below and state in the handover what is done and outstanding:
    - Wiki: the app's chapter and every other chapter naming changed items.
    - Website: the app's line in Nexus Website's `copy.md` and the article written into `bc250-bazzite-suite`.
    - CHANGELOGs: correctly typed entries for every changed part, including the website.
    - `portal/apps.toml`: app entry and `board_change` matching the wiki warning.
    - READMEs, home page, and app lists.
    - Privacy page and disclaimer: every networked app and every name belonging to someone else.
    - Deps catalog, `DESIGN.md`, and `ALL-TESTS.md`.
    - Default app and portal designs: every added color, font, and size.
    - Tests for changed code, installer test, and text check.
15. Run only tests for changed code. Never run full CI; NRT does that. Never record or update a Portal Tour, which NRT checks, except when a test requires video.
16. Current releases, tested on two boards, are the baseline. Moving code must preserve behavior. Describe findings in existing code as "a code path to check", not a known failure. Prove behavior is unchanged with diffs, pixel comparisons, and installer tests.

## Documentation

17. Keep the wiki current, along with the Website app's websites. Document new information, workflows, and logic in the relevant wiki chapter in the same change as the code, for the person using it. Name changed chapters in the handover.
    - When code changes, search the entire wiki for changed file names and names they define; update every mention, not just the app chapter.
    - `tools/check_wiki.py` lists sections naming changed files. `tools/tests/test_wiki_names.py` fails when the wiki names a removed item.
    - Document Nexus tools in `nexus/docs/`; each Bazzite Suite documents its own copies in its wiki.
18. The MkDocs manual (`docs/`) is called "the wiki" in user-facing text. The header link and Home page footer say Wiki. Do not use the repository's GitHub wiki.
19. READMEs and wiki pages contain no status, plans, step numbers, decision notes, or placeholder folders. Put plans in Nexus Improvements (`dev/improvements/issues.json`).
20. An app README has a short introduction, then `How to install and use it: [<app name> in the wiki](URL).`, then its License section. Use:
    - ps5-bazzite: `https://robertotorino.github.io/ps5-bazzite/apps/<key>/`
    - bc250-bazzite: `https://robertotorino.github.io/bc250-bazzite/apps/<key>/`
    - bc250-windows: `https://robertotorino.github.io/bc250-windows/apps/<key>/`
    Keep badges, install blocks, and license notices.
21. Every text file starts with the correct `SPDX-License-Identifier` comment: `GPL-3.0-or-later`, or the app's own license. `tools/tests/test_spdx.py` checks this and reports each failing file and reason. Generated files inherit the line from their generator.

## Text and files

22. Match surrounding code style, including comment density, naming, and idiom. Write docs in plain, short sentences for users, following `.claude/writing.md`. Check new text with `python3 tools/text_check.py --details FILE`. Owner text decisions are in `.claude/text-decisions.md`; `/rewrite-text` follows the rewrite workflow.
    - One fact per sentence, ideally under 25 words and never over 30.
    - Avoid chains: no semicolons between facts, colons followed by more sentences, or factual parentheses. Parentheses may contain a short name or unit of up to four words.
    - Use a list for three or more items. Non-sentence list items have no period or semicolon.
    - Prefer plain words: "turn on" over "enable", "remove" over "uninstall", and "restart" over "reboot".
    - Avoid version/build numbers unless the text concerns that version.
    - Use American English: color, gray, center, canceled, license, catalog, labeled, behavior, authorized, afterward, toward, anymore; use **check**/**uncheck** for boxes and **ID**. Preserve spelling in identifiers, settings keys, file names, and recorded data.
23. Rewrites must preserve every command, path, number, link, limit, parsed string, settings key, and disclaimer. Keep headings unchanged. Change button and field labels only to correct their English, and update related tests and wiki text. Correct wrong facts and identify the correction in the CHANGELOG.
24. Keep window text short. Use a one- or two-line `hint_label` under a control. Put longer explanations behind core's `InfoButton`, opened by click and linked to the wiki.
25. A dialog asks one question. Put the question first, then one fact per line describing what will happen, and last say when the password will be requested. Exception: the close-while-running prompt may say, "A download ... is still running. Close anyway?"
26. Use LF line endings in Git and the working tree (`* text=auto eol=lf`). On Windows, check line endings by counting bytes in Python. Match exact path and link case; Linux and GitHub are case-sensitive.
27. Use WebP wherever supported. Keep PNG only where WebP is unsupported: favicons, `-128.png` menu and Desktop icons, source drawings in `icons/` and `nexus/images/`, and images inherited from ported tools.

## Apps

28. Use the same app structure everywhere. `apps/<name>/` contains the Python package directly (`<package>/__main__.py`, no wrapper folder), plus `images/`, `tests/`, `install.sh`, and the four files. `<package>` is the app name without the Suite prefix.
    - Store package data inside the package or beside it in the app folder.
    - Put a renamed app's old key in `RENAMED` in the portal's `manifest.py`.
    - `tools/tests/test_layout.py` checks layout; `docs/development/architecture.md` explains new-app setup.
    - App icons copy their category icon. `icons/categories.toml` assigns them; `tools/sync_icons.py` creates the copies.
29. Shared code comes from core and is bundled per app at release. The Suite shared venv contains only PyQt6 and pygame-ce. Each installer creates a launcher in `~/.local/bin` whose exec line names the app's Python, a menu entry, and an optional Desktop icon. Every app and `portal/apps.toml` entry needs an installer test at `tools/installer-tests/<name>.sh`; CI runs it, and `tools/tests/test_installer_tests.py` checks it.
30. New app names include the device prefix: `PS5 <Name>` in ps5-bazzite, `BC-250 <Name>` in bc250-bazzite, and `Win <Name>` in bc250-windows. Windows development apps use `Nexus <Name> for Windows`.
31. Keep each Suite's system design; never transfer one system's design to another. Before changing a window design, show a screenshot of the proposal and wait.
    - Bazzite Suites use Bazzite purple.
    - Windows Suites use their own design.
    - bc250-windows uses Windows Portable's near-black design, one amber, `portable` theme, and Windows Portable logo.
    - Nexus uses `nexus/docs/stylesheets/nexus.css`.
    - `dev/` apps use Nexus names and design: teal, `NEXUS` theme, and icon from `tools/make_icons.py`.
32. Mark apps that change board behavior as `changes_board`; the portal must ask first. Explain that changes are software-only and reversible.
    - Every such app needs a `board_change` in `portal/apps.toml`, based on code. State what it touches, what survives restart or power-off, what it never touches, and how to undo it.
    - Show this text in the tile tooltip under "Changes the board" and word-for-word at the start of the app's wiki chapter, in a `!!! warning "Changes the board"` box after the title.
    - Update both together; `tools/check_manifest.py` compares them.
    - The portal prompt must retain "Read the app's manual first and know how to undo the change." and "Read their manuals first."
33. Support every option the hardware reports, not just the owner's setup, and state where options do not apply. Owner-board data can provide fixtures, but tests must cover other setups too. Never assume another device's features or paths, or identify hardware by a name in code.
34. Never show a user's name on screen or in logs. Display paths through core's `platform.private()` and log with `applog.setup(..., private=True)`.
35. Apps never delete user data automatically. First show core's `keep.py` page: one row per item with its size, initially marked Delete. A changes a row to Keep; X deletes rows still marked Delete; B deletes nothing.
36. A controller reader gives SDL dummy drivers only while SDL starts. Programs started by our apps must not inherit them; core starts Steam without them.
37. System-wide package updates and security fixes belong to the OS. Our code and app-environment Python packages are ours. An rpm-ostree change takes effect after restart; Nexus Deps advises but never performs it.

## Portal

38. Install all apps through the portal to keep installed versions in sync. A portal run from a checkout installs that checkout's released apps. Install the portal as a copy in the home folder, never under `/opt` and never with sudo.
39. `dev/` apps contain `.checkout-only`, import core directly, and never appear as portal tiles or get installed by the portal. The portal's Development tab has one tile that starts Nexus Dashboard through the launcher created by its `install.sh`.

## Development environment

40. Keep one venv per OS at the repo root: `.venv-linux/` and `.venv-windows/`. `./test.sh` selects it. The system `python3` must not have PyQt6. Create environments with:
    - Linux: `python3 -m venv .venv-linux && .venv-linux/bin/python -m pip install -r requirements-dev.txt`
    - Windows Git Bash: `py -m venv .venv-windows && .venv-windows/Scripts/python.exe -m pip install -r requirements-dev.txt`
41. `./test.sh` runs core, tools, and `dev/` everywhere, plus only Suites whose `SYSTEM` matches. Set `NEXUS_SYSTEM=bazzite` or `windows` to select manually.
42. Tests store settings in a temporary folder. `conftest` fixtures turn them into `.ini` files; tests never write to the Windows registry.
43. With `core.fileMode=false`, new files are recorded as `100644`. Run `tools/fix-modes.sh` before committing so every `.sh` is executable; CI fails otherwise.
