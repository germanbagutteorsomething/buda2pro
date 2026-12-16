import React from "react";

const ECOSYSTEM_PROJECTS = [
  {
    name: "EarA-linux",
    repo: "oneydef/EarA-linux",
    stack: "Python · GTK4 / Libadwaita · BlueZ",
    findings:
      "Demonstrated native AdwPreferencesPage layout, radial battery telemetry, 8-band/preset EQ, and verified CMF Buds 2 RFCOMM compatibility.",
  },
  {
    name: "nothingctl",
    repo: "FormalSnake/nothingctl",
    stack: "Rust · BlueZ RFCOMM · JSON Watch",
    findings:
      "Documented the status/set/watch paradigm, dynamic SDP channel resolution for UUID aeac4a03, and Fast Pair model detection.",
  },
  {
    name: "ear-web",
    repo: "radiance-project/ear-web",
    stack: "TypeScript · WebSerial / RFCOMM",
    findings:
      "Mapped the 0x55 0x60 0x01 framing header, CRC-16/MODBUS checksum validation, and CMF Buds 2 capability flags (48 dB ANC, Dirac Opteo, Ultra Bass).",
  },
  {
    name: "nadamas / something-x",
    repo: "ezvk/nadamas",
    stack: "GTK4 / Libadwaita · Python",
    findings:
      "Pioneered pure black & neutral Adwaita hardware dashboards with per-model JSON feature matrices and glowing battery gauges.",
  },
];

const PROTOCOL_BYTES = [
  { offset: "0–1", field: "Magic Header", value: "0x55 0x60", notes: "Fixed Nothing NT Link start delimiter" },
  { offset: "2", field: "Protocol Version", value: "0x01", notes: "Standard framing revision" },
  { offset: "3–4", field: "Command ID", value: "uint16 LE", notes: "e.g. 0x0FF0 (ANC), 0xC007 (Battery), 0xF01F (EQ)" },
  { offset: "5", field: "Payload Length", value: "uint8", notes: "Number of payload bytes following byte 7" },
  { offset: "6", field: "Reserved", value: "0x00", notes: "Padding byte" },
  { offset: "7", field: "Sequence Counter", value: "1–255", notes: "Rolling packet sequence number" },
  { offset: "8..N", field: "Payload", value: "Command-specific", notes: "e.g. [0x01, mode, 0x00] for 0x0FF0 ANC" },
  { offset: "Last 2", field: "Checksum", value: "CRC-16/MODBUS", notes: "Little-endian CRC over bytes 0..N" },
];

