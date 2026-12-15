"""Nothing / CMF Buds 2 Bluetooth Classic RFCOMM wire protocol.

Implements the clean-room reverse-engineered Nothing NT Link SPP protocol
documented across open-source Linux clients (EarA-linux, nothingctl, ear-web):
- Service UUID: aeac4a03-dff5-498f-843a-34487cf133eb
- Fast Pair UUID: df21fe2c-2515-4fdb-8886-f12c4d67927c
- Frame format: [0x55, 0x60, 0x01, cmd_lo, cmd_hi, len, 0x00, seq, ...payload, crc_lo, crc_hi]
- Checksum: CRC-16/MODBUS (poly 0xA001, init 0xFFFF)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum, Enum
from typing import Callable, List, Optional


NOTHING_SPP_UUID = "aeac4a03-dff5-498f-843a-34487cf133eb"
FAST_PAIR_UUID = "df21fe2c-2515-4fdb-8886-f12c4d67927c"

FRAME_MAGIC = bytes((0x55, 0x60, 0x01))

# Command IDs (little-endian uint16 on the wire)
CMD_GET_DEVICE_INFO = 0xC001
CMD_GET_BATTERY = 0xC007
CMD_SET_ANC = 0x0FF0
CMD_GET_ANC = 0xC01E
CMD_SET_EQ = 0xF01F
CMD_GET_EQ = 0xC01F
CMD_SET_ULTRA_BASS = 0xF022
CMD_SET_SPATIAL_AUDIO = 0xF024
CMD_SET_LOW_LATENCY = 0xF004
CMD_SET_IN_EAR = 0xF006
CMD_SET_GESTURE = 0xF003
CMD_FIND_MY_BUDS = 0xF002
CMD_SET_DUAL_CONNECTION = 0xF015


class AncMode(IntEnum):
    OFF = 0x05
    TRANSPARENCY = 0x07
    ANC_HIGH = 0x01
    ANC_MID = 0x02
    ANC_LOW = 0x03
    ANC_ADAPTIVE = 0x04

    @property
    def label(self) -> str:
        return {
            AncMode.OFF: "Off",
            AncMode.TRANSPARENCY: "Transparency",
            AncMode.ANC_HIGH: "Noise Cancellation (High · 48 dB)",
            AncMode.ANC_MID: "Noise Cancellation (Mid)",
            AncMode.ANC_LOW: "Noise Cancellation (Low)",
            AncMode.ANC_ADAPTIVE: "Adaptive ANC",
        }[self]

    @property
    def short_label(self) -> str:
        return {
            AncMode.OFF: "Off",
            AncMode.TRANSPARENCY: "Transparency",
            AncMode.ANC_HIGH: "ANC High",
            AncMode.ANC_MID: "ANC Mid",
            AncMode.ANC_LOW: "ANC Low",
            AncMode.ANC_ADAPTIVE: "Adaptive",
        }[self]


class EqPreset(IntEnum):
    DIRAC_OPTEO = 0x00
    POP = 0x01
    ROCK = 0x02
    ELECTRONIC = 0x03
    CLASSICAL = 0x04
    ENHANCE_VOCALS = 0x05
    CUSTOM = 0x06

    @property
    def label(self) -> str:
        return {
            EqPreset.DIRAC_OPTEO: "Dirac Opteo™ (Balanced)",
            EqPreset.POP: "Pop",
            EqPreset.ROCK: "Rock",
            EqPreset.ELECTRONIC: "Electronic",
            EqPreset.CLASSICAL: "Classical",
            EqPreset.ENHANCE_VOCALS: "Enhance Vocals",
            EqPreset.CUSTOM: "Custom 3-Band",
        }[self]

    @property
    def default_bands(self) -> tuple[int, int, int]:
        return {
            EqPreset.DIRAC_OPTEO: (0, 0, 0),
            EqPreset.POP: (2, 1, 2),
            EqPreset.ROCK: (4, -1, 3),
            EqPreset.ELECTRONIC: (5, -2, 4),
            EqPreset.CLASSICAL: (1, 0, 3),
            EqPreset.ENHANCE_VOCALS: (-2, 4, 2),
            EqPreset.CUSTOM: (0, 0, 0),
        }[self]


class GestureAction(str, Enum):
    PLAY_PAUSE = "play_pause"
    NEXT_TRACK = "next_track"
    PREV_TRACK = "prev_track"
    VOICE_ASSISTANT = "voice_assistant"
    VOLUME_UP = "volume_up"
    VOLUME_DOWN = "volume_down"
    NOISE_CONTROL = "noise_control"
    NONE = "none"

    @property
    def wire_code(self) -> int:
        return {
            GestureAction.NONE: 0x00,
            GestureAction.PLAY_PAUSE: 0x02,
            GestureAction.PREV_TRACK: 0x08,
            GestureAction.NEXT_TRACK: 0x09,
            GestureAction.VOICE_ASSISTANT: 0x0B,
            GestureAction.NOISE_CONTROL: 0x0A,
            GestureAction.VOLUME_UP: 0x12,
            GestureAction.VOLUME_DOWN: 0x13,
        }[self]

    @property
    def label(self) -> str:
        return {
            GestureAction.PLAY_PAUSE: "Play / Pause",
            GestureAction.NEXT_TRACK: "Next Track",
            GestureAction.PREV_TRACK: "Previous Track",
            GestureAction.VOICE_ASSISTANT: "Voice Assistant",
            GestureAction.VOLUME_UP: "Volume Up",
            GestureAction.VOLUME_DOWN: "Volume Down",
            GestureAction.NOISE_CONTROL: "Cycle Noise Control",
            GestureAction.NONE: "No Action",
        }[self]


@dataclass
class GestureConfig:
    left_double_tap: GestureAction = GestureAction.NEXT_TRACK
    right_double_tap: GestureAction = GestureAction.PLAY_PAUSE
    left_triple_tap: GestureAction = GestureAction.PREV_TRACK
    right_triple_tap: GestureAction = GestureAction.NEXT_TRACK
    left_tap_hold: GestureAction = GestureAction.NOISE_CONTROL
    right_tap_hold: GestureAction = GestureAction.NOISE_CONTROL
    left_double_tap_hold: GestureAction = GestureAction.VOLUME_DOWN
    right_double_tap_hold: GestureAction = GestureAction.VOLUME_UP


@dataclass
class BudsState:
    connected: bool = False
    demo_mode: bool = False
    device_name: str = "CMF Buds 2"
    mac_address: str = "00:00:00:00:00:00"
    model_id: str = "B179"
    firmware_version: str = "1.0.2.42"
    codec: str = "AAC"

    left_battery: int = 86
    right_battery: int = 84
    case_battery: int = 72
    left_charging: bool = False
    right_charging: bool = False
    case_charging: bool = False

    anc_mode: AncMode = AncMode.ANC_ADAPTIVE
    eq_preset: EqPreset = EqPreset.DIRAC_OPTEO
    eq_bass: int = 0
    eq_mid: int = 0
    eq_treble: int = 0

    ultra_bass_enabled: bool = True
    ultra_bass_level: int = 3  # 1..5
    spatial_audio: bool = False
    low_latency: bool = False
    in_ear_detection: bool = True
    dual_connection: bool = True
    dual_devices: List[str] = field(
        default_factory=lambda: ["Fedora Workstation", "Pixel 9"]
    )
    find_my_buds_target: Optional[str] = None  # None | "left" | "right" | "both"
    gestures: GestureConfig = field(default_factory=GestureConfig)
    last_tx_hex: str = ""


def crc16_modbus(data: bytes) -> int:
    """Compute CRC-16/MODBUS (polynomial 0xA001, initial 0xFFFF)."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def build_frame(cmd_id: int, payload: bytes = b"", seq: int = 1) -> bytes:
    """Build a Nothing/CMF binary protocol frame."""
    header = bytes([
        0x55,
        0x60,
        0x01,
        cmd_id & 0xFF,
        (cmd_id >> 8) & 0xFF,
        len(payload) & 0xFF,
        0x00,
        seq & 0xFF,
    ])
    body = header + payload
    crc = crc16_modbus(body)
    return body + bytes([crc & 0xFF, (crc >> 8) & 0xFF])


