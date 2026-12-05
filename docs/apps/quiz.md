<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![BC-250 PlayStation Quiz](../assets/quiz/bc250-playstation-quiz.webp){ .app-logo }

# BC-250 PlayStation Quiz

BC-250 PlayStation Quiz is a PlayStation quiz on **Bazzite** or any other Linux desktop. You play rounds of
PlayStation questions against the clock, in a category you choose. The app keeps your scores and the trophies of
perfect rounds.

The app does not change how the board runs. Nothing is installed system-wide and nothing is layered with
`rpm-ostree`.

## What it needs

- Python 3.10 or newer: Bazzite ships `python3`. The installer makes the app's own virtual environment with PyQt6
  in it (the wheel bundles Qt, with Qt Multimedia for the quiz music), so nothing else is needed.
- No network connection. The questions ship with the app.
- For Game Mode: Steam, for the non-Steam game the app adds.

## Install

In the [portal](../portal.md), click the Install button beside its icon. Or by hand: from the suite's
[Releases](https://github.com/RobertoTorino/bc250-bazzite/releases) page, download the
`bc250-quiz-v<version>.tar.gz` release and extract it. Run `install.sh` as your own user, without `sudo`:

```shell
./install.sh
```

It installs:

- `~/.local/share/bc250-playstation-quiz/app`: the app, and `venv` next to it with PyQt6.
- `~/.local/bin/bc250-playstation-quiz`: starts the window.
- An app menu entry ("BC-250 PlayStation Quiz", under Games) and an icon on the Desktop.
  `./install.sh --no-desktop-shortcut` leaves the Desktop icon out.

Install it again to update. Uninstall it in the portal, or with `./install.sh --uninstall`. That removes the app,
the venv, the launcher and the menu entry, and keeps your settings and scores. `./install.sh --uninstall --purge`
removes those too.

**Steam Game Mode:** in the app, click the **Menu** tile and choose **Add to Steam (Game Mode)**. It adds the app as a
non-Steam game for every Steam user on the board, with artwork drawn from the app's icon. Steam closes while its
shortcut file changes and starts again afterward, so do this from Desktop Mode. From Game Mode the app asks you to
switch. **Remove from Steam** takes it out again, artwork included. You can choose it only while the app is in Steam.

## Using it

The window opens with the **PlayStation Quiz** heading on a black background. Under it is a row of four tiles:

- **Quick Quiz** starts a quick round, also from Scores & Trophies.
- **Scores & Trophies** opens your scores.
- **Music On** or **Music Off** turns the music on or off.
- **Menu** holds Add to Steam, Remove from Steam, the project page and About.

Under the tiles the quiz opens on its categories. The tiles stay at the top on every page. You play one quiz at a
time. Quick Quiz is off during a round and on its results. Exit quiz, Change or Escape turn it on again.

Escape leaves a round for the categories and goes back from Scores & Trophies. On the categories it closes the
window. With a controller in Game Mode, Steam Input's default desktop layout does the work. The D-pad or the left
stick moves between the buttons, A (cross) presses one, and B (circle) is Escape. The keys 1 to 4 answer a question
when the layout has them.

### PlayStation Quiz

Pick a category (ALL, TRUE/FALSE, PS1 to PS5, PSVITA, PSP, CONTROLLER, GENERAL, DIALOGUE, APPS; the tooltip says
how many questions it has), or the **Quick Quiz** tile: 6 questions, nothing saved.

A round starts with 42 seconds on the clock. A right answer adds 5 seconds and the question's points (10); a
wrong answer or **Skip (-5s)** takes 5 seconds. The clock stops while an answer is shown and while the game is paused
(**Pause**, then **Resume**). The right answer turns green, a wrong choice orange, and for a wrong answer the right
one is named, with an explanation where the question has one. A question is not asked twice in one game until
the category's questions are used up.

The round ends when all its questions are answered, or when the clock runs out. The results show the right and
wrong answers, the time left, the total score with the share of right answers and, for a complete round, a review
with a bronze (50 % and more), silver (75 %) or gold (95 %) star. A round with every answer right is a **Perfect
round**: **Next round** then asks five questions more, with the score and the clock kept. Otherwise **Retry**
starts the category again from zero. **Change** picks another category.

Every finished round of a saved game adds a score to Scores & Trophies; a perfect round adds a Perfect trophy. The
quick quiz adds nothing. The music can be turned off with the **Music On / Music Off** tile, and the choice
is kept.

### Scores & Trophies

Open it with the **Scores & Trophies** tile. It shows your best score, the
top ten rounds with their category, round and time, and the trophies. **Clear scores** removes them all, after
asking. **Back** returns to the quiz.

## From the terminal

```bash
bc250-playstation-quiz              # the window
bc250-playstation-quiz --version    # the app's and core's version
```

The window opens once: a second launch (the menu entry, the Desktop icon, the Steam shortcut) brings the open
window to the front.

## Files

- `~/.local/share/bc250-playstation-quiz/scores.json`: the quiz scores and trophies.
- `~/.config/bc250-playstation-quiz/bc250-playstation-quiz.ini`: the window size and the music setting.
- Steam's `userdata/<user>/config/shortcuts.vdf` and `grid/`: the non-Steam game and its artwork, only when you
  choose Add to Steam, and removed again with Remove from Steam.

## Privacy

The app collects no personal data and sends none. It has no accounts, no analytics and no crash reporting. It
makes no network requests of its own. The Menu's project page opens in your browser when you click it. Your scores,
trophies and settings stay in the files above, in your home folder, and go with `--uninstall --purge`.

## When something does not work

- **No music:** the music needs an audio output and Qt Multimedia, which the PyQt6 wheel brings. Check that the
  music tile shows **Music On**. The quiz plays the same without music.
- **"The launcher ... does not exist" from Add to Steam:** the app runs from a checkout; run `install.sh` first,
  so Steam has a program to start.
- **"Steam did not close":** Steam was asked to close for the change and did not within 30 seconds; nothing was
  changed. Close Steam yourself and try again.
- **Add to Steam from Game Mode:** the app asks you to switch to Desktop Mode; closing Steam from Game Mode would
  end the session.
- **No window on an X11 session:** PyQt6's X11 plugin needs `libxcb-cursor`; Bazzite's Wayland sessions do not.
  `QT_QPA_PLATFORM=xcb bc250-playstation-quiz` or `=wayland` picks the backend by hand.

## Development

The app follows the suite's [architecture](../development/architecture.md): the package `playstation_quiz/` at
the app root (the questions in `data/`, the music in `sounds/`), `images/` (the icon),
`tests/`, `install.sh`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`, on `bc250_core` (the
settings, the Steam shortcuts, the one-instance socket). The window's tiles are in `tiles.py`. The quiz engine (`quiz.py`) has no Qt in it, so its tests
run without a display; the pages are tested offscreen.

```bash
./test.sh                                              # every test suite of the checkout, offscreen
.venv-linux/bin/python -m pytest apps/quiz/tests      # this app's only
```

**How the data got here.** The questions come from the Android quiz this app was ported from. Its `questions.dat`
was decrypted once and ships as plain JSON (`data/questions.json`). The key was in the Android repository, so the
encryption protected nothing.
True/false questions whose answer carried its explanation after a colon were split into the answer and an
`explanation` field. The music is that app's `sea_breeze.ogg`.

**Security around the build.**

- The app runs as your own user: `install.sh` refuses to run with sudo and installs only into your home folder.
  Nothing runs as root, nothing is layered, no service is installed.
- The only dependency is PyQt6, pinned to a major version (`PyQt6>=6.11,<7`) and installed from PyPI into the
  app's own venv; the installer upgrades it within that range on every install, so a security fix in PyQt6
  reaches the app with the next `./install.sh`. [Nexus Dependencies](../development/dashboard.md#deps), run from a checkout, lists the version
  and its known vulnerabilities.
- `bc250_core` ships with the app, so it runs on the core it was tested with; the launcher puts the app folder
  first on Python's path, so a module in the folder you start it from cannot shadow the app's own.
- Steam's shortcut file is written atomically (a temporary file, then a rename), with Steam closed, and only the
  app's own entry is added or removed; the other shortcuts stay as they are.
- A release of the suite comes with `SHA256SUMS`; check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes. CI runs the tests, shellcheck and the installer end to end on every
  push.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
