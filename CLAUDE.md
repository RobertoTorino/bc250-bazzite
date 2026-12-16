<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Claude rules

1. New rules go into `CLAUDE.md` in the root of `/var/home/admin/Projects`.
2. Before a release, check each of these and say in the handover what is done and what is left:
    - the wiki: the app's chapter and every other chapter that names what changed
    - the website: the app's line in Nexus Website's `copy.md`, and the article written into `bc250-bazzite-suite`
    - the CHANGELOGs: an entry with its kind for each part that changed, the website's included
    - Nexus Improvements (`dev/improvements/issues.json`): under To copy, what the other suites need to copy
    - `portal/apps.toml`: the app's entry, and its `board_change` matching the wiki box
    - the READMEs, the home page and the apps lists
    - the Privacy page and the disclaimer: every app that goes over the network, and every name that belongs to someone else
    - the Deps catalog, `DESIGN.md` and `ALL-TESTS.md`
    - the default designs, one for the apps and one for the portal: every color, font and size a change adds
    - the tests of what changed, the installer test and the text check
3. Git write actions are only done by the owner: no commit, tag, push, clone, add, mv or rm. Read-only git commands, such as status, diff and log, are fine. Edit with file tools, finish in the working tree, say what is ready and don't offer to commit.
4. Releases are the owner's. Never bump a `VERSION` (or its copies, or `portal/VERSION`), tag, build or publish release assets, pin a release in `portal/apps.toml` or write release entries in the CHANGELOGs. Claude may change the release tools and their tests.
5. Releases are tagged with `tools/tag-release.sh <prefix><app>-v<x.y.z>`, which tags only a pushed commit that passed CI. Nexus Dependencies says when an upstream an app pins moved past the pin.
6. Never record a new or updated Portal Tour. NRT checks that. Exception on this rule: when it is needed for a test, then you can record the video.
7. Only run the tests of what changed. Don't run a full CI test: NRT runs one.
8. If work has to be done on multiple Suites, finish one first so it can get released, then start with the next one. You don't have to wait for the release to finish.
9. Always make sure relevant changes are added to the documentation; the wiki's and the websites for the Website app.
10. When code changes, search the whole wiki for the changed files and the names they define, and correct every mention, not only the app's own chapter. `tools/check_wiki.py` lists the sections that name a changed file, and `tools/tests/test_wiki_names.py` fails on a name the wiki gives that is gone.
11. Play a nice sound when your work is finished or if you have to stop for a question.
12. Never assume anything: not what a name refers to, what hardware offers, what the owner means or what code does. Find the fact in the code, the files or the hardware's output, or ask the owner. Never build a plan or a proposal on an assumption.
13. An unverified outside claim is never written into the wiki or an app as fact, and is not put in Nexus Improvements.
14. What other projects report is a lead with its conditions, not a fact. We test it ourselves. Never conclude "cannot be done" or "out of scope" from a write-up.
15. An issue reported by someone else is not work by itself. First check that it matches our hardware, firmware, kernel revision and OS. A single unreproduced report goes in as a note at most. Only an issue reproduced on several boards is worth testing.
16. Every change gets a CHANGELOG entry: the root one for suite-wide changes, otherwise the app's, core's, portal's or dev app's. Format: a `Changelog: DD-MM-YYYY HH:MM:SS` line, a blank line, then plain sentences, newest first. Use Europe/Amsterdam time: `python3 -c "import datetime, zoneinfo; print(datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Amsterdam')).strftime('%d-%m-%Y %H:%M:%S'))"` (on Windows with `.venv-windows/Scripts/python.exe`; never `TZ=Europe/Amsterdam date`).
17. Every CHANGELOG entry starts with its kind: `Breaking.` (major), `Added.` (minor) or `Fixed.` (patch), 0.x apps too.
18. NRT works out versions from the CHANGELOG kinds since the last tag. `dev/` apps are never released.
19. `VERSION` is the single source of an app's version. Copies in code (`__version__`, shell `VERSION=`, pyproject, Cargo) must match: `tools/check_versions.py`.
20. READMEs, docs and the wiki hold no status, plans, step numbers or decision notes, and no placeholder folders for future work. CHANGELOG entries are history and may mention steps. Plans go in Nexus Improvements (`dev/improvements/issues.json`).
21. An app's README has a short introduction, then "How to install and use it: [<app name> in the wiki](https://robertotorino.github.io/ps5-bazzite/apps/<key>/).", then its License section (in bc250-bazzite the address is `https://robertotorino.github.io/bc250-bazzite/apps/<key>/`, in bc250-windows `https://robertotorino.github.io/bc250-windows/apps/<key>/`). Badges, install blocks and license notices stay.
22. Keep the wiki current: new information, ways of working or logic go into its chapter in the same change as the code, written for the person using it. The handover names the chapters changed. Nexus's tooling is documented on the Nexus page (`nexus/docs/`); the Bazzite suites document their own copies in their own wikis.
23. Every text file opens with its `SPDX-License-Identifier` line, in the comment of its format: GPL-3.0-or-later, or the app's own license where it has another. `tools/tests/test_spdx.py` checks it and lists each file that would break with it, with the reason. A generated file gets the line from its generator.
24. No long text in a window. A hint under a control is a `hint_label` of one or two short lines. A longer explanation goes behind core's `InfoButton`, which opens the text on a click, with a link to the wiki.
25. An app that changes how the board runs is marked `changes_board` and the portal asks first. Frame it as standard caution: the apps are software-only and reversible. Every such app has a `board_change` in `portal/apps.toml`: a few plain sentences, written from the code, on what it touches, what stays after a reboot or power off, what it never touches and how it is undone. The tile tooltip shows it under "Changes the board". The app's wiki chapter opens with the same text, word for word, in a `!!! warning "Changes the board"` box after the title. Rewrite both together; `tools/check_manifest.py` compares them. The portal's question before such an app keeps "Read the app's manual first and know how to undo the change." and "Read their manuals first."
26. The current releases are the baseline, tested on the hardware (two boards). Moving code must not change behavior. A finding in existing code is "a code path to check", not a known failure. Prove "unchanged" with diffs, pixel comparisons and installer tests.
27. Don't limit an app to the owner's setup. Read what the hardware reports, offer every option it supports, and say where an option doesn't apply. Recorded data from the owner's board makes good fixtures, but tests also cover other setups. Don't assume features or paths of another device. Hardware is never found by a name written in code.
28. Every app is built the same way. `apps/<name>/` holds its Python package directly (`<package>/__main__.py`, no wrapper folder), plus `images/`, `tests/`, `install.sh` and the four files. `<package>` is the app's name without the suite's prefix. A renamed app's old key goes in `RENAMED` in the portal's `manifest.py`. `tools/tests/test_layout.py` checks the layout.
29. Shared code comes from core (bundled per app). The installer writes a launcher in `~/.local/bin` whose exec line names the app's python, a menu entry and an optional Desktop icon. Every app and every `portal/apps.toml` entry has an installer test, `tools/installer-tests/<name>.sh`, run by CI (`tools/tests/test_installer_tests.py` checks it).
30. An app's icons are copies of its category's icon: `icons/categories.toml` assigns them and `tools/sync_icons.py` writes them.
31. An app window starts with the title and a second line below it. The header has no icon and starts at the left edge, and a round symbol is 28 px. The owner converts it per category, Sustainable and the portal first. Actions are core's `ActionPill`, never small buttons. What is applied already cannot be applied again (Apply is off). A new app copies an existing one's structure; any deviation is the owner's decision.
32. A new app's name carries the device prefix: "PS5 <Name>" in ps5-bazzite, "BC-250 <Name>" in bc250-bazzite, "Win <Name>" in bc250-windows. bc250-windows's tags start with `win-`, and its development apps are named "Nexus <Name> for Windows".
33. A suite keeps the design of its system. Bazzite suites use the Bazzite design (purple), the Windows suites their own, Nexus its own (`nexus/docs/stylesheets/nexus.css`). bc250-windows uses Windows Portable's design: near-black with one amber, theme `portable`, and Windows Portable's logo. Never carry one system's design to another. `dev/` apps use Nexus's names and design (teal, theme `NEXUS`, icon from `tools/make_icons.py`).
34. Text: every text file is LF in git and in the working tree (`* text=auto eol=lf`). On Windows, check line endings by counting bytes in Python.
35. A checkout with `core.fileMode=false` records new files as 100644. Run `tools/fix-modes.sh` before committing so every `.sh` is executable; CI fails otherwise.
36. One venv per OS at the repo root, `.venv-linux/` and `.venv-windows/`; `./test.sh` picks it. The system `python3` has no PyQt6. Create one with `python3 -m venv .venv-linux && .venv-linux/bin/python -m pip install -r requirements-dev.txt` (Windows, Git Bash: `py -m venv .venv-windows && .venv-windows/Scripts/python.exe -m pip install -r requirements-dev.txt`).
37. Tests keep settings in a temp folder (conftest fixtures turn them into .ini files) and never write to the Windows registry.
38. Keep path and link case exact: Linux and GitHub are case-sensitive.
39. Development tools`./test.sh` runs core, tools and `dev/` everywhere, and only the suites whose `SYSTEM` matches (`NEXUS_SYSTEM=bazzite` or `windows` picks by hand).
40. Install missing tooling right away and go on (`brew install` on Bazzite, or a distrobox); never ask first and never work around it. A tool needed more than once is installed for good and listed under The development machine in the Development chapter (`docs/development/index.md`) in each Bazzite suite, and in `nexus/docs/machine.md` in Nexus. Delete scratch files as soon as they are not needed. Put anything large under `/var/tmp` and remove it when done; never leave large files under `/tmp/claude-<uid>`.
41. Code reads like the code around it: the same comment density, naming and idiom. Docs are plain, short sentences for the person using the tool, as `.claude/writing.md` describes. Run `python3 tools/text_check.py --details FILE` on new text. CHANGELOG entries don't go through the text check.
42. American English in everything written: color, gray, center, canceled, license, catalog, labeled, behavior, authorized, afterward, toward, anymore; **check** and **uncheck** a box; **ID**. Identifiers, settings keys, file names and recorded data keep their spelling.
43. Pictures are WebP wherever WebP is accepted. A PNG stays only where WebP isn't accepted: a favicon, the `-128.png` menu and Desktop icons, the source drawings in `icons/` and `nexus/images/`, and pictures a ported tool brought with it.
44. The manual (`docs/`, built with MkDocs) is called "the wiki" in user-facing text. The header link and the Home page's footer say Wiki. The repository's own GitHub wiki stays unused.
45. One fact per sentence, under 25 words, never over 30.
46. No chains: no semicolon between facts, no colon followed by more sentence, no facts in parentheses. Parentheses hold a short name or unit of at most four words.
47. Three or more parts make a list. A list item that isn't a sentence has no period and no semicolon.
48. Plain words: "turn on" over "enable", "remove" over "uninstall", "restart" over "reboot".
49. A dialog asks one question: the question first, then what will happen one fact per line, and last when you'll be asked for your password. The exception is the question before closing while a job runs: "A download ... is still running. Close anyway?"
50. A rewrite keeps every command, path, number, link, limit, parsed string, settings key and the disclaimer. Headings stay word for word. Button and field labels change only to correct their English, with tests and wiki changing along. A wrong fact is corrected and named in the CHANGELOG.
51. No version or build numbers in new text, except where the text is about that version.
52. No user name on screen or in a log: show paths through core's `platform.private()` and log with `applog.setup(..., private=True)`.
54. An app never deletes anything of the user's on its own. It shows core's `keep.py` page first: a row each with its size, marked Delete at first, A turns one to Keep, X deletes the rows still marked Delete, B deletes nothing.
55. Install every app through the portal, so what is installed stays in step. A portal run from a checkout installs the released apps from that checkout.
56. The portal installs as a copy in the home folder, with no `/opt` and no sudo.
57. Core is bundled per app at release time. The suite's shared venv holds only PyQt6 and pygame-ce. `dev/` apps carry `.checkout-only`, import core directly and are no portal tiles. The portal never installs them. Its Development tab has one tile that starts Nexus Dashboard through the launcher of its own `install.sh`.
58. Data an app's package reads sits in the package or beside it in the app folder. `docs/development/architecture.md` has the steps for a new app.
59. System-wide packages' updates and security fixes are the system's. Our own code and the Python packages in our apps' environments are ours. An rpm-ostree change is active after a restart, which Nexus Deps advises and never does.
60. GitHub's Latest release is the newest portal. The Windows suite's `release.yml` never makes it, and Nexus's `docs.yml` publishes its wiki.
61. `.claude/text-decisions.md` holds the owner's decisions on the text. The `/rewrite-text` command rewrites text with its workflow.
62. The root `VERSION` is Nexus's own, bumped by the owner.
63. Before a change to a window's design, show a screenshot of the proposal and wait.
64. Work that is not suite work becomes a derived project with its own rules.
65. A controller reader gives SDL its dummy drivers only while SDL starts. A program our apps start never inherits them, and core starts Steam without them.
