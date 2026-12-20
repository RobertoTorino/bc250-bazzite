<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![BC-250 LED Manager](../assets/led/bc250-led.webp){ .app-logo }

# BC-250 LED Manager

!!! warning "Changes the board"
    BC-250 LED Manager sets what the LEDs of the Ethernet port show. The setting is in the network chip. Read turns on
    the kernel's netdev trigger for those LEDs. That changes nothing they show. Apply writes the setting through that
    trigger and saves it in /etc/bc250-led. It also turns on bc250-led.service, a root system service that sets the saved
    LEDs again at each start-up. The service stays enabled across reboots and power offs. The chip itself forgets the
    setting at a restart. Nothing is written to the BIOS, the firmware, the CMOS or the kernel's arguments. No other LED
    of the board is touched. Restore sets the LEDs back to what they showed at the first read. It also removes the
    service and its files.

BC-250 LED Manager sets what the LEDs of the Ethernet port show on the **AMD BC-250** on **Bazzite**. You can turn
an LED off, keep it on while the port is connected, or let it blink with traffic. The window also lists the
board's other LEDs, so you see all of them in one place. Those cannot be set.

## Using it

The title row ends with three round symbols:

- **The LEDs** shows the state. It is green when the LEDs show what the rows say. It is orange when you changed a
  row or an LED is not read.
- **Read the LEDs again** reads what each LED shows now.
- The **i** shows the app's version, what the app changes and a link to this chapter.

The row under the title has two boxes and three pills:

- **Port** shows the speed of the link, or **No link**.
- **Can be set** shows how many of the listed LEDs can be set.
- **Read** shows what each LED is set to. It asks for your password. It is off when every LED is read.
- **Apply** sets the LEDs as you picked. It is off while nothing is changed.
- **Restore** sets the LEDs back to what they showed when the app first read them.

Then there is a row for each LED, in the order you see them on the board from left to right. Each row starts with
a dot in the LED's color. The dot is lit when the LED is on now, and gray when it is off. The text at the end of
the row says the same in words.

## The LEDs

| LED | Where it is | What you can do |
|---|---|---|
| **SSD** | Near the SSD slot | Nothing. It blinks red. |
| **Blue** | Above the power LED | Nothing. It is bright blue. |
| **Power** | At the power and reset button | Nothing. It is green. |
| **GPU load** | At the bottom, left of the Ethernet port | Nothing. It is red, and green under heavy GPU load. |
| **Ethernet, left** | The Ethernet port's left LED | Set it. It is green. |
| **Ethernet, right, green** | The Ethernet port's right LED | Set it. |
| **Ethernet, right, orange** | The Ethernet port's right LED | Set it. |

The Ethernet port's right LED has two colors, and each color has its own row. **The right LED is dark while both
colors are on.** The row then says **Off now: both colors of this LED are on**. Pick **Off** for one of the two
colors to see the other.

The kernel shows no setting for the first four LEDs, so the app only lists them.

On a board that is not a BC-250 the app lists the LEDs of the network ports as **LED 1**, **LED 2** and so on.
The kernel does not say where an LED sits or what color it has. The app offers only what the network chip
supports.

## What an LED can show

Pick one of these in the LED's row:

- **Off:** the LED stays dark.
- **On while connected:** the LED is on at every link speed.
- **On while connected, blinks with traffic:** the same, and it blinks while data is sent or received.
- **Blinks with traffic:** the LED only blinks while data is sent or received.
- **On at 1 Gbps only:** the LED is on at that link speed and off at the others. Each speed has such a choice.
- **Custom:** opens a box for each link speed and one for **Traffic**. Check the ones you want.

An LED set to one speed is off while the link has another speed. The row then says so, for example **Off now: the
link is 1 Gbps**.

Then press **Apply**. The app lists what each LED will show and asks you to confirm. Then it asks for your
password.

## After a restart

The network chip forgets what you set when the board restarts. So **Apply** also turns on a system service,
`bc250-led.service`. The service sets the saved LEDs again each time the board starts. It waits up to 30 seconds
for the network driver to show its LEDs and their link speeds.

After a restart the app shows the LEDs that the service set. An LED that is not saved says **Not read yet**.
Press **Read** to see its setting. Without the service every LED says **Not read yet** after a restart.

**Restore** sets the LEDs back to what they showed at the first read and removes the service. The app remembers
that first read in its settings.

## Files

- `/etc/bc250-led/helper.py` and `leds.json`: the service's program and the saved LEDs, after **Apply**.
- `/etc/systemd/system/bc250-led.service`: the service that sets the saved LEDs when the board starts.
- `~/.config/bc250-led/bc250-led.ini`: what each LED showed at the first read.

To read the service's log, run `journalctl -u bc250-led`.

## Install

Install the app from the BC250 Bazzite Suite portal. You can also install it from a clone or a release folder, as
your own user:

```bash
./install.sh                         # app menu entry and Desktop icon
./install.sh --no-desktop-shortcut   # app menu entry only
./install.sh --uninstall             # remove the app and the start-up service; keeps its settings
./install.sh --uninstall --purge     # also remove its settings
```

Reading and setting the LEDs needs `pkexec` and the system `python3`. Bazzite has both. Removing the app also
removes the start-up service, which needs `sudo`. The LEDs then keep what they show until the next restart.

## License

GPL-3.0-or-later. See [LICENSE](https://github.com/RobertoTorino/bc250-bazzite/blob/main/apps/led/LICENSE).
