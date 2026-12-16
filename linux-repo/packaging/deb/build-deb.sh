#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:-1.0.0}"
PKG_NAME="cmf-buds-desktop"
BUILD_ROOT="$(pwd)/deb-build/${PKG_NAME}_${VERSION}_all"
OUT_DEB="${PKG_NAME}_${VERSION}_all.deb"

rm -rf "$(pwd)/deb-build"
mkdir -p \
  "${BUILD_ROOT}/DEBIAN" \
  "${BUILD_ROOT}/usr/bin" \
  "${BUILD_ROOT}/usr/lib/python3/dist-packages" \
  "${BUILD_ROOT}/usr/share/applications" \
  "${BUILD_ROOT}/usr/share/metainfo" \
  "${BUILD_ROOT}/usr/share/glib-2.0/schemas" \
  "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/apps" \
  "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/status" \
  "${BUILD_ROOT}/usr/share/doc/${PKG_NAME}"

# 1. Python package + CLI launcher
cp -r cmf_buds_desktop "${BUILD_ROOT}/usr/lib/python3/dist-packages/"
find "${BUILD_ROOT}/usr/lib/python3/dist-packages/cmf_buds_desktop" -name "__pycache__" -exec rm -rf {} +

cat > "${BUILD_ROOT}/usr/bin/${PKG_NAME}" << 'EOF'
#!/usr/bin/python3
import sys
from cmf_buds_desktop.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
EOF
chmod 0755 "${BUILD_ROOT}/usr/bin/${PKG_NAME}"

# 2. Desktop entry, AppStream metadata, GSettings schema, icons, license
install -m 0644 data/io.github.cmfbuds.Controller.desktop \
  "${BUILD_ROOT}/usr/share/applications/"
install -m 0644 data/io.github.cmfbuds.Controller.metainfo.xml \
  "${BUILD_ROOT}/usr/share/metainfo/"
install -m 0644 data/io.github.cmfbuds.Controller.gschema.xml \
  "${BUILD_ROOT}/usr/share/glib-2.0/schemas/"
install -m 0644 data/icons/hicolor/scalable/apps/io.github.cmfbuds.Controller.svg \
  "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/apps/"
install -m 0644 data/icons/hicolor/scalable/status/cmf-buds-tray-symbolic.svg \
  "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/status/"
install -m 0644 LICENSE "${BUILD_ROOT}/usr/share/doc/${PKG_NAME}/copyright"

# 3. DEBIAN control metadata (strictly DE-independent — never pulls in GNOME Shell)
cat > "${BUILD_ROOT}/DEBIAN/control" << EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: sound
Priority: optional
Architecture: all
Maintainer: CMF Buds Desktop Contributors <noreply@github.com>
Depends: python3 (>= 3.10), python3-gi, python3-gi-cairo, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.2), bluez
Description: Desktop-independent GTK4 and Libadwaita controller for CMF Buds 2
 Native Linux companion application for CMF Buds 2 built with GTK4 and
 Libadwaita, featuring live battery gauges, 48 dB Hybrid ANC switching,
 Dirac Opteo EQ presets, Ultra Bass levels 1-5, Spatial Audio, touch gesture
 remapping, and desktop-independent StatusNotifierItem system tray support
 (Cutefish, KDE Plasma, XFCE, LXQt, Waybar, and GNOME).
EOF

cat > "${BUILD_ROOT}/DEBIAN/postinst" << 'EOF'
#!/bin/sh
set -e
if command -v glib-compile-schemas >/dev/null 2>&1; then
  glib-compile-schemas /usr/share/glib-2.0/schemas || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database -q /usr/share/applications || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
EOF
chmod 0755 "${BUILD_ROOT}/DEBIAN/postinst"

cat > "${BUILD_ROOT}/DEBIAN/postrm" << 'EOF'
#!/bin/sh
set -e
if command -v glib-compile-schemas >/dev/null 2>&1; then
  glib-compile-schemas /usr/share/glib-2.0/schemas || true
fi
EOF
chmod 0755 "${BUILD_ROOT}/DEBIAN/postrm"

# 4. Build .deb and generate checksum
dpkg-deb --root-owner-group --build "${BUILD_ROOT}" "${OUT_DEB}"
sha256sum "${OUT_DEB}" > "${OUT_DEB}.sha256"
echo "Built ${OUT_DEB}"
