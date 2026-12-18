<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![BC-250 Game Benchmark](../assets/benchmark/bc250-game-benchmark.webp){ .app-logo }

# BC-250 Game Benchmark

BC-250 Game Benchmark compares how a game runs on **Bazzite** and on **Windows** on the **AMD BC-250**. It reads logs
that hold the time of every frame. Both systems' numbers come from the same math. It can also run a game's own benchmark
five times, with nobody at the keys.

The window has three tabs under the header: **Compare**, **Logs** and **Run**. The pills of the open tab follow the
**Game** pill. The speech bubble at the top right holds what the app has to say. Click it to read the last message. It is
orange when that message is a problem.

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

**Add** also takes the frame times of a game's own benchmark. Shadow of the Tomb Raider writes them to its folder in
**Documents**, as `SOTTR_<computer>_frametimes_<date>.txt`.

## Record a fair comparison

- Use the game's own benchmark, or walk the same route each time.
- Record at least three runs on each system.
- Use the same game version, resolution and settings on both. Turn off V-Sync, frame limits and upscaling.
- Run the GPU at the same clock on both. A different clock changes the result more than the system does.
- Play the benchmark once before you record. The first run also builds shaders.

## Choose the game

The app makes the list of games from the logs and from the games the **Run** tab knows. Click the wide **Game** pill to
open the list. It shows the chosen game, which counts for every tab.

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

## Run

**Run** starts a game's own benchmark five times and records every run. Nobody needs to be at the keys. The app knows
two games, both through Proton:

- **Shadow of the Tomb Raider** from Steam
- **Cyberpunk 2077** from GOG, through Heroic

Set it up once:

1. Start the game once from Steam, so that it writes its settings.
2. Set the desktop to 1920 x 1080 at 60 Hz with 100% scaling.
3. Choose the game with the **Game** pill.

Cyberpunk 2077 needs two steps in Heroic first:

1. Add the game to Steam with Heroic's **Add to Steam**. The app starts it through that shortcut.
2. In the game's settings in Heroic, put `--launcher-skip` in the game's arguments. The game then starts without the
   CD Projekt launcher, which the keys can't pass.

Then open **Run** and click **Start**. Keep your hands off the keyboard and the mouse while it runs. One run of Shadow of
the Tomb Raider takes about four minutes. One run of Cyberpunk 2077 takes about two and a half minutes.

What a series does:

1. It reads the board and shows it under **Board**.
2. It writes the agreed settings into the game's registry or settings file in its Proton folder.
3. It starts the game through Steam and passes its launcher or start screens with the keys.
4. It opens the game's graphics settings and starts the benchmark.
5. It reads the game's own results after every run.
6. It quits the game after the fifth run.

The agreed settings are 1920 x 1080 in full screen, the **High** preset and DirectX 12. VSync, ray tracing, FSR and
XeSS are off.

Cyberpunk 2077's High preset turns on FSR. The agreed settings for it are the High preset with **Resolution Scaling**
off, so the game names them **Custom**. Frame generation is off too. The app reads each run's `summary.json` and checks
them there.

The first run builds the shaders and warms up the board. It does not count. The other four count. Their frame times go
to the app's runs folder, and **Compare** and **Logs** show them.

**Stop** ends the series after the run that goes on. The game quits as at the end.

A series does not start while a system update waits for a restart. Bazzite downloads updates in the background, and
the next restart switches to them. Restart the board first, so all runs of a series use the same system. **Board**
shows the running system as **System**, and a waiting one as **Update waiting**.

A series stops by itself in these cases:

- The board differs from the start of the series. A changed value is orange under **Now**.
- A run had other settings than the agreed ones. The note names them.
- The game saw another desktop than 1920 x 1080 at 60 Hz.
- MangoHud wrote no log of the game by its main menu. The message says where to turn MangoHud on.
- MangoHud's log of the warm-up has no GPU power, clock or temperature.
- The game closed.
- A run hung.

Nexus Flight Recorder stops for the series, so it takes no CPU time from the game. You give your password for that once,
at the start. It starts again when the series ends, also when it stops early or the app closes. The **Board** table
shows it as **Flight Recorder**.

