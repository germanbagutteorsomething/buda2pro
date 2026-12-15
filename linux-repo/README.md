# CMF Buds Desktop (Linux · GTK4 / Libadwaita)

A native Linux desktop companion for **CMF Buds 2** built with **GTK4**, **Libadwaita**, **BlueZ RFCOMM**, and **pure D-Bus GNOME Tray (`StatusNotifierItem`)** integration. Runs on **Arch Linux**, **Fedora**, **Ubuntu**, and via portable **AppImage** with automated **GitHub Actions** verification and releases.

## Features

- **Battery Telemetry:** Live radial battery gauges for Left earbud, Right earbud, and Charging Case with charging state detection.
- **Noise Control (48 dB Hybrid ANC):** Instant switching between *Adaptive ANC*, *Noise Cancellation (High / Mid / Low)*, *Transparency*, and *Off* (`0x0FF0` wire command).
- **Sound & Dirac Opteo™ EQ:** Profile presets (*Dirac Opteo™*, *Pop*, *Rock*, *Electronic*, *Classical*, *Enhance Vocals*, *Custom 3-Band*), live Cairo EQ curve, and **Ultra Bass** intensity (Levels 1–5).
- **Spatial Audio & Low Latency:** Toggle 360° Spatial Audio and Gaming Low Latency mode.
- **Touch Gesture Remapping:** Independently configure Left & Right *Double Tap*, *Triple Tap*, *Tap & Hold*, and *Double Tap & Hold*.
- **Device & Multipoint:** In-Ear Detection, Dual Connection toggle, and *Find My Earbuds* Left/Right chime.
- **GNOME System Tray (`StatusNotifierItem`):** Pure `Gio.DBusConnection` implementation (`org.kde.StatusNotifierItem` + `com.canonical.dbusmenu`) with zero GTK3 conflicts.

## Installation & Running Locally

### Arch Linux (Native PKGBUILD)
```bash
sudo pacman -S --needed python python-gobject python-cairo gtk4 libadwaita bluez
cd packaging/arch
makepkg -si
cmf-buds-desktop --demo   # Preview UI without paired earbuds
```
*Note: The BlueZ driver uses `org.bluez.ProfileManager1` D-Bus FD handoff first, so it works out of the box on Arch Linux without needing deprecated `sdptool`.*

### Ubuntu / Debian / Pop!_OS
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 bluez
python3 -m cmf_buds_desktop --demo
```

### Fedora
```bash
sudo dnf install python3-gobject gtk4 libadwaita bluez
python3 -m cmf_buds_desktop
```

### AppImage (Universal x86_64 — Ubuntu, Fedora, Arch Linux)
Download `CMF-Buds-Desktop-*.AppImage` from **GitHub Releases**, mark it executable, and run:
```bash
chmod +x CMF-Buds-Desktop-*.AppImage
./CMF-Buds-Desktop-*.AppImage
```
On Arch Linux hosts, `AppRun` isolates `GI_TYPELIB_PATH`, `GIO_MODULE_DIR`, and `GDK_PIXBUF_MODULE_FILE` so bundled GTK4/Libadwaita libraries do not collide with host rolling-release modules.

## GNOME Tray Support

Because GTK4 cannot load `libayatana-appindicator3` (which links GTK3), this app implements `org.kde.StatusNotifierItem` and `com.canonical.dbusmenu` directly over `Gio.DBusConnection`. On GNOME Shell, enable **AppIndicator and KStatusNotifierItem Support** (`gnome-shell-extension-appindicator` on Arch). Closing the window hides it to the tray (`--background` starts minimized).

## Syncing to GitHub & Automated Releases

1. Push this repository to GitHub (`main` branch).
2. GitHub Actions automatically runs:
   - **Arch Linux CI verification** (`archlinux:latest` container: `makepkg` PKGBUILD build + headless `xvfb-run` boot test)
   - **Ubuntu 24.04 AppImage build** + headless `xvfb-run` AppImage smoke test
3. Push a `v*` tag (or trigger **Run workflow** with a `release_tag`) to automatically publish a **GitHub Release** with the `.AppImage` and `.sha256` attached:
```bash
git tag v1.0.0
git push origin v1.0.0
```

## License & Open-Source Acknowledgments

Licensed under **GPL-3.0-or-later** (`LICENSE`). Informed by clean-room community protocol documentation and GTK4/Libadwaita design patterns from open-source Linux Nothing/CMF projects including `oneydef/EarA-linux` (GPL-3.0-or-later), `FormalSnake/nothingctl`, and `radiance-project/ear-web`.
