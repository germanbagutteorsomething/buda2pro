#!/usr/bin/env bash
set -euo pipefail

# CMF Buds Desktop — Distro-Aware Setup & Diagnostics Helper
# Guides Debian, Ubuntu, Arch Linux, and Fedora users through installation,
# GNOME Tray extension setup, and BlueZ pairing verification.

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

print_header() {
  echo "============================================================"
  echo "  CMF Buds Desktop — Linux Setup & Diagnostics Helper"
  echo "  Detected OS: ${PRETTY_NAME} (${DISTRO_ID})"
  echo "============================================================"
  echo
}

check_environment() {
  echo "[1/4] Checking Python, GTK4 & Libadwaita bindings..."
  if python3 -c "import gi; gi.require_version('Gtk', '4.0'); gi.require_version('Adw', '1'); from gi.repository import Gtk, Adw; print(f'  OK: GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()}, Libadwaita {Adw.get_major_version()}.{Adw.get_minor_version()}')" 2>/dev/null; then
    true
  else
    echo "  MISSING: PyGObject GTK4/Libadwaita bindings are not installed yet."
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

  echo "[3/4] Checking GNOME System Tray (AppIndicator extension)..."
  if [[ "${XDG_CURRENT_DESKTOP:-}" == *GNOME* ]]; then
    if command -v gnome-extensions >/dev/null 2>&1; then
      if gnome-extensions list --enabled 2>/dev/null | grep -qiE "appindicator|ubuntu-appindicators"; then
        echo "  OK: GNOME AppIndicator tray extension is enabled."
      else
        echo "  NOTE: Stock GNOME hides tray icons unless AppIndicator Support is enabled."
        echo "        Enable it after installing:"
        echo "        gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com"
      fi
    fi
  else
    echo "  INFO: Desktop is '${XDG_CURRENT_DESKTOP:-unknown}' (KDE/XFCE support StatusNotifierItem natively)."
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
  echo "--- Recommended Setup Instructions for ${PRETTY_NAME} ---"
  if [[ "$DISTRO_ID" == "debian" || "$DISTRO_ID" == "ubuntu" || "$DISTRO_ID" == "pop" || "$DISTRO_ID" == "linuxmint" || "$DISTRO_LIKE" == *debian* || "$DISTRO_LIKE" == *ubuntu* ]]; then
    cat << 'EOF'
Option A — Build & install native .deb package:
  sudo apt update
  sudo apt install -y dpkg-dev python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 bluez gnome-shell-extension-appindicator
  chmod +x packaging/deb/build-deb.sh
  ./packaging/deb/build-deb.sh 1.0.0
  sudo apt install -y ./cmf-buds-desktop_1.0.0_all.deb

Option B — Or download the prebuilt .deb directly from GitHub Releases:
  sudo apt install -y ./cmf-buds-desktop_*_all.deb

Run:
  cmf-buds-desktop --demo   # Preview UI without paired earbuds
  cmf-buds-desktop          # Connect to paired CMF Buds 2
EOF
  elif [[ "$DISTRO_ID" == "arch" || "$DISTRO_ID" == "endeavouros" || "$DISTRO_ID" == "manjaro" || "$DISTRO_LIKE" == *arch* ]]; then
    cat << 'EOF'
Option A — Build & install native Arch package (PKGBUILD):
  sudo pacman -S --needed base-devel python python-gobject python-cairo gtk4 libadwaita bluez python-build python-installer python-setuptools python-wheel
  (Optional GNOME Tray): sudo pacman -S --needed gnome-shell-extension-appindicator
  cd packaging/arch && makepkg -si

Run:
  cmf-buds-desktop --demo   # Preview UI without paired earbuds
  cmf-buds-desktop          # Connect to paired CMF Buds 2
EOF
  elif [[ "$DISTRO_ID" == "fedora" || "$DISTRO_LIKE" == *fedora* ]]; then
    cat << 'EOF'
Install dependencies & run on Fedora:
  sudo dnf install -y python3-gobject python3-cairo gtk4 libadwaita bluez gnome-shell-extension-appindicator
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
  if [[ "$DISTRO_ID" == "debian" || "$DISTRO_ID" == "ubuntu" || "$DISTRO_ID" == "pop" || "$DISTRO_ID" == "linuxmint" || "$DISTRO_LIKE" == *debian* || "$DISTRO_LIKE" == *ubuntu* ]]; then
    echo "Installing dependencies and building .deb package..."
    sudo apt-get update
    sudo apt-get install -y dpkg-dev python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 bluez
    chmod +x packaging/deb/build-deb.sh
    ./packaging/deb/build-deb.sh 1.0.0
    sudo apt-get install -y ./cmf-buds-desktop_1.0.0_all.deb
    echo "Installed! Run 'cmf-buds-desktop' or launch from your app grid."
  elif [[ "$DISTRO_ID" == "arch" || "$DISTRO_ID" == "endeavouros" || "$DISTRO_ID" == "manjaro" || "$DISTRO_LIKE" == *arch* ]]; then
    echo "Installing Arch dependencies and building package via makepkg..."
    sudo pacman -S --needed base-devel python python-gobject python-cairo gtk4 libadwaita bluez python-build python-installer python-setuptools python-wheel
    (cd packaging/arch && makepkg -si)
    echo "Installed! Run 'cmf-buds-desktop' or launch from your app grid."
  elif [[ "$DISTRO_ID" == "fedora" || "$DISTRO_LIKE" == *fedora* ]]; then
    sudo dnf install -y python3-gobject python3-cairo gtk4 libadwaita bluez
    echo "Dependencies installed! Run 'python3 -m cmf_buds_desktop'."
  else
    echo "Automatic install is only configured for Debian/Ubuntu, Arch, and Fedora."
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
