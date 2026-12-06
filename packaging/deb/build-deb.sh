#!/usr/bin/env bash
set -euo pipefail

# Build Debian/Ubuntu/Mint/Pop!_OS (.deb) package for Recompdragon (Redragon Cobra M711 v3)
VERSION="1.0.0"
PKG_NAME="recompdragon"
ARCH="all"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
STAGE="${ROOT_DIR}/build/deb/${PKG_NAME}_${VERSION}_${ARCH}"
OUT_DIR="${ROOT_DIR}/dist"

rm -rf "${STAGE}"
mkdir -p "${STAGE}/DEBIAN" \
         "${STAGE}/usr/bin" \
         "${STAGE}/usr/share/recompdragon" \
         "${STAGE}/usr/share/applications" \
         "${STAGE}/usr/share/metainfo" \
         "${STAGE}/lib/udev/rules.d" \
         "${OUT_DIR}"

# Copy Python package & assets
cp -r "${ROOT_DIR}/cobra_m711" "${STAGE}/usr/share/recompdragon/"
find "${STAGE}/usr/share/recompdragon" -name "__pycache__" -exec rm -rf {} +

# Launcher binaries in /usr/bin
cat > "${STAGE}/usr/bin/cobra-m711" <<'EOF'
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/usr/share/recompdragon")
from cobra_m711.cli import main
raise SystemExit(main())
EOF
chmod 0755 "${STAGE}/usr/bin/cobra-m711"

cat > "${STAGE}/usr/bin/recompdragon" <<'EOF'
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/usr/share/recompdragon")
from cobra_m711.launcher import main
raise SystemExit(main())
EOF
chmod 0755 "${STAGE}/usr/bin/recompdragon"

# Desktop entry, AppStream metadata, hicolor PNG icons, udev rule
install -Dm644 "${ROOT_DIR}/packaging/io.github.maxdantas.Recompdragon.desktop" \
    "${STAGE}/usr/share/applications/io.github.maxdantas.Recompdragon.desktop"
install -Dm644 "${ROOT_DIR}/packaging/io.github.maxdantas.Recompdragon.metainfo.xml" \
    "${STAGE}/usr/share/metainfo/io.github.maxdantas.Recompdragon.metainfo.xml"
for sz in 32 64 128 256 512; do
    install -Dm644 "${ROOT_DIR}/packaging/icons/hicolor/${sz}x${sz}/apps/io.github.maxdantas.Recompdragon.png" \
        "${STAGE}/usr/share/icons/hicolor/${sz}x${sz}/apps/io.github.maxdantas.Recompdragon.png"
done
install -Dm644 "${ROOT_DIR}/linux/99-redragon-cobra-m711.rules" \
    "${STAGE}/lib/udev/rules.d/99-redragon-cobra-m711.rules"

# DEBIAN/control
cat > "${STAGE}/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${ARCH}
Maintainer: Maxwel Dantas <maxweldantas@gmail.com>
Homepage: https://github.com/maxdantas/recompdragon
Depends: python3 (>= 3.9), libusb-1.0-0
Recommends: python3-pyside6.qtwidgets | python3-pyside6
Description: Open-source configurator (GUI & CLI) for Redragon Cobra M711 v3
 Reverse-engineered Linux utility to configure DPI (200-12400 PAW3327),
 RGB lighting modes, colors, brightness, animation speed, polling rate
 (125-1000 Hz), and 5 onboard profiles on the Redragon Cobra M711 v3 mouse.
EOF

# DEBIAN/postinst (reload udev rules automatically)
cat > "${STAGE}/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if command -v udevadm >/dev/null 2>&1; then
    udevadm control --reload-rules || true
    udevadm trigger --attr-match=idVendor=04d9 --attr-match=idProduct=fc30 || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
EOF
chmod 0755 "${STAGE}/DEBIAN/postinst"

OUT_DEB="${OUT_DIR}/${PKG_NAME}_${VERSION}_${ARCH}.deb"
dpkg-deb --build --root-owner-group "${STAGE}" "${OUT_DEB}"
echo "Built: ${OUT_DEB}"
