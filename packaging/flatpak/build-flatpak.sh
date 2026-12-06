#!/usr/bin/env bash
set -euo pipefail

# Build Flatpak single-file bundle (.flatpak) for Recompdragon
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
OUT_DIR="${ROOT_DIR}/dist"
BUILD_DIR="${ROOT_DIR}/build/flatpak-build"
REPO_DIR="${ROOT_DIR}/build/flatpak-repo"

mkdir -p "${OUT_DIR}"

echo "==> Ensuring KDE 6.8 + PySide6 BaseApp runtimes are installed from Flathub..."
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user -y flathub \
    org.kde.Platform//6.8 \
    org.kde.Sdk//6.8 \
    io.qt.PySide.BaseApp//6.8

echo "==> Building Flatpak..."
flatpak-builder --user --force-clean --repo="${REPO_DIR}" \
    "${BUILD_DIR}" \
    "${SCRIPT_DIR}/io.github.maxdantas.Recompdragon.yml"

BUNDLE="${OUT_DIR}/io.github.maxdantas.Recompdragon.flatpak"
flatpak build-bundle "${REPO_DIR}" "${BUNDLE}" io.github.maxdantas.Recompdragon

echo ""
echo "Built Flatpak bundle: ${BUNDLE}"
echo "Install with: flatpak install --user ${BUNDLE}"
echo "Run with:     flatpak run io.github.maxdantas.Recompdragon"
