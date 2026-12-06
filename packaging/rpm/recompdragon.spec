Name:           recompdragon
Version:        1.0.0
Release:        1%{?dist}
Summary:        Open-source configurator (GUI & CLI) for Redragon Cobra M711 v3
License:        MIT
URL:            https://github.com/maxdantas/recompdragon
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

Requires:       python3 >= 3.9
Requires:       libusb1
Recommends:     python3-pyside6

%description
Recompdragon is an open-source, reverse-engineered Linux configurator
(Qt6 GUI + zero-dependency CLI) for the Redragon Cobra M711 v3
(PAW3327 / 2710-H) gaming mouse. Configure all 5 DPI stages (200-12400 DPI),
8 RGB lighting modes, color, brightness, animation speed, USB polling rate
(125-1000 Hz), and all 5 onboard hardware profiles.

%prep
%autosetup

%install
mkdir -p %{buildroot}%{_bindir}
mkdir -p %{buildroot}%{_datadir}/recompdragon
mkdir -p %{buildroot}%{_datadir}/applications
mkdir -p %{buildroot}%{_datadir}/metainfo
mkdir -p %{buildroot}%{_udevrulesdir}

cp -r cobra_m711 %{buildroot}%{_datadir}/recompdragon/
find %{buildroot}%{_datadir}/recompdragon -name "__pycache__" -exec rm -rf {} +

cat > %{buildroot}%{_bindir}/cobra-m711 <<'EOF'
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/usr/share/recompdragon")
from cobra_m711.cli import main
raise SystemExit(main())
EOF
chmod 0755 %{buildroot}%{_bindir}/cobra-m711

cat > %{buildroot}%{_bindir}/recompdragon <<'EOF'
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/usr/share/recompdragon")
from cobra_m711.launcher import main
raise SystemExit(main())
EOF
chmod 0755 %{buildroot}%{_bindir}/recompdragon

install -Dm644 packaging/io.github.maxdantas.Recompdragon.desktop \
    %{buildroot}%{_datadir}/applications/io.github.maxdantas.Recompdragon.desktop
install -Dm644 packaging/io.github.maxdantas.Recompdragon.metainfo.xml \
    %{buildroot}%{_datadir}/metainfo/io.github.maxdantas.Recompdragon.metainfo.xml
for sz in 32 64 128 256 512; do
    install -Dm644 packaging/icons/hicolor/${sz}x${sz}/apps/io.github.maxdantas.Recompdragon.png \
        %{buildroot}%{_datadir}/icons/hicolor/${sz}x${sz}/apps/io.github.maxdantas.Recompdragon.png
done
install -Dm644 linux/99-redragon-cobra-m711.rules \
    %{buildroot}%{_udevrulesdir}/99-redragon-cobra-m711.rules

%post
if command -v udevadm >/dev/null 2>&1; then
    udevadm control --reload-rules || :
    udevadm trigger --attr-match=idVendor=04d9 --attr-match=idProduct=fc30 || :
fi

%files
%license LICENSE
%doc README.md PROTOCOL.md
%{_bindir}/cobra-m711
%{_bindir}/recompdragon
%{_datadir}/recompdragon/
%{_datadir}/applications/io.github.maxdantas.Recompdragon.desktop
%{_datadir}/metainfo/io.github.maxdantas.Recompdragon.metainfo.xml
%{_datadir}/icons/hicolor/*/apps/io.github.maxdantas.Recompdragon.png
%{_udevrulesdir}/99-redragon-cobra-m711.rules

%changelog
* Sun Dec 06 2026 Maxwel Dantas <maxweldantas@gmail.com> - 1.0.0-1
- Initial open-source release with PAW3327 DPI support, RGB effects, and Recompdragon Qt6 GUI