def format_hex(frame: bytes) -> str:
    return " ".join(f"{b:02X}" for b in frame)


class FrameStreamParser:
    """Incremental parser for coalesced or fragmented RFCOMM packets."""

    def __init__(self, on_frame: Callable[[int, int, bytes], None]) -> None:
        self._buf = bytearray()
        self._on_frame = on_frame

    def feed(self, chunk: bytes) -> None:
        self._buf.extend(chunk)
        while len(self._buf) >= 10:
            magic_idx = self._buf.find(FRAME_MAGIC)
            if magic_idx == -1:
                # Keep trailing 2 bytes in case magic spans read boundary
                del self._buf[:-2]
                return
            if magic_idx > 0:
                del self._buf[:magic_idx]
            if len(self._buf) < 10:
                return

            payload_len = self._buf[5]
            total_len = 8 + payload_len + 2
            if len(self._buf) < total_len:
                return

            raw = bytes(self._buf[:total_len])
            del self._buf[:total_len]

            expected_crc = crc16_modbus(raw[:-2])
            actual_crc = raw[-2] | (raw[-1] << 8)
            if expected_crc != actual_crc:
                continue

            cmd_id = raw[3] | (raw[4] << 8)
            seq = raw[7]
            payload = raw[8 : 8 + payload_len]
            self._on_frame(cmd_id, seq, payload)


