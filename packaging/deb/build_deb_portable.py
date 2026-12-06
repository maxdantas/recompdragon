"""Cross-platform pure-Python Debian (.deb) package builder.

Produces a standards-compliant Unix ar archive containing:
  - debian-binary (2.0)
  - control.tar.gz (control + postinst + md5sums)
  - data.tar.gz (cobra_m711 package, /usr/bin/recompdragon & cobra-m711, udev rule, .desktop, metainfo, hicolor PNG icons)
"""

from __future__ import annotations

import hashlib
import io
import tarfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSION = "1.0.0"
PKG_NAME = "recompdragon"
ARCH = "all"


def _add_bytes(tf: tarfile.TarFile, arcname: str, data: bytes, mode: int = 0o644) -> None:
    ti = tarfile.TarInfo(name=arcname)
    ti.size = len(data)
    ti.mode = mode
    ti.uid = 0
    ti.gid = 0
    ti.uname = "root"
    ti.gname = "root"
    ti.mtime = int(time.time())
    tf.addfile(ti, io.BytesIO(data))


def _ar_entry(name: str, data: bytes) -> bytes:
    header = (
        f"{name:<16}"
        f"{int(time.time()):<12}"
        f"{0:<6}"
        f"{0:<6}"
        f"{'100644':<8}"
        f"{len(data):<10}"
        "`\n"
    ).encode("ascii")
    pad = b"\n" if len(data) % 2 == 1 else b""
    return header + data + pad


