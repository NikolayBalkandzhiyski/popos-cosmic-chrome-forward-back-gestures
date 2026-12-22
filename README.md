# Three-finger back/forward gestures for Pop!_OS COSMIC

Swipe three fingers on the touchpad to go back and forward in Chrome, with an on-screen arrow that shows what is about to happen.

![The arrow at different stages of a swipe](docs/arrows.png)

COSMIC does nothing with three-finger swipes yet, and Touchégg/Touché only work on X11. This small helper fills that gap on Wayland.

| Swipe | Keys sent | In Chrome |
|---|---|---|
| Three fingers right | `Alt` + `Left` | Back |
| Three fingers left | `Alt` + `Right` | Forward |

- The arrow slides in from the edge of the screen, and its ring fills up as you swipe.
- When it turns solid, letting go goes back or forward.
- To cancel, move your fingers back until it turns dark again, then let go.

COSMIC's four-finger workspace swipes keep working.

> **It works in every app, not only Chrome.** The keys go to whichever window is focused, so any app that uses `Alt` + `Left`/`Right` reacts too.

## Requirements

- Pop!_OS 24.04 with COSMIC (Wayland)
- A touchpad that supports three-finger gestures
- `sudo` access

Tested on one laptop with Pop!_OS 24.04, COSMIC 1.12 and Google Chrome. Other distributions and Wayland desktops are untested.

## Install

```bash
git clone https://github.com/NikolayBalkandzhiyski/popos-cosmic-chrome-forward-back-gestures.git
cd popos-cosmic-chrome-forward-back-gestures
./install.sh
```

Run it as your normal user, not with `sudo`. It asks for your password when it needs it.

The installer finds your touchpad, installs the required packages with `apt`, and starts two services that also start by themselves after a reboot.

If it finds no touchpad, or the wrong one, choose it yourself:

```bash
ls -l /dev/input/by-path/
TOUCHPAD=/dev/input/by-path/your-touchpad-event-mouse ./install.sh
```

## Update

```bash
git pull
./install.sh
```

## Uninstall

```bash
./uninstall.sh
```

This removes the services and programs. It leaves the `apt` packages installed and prints the command to remove the ones you probably don't need.

## Adjust it

Edit the values below, then run `./install.sh` again.

| What | File | Setting | Default |
|---|---|---|---|
| Swipe distance (higher = longer swipe) | `src/three-finger-swipe.py` | `MIN_DISTANCE` | `60` |
| Arrow size | `src/three-finger-swipe-overlay.py` | `SIZE`, `RADIUS` | `150`, `46` |
| Arrow colour (red, green, blue from 0 to 1) | `src/three-finger-swipe-overlay.py` | `ACCENT` | `(0.39, 0.82, 0.87)` |

To keep the swipes but turn off the arrow:

```bash
systemctl --user disable --now three-finger-swipe-overlay
```

To pause the swipes until the next reboot:

```bash
sudo systemctl stop three-finger-swipe
```

## Troubleshooting

Swipe a few times, then look at the log:

```bash
journalctl -u three-finger-swipe -n 20 --no-pager
```

| What you see | What it means |
|---|---|
| `swipe right -> Alt+Left` | The swipe was recognised and the keys were sent |
| No `swipe` lines | The swipe wasn't recognised. Try a longer, level swipe, or check that the installer found the right touchpad |
| `FAILED` | The desktop refused the key press |
| `Touch jump detected and discarded` | A message from the touchpad driver. Swipes usually still work |

If the swipe works but no arrow appears:

```bash
systemctl --user status three-finger-swipe-overlay
journalctl --user -u three-finger-swipe-overlay -n 20 --no-pager
```

If it stops working after a system upgrade, run `./install.sh` again.

## How it works

| Part | What it does |
|---|---|
| `three-finger-swipe` (system service) | Reads swipes with `libinput debug-events` and sends the keys with `wtype` |
| `three-finger-swipe-overlay` (user service) | Draws the arrow with GTK 3 and `gtk-layer-shell`. Clicks pass through it |

The first part tells the second how far the swipe is through a private socket in `/run/user/<your id>/`. If the arrow isn't running, the swipes still work.

### Permissions

Reading a touchpad needs access to Linux input devices, which normally includes the keyboard. To limit that:

- Only this one service gets the access. Your user account is **not** added to the `input` group.
- The service may open only your touchpad, not the keyboard.
- It has no network access and runs as your user, not as root.

## License

[MIT](LICENSE)
