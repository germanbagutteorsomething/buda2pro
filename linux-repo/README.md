# CMF Buds Desktop (Linux · GTK4 / Libadwaita)

A native Linux desktop companion for **CMF Buds 2** built with **GTK4**, **Libadwaita**, **BlueZ RFCOMM**, and **pure D-Bus GNOME Tray (`StatusNotifierItem`)** integration. Supports **Debian 12 (Bookworm)**, **Debian 13 (Trixie)**, **Ubuntu 22.04/24.04**, **Arch Linux**, and **Fedora** with native `.deb` and Arch `PKGBUILD` releases via **GitHub Actions**.

## Features

- **Battery Telemetry:** Live radial battery gauges for Left earbud, Right earbud, and Charging Case with charging state detection.
- **Noise Control (48 dB Hybrid ANC):** Instant switching between *Adaptive ANC*, *Noise Cancellation (High / Mid / Low)*, *Transparency*, and *Off* (`0x0FF0` wire command).
- **Sound & Dirac Opteo™ EQ:** Profile presets (*Dirac Opteo™*, *Pop*, *Rock*, *Electronic*, *Classical*, *Enhance Vocals*, *Custom 3-Band*), live Cairo EQ curve, and **Ultra Bass** intensity (Levels 1–5).
- **Spatial Audio & Low Latency:** Toggle 360° Spatial Audio and Gaming Low Latency mode.
- **Touch Gesture Remapping:** Independently configure Left & Right *Double Tap*, *Triple Tap*, *Tap & Hold*, and *Double Tap & Hold*.
- **Device & Multipoint:** In-Ear Detection, Dual Connection toggle, and *Find My Earbuds* Left/Right chime.
- **GNOME System Tray (`StatusNotifierItem`):** Pure `Gio.DBusConnection` implementation (`org.kde.StatusNotifierItem` + `com.canonical.dbusmenu`) with zero GTK3 conflicts.

## Quick Setup Helper Script (Recommended)

Run the interactive helper script to inspect your distro, check BlueZ & GNOME Tray readiness, print exact instructions, or install automatically:
```bash
chmod +x scripts/setup-helper.sh
./scripts/setup-helper.sh
```

## Installation by Distribution

### Debian 12 (Bookworm) / Debian 13 (Trixie) / Ubuntu 22.04–24.04
Download `cmf-buds-desktop_*_all.deb` from **GitHub Releases** and install with `apt`:
```bash
sudo apt update
sudo apt install -y ./cmf-buds-desktop_*_all.deb
```
Or build the `.deb` locally from source:
```bash
sudo apt install -y dpkg-dev python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 bluez
./packaging/deb/build-deb.sh 1.0.0
sudo apt install -y ./cmf-buds-desktop_1.0.0_all.deb
```

### Arch Linux (Native PKGBUILD)
```bash
sudo pacman -S --needed base-devel python python-gobject python-cairo gtk4 libadwaita bluez python-build python-installer python-setuptools python-wheel
cd packaging/arch && makepkg -si
```
*Note: The BlueZ driver uses `org.bluez.ProfileManager1` D-Bus FD handoff first, so it works natively on Arch Linux without needing deprecated `sdptool`.*

### Fedora
```bash
sudo dnf install -y python3-gobject python3-cairo gtk4 libadwaita bluez gnome-shell-extension-appindicator
python3 -m cmf_buds_desktop --demo
```

## GNOME Tray Support

Because GTK4 cannot load `libayatana-appindicator3` (which links GTK3), this app implements `org.kde.StatusNotifierItem` and `com.canonical.dbusmenu` directly over `Gio.DBusConnection`. On GNOME Shell, enable **AppIndicator and KStatusNotifierItem Support** (`gnome-shell-extension-appindicator`). Closing the window hides it to the tray (`--background` starts minimized).

## Syncing to GitHub & Automated Releases

Every push runs automated GitHub Actions verification across **Debian 12 (Bookworm)**, **Ubuntu 24.04**, and **Arch Linux** (`xvfb-run --demo` UI launch checks). Push a `v*` tag (or trigger **Run workflow** with a `release_tag`) to automatically publish `.deb` and `.pkg.tar.zst` packages to **GitHub Releases**:
```bash
git tag v1.0.0
git push origin v1.0.0
```

## License & Open-Source Acknowledgments

Licensed under **GPL-3.0-or-later** (`LICENSE`). Informed by clean-room community protocol documentation and GTK4/Libadwaita design patterns from open-source Linux Nothing/CMF projects including `oneydef/EarA-linux` (GPL-3.0-or-later), `FormalSnake/nothingctl`, and `radiance-project/ear-web`.
