<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![BC-250 Game Benchmark](../assets/benchmark/bc250-game-benchmark.webp){ .app-logo }

# BC-250 Game Benchmark

BC-250 Game Benchmark compares how a game runs on **Bazzite** and on **Windows** on the **AMD BC-250**. It reads logs
that hold the time of every frame. Both systems' numbers come from the same math. It can also run a game's own benchmark
five times, with nobody at the keys.

The window fills the screen, as that of [BC-250 Game Loader](loader.md). The boxes hold the games. The three buttons at the
right open the pages **Benchmark**, **Previous**, **Runs**, **Compare** and **Logs**.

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

## The window

The line under the title shows the load, the temperatures, the memory and the time. The line at the bottom holds what the
app has to say.

| Symbol | What it does |
|---|---|
| Play | Runs the benchmark of the chosen game, or goes on with a saved series |
| Stop | Ends the series after the run that goes on. Without a series it forgets the saved one. |
| Add | Adds Windows runs |
| Refresh | Reads the logs again |
| Camera | Makes a picture of the graphs on **Compare** |
| Info | Says what the app does |
| Log | Opens the log of the last game that `umu-run` started |
| Exit | Closes the app. During a series it ends the game first, without saving. |
| ☰ | Opens the settings: full screen or a window, and the wiki |
| Minimize | Hides the window |
| Close | Closes the app. A game that runs goes on. |

**Compare** and **Logs** add symbols of their own at the end of the row. A symbol that can do nothing now is gray.

A controller and the arrow keys work the window too:

| Controller | Keyboard | What it does |
|---|---|---|
| D-pad or left stick | Arrow keys | Moves to another game or symbol |
| A | Enter | Chooses the game. On **Benchmark**, press it again to start. |
| Y | | Stops the series after this run |
| LB and RB | | Opens the page before or after |
| ☰ | | Opens the settings |
| B | Esc | Closes the app, but not during a series |

The window reads nothing while another window has the focus, so it takes almost nothing from a game.

## Choose the game

The app makes the list of games from the logs and from the games it can run. Click a game's box to choose it. It turns
orange. The chosen game counts for every page. A game with **Only compared** in its box has no benchmark the app can run.

A game's program can have another name on each system. Shadow of the Tomb Raider is `ShadowOfTheTombRaider` on Linux
and `SOTTR.exe` on Windows. The app finds the game's title in three ways:

- by the program's file in the folder of a game that Steam or Heroic installed
- by a title that is spelled the same
- by the title's initials, from three words on

Runs with the same title are compared. When two games fit, the app joins nothing. Point at the box to see the names
in the logs.

A game's Linux version and its Windows version through Proton get the same title. Uncheck the runs of the one you don't
want to compare.

## Previous

**Previous** lists every series of the chosen game, of both systems. Choose a series to see its runs and its board below,
as **Benchmark** showed them.

| Column | What it means |
|---|---|
| Runs that count | The runs of the series whose logs are checked on **Logs** |
| Average, 1% low | The median of those runs |
| GPU limit | The GPU's highest clock at the start of the series |
| Kernel or build | The kernel on Bazzite, or the build on Windows |
| Driver | Mesa on Bazzite, or the GPU driver on Windows |

The app saves the board's settings with every series. A dash means that a value was not saved. The app puts older series
together from the times of their runs.

## Runs

**Runs** lists every run that counts, of both systems. Each run has its frame rates, what the board did, the kernel and the
driver.

Click a column to sort on it. Click it again to turn the order around. A dash always comes last. **Previous** sorts the
same way.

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
stutter. It also names the kernels and the drivers of the runs.

## Print the graphs

The camera symbol makes a picture of the graphs. The window that **View** opens has one too. You see
the picture first, with three pills under it:

| Pill | What it does |
|---|---|
| Save | Saves the picture as a PNG where you choose |
| Copy | Puts it on the clipboard, to paste in a chat or a forum post |
| Share | Sends it to a phone paired with KDE Connect, opens an email with it, or shows it in the file manager |

## Logs

**Logs** lists the logs of the chosen game. Only checked logs count. Uncheck a run that went wrong. A log that cannot be
used is listed with every game, and its note says why. Click a row to choose the log for the symbols:

| Symbol | What it does |
|---|---|
| View | Shows the log on its own, where you choose the part that counts |
| Edit | Opens the file in your text editor |
| Delete | Shows the selected logs first, so you can uncheck what you want to keep |
| Folder | Shows the file in its folder |

A log starts when the game starts, so it also holds the menus and loading screens. Click **View** and set **From** and
**To** around the benchmark. The file itself stays as it is.