export const ResearchView: React.FC = () => {
  return (
    <div className="space-y-8">
      <div className="pb-4 border-b border-neutral-200 dark:border-neutral-800">
        <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
          Linux Ecosystem Research & Architecture Decisions
        </h1>
        <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1 max-w-3xl">
          How existing open-source Libadwaita clients reverse-engineered the Nothing/CMF protocol, and how this repository solves desktop-independent tray integration and packaging.
        </p>
      </div>

      {/* Ecosystem Comparison Table */}
      <section className="space-y-3">
        <h2 className="text-base font-semibold text-neutral-900 dark:text-neutral-100">
          01. Open-Source Reference Clients Studied
        </h2>
        <div className="rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#1E1E20] overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-neutral-200 dark:border-neutral-800 text-xs text-neutral-500 dark:text-neutral-400">
                <th className="py-3 px-4 font-semibold">Project</th>
                <th className="py-3 px-4 font-semibold">Repository</th>
                <th className="py-3 px-4 font-semibold">Stack</th>
                <th className="py-3 px-4 font-semibold">Architectural Takeaway</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100 dark:divide-neutral-800/80">
              {ECOSYSTEM_PROJECTS.map((item) => (
                <tr key={item.name} className="hover:bg-neutral-50 dark:hover:bg-neutral-800/40">
                  <td className="py-3 px-4 font-medium text-neutral-900 dark:text-neutral-100 whitespace-nowrap">
                    {item.name}
                  </td>
                  <td className="py-3 px-4 font-mono text-xs text-neutral-600 dark:text-neutral-300 whitespace-nowrap">
                    {item.repo}
                  </td>
                  <td className="py-3 px-4 text-xs text-neutral-600 dark:text-neutral-300 whitespace-nowrap">
                    {item.stack}
                  </td>
                  <td className="py-3 px-4 text-xs text-neutral-600 dark:text-neutral-300">
                    {item.findings}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Two-Column Technical Decisions */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#1E1E20] p-5 space-y-3">
          <h2 className="text-base font-semibold text-neutral-900 dark:text-neutral-100">
            02. DE-Independent System Tray in GTK4 (Cutefish, KDE, XFCE, GNOME)
          </h2>
          <p className="text-sm text-neutral-600 dark:text-neutral-300 leading-relaxed">
            Traditional Linux tray libraries like <code className="font-mono text-xs">libayatana-appindicator3</code> link against GTK3 and crash inside a GTK4 / Libadwaita process, while GNOME extension dependencies pull in <code className="font-mono text-xs">gnome-shell</code> on non-GNOME desktops like Cutefish.
          </p>
          <p className="text-sm text-neutral-600 dark:text-neutral-300 leading-relaxed">
            Our tray module (<code className="font-mono text-xs">cmf_buds_desktop/tray.py</code>) implements <code className="font-mono text-xs">org.kde.StatusNotifierItem</code> and <code className="font-mono text-xs">com.canonical.dbusmenu</code> directly over <code className="font-mono text-xs">Gio.DBusConnection</code> with zero DE packages. It checks <code className="font-mono text-xs">NameHasOwner("org.kde.StatusNotifierWatcher")</code> so Cutefish, KDE, XFCE, and Waybar get tray minimization while tray-less desktops exit cleanly on close.
          </p>
        </div>

        <div className="rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#1E1E20] p-5 space-y-3">
          <h2 className="text-base font-semibold text-neutral-900 dark:text-neutral-100">
            03. Native .deb (Debian 12/13 & Ubuntu) & Arch Packaging
          </h2>
          <p className="text-sm text-neutral-600 dark:text-neutral-300 leading-relaxed">
            Instead of bundling an 80 MB AppImage with brittle <code className="font-mono text-xs">.typelib</code> copies, <code className="font-mono text-xs">packaging/deb/build-deb.sh</code> produces a lightweight <code className="font-mono text-xs">Architecture: all</code> Debian package using system GTK4/Libadwaita 1.2+ APIs—making it compatible with Debian 12 (Bookworm), Debian 13 (Trixie), and Ubuntu 22.04–24.04.
          </p>
          <p className="text-sm text-neutral-600 dark:text-neutral-300 leading-relaxed">
            For Arch Linux, <code className="font-mono text-xs">packaging/arch/PKGBUILD</code> builds a native <code className="font-mono text-xs">pacman</code> package and <code className="font-mono text-xs">bluez.py</code> uses <code className="font-mono text-xs">org.bluez.ProfileManager1</code> without <code className="font-mono text-xs">sdptool</code>. GitHub Actions tests the <code className="font-mono text-xs">.deb</code> inside <code className="font-mono text-xs">debian:bookworm</code> and <code className="font-mono text-xs">ubuntu-24.04</code>, plus <code className="font-mono text-xs">archlinux:latest</code> under <code className="font-mono text-xs">xvfb-run</code>.
          </p>
        </div>
      </section>

      {/* RFCOMM Packet Spec */}
      <section className="space-y-3">
        <h2 className="text-base font-semibold text-neutral-900 dark:text-neutral-100">
          04. CMF Buds 2 RFCOMM Wire Frame Specification
        </h2>
        <div className="rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#1E1E20] overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-neutral-200 dark:border-neutral-800 text-xs text-neutral-500 dark:text-neutral-400">
                <th className="py-3 px-4 font-semibold">Byte Offset</th>
                <th className="py-3 px-4 font-semibold">Field</th>
                <th className="py-3 px-4 font-semibold">Encoding</th>
                <th className="py-3 px-4 font-semibold">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100 dark:divide-neutral-800/80">
              {PROTOCOL_BYTES.map((row) => (
                <tr key={row.offset} className="hover:bg-neutral-50 dark:hover:bg-neutral-800/40">
                  <td className="py-2.5 px-4 font-mono tabular-nums text-xs text-neutral-600 dark:text-neutral-300 whitespace-nowrap">
                    {row.offset}
                  </td>
                  <td className="py-2.5 px-4 font-medium text-neutral-900 dark:text-neutral-100 whitespace-nowrap">
                    {row.field}
                  </td>
                  <td className="py-2.5 px-4 font-mono text-xs text-[#EA580C] whitespace-nowrap">
                    {row.value}
                  </td>
                  <td className="py-2.5 px-4 text-xs text-neutral-600 dark:text-neutral-300">
                    {row.notes}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
};
