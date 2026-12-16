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

## Compare

Choose a game to see its runs on both systems side by side.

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

## Logs

The **Logs** tab lists every log. Only checked logs count. Uncheck a run that went wrong.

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

The app does not use the network.
