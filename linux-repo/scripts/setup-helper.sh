#!/usr/bin/env bash
set -euo pipefail

# CMF Buds Desktop — Distro & Desktop-Independent Setup Helper
# Works cleanly on Cutefish, KDE Plasma, XFCE, LXQt, Sway/Waybar, and GNOME
# without pulling in unwanted desktop environment packages.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

DISTRO_ID="unknown"
DISTRO_LIKE=""
PRETTY_NAME="Linux"
if [ -f /etc/os-release ]; then
  # shellcheck disable=SC1091
  . /etc/os-release
  DISTRO_ID="${ID:-unknown}"
  DISTRO_LIKE="${ID_LIKE:-}"
  PRETTY_NAME="${PRETTY_NAME:-$DISTRO_ID}"
fi

CURRENT_DE="${XDG_CURRENT_DESKTOP:-unknown}"

print_header() {
  echo "============================================================"
  echo "  CMF Buds Desktop — Linux Setup & Diagnostics Helper"
  echo "  Detected OS: ${PRETTY_NAME} (${DISTRO_ID}) · DE: ${CURRENT_DE}"
  echo "============================================================"
  echo
}

check_environment() {
  echo "[1/4] Checking Python, GTK4 & Libadwaita libraries..."
  if python3 -c "import gi; gi.require_version('Gtk', '4.0'); gi.require_version('Adw', '1'); from gi.repository import Gtk, Adw; print(f'  OK: GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()}, Libadwaita {Adw.get_major_version()}.{Adw.get_minor_version()}')" 2>/dev/null; then
    true
  else
    echo "  MISSING: PyGObject GTK4/Libadwaita libraries are not installed yet."
  fi

  echo "[2/4] Checking BlueZ Bluetooth daemon..."
  if command -v bluetoothctl >/dev/null 2>&1; then
    if systemctl is-active --quiet bluetooth 2>/dev/null; then
      echo "  OK: bluetooth.service is active."
    else
      echo "  NOTE: bluetooth.service is not running. Start it with:"
      echo "        sudo systemctl enable --now bluetooth"
    fi
  else
    echo "  MISSING: bluez / bluetoothctl not found."
  fi

  echo "[3/4] Checking System Tray (StatusNotifierItem) support..."
  if python3 -c "import gi; gi.require_version('Gio', '2.0'); from gi.repository import Gio; b=Gio.bus_get_sync(Gio.BusType.SESSION, None); r=b.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'NameHasOwner', __import__('gi').repository.GLib.Variant('(s)', ('org.kde.StatusNotifierWatcher',)), None, 0, 1000, None); exit(0 if r.unpack()[0] else 1)" 2>/dev/null; then
    echo "  OK: org.kde.StatusNotifierWatcher is active (${CURRENT_DE} tray ready)."
  elif [[ "$CURRENT_DE" == *GNOME* ]]; then
    echo "  NOTE: GNOME Shell hides tray icons unless an AppIndicator extension is enabled."
  else
    echo "  INFO: No StatusNotifierWatcher detected on session D-Bus right now;"
    echo "        closing the window will exit cleanly instead of hiding."
  fi

  echo "[4/4] Checking paired CMF / Nothing devices..."
  if command -v bluetoothctl >/dev/null 2>&1; then
    PAIRED=$(bluetoothctl devices Paired 2>/dev/null || bluetoothctl paired-devices 2>/dev/null || true)
    if echo "$PAIRED" | grep -qiE "cmf|nothing"; then
      echo "  OK: Found paired earbuds:"
      echo "$PAIRED" | grep -iE "cmf|nothing" | sed 's/^/    /'
    else
      echo "  INFO: No CMF/Nothing earbuds paired yet. Pair them in Bluetooth settings,"
      echo "        or launch with --demo to preview the interface."
    fi
  fi
  echo
}