def build_deb() -> Path:
    out_dir = ROOT / "dist"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{PKG_NAME}_{VERSION}_{ARCH}.deb"

    md5_lines = []
    installed_bytes = 0

    # 1. Build data.tar.gz
    data_buf = io.BytesIO()
    with tarfile.open(fileobj=data_buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tf:
        def add_file(dst_rel: str, src: Path, mode: int = 0o644, text_lf: bool = False) -> None:
            nonlocal installed_bytes
            raw = src.read_bytes()
            if text_lf:
                raw = raw.replace(b"\r\n", b"\n")
            _add_bytes(tf, "./" + dst_rel, raw, mode=mode)
            md5_lines.append(f"{hashlib.md5(raw).hexdigest()}  {dst_rel}")
            installed_bytes += len(raw)

        # Python package files
        pkg_root = ROOT / "cobra_m711"
        for path in sorted(pkg_root.rglob("*")):
            if path.is_dir() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            rel = path.relative_to(ROOT).as_posix()
            is_text = path.suffix in (".py", ".txt", ".md")
            add_file(f"usr/share/recompdragon/{rel}", path, mode=0o644, text_lf=is_text)

        # /usr/bin/cobra-m711 and /usr/bin/recompdragon launchers
        cli_launcher = (
            "#!/usr/bin/env python3\n"
            "import sys\n"
            "sys.path.insert(0, '/usr/share/recompdragon')\n"
            "from cobra_m711.cli import main\n"
            "raise SystemExit(main())\n"
        ).encode("utf-8")
        _add_bytes(tf, "./usr/bin/cobra-m711", cli_launcher, mode=0o755)
        md5_lines.append(f"{hashlib.md5(cli_launcher).hexdigest()}  usr/bin/cobra-m711")
        installed_bytes += len(cli_launcher)

        gui_launcher = (
            "#!/usr/bin/env python3\n"
            "import sys\n"
            "sys.path.insert(0, '/usr/share/recompdragon')\n"
            "from cobra_m711.launcher import main\n"
            "raise SystemExit(main())\n"
        ).encode("utf-8")
        _add_bytes(tf, "./usr/bin/recompdragon", gui_launcher, mode=0o755)
        md5_lines.append(f"{hashlib.md5(gui_launcher).hexdigest()}  usr/bin/recompdragon")
        installed_bytes += len(gui_launcher)

        # Desktop entry, AppStream metadata, hicolor PNG icons, udev rule
        add_file(
            "usr/share/applications/io.github.maxdantas.Recompdragon.desktop",
            ROOT / "packaging" / "io.github.maxdantas.Recompdragon.desktop",
            0o644,
            text_lf=True,
        )
        add_file(
            "usr/share/metainfo/io.github.maxdantas.Recompdragon.metainfo.xml",
            ROOT / "packaging" / "io.github.maxdantas.Recompdragon.metainfo.xml",
            0o644,
            text_lf=True,
        )
        for sz in (32, 64, 128, 256, 512):
            add_file(
                f"usr/share/icons/hicolor/{sz}x{sz}/apps/io.github.maxdantas.Recompdragon.png",
                ROOT / "packaging" / "icons" / "hicolor" / f"{sz}x{sz}" / "apps" / "io.github.maxdantas.Recompdragon.png",
                0o644,
                text_lf=False,
            )
        add_file(
            "lib/udev/rules.d/99-redragon-cobra-m711.rules",
            ROOT / "linux" / "99-redragon-cobra-m711.rules",
            0o644,
            text_lf=True,
        )
        add_file(
            "usr/share/doc/recompdragon/copyright",
            ROOT / "LICENSE",
            0o644,
            text_lf=True,
        )

    data_tar_gz = data_buf.getvalue()

    # 2. Build control.tar.gz
    installed_kb = max(1, (installed_bytes + 1023) // 1024)
    control_txt = (
        f"Package: {PKG_NAME}\n"
        f"Version: {VERSION}\n"
        f"Section: utils\n"
        f"Priority: optional\n"
        f"Architecture: {ARCH}\n"
        f"Installed-Size: {installed_kb}\n"
        f"Maintainer: Maxwel Dantas <maxweldantas@gmail.com>\n"
        f"Homepage: https://github.com/maxdantas/recompdragon\n"
        f"Depends: python3 (>= 3.9), libusb-1.0-0\n"
        f"Recommends: python3-pyside6.qtwidgets | python3-pyside6\n"
        f"Description: Open-source configurator (GUI & CLI) for Redragon Cobra M711 v3\n"
        f" Reverse-engineered Linux utility to configure DPI (200-12400 PAW3327),\n"
        f" RGB lighting modes, colors, brightness, animation speed, polling rate\n"
        f" (125-1000 Hz), and 5 onboard profiles on the Redragon Cobra M711 v3 mouse.\n"
    ).encode("utf-8")

    postinst_txt = (
        "#!/bin/sh\n"
        "set -e\n"
        "if command -v udevadm >/dev/null 2>&1; then\n"
        "    udevadm control --reload-rules || true\n"
        "    udevadm trigger --attr-match=idVendor=04d9 --attr-match=idProduct=fc30 || true\n"
        "fi\n"
        "if command -v update-desktop-database >/dev/null 2>&1; then\n"
        "    update-desktop-database -q /usr/share/applications || true\n"
        "fi\n"
        "if command -v gtk-update-icon-cache >/dev/null 2>&1; then\n"
        "    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true\n"
        "fi\n"
    ).encode("utf-8")

    md5sums_txt = ("\n".join(md5_lines) + "\n").encode("utf-8")

    ctrl_buf = io.BytesIO()
    with tarfile.open(fileobj=ctrl_buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tf:
        _add_bytes(tf, "./control", control_txt, mode=0o644)
        _add_bytes(tf, "./postinst", postinst_txt, mode=0o755)
        _add_bytes(tf, "./md5sums", md5sums_txt, mode=0o644)
    control_tar_gz = ctrl_buf.getvalue()

    # 3. Assemble ar archive (.deb)
    ar_bytes = (
        b"!<arch>\n"
        + _ar_entry("debian-binary", b"2.0\n")
        + _ar_entry("control.tar.gz", control_tar_gz)
        + _ar_entry("data.tar.gz", data_tar_gz)
    )
    out_path.write_bytes(ar_bytes)
    print(f"Built Debian package: {out_path} ({len(ar_bytes)} bytes)")
    return out_path


if __name__ == "__main__":
    build_deb()
