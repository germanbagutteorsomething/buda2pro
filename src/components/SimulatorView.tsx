import React, { useMemo, useState } from "react";
import {
  Bluetooth,
  Check,
  Headphones,
  Moon,
  RefreshCw,
  Sliders,
  Smartphone,
  Sun,
  Touchpad,
  Volume2,
  Wifi,
} from "lucide-react";
import {
  ANC_MODE_BYTES,
  ANC_MODE_LABELS,
  type AncModeKey,
  buildWireFrame,
  CMD_IDS,
  EQ_PRESETS,
  type EqPresetKey,
  GESTURE_ACTIONS,
  type GestureActionKey,
  type WireFrame,
} from "../lib/cmfProtocol";

type AdwPage = "overview" | "sound" | "gestures" | "device";

interface GestureState {
  left_double_tap: GestureActionKey;
  right_double_tap: GestureActionKey;
  left_triple_tap: GestureActionKey;
  right_triple_tap: GestureActionKey;
  left_tap_hold: GestureActionKey;
  right_tap_hold: GestureActionKey;
  left_double_tap_hold: GestureActionKey;
  right_double_tap_hold: GestureActionKey;
}

function RadialGauge({
  label,
  value,
  charging,
}: {
  label: string;
  value: number;
  charging?: boolean;
}) {
  const radius = 34;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - Math.max(0, Math.min(100, value)) / 100);
  const strokeColor =
    value <= 15 ? "#DC2626" : charging ? "#16A34A" : "#FF4D00";

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative w-24 h-24 flex items-center justify-center">
        <svg viewBox="0 0 88 88" className="w-24 h-24 -rotate-90">
          <circle
            cx="44"
            cy="44"
            r={radius}
            fill="none"
            stroke="currentColor"
            strokeWidth="6"
            className="text-neutral-200 dark:text-neutral-700"
          />
          <circle
            cx="44"
            cy="44"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="6"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-all duration-200"
          />
        </svg>
        <span className="absolute text-base font-semibold font-mono tabular-nums text-neutral-900 dark:text-neutral-100">
          {value}%
        </span>
      </div>
      <span className="text-xs text-neutral-500 dark:text-neutral-400">
        {label}
      </span>
    </div>
  );
}

function CmfBudsIllustration({
  findTarget,
}: {
  findTarget: "left" | "right" | null;
}) {
  return (
    <svg
      viewBox="0 0 260 120"
      className="w-full max-w-[260px] h-28 select-none"
      aria-label="CMF Buds 2 Hardware Illustration"
    >
      {/* Charging Case with signature dial */}
      <rect
        x="16"
        y="16"
        width="88"
        height="88"
        rx="22"
        className="fill-neutral-800 dark:fill-neutral-900 stroke-neutral-600 dark:stroke-neutral-700"
        strokeWidth="1.5"
      />
      <rect
        x="23"
        y="23"
        width="74"
        height="74"
        rx="17"
        fill="none"
        className="stroke-neutral-700"
        strokeWidth="1"
      />
      {/* Signature rotating dial corner */}
      <circle cx="84" cy="84" r="11" fill="#FF4D00" />
      <circle cx="84" cy="84" r="4" className="fill-neutral-900" />
      <circle cx="60" cy="40" r="2.2" fill="#22C55E" />

      {/* Left Earbud */}
      <g
        transform="translate(132, 22)"
        className={findTarget === "left" ? "animate-pulse" : ""}
      >
        {findTarget === "left" && (
          <circle
            cx="18"
            cy="24"
            r="26"
            fill="none"
            stroke="#FF4D00"
            strokeWidth="2"
            strokeDasharray="4 3"
          />
        )}
        <path
          d="M18 4 C8 4 2 12 2 22 C2 30 7 35 12 37 L12 68 C12 72 15 75 18 75 C21 75 24 72 24 68 L24 38 C30 35 34 29 34 21 C34 11 27 4 18 4 Z"
          className="fill-neutral-200 dark:fill-neutral-300 stroke-neutral-400 dark:stroke-neutral-500"
          strokeWidth="1.2"
        />
        <circle cx="18" cy="20" r="6" className="fill-neutral-700" />
        <text
          x="18"
          y="92"
          textAnchor="middle"
          className="fill-neutral-500 dark:fill-neutral-400 text-[10px] font-mono"
        >
          L
        </text>
      </g>

      {/* Right Earbud */}
      <g
        transform="translate(198, 22)"
        className={findTarget === "right" ? "animate-pulse" : ""}
      >
        {findTarget === "right" && (
          <circle
            cx="18"
            cy="24"
            r="26"
            fill="none"
            stroke="#FF4D00"
            strokeWidth="2"
            strokeDasharray="4 3"
          />
        )}
        <path
          d="M18 4 C9 4 2 11 2 21 C2 29 6 35 12 38 L12 68 C12 72 15 75 18 75 C21 75 24 72 24 68 L24 37 C29 35 34 30 34 22 C34 12 28 4 18 4 Z"
          className="fill-neutral-200 dark:fill-neutral-300 stroke-neutral-400 dark:stroke-neutral-500"
          strokeWidth="1.2"
        />
        <circle cx="18" cy="20" r="6" className="fill-neutral-700" />
        <text
          x="18"
          y="92"
          textAnchor="middle"
          className="fill-neutral-500 dark:fill-neutral-400 text-[10px] font-mono"
        >
          R
        </text>
      </g>
    </svg>
  );
}

