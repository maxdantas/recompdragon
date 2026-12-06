#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "==> Installing udev rule for Redragon Cobra M711 (04d9:fc30)..."
sudo install -Dm644 "${SCRIPT_DIR}/99-redragon-cobra-m711.rules" /etc/udev/rules.d/99-redragon-cobra-m711.rules
sudo udevadm control --reload-rules
sudo udevadm trigger

echo "==> Installing cobra-m711 CLI & Cobra Studio GUI..."
if command -v pipx >/dev/null 2>&1; then
    pipx install --force "${PROJECT_DIR}[gui]"
else
    python3 -m pip install --user --break-system-packages "${PROJECT_DIR}[gui]" 2>/dev/null \
        || python3 -m pip install --user "${PROJECT_DIR}[gui]"
fi

DESKTOP_DIR="${HOME}/.local/share/applications"
mkdir -p "${DESKTOP_DIR}"
cat > "${DESKTOP_DIR}/cobra-m711.desktop" <<EOF
[Desktop Entry]
Name=Redragon Cobra M711 v3
Comment=Configure DPI, RGB lighting, brightness, and polling rate
Exec=cobra-m711 gui
Icon=input-mouse
Terminal=false
Type=Application
Categories=Settings;HardwareSettings;Utility;
EOF

echo ""
echo "Done! Unplug and replug your mouse once so the udev rule takes effect."
echo "Then test with:"
echo "  cobra-m711 status"
echo "  cobra-m711 gui"
