# CMF Buds Desktop (Linux · GTK4 / Libadwaita)

A native Linux desktop companion for **CMF Buds 2** built with **GTK4**, **Libadwaita**, **BlueZ RFCOMM**, and **pure D-Bus GNOME Tray (`StatusNotifierItem`)** integration, packaged as a portable **AppImage** with automated **GitHub Actions** releases.

## Features

- **Battery Telemetry:** Live radial battery gauges for Left earbud, Right earbud, and Charging Case with charging state detection.
- **Noise Control (48 dB Hybrid ANC):** Instant switching between *Adaptive ANC*, *Noise Cancellation (High / Mid / Low)*, *Transparency*, and *Off* (`0x0FF0` wire command).
- **Sound & Dirac Opteo™ EQ:** Profile presets (*Dirac Opteo™*, *Pop*, *Rock*, *Electronic*, *Classical*, *Enhance Vocals*, *Custom 3-Band*), live Cairo EQ curve, and **Ultra Bass** intensity (Levels 1–5).
- **Spatial Audio & Low Latency:** Toggle 360° Spatial Audio and Gaming Low Latency mode.
- **Touch Gesture Remapping:** Independently configure Left & Right *Double Tap*, *Triple Tap*, *Tap & Hold*, and *Double Tap & Hold*.
- **Device & Multipoint:** In-Ear Detection, Dual Connection toggle, and *Find My Earbuds* Left/Right chime.
- **GNOME System Tray (`StatusNotifierItem`):** Pure `Gio.DBusConnection` implementation (`org.kde.StatusNotifierItem` + `com.canonical.dbusmenu`) with zero GTK3 conflicts. Works cleanly with GNOME's *AppIndicator and KStatusNotifierItem Support* extension as well as KDE Plasma and XFCE.

## Running Locally

### Ubuntu / Debian / Pop!_OS
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 bluez
python3 -m cmf_buds_desktop --demo   # Preview UI without paired earbuds
python3 -m cmf_buds_desktop          # Connect to paired CMF Buds 2 via BlueZ
```

### Fedora
```bash
sudo dnf install python3-gobject gtk4 libadwaita bluez
python3 -m cmf_buds_desktop
```

## GNOME Tray Support

Because GTK4 cannot load `libayatana-appindicator3` (which pulls in GTK3), this app implements `org.kde.StatusNotifierItem` and `com.canonical.dbusmenu` directly over `Gio.DBusConnection`. On GNOME Shell, ensure the **AppIndicator and KStatusNotifierItem Support** extension is enabled. Closing the window hides it to the tray (`--background` starts minimized).

## Syncing to GitHub & Automated AppImage Releases

1. Push this repository to GitHub (`main` branch).
2. Every push runs the CI build and uploads a nightly AppImage artifact.
3. Push a version tag to automatically publish a **GitHub Release** with the `.AppImage` and `.sha256`:
```bash
git init
git add .
git commit -m "Initial CMF Buds Desktop GTK4/Libadwaita release"
git branch -M main
git remote add origin https://github.com/<your-username>/cmf-buds-desktop.git
git push -u origin main

git tag v1.0.0
git push origin v1.0.0
```
