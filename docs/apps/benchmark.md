<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![BC-250 Game Benchmark](../assets/benchmark/bc250-game-benchmark.webp){ .app-logo }

# BC-250 Game Benchmark

BC-250 Game Benchmark compares how a game runs on **Bazzite** and on **Windows** on the **AMD BC-250**. It reads logs
that hold the time of every frame. Both systems' numbers come from the same math.

## Install

Install it from the portal, on the **Graphics** tab. You can also install it from a checkout of the repository:

```bash
bc250-bazzite/apps/benchmark/install.sh                         # the app, its launcher, a menu entry and a Desktop icon
bc250-bazzite/apps/benchmark/install.sh --no-desktop-shortcut   # without the Desktop icon
bc250-bazzite/apps/benchmark/install.sh --uninstall             # remove it; --purge removes its settings too
```

The launcher is `~/.local/bin/bc250-game-benchmark`. The app runs on the suite's shared Python environment. Your logs
stay when you remove the app.

## Record on Bazzite

MangoHud writes the logs. You set it up once:

1. Open [MangoHud Config](quickfix.md#mangohud-config) in BC-250 Quickfix.
2. Choose **Every frame**, then click **FPS log** and **Save**.
3. Make MangoHud active for the game. In Steam, the launch option is `mangohud %command%`. In Heroic, turn on MangoHud
   in the game's settings.

A game from Heroic that you start from Steam needs only Heroic's setting.

After that, MangoHud writes a log each time you play. Heroic is a Flatpak and has a home folder of its own. Its logs go to
`~/.var/app/com.heroicgameslauncher.hgl/mangohud-logs`. The app looks there too.

## Record on Windows

[Win Board Test](https://robertotorino.github.io/bc250-windows/apps/check/) records the frames with PresentMon. Its
Game details page shows the launch line for Steam. The logs are in
`%LOCALAPPDATA%\bc250-windows-suite\win-check\game-logs\`. Copy that folder to the board, for example with a USB drive.
Then click **Add** and choose it.

## Record a fair comparison

- Use the game's own benchmark, or walk the same route each time.
- Record at least three runs on each system.
- Use the same game version, resolution and settings on both. Turn off V-Sync, frame limits and upscaling.
- Run the GPU at the same clock on both. A different clock changes the result more than the system does.
- Play the benchmark once before you record. The first run also builds shaders.

## Choose the game

The app makes the list of games from the logs. Click the wide **Game** pill to open the list. It shows the
chosen game, which counts for **Compare** and for **Logs**.

A game's program can have another name on each system. Shadow of the Tomb Raider is `ShadowOfTheTombRaider` on Linux
and `SOTTR.exe` on Windows. The app finds the game's title in three ways:

- by the program's file in the folder of a game that Steam or Heroic installed
- by a title that is spelled the same
- by the title's initials, from three words on

Runs with the same title are compared. When two games fit, the app joins nothing. Point at the pill to see the names
in the logs.

A game's Linux version and its Windows version through Proton get the same title. Uncheck the runs of the one you don't
want to compare.

## Compare

**Compare** shows a game's runs on both systems side by side. The **i** beside each chart says what it shows.

| Number | What it means |
|---|---|
| Average | The frames per second over the whole run |
| 1% low | The frame rate of the slowest 1% of the frames |
| 0.1% low | The frame rate of the slowest 0.1% of the frames |

Each bar is the median of the runs. The white line on it runs from the worst run to the best. The text at the right is
the difference between the systems. **Within run spread** means that the runs of both systems overlap. The difference
may then be chance.

The second chart shows the slowest frame of every half second, in the middle run of each system. High peaks are
stutter.

**Save** writes the comparison as one page for a browser. It has the numbers, the charts and the share of frames that
stutter.

## Print the graphs

The camera symbol at the top right makes a picture of the graphs. The window that **View** opens has one too. You see
the picture first, with three pills under it:

| Pill | What it does |
|---|---|
| Save | Saves the picture as a PNG where you choose |
| Copy | Puts it on the clipboard, to paste in a chat or a forum post |
| Share | Sends it to a phone paired with KDE Connect, opens an email with it, or shows it in the file manager |

## Logs

**Logs** lists the logs of the chosen game. Only checked logs count. Uncheck a run that went wrong. A log that cannot be
used is listed with every game, and its note says why. Click a row to choose the log for the pills:

| Pill | What it does |
|---|---|
| View | Shows the log on its own, where you choose the part that counts |
| Edit | Opens the file in your text editor |
| Delete | Shows the selected logs first, so you can uncheck what you want to keep |
| Folder | Shows the file in its folder |

A log starts when the game starts, so it also holds the menus and loading screens. Click **View** and set **From** and
**To** around the benchmark. The file itself stays as it is.

**Only some of the frames are in it** means that MangoHud wrote a line now and then. Choose **Every frame** in
[MangoHud Config](quickfix.md#mangohud-config) and record the run again.

## Files

| Path | What it holds |
|---|---|
| `~/mangohud-logs` | MangoHud's logs, or the folder its settings name |
| `~/.local/share/bc250-game-benchmark-windows-logs` | The Windows logs you added |
| `~/.config/bc250-game-benchmark` | Which logs count, and which part of each |
| `~/.cache/bc250-game-benchmark` | The last picture you shared |

The app itself does not use the network. **Share** hands the picture to KDE Connect or to your mail app.