export const SimulatorView: React.FC<{
  dark: boolean;
  onToggleDark: () => void;
}> = ({ dark, onToggleDark }) => {
  const [activePage, setActivePage] = useState<AdwPage>("overview");
  const [trayOpen, setTrayOpen] = useState<boolean>(false);
  const [windowVisible, setWindowVisible] = useState<boolean>(true);
  const [seq, setSeq] = useState<number>(2);

  // Device State
  const [leftBattery, setLeftBattery] = useState<number>(86);
  const [rightBattery, setRightBattery] = useState<number>(84);
  const [caseBattery, setCaseBattery] = useState<number>(72);
  const [ancMode, setAncMode] = useState<AncModeKey>("adaptive");
  const [eqPreset, setEqPreset] = useState<EqPresetKey>("dirac_opteo");
  const [eqBands, setEqBands] = useState<[number, number, number]>([0, 0, 0]);
  const [ultraBassEnabled, setUltraBassEnabled] = useState<boolean>(true);
  const [ultraBassLevel, setUltraBassLevel] = useState<number>(3);
  const [spatialAudio, setSpatialAudio] = useState<boolean>(false);
  const [lowLatency, setLowLatency] = useState<boolean>(false);
  const [inEarDetection, setInEarDetection] = useState<boolean>(true);
  const [dualConnection, setDualConnection] = useState<boolean>(true);
  const [findTarget, setFindTarget] = useState<"left" | "right" | null>(null);
  const [gestures, setGestures] = useState<GestureState>({
    left_double_tap: "next_track",
    right_double_tap: "play_pause",
    left_triple_tap: "prev_track",
    right_triple_tap: "next_track",
    left_tap_hold: "noise_control",
    right_tap_hold: "noise_control",
    left_double_tap_hold: "volume_down",
    right_double_tap_hold: "volume_up",
  });

  const [wireLog, setWireLog] = useState<WireFrame[]>(() => [
    buildWireFrame(
      "Query Battery (0xC007)",
      CMD_IDS.GET_BATTERY,
      [],
      1
    ),
  ]);

  const emitCommand = (action: string, cmdId: number, payload: number[]) => {
    const nextSeq = (seq % 255) + 1;
    setSeq(nextSeq);
    const frame = buildWireFrame(action, cmdId, payload, nextSeq);
    setWireLog((prev) => [frame, ...prev].slice(0, 8));
  };

  const handleSetAnc = (mode: AncModeKey) => {
    setAncMode(mode);
    emitCommand(
      `Set ANC: ${ANC_MODE_LABELS[mode]}`,
      CMD_IDS.SET_ANC,
      [0x01, ANC_MODE_BYTES[mode], 0x00]
    );
  };

  const handleSelectEqPreset = (preset: EqPresetKey) => {
    const def = EQ_PRESETS[preset];
    setEqPreset(preset);
    setEqBands(def.bands);
    emitCommand(`EQ Preset: ${def.label}`, CMD_IDS.SET_EQ, [
      def.code,
      def.bands[0] & 0xff,
      def.bands[1] & 0xff,
      def.bands[2] & 0xff,
    ]);
  };

  const handleBandChange = (idx: 0 | 1 | 2, val: number) => {
    const next: [number, number, number] = [...eqBands] as [number, number, number];
    next[idx] = val;
    setEqPreset("custom");
    setEqBands(next);
    emitCommand(
      `Custom EQ (${next.map((v) => `${v > 0 ? "+" : ""}${v}`).join(" / ")} dB)`,
      CMD_IDS.SET_EQ,
      [
        EQ_PRESETS.custom.code,
        next[0] & 0xff,
        next[1] & 0xff,
        next[2] & 0xff,
      ]
    );
  };

  const handleUltraBass = (enabled: boolean, level: number) => {
    setUltraBassEnabled(enabled);
    setUltraBassLevel(level);
    emitCommand(
      enabled ? `Ultra Bass Level ${level}` : "Ultra Bass Off",
      CMD_IDS.SET_ULTRA_BASS,
      [enabled ? 0x01 : 0x00, enabled ? level : 0x00]
    );
  };

  const handleSpatialAudio = (enabled: boolean) => {
    setSpatialAudio(enabled);
    emitCommand(
      `Spatial Audio ${enabled ? "On" : "Off"}`,
      CMD_IDS.SET_SPATIAL_AUDIO,
      [enabled ? 0x01 : 0x00]
    );
  };

  const handleLowLatency = (enabled: boolean) => {
    setLowLatency(enabled);
    emitCommand(
      `Low Latency ${enabled ? "On" : "Off"}`,
      CMD_IDS.SET_LOW_LATENCY,
      [enabled ? 0x01 : 0x00, 0x00]
    );
  };

  const handleInEar = (enabled: boolean) => {
    setInEarDetection(enabled);
    emitCommand(
      `In-Ear Detection ${enabled ? "On" : "Off"}`,
      CMD_IDS.SET_IN_EAR,
      [enabled ? 0x01 : 0x00]
    );
  };

  const handleDualConnection = (enabled: boolean) => {
    setDualConnection(enabled);
    emitCommand(
      `Dual Connection ${enabled ? "On" : "Off"}`,
      CMD_IDS.SET_DUAL_CONNECTION,
      [enabled ? 0x01 : 0x00]
    );
  };

  const handleGestureChange = (
    key: keyof GestureState,
    side: "left" | "right",
    triggerCode: number,
    action: GestureActionKey
  ) => {
    setGestures((prev) => ({ ...prev, [key]: action }));
    emitCommand(
      `Gesture (${side}): ${GESTURE_ACTIONS[action].label}`,
      CMD_IDS.SET_GESTURE,
      [0x01, side === "left" ? 0x02 : 0x03, triggerCode, GESTURE_ACTIONS[action].code]
    );
  };

  const handleFindBuds = (target: "left" | "right" | null) => {
    setFindTarget(target);
    const payload =
      target === "left"
        ? [0x01, 0x01]
        : target === "right"
          ? [0x02, 0x01]
          : [0x03, 0x00];
    emitCommand(
      target ? `Find My Buds (${target})` : "Find My Buds (Stop)",
      CMD_IDS.FIND_MY_BUDS,
      payload
    );
  };

  const eqPath = useMemo(() => {
    const w = 360;
    const h = 112;
    const padX = 20;
    const padY = 18;
    const plotW = w - padX * 2;
    const plotH = h - padY * 2;
    const midY = padY + plotH / 2;
    const pts = [
      { x: padX, y: midY - (eqBands[0] / 6) * (plotH / 2) },
      { x: padX + plotW * 0.5, y: midY - (eqBands[1] / 6) * (plotH / 2) },
      { x: padX + plotW, y: midY - (eqBands[2] / 6) * (plotH / 2) },
    ];
    const line = `M ${pts[0].x} ${pts[0].y} C ${(pts[0].x + pts[1].x) / 2} ${pts[0].y}, ${(pts[0].x + pts[1].x) / 2} ${pts[1].y}, ${pts[1].x} ${pts[1].y} C ${(pts[1].x + pts[2].x) / 2} ${pts[1].y}, ${(pts[1].x + pts[2].x) / 2} ${pts[2].y}, ${pts[2].x} ${pts[2].y}`;
    const area = `${line} L ${pts[2].x} ${h - padY} L ${pts[0].x} ${h - padY} Z`;
    return { pts, line, area, midY, padX, w };
  }, [eqBands]);

  const primaryAncSegment: AncModeKey =
    ancMode === "mid" || ancMode === "low" ? "high" : ancMode;

  return (
    <div className="space-y-6">
      {/* Workspace Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-neutral-200 dark:border-neutral-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
            Libadwaita Desktop & System Tray Simulator
          </h1>
          <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-0.5">
            Interactive preview of the GTK4 window, DE-independent D-Bus StatusNotifierItem tray (Cutefish, KDE, XFCE), and live RFCOMM wire frames.
          </p>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <button
            type="button"
            onClick={() => setTrayOpen((v) => !v)}
            className="px-3 py-1.5 text-xs font-medium rounded-lg border border-neutral-200 dark:border-neutral-700 text-neutral-700 dark:text-neutral-200 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors whitespace-nowrap shrink-0"
          >
            {trayOpen ? "Close Tray Menu" : "Inspect System Tray"}
          </button>
          <button
            type="button"
            onClick={onToggleDark}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg border border-neutral-200 dark:border-neutral-700 text-neutral-700 dark:text-neutral-200 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors whitespace-nowrap shrink-0"
            aria-label="Toggle Adwaita Dark Theme"
          >
            {dark ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            <span>{dark ? "Adwaita Light" : "Adwaita Dark"}</span>
          </button>
        </div>
      </div>

      {/* Main Desktop + Wire Inspector Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Left 8 Cols: Simulated GNOME Shell + Libadwaita Window */}
        <div className="xl:col-span-8 rounded-xl border border-neutral-200 dark:border-neutral-800 bg-neutral-100 dark:bg-[#161618] overflow-visible">
          {/* Simulated GNOME Top Bar */}
          <div className="relative flex items-center justify-between px-4 h-9 bg-neutral-900 text-neutral-100 text-xs rounded-t-xl select-none">
            <div className="flex items-center gap-4">
              <span className="font-semibold">Activities</span>
              <span className="text-neutral-400">CMF Buds 2</span>
            </div>
            <span className="font-mono tabular-nums text-neutral-300">
              Tue Dec 15 · 00:54
            </span>
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setTrayOpen((v) => !v)}
                className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded transition-colors ${
                  trayOpen
                    ? "bg-white/20 text-white"
                    : "hover:bg-white/10 text-neutral-200"
                }`}
                title="StatusNotifierItem Tray Indicator"
              >
                <Headphones className="w-3.5 h-3.5 text-[#FF4D00]" />
                <span className="font-mono tabular-nums">
                  {leftBattery}% / {rightBattery}%
                </span>
              </button>
              <Wifi className="w-3.5 h-3.5 text-neutral-300" />
              <Volume2 className="w-3.5 h-3.5 text-neutral-300" />
            </div>

            {/* GNOME AppIndicator / StatusNotifierItem Dropdown */}
            {trayOpen && (
              <div className="absolute right-3 top-10 z-30 w-68 rounded-xl border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-[#242428] text-neutral-900 dark:text-neutral-100 shadow-xl py-1.5 text-xs">
                <div className="px-3 py-1.5 text-neutral-500 dark:text-neutral-400 font-mono tabular-nums">
                  L {leftBattery}% · R {rightBattery}% · Case {caseBattery}%
                </div>
                <div className="my-1 border-t border-neutral-200 dark:border-neutral-700" />
                {(
                  [
                    ["adaptive", "Adaptive ANC"],
                    ["high", "Noise Cancellation (High)"],
                    ["transparency", "Transparency"],
                    ["off", "Noise Control Off"],
                  ] as [AncModeKey, string][]
                ).map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => handleSetAnc(key)}
                    className="w-full flex items-center justify-between px-3 py-1.5 hover:bg-neutral-100 dark:hover:bg-neutral-700/60 text-left transition-colors"
                  >
                    <span>{label}</span>
                    {ancMode === key && (
                      <Check className="w-3.5 h-3.5 text-[#FF4D00]" />
                    )}
                  </button>
                ))}
                <div className="my-1 border-t border-neutral-200 dark:border-neutral-700" />
                <button
                  type="button"
                  onClick={() =>
                    handleUltraBass(!ultraBassEnabled, ultraBassLevel)
                  }
                  className="w-full flex items-center justify-between px-3 py-1.5 hover:bg-neutral-100 dark:hover:bg-neutral-700/60 text-left transition-colors"
                >
                  <span>Ultra Bass (Level {ultraBassLevel})</span>
                  {ultraBassEnabled && (
                    <Check className="w-3.5 h-3.5 text-[#FF4D00]" />
                  )}
                </button>
                <button
                  type="button"
                  onClick={() => handleLowLatency(!lowLatency)}
                  className="w-full flex items-center justify-between px-3 py-1.5 hover:bg-neutral-100 dark:hover:bg-neutral-700/60 text-left transition-colors"
                >
                  <span>Low Latency Mode</span>
                  {lowLatency && (
                    <Check className="w-3.5 h-3.5 text-[#FF4D00]" />
                  )}
                </button>
                <div className="my-1 border-t border-neutral-200 dark:border-neutral-700" />
                <button
                  type="button"
                  onClick={() => {
                    setWindowVisible(true);
                    setTrayOpen(false);
                  }}
                  className="w-full px-3 py-1.5 hover:bg-neutral-100 dark:hover:bg-neutral-700/60 text-left font-medium"
                >
                  Open CMF Buds Window
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setWindowVisible(false);
                    setTrayOpen(false);
                  }}
                  className="w-full px-3 py-1.5 hover:bg-neutral-100 dark:hover:bg-neutral-700/60 text-left text-neutral-500 dark:text-neutral-400"
                >
                  Hide Window to Tray
                </button>
              </div>
            )}
          </div>

          {/* Desktop Canvas */}
          <div className="p-5 sm:p-7">
            {!windowVisible ? (
              <div className="py-20 text-center space-y-3">
                <p className="text-sm text-neutral-600 dark:text-neutral-300">
                  Window hidden to the System Tray (`hide-on-close`).
                </p>
                <button
                  type="button"
                  onClick={() => setWindowVisible(true)}
                  className="px-4 py-2 text-xs font-medium rounded-lg bg-[#EA580C] text-white hover:bg-[#DC4A05] transition-colors"
                >
                  Restore from Tray
                </button>
              </div>
            ) : (
              /* Libadwaita AdwApplicationWindow */
              <div className="rounded-xl border border-neutral-300 dark:border-neutral-700 bg-[#FAFAFA] dark:bg-[#242424] shadow-lg overflow-hidden">
                {/* AdwHeaderBar */}
                <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 bg-[#EBEBEB] dark:bg-[#2E2E30] border-b border-neutral-300/80 dark:border-neutral-700/80">
                  <button
                    type="button"
                    onClick={() => {
                      setLeftBattery((b) => (b > 20 ? b - 1 : 95));
                      setRightBattery((b) => (b > 20 ? b - 1 : 94));
                      emitCommand("Poll Battery (0xC007)", CMD_IDS.GET_BATTERY, []);
                    }}
                    className="p-1.5 rounded-md hover:bg-black/5 dark:hover:bg-white/10 text-neutral-700 dark:text-neutral-200 transition-colors"
                    title="Refresh BlueZ Battery Telemetry"
                  >
                    <RefreshCw className="w-4 h-4" />
                  </button>

                  {/* AdwViewSwitcher */}
                  <div className="flex items-center gap-1">
                    {(
                      [
                        ["overview", "Overview", Headphones],
                        ["sound", "Sound & EQ", Sliders],
                        ["gestures", "Gestures", Touchpad],
                        ["device", "Device", Smartphone],
                      ] as const
                    ).map(([id, label, Icon]) => {
                      const active = activePage === id;
                      return (
                        <button
                          key={id}
                          type="button"
                          onClick={() => setActivePage(id)}
                          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                            active
                              ? "bg-white dark:bg-[#3B3B3E] text-neutral-900 dark:text-white shadow-xs"
                              : "text-neutral-600 dark:text-neutral-300 hover:bg-black/5 dark:hover:bg-white/5"
                          }`}
                        >
                          <Icon className="w-3.5 h-3.5" />
                          <span>{label}</span>
                        </button>
                      );
                    })}
                  </div>

                  {/* Window Close-to-Tray Control */}
                  <button
                    type="button"
                    onClick={() => setWindowVisible(false)}
                    className="w-6 h-6 rounded-full bg-neutral-300/80 dark:bg-neutral-600/80 hover:bg-neutral-400 dark:hover:bg-neutral-500 flex items-center justify-center text-neutral-700 dark:text-neutral-100 text-xs transition-colors"
                    title="Close to System Tray"
                  >
                    ×
                  </button>
                </div>

                {/* AdwPreferencesPage Body */}
                <div className="p-5 sm:p-6 space-y-6">
                  {activePage === "overview" && (
                    <>
                      {/* Hardware Identity + Illustration */}
                      <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] p-4 flex flex-col sm:flex-row items-center justify-between gap-4">
                        <div className="space-y-1.5 text-center sm:text-left">
                          <div className="flex items-center justify-center sm:justify-start gap-2 text-base font-semibold text-neutral-900 dark:text-neutral-100">
                            <Bluetooth className="w-4 h-4 text-[#FF4D00]" />
                            <span>CMF Buds 2</span>
                          </div>
                          <div className="text-xs text-neutral-500 dark:text-neutral-400 font-mono tabular-nums">
                            2C:BE:EB:4A:19:7F · AAC · Firmware 1.0.2.42
                          </div>
                          <div className="text-xs text-neutral-500 dark:text-neutral-400">
                            RFCOMM Connected · {ANC_MODE_LABELS[ancMode]}
                          </div>
                        </div>
                        <CmfBudsIllustration findTarget={findTarget} />
                      </div>

                      {/* Battery Telemetry */}
                      <div>
                        <h3 className="text-xs font-semibold text-neutral-500 dark:text-neutral-400 mb-2">
                          Battery Telemetry
                        </h3>
                        <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] p-4 grid grid-cols-3 gap-4">
                          <RadialGauge label="Left Bud" value={leftBattery} />
                          <RadialGauge label="Right Bud" value={rightBattery} />
                          <RadialGauge
                            label="Charging Case"
                            value={caseBattery}
                            charging
                          />
                        </div>
                      </div>

                      {/* Noise Control */}
                      <div className="space-y-2.5">
                        <div>
                          <h3 className="text-xs font-semibold text-neutral-500 dark:text-neutral-400">
                            Noise Control
                          </h3>
                          <p className="text-xs text-neutral-500 dark:text-neutral-400">
                            48 dB Hybrid Active Noise Cancellation & Environmental Adaptive mode
                          </p>
                        </div>
                        <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] p-3 space-y-3">
                          <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5 p-1 rounded-lg bg-neutral-100 dark:bg-neutral-800">
                            {(
                              [
                                ["adaptive", "Adaptive"],
                                ["high", "Noise Cancel"],
                                ["transparency", "Transparency"],
                                ["off", "Off"],
                              ] as [AncModeKey, string][]
                            ).map(([mode, label]) => (
                              <button
                                key={mode}
                                type="button"
                                onClick={() => handleSetAnc(mode)}
                                className={`py-2 px-3 rounded-md text-xs font-semibold transition-colors whitespace-nowrap ${
                                  primaryAncSegment === mode
                                    ? "bg-[#FF4D00] text-white"
                                    : "text-neutral-700 dark:text-neutral-300 hover:bg-black/5 dark:hover:bg-white/5"
                                }`}
                              >
                                {label}
                              </button>
                            ))}
                          </div>

                          <div className="flex items-center justify-between pt-2 border-t border-neutral-100 dark:border-neutral-700/70">
                            <div>
                              <div className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                                ANC Depth Level
                              </div>
                              <div className="text-xs text-neutral-500 dark:text-neutral-400">
                                Attenuation intensity for Noise Cancellation
                              </div>
                            </div>
                            <select
                              value={ancMode}
                              onChange={(e) =>
                                handleSetAnc(e.target.value as AncModeKey)
                              }
                              className="px-3 py-1.5 text-xs rounded-lg border border-neutral-200 dark:border-neutral-600 bg-neutral-50 dark:bg-neutral-800 text-neutral-900 dark:text-neutral-100"
                            >
                              <option value="adaptive">Adaptive</option>
                              <option value="high">High (48 dB)</option>
                              <option value="mid">Mid</option>
                              <option value="low">Low</option>
                              <option value="transparency">Transparency</option>
                              <option value="off">Off</option>
                            </select>
                          </div>
                        </div>
                      </div>

                      {/* Quick Features */}
                      <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] divide-y divide-neutral-100 dark:divide-neutral-700/70">
                        <div className="flex items-center justify-between p-3.5">
                          <div>
                            <div className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                              Spatial Audio
                            </div>
                            <div className="text-xs text-neutral-500 dark:text-neutral-400">
                              360° Dirac-calibrated soundstage
                            </div>
                          </div>
                          <button
                            type="button"
                            role="switch"
                            aria-checked={spatialAudio}
                            onClick={() => handleSpatialAudio(!spatialAudio)}
                            className={`w-11 h-6 rounded-full transition-colors p-0.5 ${
                              spatialAudio
                                ? "bg-[#FF4D00]"
                                : "bg-neutral-300 dark:bg-neutral-600"
                            }`}
                          >
                            <span
                              className={`block w-5 h-5 rounded-full bg-white transition-transform ${
                                spatialAudio ? "translate-x-5" : "translate-x-0"
                              }`}
                            />
                          </button>
                        </div>
                        <div className="flex items-center justify-between p-3.5">
                          <div>
                            <div className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                              Low Latency Mode
                            </div>
                            <div className="text-xs text-neutral-500 dark:text-neutral-400">
                              Minimize Bluetooth audio delay for gaming
                            </div>
                          </div>
                          <button
                            type="button"
                            role="switch"
                            aria-checked={lowLatency}
                            onClick={() => handleLowLatency(!lowLatency)}
                            className={`w-11 h-6 rounded-full transition-colors p-0.5 ${
                              lowLatency
                                ? "bg-[#FF4D00]"
                                : "bg-neutral-300 dark:bg-neutral-600"
                            }`}
                          >
                            <span
                              className={`block w-5 h-5 rounded-full bg-white transition-transform ${
                                lowLatency ? "translate-x-5" : "translate-x-0"
                              }`}
                            />
                          </button>
                        </div>
                      </div>
                    </>
                  )}

                  {activePage === "sound" && (
                    <>
                      <div className="space-y-3">
                        <div className="flex items-center justify-between">
                          <div>
                            <h3 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100">
                              Dirac Opteo™ & Equalizer
                            </h3>
                            <p className="text-xs text-neutral-500 dark:text-neutral-400">
                              Select a tuned profile or dial in a custom 3-band EQ curve
                            </p>
                          </div>
                          <select
                            value={eqPreset}
                            onChange={(e) =>
                              handleSelectEqPreset(e.target.value as EqPresetKey)
                            }
                            className="px-3 py-1.5 text-xs rounded-lg border border-neutral-200 dark:border-neutral-600 bg-white dark:bg-neutral-800 text-neutral-900 dark:text-neutral-100"
                          >
                            {Object.entries(EQ_PRESETS).map(([key, item]) => (
                              <option key={key} value={key}>
                                {item.label}
                              </option>
                            ))}
                          </select>
                        </div>

                        {/* Smooth SVG EQ Curve */}
                        <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] p-3">
                          <svg
                            viewBox="0 0 360 112"
                            className="w-full h-28"
                            aria-label="3-Band EQ Response Curve"
                          >
                            <line
                              x1={eqPath.padX}
                              y1={eqPath.midY}
                              x2={eqPath.w - eqPath.padX}
                              y2={eqPath.midY}
                              stroke="currentColor"
                              strokeOpacity="0.18"
                              strokeWidth="1"
                            />
                            <path
                              d={eqPath.area}
                              fill="#FF4D00"
                              fillOpacity="0.14"
                            />
                            <path
                              d={eqPath.line}
                              fill="none"
                              stroke="#FF4D00"
                              strokeWidth="2.5"
                            />
                            {eqPath.pts.map((pt, idx) => (
                              <circle
                                key={idx}
                                cx={pt.x}
                                cy={pt.y}
                                r="4.5"
                                fill="#FF4D00"
                              />
                            ))}
                          </svg>
                          <div className="grid grid-cols-3 text-center text-xs text-neutral-500 dark:text-neutral-400 font-mono tabular-nums">
                            <span>
                              Bass {eqBands[0] > 0 ? `+${eqBands[0]}` : eqBands[0]} dB
                            </span>
                            <span>
                              Mid {eqBands[1] > 0 ? `+${eqBands[1]}` : eqBands[1]} dB
                            </span>
                            <span>
                              Treble {eqBands[2] > 0 ? `+${eqBands[2]}` : eqBands[2]} dB
                            </span>
                          </div>
                        </div>

                        {/* 3-Band Sliders */}
                        <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] divide-y divide-neutral-100 dark:divide-neutral-700/70">
                          {(["Bass", "Mid", "Treble"] as const).map((band, idx) => (
                            <div
                              key={band}
                              className="flex items-center justify-between gap-4 p-3.5"
                            >
                              <span className="text-sm font-medium text-neutral-900 dark:text-neutral-100 w-20">
                                {band}
                              </span>
                              <input
                                type="range"
                                min={-6}
                                max={6}
                                step={1}
                                value={eqBands[idx]}
                                onChange={(e) =>
                                  handleBandChange(
                                    idx as 0 | 1 | 2,
                                    Number(e.target.value)
                                  )
                                }
                                className="flex-1 accent-[#FF4D00]"
                              />
                              <span className="w-12 text-right text-xs font-mono tabular-nums text-neutral-600 dark:text-neutral-300">
                                {eqBands[idx] > 0 ? `+${eqBands[idx]}` : eqBands[idx]} dB
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Ultra Bass */}
                      <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] divide-y divide-neutral-100 dark:divide-neutral-700/70">
                        <div className="flex items-center justify-between p-3.5">
                          <div>
                            <div className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                              Ultra Bass Technology
                            </div>
                            <div className="text-xs text-neutral-500 dark:text-neutral-400">
                              Dynamic real-time low-frequency enhancement
                            </div>
                          </div>
                          <button
                            type="button"
                            role="switch"
                            aria-checked={ultraBassEnabled}
                            onClick={() =>
                              handleUltraBass(!ultraBassEnabled, ultraBassLevel)
                            }
                            className={`w-11 h-6 rounded-full transition-colors p-0.5 ${
                              ultraBassEnabled
                                ? "bg-[#FF4D00]"
                                : "bg-neutral-300 dark:bg-neutral-600"
                            }`}
                          >
                            <span
                              className={`block w-5 h-5 rounded-full bg-white transition-transform ${
                                ultraBassEnabled
                                  ? "translate-x-5"
                                  : "translate-x-0"
                              }`}
                            />
                          </button>
                        </div>
                        <div className="flex items-center justify-between p-3.5">
                          <span className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                            Bass Intensity Level
                          </span>
                          <div className="flex items-center gap-1.5">
                            {[1, 2, 3, 4, 5].map((lvl) => (
                              <button
                                key={lvl}
                                type="button"
                                disabled={!ultraBassEnabled}
                                onClick={() =>
                                  handleUltraBass(ultraBassEnabled, lvl)
                                }
                                className={`w-8 h-8 rounded-lg text-xs font-mono tabular-nums font-semibold transition-colors ${
                                  ultraBassEnabled && ultraBassLevel === lvl
                                    ? "bg-[#FF4D00] text-white"
                                    : "bg-neutral-100 dark:bg-neutral-800 text-neutral-700 dark:text-neutral-300 disabled:opacity-40"
                                }`}
                              >
                                {lvl}
                              </button>
                            ))}
                          </div>
                        </div>
                      </div>
                    </>
                  )}

                  {activePage === "gestures" && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {(
                        [
                          ["left", "Left Earbud Gestures"],
                          ["right", "Right Earbud Gestures"],
                        ] as const
                      ).map(([side, heading]) => (
                        <div key={side} className="space-y-2">
                          <h3 className="text-xs font-semibold text-neutral-500 dark:text-neutral-400">
                            {heading}
                          </h3>
                          <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] divide-y divide-neutral-100 dark:divide-neutral-700/70">
                            {(
                              [
                                ["double_tap", "Double Tap", 0x02],
                                ["triple_tap", "Triple Tap", 0x03],
                                ["tap_and_hold", "Tap & Hold", 0x07],
                                ["double_tap_and_hold", "Double Tap & Hold", 0x09],
                              ] as const
                            ).map(([slot, label, triggerCode]) => {
                              const stateKey =
                                `${side}_${slot}` as keyof GestureState;
                              return (
                                <div
                                  key={slot}
                                  className="flex items-center justify-between gap-2 p-3"
                                >
                                  <span className="text-xs font-medium text-neutral-800 dark:text-neutral-200">
                                    {label}
                                  </span>
                                  <select
                                    value={gestures[stateKey]}
                                    onChange={(e) =>
                                      handleGestureChange(
                                        stateKey,
                                        side,
                                        triggerCode,
                                        e.target.value as GestureActionKey
                                      )
                                    }
                                    className="px-2.5 py-1 text-xs rounded-md border border-neutral-200 dark:border-neutral-600 bg-neutral-50 dark:bg-neutral-800 text-neutral-900 dark:text-neutral-100"
                                  >
                                    {Object.entries(GESTURE_ACTIONS).map(
                                      ([k, item]) => (
                                        <option key={k} value={k}>
                                          {item.label}
                                        </option>
                                      )
                                    )}
                                  </select>
                                </div>
                              );
                            })}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {activePage === "device" && (
                    <div className="space-y-4">
                      <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] divide-y divide-neutral-100 dark:divide-neutral-700/70">
                        <div className="flex items-center justify-between p-3.5">
                          <div>
                            <div className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                              In-Ear Detection
                            </div>
                            <div className="text-xs text-neutral-500 dark:text-neutral-400">
                              Automatically pause playback when earbuds are removed
                            </div>
                          </div>
                          <button
                            type="button"
                            role="switch"
                            aria-checked={inEarDetection}
                            onClick={() => handleInEar(!inEarDetection)}
                            className={`w-11 h-6 rounded-full transition-colors p-0.5 ${
                              inEarDetection
                                ? "bg-[#FF4D00]"
                                : "bg-neutral-300 dark:bg-neutral-600"
                            }`}
                          >
                            <span
                              className={`block w-5 h-5 rounded-full bg-white transition-transform ${
                                inEarDetection ? "translate-x-5" : "translate-x-0"
                              }`}
                            />
                          </button>
                        </div>

                        <div className="flex items-center justify-between p-3.5">
                          <div>
                            <div className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                              Dual Connection (Multipoint)
                            </div>
                            <div className="text-xs text-neutral-500 dark:text-neutral-400">
                              Connected hosts: Fedora Workstation · Pixel 9
                            </div>
                          </div>
                          <button
                            type="button"
                            role="switch"
                            aria-checked={dualConnection}
                            onClick={() => handleDualConnection(!dualConnection)}
                            className={`w-11 h-6 rounded-full transition-colors p-0.5 ${
                              dualConnection
                                ? "bg-[#FF4D00]"
                                : "bg-neutral-300 dark:bg-neutral-600"
                            }`}
                          >
                            <span
                              className={`block w-5 h-5 rounded-full bg-white transition-transform ${
                                dualConnection ? "translate-x-5" : "translate-x-0"
                              }`}
                            />
                          </button>
                        </div>
                      </div>

                      <div className="rounded-xl border border-neutral-200 dark:border-neutral-700/80 bg-white dark:bg-[#2C2C2E] p-4 flex flex-wrap items-center justify-between gap-3">
                        <div>
                          <div className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                            Find My Earbuds
                          </div>
                          <div className="text-xs text-neutral-500 dark:text-neutral-400">
                            Emit a locating chime on an individual earbud
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => handleFindBuds("left")}
                            className={`px-3 py-1.5 text-xs font-medium rounded-lg border transition-colors ${
                              findTarget === "left"
                                ? "bg-[#FF4D00] border-[#FF4D00] text-white"
                                : "border-neutral-200 dark:border-neutral-600 text-neutral-800 dark:text-neutral-200"
                            }`}
                          >
                            Ring Left
                          </button>
                          <button
                            type="button"
                            onClick={() => handleFindBuds("right")}
                            className={`px-3 py-1.5 text-xs font-medium rounded-lg border transition-colors ${
                              findTarget === "right"
                                ? "bg-[#FF4D00] border-[#FF4D00] text-white"
                                : "border-neutral-200 dark:border-neutral-600 text-neutral-800 dark:text-neutral-200"
                            }`}
                          >
                            Ring Right
                          </button>
                          <button
                            type="button"
                            onClick={() => handleFindBuds(null)}
                            className="px-3 py-1.5 text-xs font-medium rounded-lg bg-red-600 text-white hover:bg-red-700 transition-colors"
                          >
                            Stop
                          </button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right 4 Cols: Live RFCOMM Wire Inspector */}
        <div className="xl:col-span-4 rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#1E1E20] p-5 space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-neutral-200 dark:border-neutral-800">
            <div>
              <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100">
                RFCOMM Wire Inspector
              </h2>
              <p className="text-xs text-neutral-500 dark:text-neutral-400 font-mono">
                UUID aeac4a03 · CRC-16/MODBUS
              </p>
            </div>
            <button
              type="button"
              onClick={() =>
                setWireLog([
                  buildWireFrame("Query Battery (0xC007)", CMD_IDS.GET_BATTERY, [], seq),
                ])
              }
              className="text-xs text-neutral-500 hover:text-neutral-900 dark:hover:text-neutral-100 transition-colors"
            >
              Reset
            </button>
          </div>

          <div className="space-y-3">
            {wireLog.map((frame, index) => (
              <div
                key={frame.id}
                className={`p-3 rounded-lg border text-xs space-y-1.5 ${
                  index === 0
                    ? "border-[#FF4D00]/40 bg-[#FF4D00]/[0.04]"
                    : "border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-900/40"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-neutral-900 dark:text-neutral-100 truncate">
                    {frame.action}
                  </span>
                  <span className="font-mono tabular-nums text-neutral-500 dark:text-neutral-400 shrink-0">
                    {frame.timestamp}
                  </span>
                </div>
                <div className="font-mono tabular-nums text-[11px] text-neutral-800 dark:text-neutral-200 break-all leading-relaxed">
                  {frame.fullHex}
                </div>
                <div className="flex items-center gap-2 text-[11px] text-neutral-500 dark:text-neutral-400 font-mono tabular-nums">
                  <span>CMD {frame.cmdHex}</span>
                  <span>·</span>
                  <span>SEQ {frame.seq}</span>
                  <span>·</span>
                  <span>CRC {frame.crcHex}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