class CmfProtocolEncoder:
    """Generates wire-ready RFCOMM frames for CMF Buds 2 features."""

    def __init__(self) -> None:
        self._seq = 1

    def _next_seq(self) -> int:
        val = self._seq
        self._seq = (self._seq % 255) + 1
        return val

    def query_battery(self) -> bytes:
        return build_frame(CMD_GET_BATTERY, b"", self._next_seq())

    def query_device_info(self) -> bytes:
        return build_frame(CMD_GET_DEVICE_INFO, b"", self._next_seq())

    def set_anc(self, mode: AncMode) -> bytes:
        # Payload [0x01, mode_byte, 0x00] per reverse-engineered 0x0FF0 spec
        return build_frame(CMD_SET_ANC, bytes([0x01, int(mode), 0x00]), self._next_seq())

    def set_eq(self, preset: EqPreset, bass: int = 0, mid: int = 0, treble: int = 0) -> bytes:
        def signed_byte(v: int) -> int:
            clamped = max(-6, min(6, v))
            return clamped & 0xFF

        payload = bytes([
            int(preset),
            signed_byte(bass),
            signed_byte(mid),
            signed_byte(treble),
        ])
        return build_frame(CMD_SET_EQ, payload, self._next_seq())

    def set_ultra_bass(self, enabled: bool, level: int) -> bytes:
        level_byte = max(1, min(5, level)) if enabled else 0
        return build_frame(
            CMD_SET_ULTRA_BASS,
            bytes([0x01 if enabled else 0x00, level_byte]),
            self._next_seq(),
        )

    def set_spatial_audio(self, enabled: bool) -> bytes:
        return build_frame(
            CMD_SET_SPATIAL_AUDIO,
            bytes([0x01 if enabled else 0x00]),
            self._next_seq(),
        )

    def set_low_latency(self, enabled: bool) -> bytes:
        return build_frame(
            CMD_SET_LOW_LATENCY,
            bytes([0x01 if enabled else 0x00, 0x00]),
            self._next_seq(),
        )

    def set_in_ear_detection(self, enabled: bool) -> bytes:
        return build_frame(
            CMD_SET_IN_EAR,
            bytes([0x01 if enabled else 0x00]),
            self._next_seq(),
        )

    def set_dual_connection(self, enabled: bool) -> bytes:
        return build_frame(
            CMD_SET_DUAL_CONNECTION,
            bytes([0x01 if enabled else 0x00]),
            self._next_seq(),
        )

    def set_gesture(self, side: str, trigger_code: int, action: GestureAction) -> bytes:
        side_byte = 0x02 if side == "left" else 0x03
        return build_frame(
            CMD_SET_GESTURE,
            bytes([0x01, side_byte, trigger_code, action.wire_code]),
            self._next_seq(),
        )

    def set_find_my_buds(self, target: Optional[str]) -> bytes:
        if target == "left":
            payload = bytes([0x01, 0x01])
        elif target == "right":
            payload = bytes([0x02, 0x01])
        elif target == "both":
            payload = bytes([0x03, 0x01])
        else:
            payload = bytes([0x03, 0x00])
        return build_frame(CMD_FIND_MY_BUDS, payload, self._next_seq())
