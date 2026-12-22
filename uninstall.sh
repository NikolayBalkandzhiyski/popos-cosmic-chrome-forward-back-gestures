#!/usr/bin/env bash
# Remove everything install.sh added, except the apt packages.
set -euo pipefail

[ "$(id -u)" -ne 0 ] || { echo "Error: run this as your normal user, not with sudo." >&2; exit 1; }

systemctl --user disable --now three-finger-swipe-overlay.service 2>/dev/null || true
rm -f "$HOME/.config/systemd/user/three-finger-swipe-overlay.service"
systemctl --user daemon-reload

sudo systemctl disable --now three-finger-swipe.service 2>/dev/null || true
sudo rm -f /etc/systemd/system/three-finger-swipe.service \
    /usr/local/bin/three-finger-swipe \
    /usr/local/bin/three-finger-swipe-overlay
sudo systemctl daemon-reload

echo "Removed. If nothing else uses these packages, you can remove them too:"
echo "  sudo apt remove wtype gir1.2-gtklayershell-0.1"