**Only some of the frames are in it** means that MangoHud wrote a line now and then. Choose **Every frame** in
[MangoHud Config](quickfix.md#mangohud-config) and record the run again.

## Benchmark

**Benchmark** starts a game's own benchmark five times and records every run. Nobody needs to be at the keys. The app knows
two games, both through Proton:

- **Shadow of the Tomb Raider** from GOG, installed with Heroic, or else from Steam
- **Cyberpunk 2077** from GOG, installed with Heroic

Set it up once:

1. Start the game once, so that it writes its settings. For a game from GOG, use
   [BC-250 Game Loader](loader.md). For a game from Steam, use Steam.
2. Set the desktop to 1920 x 1080 at 60 Hz with 100% scaling.
3. Choose the game's box.

The app starts a game from GOG with `umu-run`, as BC-250 Game Loader does. Steam and Heroic can stay closed, so the game
has more memory. The app skips the CD Projekt launcher by itself. Shadow of the Tomb Raider from Steam still needs Steam.

A series runs without MangoHud, which costs time on every frame. The app turns it off for Cyberpunk 2077. For Shadow of
the Tomb Raider, remove `MANGOHUD=1` or `mangohud` from the game's launch options in Steam.

Then open **Benchmark** and choose **Play**. The app first looks at the board's settings, then asks what to close and
pause. Keep your hands off the keyboard and the mouse while it runs. One run of Shadow of
the Tomb Raider takes about four minutes. One run of Cyberpunk 2077 takes about two and a half minutes.

What a series does:

1. It reads the board and shows it in the bottom row of cards.
2. It writes the agreed settings into the game's registry or settings file in its Proton folder. For Cyberpunk 2077 they
   include English voices, subtitles and screen texts.
3. It starts the game and passes its launcher or start screens with the keys.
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
the next restart switches to them. Restart the board first, so all runs of a series use the same system. The bottom row
shows the running system as **System**, and a waiting one as **Update waiting**.

A series stops by itself in these cases:

- The board differs from the start of the series. A changed value is orange. Point at it to see
  what it was.
- A run had other settings than the agreed ones. The line at the bottom names them.
- The game saw another desktop than 1920 x 1080 at 60 Hz.
- MangoHud runs in the game.
- The board gave no GPU power, clock or temperature during the warm-up.
- The game closed.
- A run hung.

The app then ends the game it started. A game that you started yourself stays open.

### Before a series

**Play** first looks at the board's settings. It takes about 10 seconds after a restart, because vkpeak measures the GPU's
speed once after each start of the board.

These must always be right:

- No update of Bazzite waits for a restart.
- No update of Bazzite runs now.
- Cyberpunk 2077's voices, subtitles and screen texts are English.
- The desktop is 1920 x 1080 with 100% scaling, on every screen that is on.

These must be the same as at the last series:

- the values of the bottom row, but **Update waiting** and **Flight Recorder**
- the CPU's governor and the tuned profile
- the processor's security mitigations, as the kernel started
- the screen's refresh rate
- the Proton that starts the game
- the GPU's speed, within 3%

When one is not right, **Not ready for a benchmark** names each one. **Cancel** starts nothing. **Start anyway** starts the
series with it, such as for a test of that setting. The app changes none of these settings itself.

Then **Before the benchmark** asks what to close and to pause:

- browsers, launchers and other programs that use more than 200 MB
- Steam, but not for a game that Steam starts
- BC-250 Flight Recorder, so it takes no CPU time from the game
- the updates of Bazzite and Flatpak
- BC250 Bazzite Suite, the portal, when it is open

The app checks every row. It checks a row for a fair series again at the next series, also when you unchecked it.
**Start benchmark** closes and pauses what is checked. **Cancel** starts nothing.

BC-250 Flight Recorder and the updates need your password, once, at the start. The app stops the recorder's service and
the timer `uupd.timer`, which updates Bazzite and the Flatpaks once a day. No update starts while the series runs. Both
start again when the series ends, also when it stops early or the app closes. A restart of the board starts them too.
To start the updates by hand, run `sudo systemctl start uupd.timer`. The bottom row shows the recorder as **Flight
Recorder**.

The app asks the portal itself to close. An app you open from the portal runs in the portal's group, so the app never
stops that group. While the portal installs or downloads, its row is unchecked and the portal stays open. Start the
portal again from the menu after the series.

The app minimizes when the game starts, so it draws nothing. It does not read the controller while the game has the focus. Its window
comes back when the series ends.

The app moves the mouse pointer to the lower right corner, so it does not stand in the game's picture.

The frame rate comes from the game itself, which saves the time of every frame. The app does not measure it.

**Benchmark** also shows what the board did in each run. The app reads it once a second, outside the game:

| Group | Value | What it is |
|---|---|---|
| Frames per second | Average, 1% low | From the game's own frame times |
| GPU | Load, Clock, Temp | How busy the GPU was, its clock and its temperature |
| GPU | Memory | What the GPU used, of its own memory and of the RAM |
| CPU | Load, Temp | How busy all cores together were, and the CPU's temperature |
| Power | GPU | The power of the chip's graphics part |
| Power | Chip | The power of the whole chip |
| Memory | RAM, Swap | What the whole board used, not only the game |
| SSD | Read, Write | The data read from and written to the drive the game is on, in MB a second |
| SSD | Busy | The share of the time that drive had work |
| SSD | Temp | The drive's temperature, when it gives one, read every 10 seconds |

Each value is the mean over the benchmark itself, without the loading before it. The drive's values count every program
that uses it, not only the game. A `_readings_` file beside the frame times of each run that counts holds every reading,
the loading too.

The app watches every run. A run hung when the game uses no CPU time for 60 seconds, or when the run takes longer than
15 minutes. The app then ends the game by force, and the run's state says **Hung**.

The app keeps the series after every step. When a run hung, or the whole board froze and had to be restarted, you
don't start over. The game's box then says how many runs are left, and **Play** goes on with the series. It starts the game again, with a new
warm-up that does not count, and goes on with the runs that are left. The board must be the same as at the start of the
series. **Stop** forgets the saved series. Its runs that count stay on **Logs**, and the series stays on **Previous**.

When the board restarted during a series, the line at the bottom says so at the next start of the app. The kernel's last
lines before the restart go to `restart-<date>.txt` in `~/.local/share/bc250-game-benchmark-runs`.

After each run of Shadow of the Tomb Raider, the app waits until the game shows its results, then presses **R** for the
next run.

Cyberpunk 2077 writes a folder per run in `benchmarkResults` in its Documents folder. The folder comes when the run
starts, and `summary.json` and `frames.csv` when it ends. After each run, the app goes back to the main menu and
opens the benchmark again. The main menu starts from the mouse pointer, so the app moves the pointer to the corner
before the menu keys.

The app presses each key once its screen has come. It looks at the screen about once a second.

For Shadow of the Tomb Raider it waits for these screens:

- the main menu, where **Enter** closes the thanks of a first start
- the main menu with **Options** chosen, which **Up** reaches
- the list of **Options**
- **Display and Graphics** with **Run benchmark**
- the results of a run

For Cyberpunk 2077 it waits for these screens:

- the intro video, which **Space** skips
- the title screen with **PRESS TO CONTINUE**
- the main menu
- a page of **Settings**, and then the **Graphics** page
- the question **Run Benchmark**

The app knows each screen by a spot that looks the same every time, such as a menu or a button. The pictures of these
spots come from a screen of 1920 x 1080. The app looks only between runs, never during one. When a screen doesn't come
in time, the window that asks for your hand opens.

The main menu of Shadow of the Tomb Raider sways a little, so the app also looks around each spot. It presses **Up**
until **Options** is chosen, so a save game doesn't change the path. A key that the game loses does no harm there. While a series runs, Esc doesn't close the app, and the window that asks for a
hand leaves the keys with the game.

When the keys still do not start a run, a window opens on top of the game with a warning sound. It names the run and
says what to press, step by step. After a run, the game usually stands on its results:

- In Shadow of the Tomb Raider, press **R** on the results.
- In Cyberpunk 2077, press **Esc** and **Enter** on the results, and **Space** on the title screen. Choose
  **Settings**, then **Graphics**, and press **B** and **Enter**.

Click on an empty spot in the game first, so no row of a menu is chosen. The app waits as long as you need. The series
goes on from there, and the window closes. **Stop** in that window ends the series and the game.

The app writes every step of a series to `steps.log`, with its time. It holds each key, each wait and each screen it
saw or missed. **Files** below says where it is.

The bottom row shows the board as it is now:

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
front. Spectacle takes the screenshots, in about 0.7 seconds each, and the app deletes each one after it looked. Bazzite
has all three.

## Files

| Path | What it holds |
|---|---|
| `~/mangohud-logs` | MangoHud's logs, or the folder its settings name |
| `~/.local/share/bc250-game-benchmark-windows-logs` | The Windows logs you added, with their readings |
| `~/.local/share/bc250-game-benchmark-runs` | The frame times and the readings of the runs that count, from **Benchmark**, the saved series `series.json` and the kernel's lines of a restart |
| `~/.local/share/bc250-game-benchmark-runs/steps.log` | Every step of every series, with its time |
| `~/.local/share/bc250-game-benchmark-runs/history.db` | Every series, with its board and its runs |
| `~/.local/share/bc250-game-benchmark-runs/last-settings.json` | The board's settings at the start of the last series |
| `~/.local/share/bc250-game-benchmark-runs/gpu-speed.json` | The GPU's speed, measured once after each start of the board |
| `~/.local/share/bc250-game-benchmark/emulator.log` | What `umu-run` and the game printed in a series |
| `~/.config/bc250-game-benchmark` | Which logs count, and which part of each |
| `~/.cache/bc250-game-benchmark` | The last picture you shared |

The app itself does not use the network. `umu-run` may download the Linux runtime that Proton needs when a series starts
Cyberpunk 2077. **Share** hands the picture to KDE Connect or to your mail app.
