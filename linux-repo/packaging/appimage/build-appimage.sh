#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:-1.0.0}"
ARCH="x86_64"
APPDIR="$(pwd)/AppDir"
OUT_NAME="CMF-Buds-Desktop-${VERSION}-${ARCH}.AppImage"

rm -rf "$APPDIR"
mkdir -p \
  "$APPDIR/usr/bin" \
  "$APPDIR/usr/lib/python3/dist-packages" \
  "$APPDIR/usr/lib/x86_64-linux-gnu/girepository-1.0" \
  "$APPDIR/usr/share/cmf-buds-desktop" \
  "$APPDIR/usr/share/applications" \
  "$APPDIR/usr/share/metainfo" \
  "$APPDIR/usr/share/glib-2.0/schemas" \
  "$APPDIR/usr/share/icons/hicolor/scalable/apps" \
  "$APPDIR/usr/share/icons/hicolor/scalable/status"

# 1. Copy application source & desktop metadata
cp -r cmf_buds_desktop "$APPDIR/usr/share/cmf-buds-desktop/"
cp data/io.github.cmfbuds.Controller.desktop "$APPDIR/usr/share/applications/"
cp data/io.github.cmfbuds.Controller.desktop "$APPDIR/"
cp data/io.github.cmfbuds.Controller.metainfo.xml "$APPDIR/usr/share/metainfo/"
cp data/icons/hicolor/scalable/apps/io.github.cmfbuds.Controller.svg \
  "$APPDIR/usr/share/icons/hicolor/scalable/apps/"
cp data/icons/hicolor/scalable/apps/io.github.cmfbuds.Controller.svg \
  "$APPDIR/io.github.cmfbuds.Controller.svg"
cp data/icons/hicolor/scalable/status/cmf-buds-tray-symbolic.svg \
  "$APPDIR/usr/share/icons/hicolor/scalable/status/"

# 2. Compile GSettings schemas
cp data/io.github.cmfbuds.Controller.gschema.xml "$APPDIR/usr/share/glib-2.0/schemas/"
glib-compile-schemas "$APPDIR/usr/share/glib-2.0/schemas/"

# 3. Copy system Python interpreter, stdlib, and PyGObject + Cairo bindings
SYS_PY="/usr/bin/python3"
PY_VER=$("$SYS_PY" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
cp -L "$SYS_PY" "$APPDIR/usr/bin/python3"
mkdir -p "$APPDIR/usr/lib/python${PY_VER}"
cp -r "/usr/lib/python${PY_VER}/"* "$APPDIR/usr/lib/python${PY_VER}/" || true
cp -r /usr/lib/python3/dist-packages/gi "$APPDIR/usr/lib/python3/dist-packages/"
cp -r /usr/lib/python3/dist-packages/cairo "$APPDIR/usr/lib/python3/dist-packages/"

# 4. Copy GTK4, Libadwaita, GLib, Gio, and Pango typelibs
for typelib in Gtk-4.0.typelib Adw-1.typelib Gio-2.0.typelib GLib-2.0.typelib GObject-2.0.typelib Gdk-4.0.typelib Gsk-4.0.typelib Pango-1.0.typelib PangoCairo-1.0.typelib GdkPixbuf-2.0.typelib Graphene-1.0.typelib cairo-1.0.typelib; do
  cp "/usr/lib/x86_64-linux-gnu/girepository-1.0/${typelib}" \
    "$APPDIR/usr/lib/x86_64-linux-gnu/girepository-1.0/" 2>/dev/null || true
done

# 5. Copy AppRun and download linuxdeploy + GTK plugin
cp packaging/appimage/AppRun "$APPDIR/AppRun"
chmod +x "$APPDIR/AppRun"

if [ ! -f linuxdeploy-x86_64.AppImage ]; then
  wget -q https://github.com/linuxdeploy/linuxdeploy/releases/download/continuous/linuxdeploy-x86_64.AppImage
  chmod +x linuxdeploy-x86_64.AppImage
fi

if [ ! -f linuxdeploy-plugin-gtk.sh ]; then
  wget -q https://raw.githubusercontent.com/linuxdeploy/linuxdeploy-plugin-gtk/master/linuxdeploy-plugin-gtk.sh
  chmod +x linuxdeploy-plugin-gtk.sh
fi

# Collect PyGObject & GI C libraries so linuxdeploy bundles GTK4 + Libadwaita deps
LIB_FLAGS=()
for lib in \
  /usr/lib/x86_64-linux-gnu/libgtk-4.so.1 \
  /usr/lib/x86_64-linux-gnu/libadwaita-1.so.0 \
  /usr/lib/x86_64-linux-gnu/libgirepository-1.0.so.1 \
  /usr/lib/python3/dist-packages/gi/_gi*.so \
  /usr/lib/python3/dist-packages/cairo/_cairo*.so; do
  if [ -f "$lib" ]; then
    LIB_FLAGS+=("-l" "$lib")
  fi
done

export ARCH=x86_64
export DEPLOY_GTK_VERSION=4
export APPIMAGE_EXTRACT_AND_RUN=1

./linuxdeploy-x86_64.AppImage \
  --appdir "$APPDIR" \
  --executable "$APPDIR/usr/bin/python3" \
  --desktop-file "$APPDIR/usr/share/applications/io.github.cmfbuds.Controller.desktop" \
  --icon-file "$APPDIR/usr/share/icons/hicolor/scalable/apps/io.github.cmfbuds.Controller.svg" \
  "${LIB_FLAGS[@]}" \
  --plugin gtk \
  --output appimage

GENERATED=$(ls -1 *.AppImage | grep -v linuxdeploy | head -n 1)
mv "$GENERATED" "$OUT_NAME"
sha256sum "$OUT_NAME" > "${OUT_NAME}.sha256"
echo "Built $OUT_NAME"