print_instructions() {
  echo "--- Setup Instructions for ${PRETTY_NAME} (${CURRENT_DE}) ---"
  if [[ "$DISTRO_ID" == "debian" || "$DISTRO_ID" == "ubuntu" || "$DISTRO_ID" == "pop" || "$DISTRO_ID" == "linuxmint" || "$DISTRO_ID" == "cutefish" || "$DISTRO_LIKE" == *debian* || "$DISTRO_LIKE" == *ubuntu* ]]; then
    cat << 'EOF'
Build & install native .deb package (DE-independent, zero GNOME deps):
  sudo apt update
  sudo apt install -y dpkg-dev python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 bluez
  chmod +x packaging/deb/build-deb.sh
  ./packaging/deb/build-deb.sh 1.0.0
  sudo apt install -y ./cmf-buds-desktop_1.0.0_all.deb

Or install a downloaded .deb from GitHub Releases:
  sudo apt install -y ./cmf-buds-desktop_*_all.deb

Run:
  cmf-buds-desktop --demo   # Preview UI without paired earbuds
  cmf-buds-desktop          # Connect to paired CMF Buds 2
EOF
  elif [[ "$DISTRO_ID" == "arch" || "$DISTRO_ID" == "endeavouros" || "$DISTRO_ID" == "manjaro" || "$DISTRO_LIKE" == *arch* ]]; then
    cat << 'EOF'
Build & install native Arch package (PKGBUILD):
  sudo pacman -S --needed base-devel python python-gobject python-cairo gtk4 libadwaita bluez python-build python-installer python-setuptools python-wheel
  cd packaging/arch && makepkg -si

Run:
  cmf-buds-desktop --demo   # Preview UI without paired earbuds
  cmf-buds-desktop          # Connect to paired CMF Buds 2
EOF
  elif [[ "$DISTRO_ID" == "fedora" || "$DISTRO_LIKE" == *fedora* ]]; then
    cat << 'EOF'
Install dependencies & run on Fedora:
  sudo dnf install -y python3-gobject python3-cairo gtk4 libadwaita bluez
  python3 -m cmf_buds_desktop --demo
EOF
  else
    cat << 'EOF'
Install Python 3.10+, PyGObject, PyCairo, GTK4, Libadwaita, and BlueZ using your distro's package manager, then run:
  python3 -m cmf_buds_desktop --demo
EOF
  fi
  echo
}

install_interactive() {
  if [[ "$DISTRO_ID" == "debian" || "$DISTRO_ID" == "ubuntu" || "$DISTRO_ID" == "pop" || "$DISTRO_ID" == "linuxmint" || "$DISTRO_ID" == "cutefish" || "$DISTRO_LIKE" == *debian* || "$DISTRO_LIKE" == *ubuntu* ]]; then
    echo "Installing DE-independent dependencies and building .deb package..."
    sudo apt-get update
    sudo apt-get install -y dpkg-dev python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 bluez
    chmod +x packaging/deb/build-deb.sh
    ./packaging/deb/build-deb.sh 1.0.0
    sudo apt-get install -y ./cmf-buds-desktop_1.0.0_all.deb
    echo "Installed! Run 'cmf-buds-desktop' or launch from your app menu."
  elif [[ "$DISTRO_ID" == "arch" || "$DISTRO_ID" == "endeavouros" || "$DISTRO_ID" == "manjaro" || "$DISTRO_LIKE" == *arch* ]]; then
    echo "Installing Arch dependencies and building package via makepkg..."
    sudo pacman -S --needed base-devel python python-gobject python-cairo gtk4 libadwaita bluez python-build python-installer python-setuptools python-wheel
    (cd packaging/arch && makepkg -si)
    echo "Installed! Run 'cmf-buds-desktop' or launch from your app menu."
  elif [[ "$DISTRO_ID" == "fedora" || "$DISTRO_LIKE" == *fedora* ]]; then
    sudo dnf install -y python3-gobject python3-cairo gtk4 libadwaita bluez
    echo "Dependencies installed! Run 'python3 -m cmf_buds_desktop'."
  else
    echo "Automatic install is only configured for Debian/Ubuntu/Cutefish, Arch, and Fedora."
    print_instructions
  fi
}

print_header
check_environment
print_instructions

if [ "${1:-}" = "--check" ]; then
  exit 0
fi

echo "Choose an action:"
echo "  1) Install dependencies & native package for this distro"
echo "  2) Launch Demo preview now (python3 -m cmf_buds_desktop --demo)"
echo "  3) Launch connected mode now (python3 -m cmf_buds_desktop)"
echo "  4) Exit (instructions only)"
read -rp "Enter choice [1-4]: " choice
case "${choice:-4}" in
  1) install_interactive ;;
  2) exec python3 -m cmf_buds_desktop --demo ;;
  3) exec python3 -m cmf_buds_desktop ;;
  *) echo "Done." ;;
esac