During a series, MangoHud sits at the top center, so it does not cover the game's own numbers. Its first line says
which run is going and whether it is still running, for example `Run 3 of 5 (counts): running`. For this the app
writes MangoHud's settings file for the game, `~/.config/MangoHud/wine-SOTTR.conf`, with the lines of your
`MangoHud.conf`. It removes the file after the series. A file of your own with that name stays as it is, and then
MangoHud shows no run line.

The app moves the mouse pointer to the lower right corner, so it does not stand in the game's picture.

**Runs** also shows the GPU's power, clock and temperature of each run. They are MangoHud's means over the run,
from the game's MangoHud log. They show once the game has quit. A series runs only with MangoHud. Steam
starts it with `MANGOHUD=1 %command%` in the game's launch options. Heroic starts it with `MANGOHUD=1` in the game's
environment variables.

Each change of the run line makes MangoHud start a new log, so a series leaves one MangoHud log per run. It also
leaves a short log of the menu and one of quitting. **Logs** leaves those two out. The files stay in MangoHud's folder,
and `hidden.json` in `~/.local/share/bc250-game-benchmark-runs` names them.

The app watches every run. A run hung when the game uses no CPU time for 60 seconds, or when the run takes longer than
15 minutes. The app then ends the game by force, and the run's state says **Hung**.

The app keeps the series after every step. When a run hung, or the whole board froze and had to be restarted, you
don't start over. **Start** then says **Resume** with the runs that are left. Resume starts the game again, with a new
warm-up that does not count, and goes on with the runs that are left. The board must be the same as at the start of the
series. **Discard** forgets the saved series. Its runs that count stay on **Logs**.

When the board restarted during a series, the speech bubble says so at the next start of the app. The kernel's last
lines before the restart go to `restart-<date>.txt` in `~/.local/share/bc250-game-benchmark-runs`.

After each run, the app waits until the game shows its results, then presses **R** for the next run. When a run does
not start, the app presses **R** once more.

Cyberpunk 2077 writes a folder per run in `benchmarkResults` in its Documents folder. The folder comes when the run
starts, and `summary.json` and `frames.csv` when it ends. After each run, the app goes back to the main menu and
opens the benchmark again. Its main menu starts from the mouse pointer, so the app moves the pointer to the corner
before the menu keys.

The menu keys of Shadow of the Tomb Raider count from the bottom of the main menu, so a save game doesn't change the path. A save adds
**Continue** and **Load Game** at the top. While a series runs, Esc doesn't close the app, and the window that asks for a
hand leaves the keys with the game.

Before it presses the menu keys, the app waits until the game has not frozen for 15 seconds. The game notes each freeze
in its own log. Keys pressed while the game stands still are lost.

When the keys still do not start a run, a window opens on top of the game with a warning sound. Do this:

1. Click in the game.
2. Press **Esc** until you see the main menu.
3. Choose **Options**, then **Display and Graphics**.
4. Press **R**.

For Cyberpunk 2077, choose **Settings**, then **Graphics**, and press **B**.

The series goes on from there, and the window closes. **Stop** in that window ends the series and the game.

**Board** shows each value now and at the start of the series:

| Value | Where it comes from |
|---|---|
| Cores | The cores and threads that are online |
| CUs | The masks that [BC-250 CU Unlock](compute.md) turns on at boot |
| GPU clock limit | The highest clock of BC-250 GPU Governor, or else the driver's highest step |
| Memory split | The GPU's own memory |
| CPU clock limit | The highest clock the CPU may run |
| Kernel | The running kernel |
| Mesa | The Vulkan driver |

The keys come from `ydotool`. Its service runs only while a series runs. `xdotool` brings the game's window to the
front. Bazzite has both.

## Files

| Path | What it holds |
|---|---|
| `~/mangohud-logs` | MangoHud's logs, or the folder its settings name |
| `~/.local/share/bc250-game-benchmark-windows-logs` | The Windows logs you added |
| `~/.local/share/bc250-game-benchmark-runs` | The frame times of the runs that count, from **Run**, the saved series `series.json` and the kernel's lines of a restart |
| `~/.config/bc250-game-benchmark` | Which logs count, and which part of each |
| `~/.cache/bc250-game-benchmark` | The last picture you shared |

The app itself does not use the network. **Share** hands the picture to KDE Connect or to your mail app.
