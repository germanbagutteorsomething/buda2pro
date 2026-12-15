export const NOTHING_SPP_UUID = "aeac4a03-dff5-498f-843a-34487cf133eb";
export const FAST_PAIR_UUID = "df21fe2c-2515-4fdb-8886-f12c4d67927c";

export const CMD_IDS = {
  GET_DEVICE_INFO: 0xc001,
  GET_BATTERY: 0xc007,
  SET_ANC: 0x0ff0,
  SET_EQ: 0xf01f,
  SET_ULTRA_BASS: 0xf022,
  SET_SPATIAL_AUDIO: 0xf024,
  SET_LOW_LATENCY: 0xf004,
  SET_IN_EAR: 0xf006,
  SET_GESTURE: 0xf003,
  FIND_MY_BUDS: 0xf002,
  SET_DUAL_CONNECTION: 0xf015,
} as const;

export type AncModeKey =
  | "adaptive"
  | "high"
  | "mid"
  | "low"
  | "transparency"
  | "off";

export const ANC_MODE_BYTES: Record<AncModeKey, number> = {
  high: 0x01,
  mid: 0x02,
  low: 0x03,
  adaptive: 0x04,
  off: 0x05,
  transparency: 0x07,
};

export const ANC_MODE_LABELS: Record<AncModeKey, string> = {
  adaptive: "Adaptive ANC",
  high: "Noise Cancellation (High · 48 dB)",
  mid: "Noise Cancellation (Mid)",
  low: "Noise Cancellation (Low)",
  transparency: "Transparency",
  off: "Off",
};

export type EqPresetKey =
  | "dirac_opteo"
  | "pop"
  | "rock"
  | "electronic"
  | "classical"
  | "vocals"
  | "custom";

export const EQ_PRESETS: Record<
  EqPresetKey,
  { code: number; label: string; bands: [number, number, number] }
> = {
  dirac_opteo: { code: 0x00, label: "Dirac Opteo™ (Balanced)", bands: [0, 0, 0] },
  pop: { code: 0x01, label: "Pop", bands: [2, 1, 2] },
  rock: { code: 0x02, label: "Rock", bands: [4, -1, 3] },
  electronic: { code: 0x03, label: "Electronic", bands: [5, -2, 4] },
  classical: { code: 0x04, label: "Classical", bands: [1, 0, 3] },
  vocals: { code: 0x05, label: "Enhance Vocals", bands: [-2, 4, 2] },
  custom: { code: 0x06, label: "Custom 3-Band", bands: [0, 0, 0] },
};

export type GestureActionKey =
  | "play_pause"
  | "next_track"
  | "prev_track"
  | "voice_assistant"
  | "volume_up"
  | "volume_down"
  | "noise_control"
  | "none";

export const GESTURE_ACTIONS: Record<
  GestureActionKey,
  { code: number; label: string }
> = {
  play_pause: { code: 0x02, label: "Play / Pause" },
  next_track: { code: 0x09, label: "Next Track" },
  prev_track: { code: 0x08, label: "Previous Track" },
  voice_assistant: { code: 0x0b, label: "Voice Assistant" },
  volume_up: { code: 0x12, label: "Volume Up" },
  volume_down: { code: 0x13, label: "Volume Down" },
  noise_control: { code: 0x0a, label: "Cycle Noise Control" },
  none: { code: 0x00, label: "No Action" },
};

export function crc16Modbus(bytes: number[]): number {
  let crc = 0xffff;
  for (const byte of bytes) {
    crc ^= byte & 0xff;
    for (let i = 0; i < 8; i++) {
      if (crc & 0x0001) {
        crc = (crc >> 1) ^ 0xa001;
      } else {
        crc >>= 1;
      }
    }
  }
  return crc & 0xffff;
}

export interface WireFrame {
  id: string;
  action: string;
  cmdHex: string;
  seq: number;
  payloadHex: string;
  crcHex: string;
  fullHex: string;
  timestamp: string;
}

export function buildWireFrame(
  action: string,
  cmdId: number,
  payload: number[],
  seq: number
): WireFrame {
  const header = [
    0x55,
    0x60,
    0x01,
    cmdId & 0xff,
    (cmdId >> 8) & 0xff,
    payload.length & 0xff,
    0x00,
    seq & 0xff,
  ];
  const body = [...header, ...payload];
  const crc = crc16Modbus(body);
  const full = [...body, crc & 0xff, (crc >> 8) & 0xff];

  const toHex = (arr: number[]) =>
    arr.map((b) => b.toString(16).toUpperCase().padStart(2, "0")).join(" ");

  return {
    id: `${seq}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    action,
    cmdHex: `0x${cmdId.toString(16).toUpperCase().padStart(4, "0")}`,
    seq,
    payloadHex: payload.length ? toHex(payload) : "—",
    crcHex: toHex([crc & 0xff, (crc >> 8) & 0xff]),
    fullHex: toHex(full),
    timestamp: new Date().toLocaleTimeString([], {
      hour12: false,
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    }),
  };
}
