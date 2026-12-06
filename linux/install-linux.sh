#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "==> Installing udev rule for Redragon Cobra M711 (04d9:fc30)..."
sudo install -Dm644 "${SCRIPT_DIR}/99-redragon-cobra-m711.rules" /etc/udev/rules.d/99-redragon-cobra-m711.rules
sudo udevadm control --reload-rules
sudo udevadm trigger

echo "==> Installing Recompdragon (CLI + GUI)..."
if command -v pipx >/dev/null 2>&1; then
    pipx install --force "${PROJECT_DIR}[gui]"
else
    python3 -m pip install --user --break-system-packages "${PROJECT_DIR}[gui]" 2>/dev/null \
        || python3 -m pip install --user "${PROJECT_DIR}[gui]"
fi

# Install app icons (hicolor) and desktop launcher
for sz in 32 64 128 256 512; do
    ICON_SRC="${PROJECT_DIR}/packaging/icons/hicolor/${sz}x${sz}/apps/io.github.maxdantas.Recompdragon.png"
    if [ -f "${ICON_SRC}" ]; then
        install -Dm644 "${ICON_SRC}" \
            "${HOME}/.local/share/icons/hicolor/${sz}x${sz}/apps/io.github.maxdantas.Recompdragon.png"
    fi
done

install -Dm644 "${PROJECT_DIR}/packaging/io.github.maxdantas.Recompdragon.desktop" \
    "${HOME}/.local/share/applications/io.github.maxdantas.Recompdragon.desktop"

echo ""
echo "Done! Unplug and replug your mouse once so the udev rule takes effect."
echo "Then test with:"
echo "  recompdragon"
echo "  cobra-m711 status"
