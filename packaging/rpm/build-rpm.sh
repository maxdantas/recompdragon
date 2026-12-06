#!/usr/bin/env bash
set -euo pipefail

# Build Fedora / Nobara / RHEL / openSUSE (.rpm) package
VERSION="1.0.0"
NAME="recompdragon"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
TOPDIR="${ROOT_DIR}/build/rpmbuild"
OUT_DIR="${ROOT_DIR}/dist"

rm -rf "${TOPDIR}"
mkdir -p "${TOPDIR}"/{BUILD,RPMS,SOURCES,SPECS,SRPMS} "${OUT_DIR}"

# Create clean source tarball
TARBALL="${TOPDIR}/SOURCES/${NAME}-${VERSION}.tar.gz"
tar --exclude='.git' --exclude='build' --exclude='dist' --exclude='__pycache__' \
    --transform "s,^,${NAME}-${VERSION}/," \
    -czf "${TARBALL}" -C "${ROOT_DIR}" \
    cobra_m711 linux packaging LICENSE README.md PROTOCOL.md pyproject.toml

cp "${SCRIPT_DIR}/${NAME}.spec" "${TOPDIR}/SPECS/"
rpmbuild --define "_topdir ${TOPDIR}" -bb "${TOPDIR}/SPECS/${NAME}.spec"

cp "${TOPDIR}"/RPMS/noarch/*.rpm "${OUT_DIR}/"
echo "Built RPM in ${OUT_DIR}:"
ls -lh "${OUT_DIR}"/*.rpm
