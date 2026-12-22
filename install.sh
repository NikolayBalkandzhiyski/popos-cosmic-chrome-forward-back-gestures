#!/usr/bin/env bash
# Install three-finger back/forward gestures for the current user.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

die() { echo "Error: $*" >&2; exit 1; }

[ "$(id -u)" -ne 0 ] || die "run this as your normal user, not with sudo. It asks for your password when needed."
[ "${XDG_SESSION_TYPE:-}" = "wayland" ] || die "this needs a Wayland session (such as COSMIC)."
command -v apt-get >/dev/null || die "this installer needs apt (Pop!_OS, Ubuntu or Debian)."

# Print a stable path for the first touchpad found.
find_touchpad() {
    local event link dir
    for event in /dev/input/event*; do
        udevadm info --query=property --name="$event" 2>/dev/null | grep -qx 'ID_INPUT_TOUCHPAD=1' || continue
        for dir in /dev/input/by-path /dev/input/by-id; do
            for link in "$dir"/*; do
                if [ -e "$link" ] && [ "$(readlink -f "$link")" = "$event" ]; then
                    echo "$link"
                    return 0
                fi
            done
        done
        echo "$event"
        return 0
    done
    return 1
}

touchpad="${TOUCHPAD:-$(find_touchpad || true)}"
[ -n "$touchpad" ] || die "no touchpad found. Set it yourself: TOUCHPAD=/dev/input/by-path/... ./install.sh"
[ -e "$touchpad" ] || die "$touchpad does not exist."
echo "Touchpad: $touchpad"

echo "Installing packages..."
sudo apt-get install -y libinput-tools wtype python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1

echo "Installing files..."
unit="$(mktemp)"
trap 'rm -f "$unit"' EXIT
sed -e "s|@USER@|$(id -un)|g" -e "s|@TOUCHPAD@|$touchpad|g" systemd/three-finger-swipe.service.in > "$unit"
sudo install -m 755 src/three-finger-swipe.py /usr/local/bin/three-finger-swipe
sudo install -m 755 src/three-finger-swipe-overlay.py /usr/local/bin/three-finger-swipe-overlay
sudo install -m 644 "$unit" /etc/systemd/system/three-finger-swipe.service
install -D -m 644 systemd/three-finger-swipe-overlay.service "$HOME/.config/systemd/user/three-finger-swipe-overlay.service"

echo "Starting services..."
systemctl --user daemon-reload
systemctl --user enable three-finger-swipe-overlay.service
systemctl --user restart three-finger-swipe-overlay.service
sudo systemctl daemon-reload
sudo systemctl enable three-finger-swipe.service
sudo systemctl restart three-finger-swipe.service

echo "Done. Swipe three fingers right to go back, left to go forward."
