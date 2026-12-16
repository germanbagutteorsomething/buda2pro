"""BlueZ D-Bus discovery and non-blocking RFCOMM transport for CMF Buds 2."""

from __future__ import annotations

import logging
import os
import socket
import subprocess
import threading
from dataclasses import dataclass
from typing import Callable, List, Optional

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gio, GLib

from .protocol import (
    AncMode,
    BudsState,
    CmfProtocolEncoder,
    EqPreset,
    FrameStreamParser,
    GestureAction,
    NOTHING_SPP_UUID,
    format_hex,
)

log = logging.getLogger(__name__)

PROFILE_XML = """
<node>
  <interface name="org.bluez.Profile1">
    <method name="Release"/>
    <method name="NewConnection">
      <arg name="device" type="o" direction="in"/>
      <arg name="fd" type="h" direction="in"/>
      <arg name="fd_properties" type="a{sv}" direction="in"/>
    </method>
    <method name="RequestDisconnection">
      <arg name="device" type="o" direction="in"/>
    </method>
  </interface>
</node>
"""


@dataclass
class DiscoveredBuds:
    object_path: str
    name: str
    address: str
    connected: bool


class BluezBudsController:
    """Manages BlueZ D-Bus device discovery, RFCOMM I/O, and Demo simulation."""

    PROFILE_PATH = "/io/github/cmfbuds/BluezProfile"

    def __init__(self, on_state_changed: Callable[[BudsState], None]) -> None:
        self._on_state_changed = on_state_changed
        self.state = BudsState()
        self.encoder = CmfProtocolEncoder()
        self._sock: Optional[socket.socket] = None
        self._reader_thread: Optional[threading.Thread] = None
        self._connect_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._bus: Optional[Gio.DBusConnection] = None
        self._parser = FrameStreamParser(self._handle_rx_frame)
        self._poll_source_id: Optional[int] = None
        self._profile_reg_id: Optional[int] = None

    def start(self, demo: bool = False) -> None:
        if demo:
            self.enable_demo_mode()
            return

        def _init_worker() -> None:
            try:
                self._bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
                self._register_bluez_profile()
                self._watch_bluez_properties()
                self.scan_and_connect(async_connect=False)
            except Exception as exc:
                log.warning("BlueZ unavailable (%s); ready without buds connected.", exc)
                GLib.idle_add(self._emit_idle)

        threading.Thread(target=_init_worker, name="cmf-bluez-init", daemon=True).start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._poll_source_id is not None:
            GLib.source_remove(self._poll_source_id)
            self._poll_source_id = None
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def enable_demo_mode(self) -> None:
        self.stop()
        self.state.demo_mode = True
        self.state.connected = True
        self.state.device_name = "CMF Buds 2"
        self.state.mac_address = "2C:BE:EB:4A:19:7F"
        self.state.left_battery = 88
        self.state.right_battery = 85
        self.state.case_battery = 74
        self._emit()

    def _register_bluez_profile(self) -> None:
        """Register BlueZ Profile1 for Nothing SPP UUID (no sdptool required)."""
        if not self._bus or self._profile_reg_id is not None:
            return
        try:
            info = Gio.DBusNodeInfo.new_for_xml(PROFILE_XML)
            self._profile_reg_id = self._bus.register_object(
                self.PROFILE_PATH,
                info.interfaces[0],
                self._handle_profile_call,
                None,
                None,
            )
            opts = {
                "Name": GLib.Variant("s", "CMF Buds Controller"),
                "Role": GLib.Variant("s", "client"),
                "AutoConnect": GLib.Variant("b", True),
            }
            self._bus.call_sync(
                "org.bluez",
                "/org/bluez",
                "org.bluez.ProfileManager1",
                "RegisterProfile",
                GLib.Variant("(osa{sv})", (self.PROFILE_PATH, NOTHING_SPP_UUID, opts)),
                None,
                Gio.DBusCallFlags.NONE,
                2000,
                None,
            )
        except Exception as exc:
            log.debug("BlueZ ProfileManager1 registration skipped: %s", exc)

    def _handle_profile_call(
        self, _conn, _sender, _path, _iface, method_name: str, params, invocation
    ) -> None:
        if method_name == "NewConnection":
            device_path, fd_idx, _props = params.unpack()
            msg = invocation.get_message()
            fd_list = msg.get_unix_fd_list()
            if fd_list is not None:
                raw_fd = fd_list.get(fd_idx)
                dup_fd = os.dup(raw_fd)
                sock = socket.fromfd(
                    dup_fd, socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM
                )
                os.close(dup_fd)
                self._attach_socket(sock, device_path)
            invocation.return_value(None)
        elif method_name == "RequestDisconnection":
            GLib.idle_add(self._on_disconnect)
            invocation.return_value(None)
        else:
            invocation.return_value(None)

    def list_paired_devices(self) -> List[DiscoveredBuds]:
        if not self._bus:
            return []
        devices: List[DiscoveredBuds] = []
        try:
            proxy = Gio.DBusProxy.new_sync(
                self._bus,
                Gio.DBusProxyFlags.NONE,
                None,
                "org.bluez",
                "/",
                "org.freedesktop.DBus.ObjectManager",
                None,
            )
            objects = proxy.call_sync(
                "GetManagedObjects", None, Gio.DBusCallFlags.NONE, 2000, None
            )
            managed = objects.unpack()[0]
            for path, interfaces in managed.items():
                dev = interfaces.get("org.bluez.Device1")
                if not dev:
                    continue
                uuids = [u.lower() for u in dev.get("UUIDs", [])]
                name = dev.get("Alias") or dev.get("Name") or "Bluetooth Audio"
                if (
                    NOTHING_SPP_UUID in uuids
                    or "cmf" in name.lower()
                    or "nothing" in name.lower()
                ):
                    devices.append(
                        DiscoveredBuds(
                            object_path=path,
                            name=name,
                            address=dev.get("Address", ""),
                            connected=bool(dev.get("Connected", False)),
                        )
                    )
        except Exception as exc:
            log.debug("BlueZ device enumeration failed: %s", exc)
        return devices

    def scan_and_connect(self, async_connect: bool = True) -> bool:
        if async_connect:
            threading.Thread(
                target=lambda: self.scan_and_connect(async_connect=False),
                name="cmf-bluez-scan",
                daemon=True,
            ).start()
            return self.state.connected

        if self._bus is None:
            try:
                self._bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            except Exception:
                self.state.connected = False
                GLib.idle_add(self._emit_idle)
                return False

        devices = self.list_paired_devices()
        connected_devs = [d for d in devices if d.connected]
        target = connected_devs[0] if connected_devs else (devices[0] if devices else None)
        if not target:
            self.state.connected = False
            GLib.idle_add(self._emit_idle)
            return False
        return self.connect_device(target.address, target.name, target.object_path)

    def _resolve_rfcomm_channel(self, address: str) -> int:
        """Resolve RFCOMM channel via sdptool if available, else fallback to 15."""
        try:
            out = subprocess.check_output(
                ["sdptool", "browse", "--tree", address],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=4,
            )
            in_target_block = False
            for line in out.splitlines():
                if NOTHING_SPP_UUID in line.lower():
                    in_target_block = True
                elif in_target_block and "Channel:" in line:
                    return int(line.split("Channel:")[-1].strip())
                elif in_target_block and line.startswith("Service Name:"):
                    in_target_block = False
        except Exception as exc:
            log.debug("sdptool unavailable/skipped (%s); defaulting to channel 15", exc)
        return 15

    def _attach_socket(self, sock: socket.socket, device_label: str = "") -> None:
        self.stop()
        sock.settimeout(None)
        self._sock = sock
        self._stop_event.clear()
        self._reader_thread = threading.Thread(
            target=self._read_loop, name="cmf-rfcomm-rx", daemon=True
        )
        self._reader_thread.start()
        self.state.demo_mode = False
        self.state.connected = True
        if device_label and not self.state.device_name:
            self.state.device_name = "CMF Buds 2"
        self._send_frame(self.encoder.query_device_info())
        self._send_frame(self.encoder.query_battery())
        GLib.idle_add(self._schedule_battery_poll)
        GLib.idle_add(self._emit_idle)

    def _schedule_battery_poll(self) -> bool:
        if self._poll_source_id is not None:
            GLib.source_remove(self._poll_source_id)
        self._poll_source_id = GLib.timeout_add_seconds(30, self._poll_battery_tick)
        return False

    def connect_device(
        self, address: str, name: str = "CMF Buds 2", object_path: str = ""
    ) -> bool:
        self.stop()
        self.state.demo_mode = False
        self.state.device_name = name
        self.state.mac_address = address

        if self._bus and object_path:
            try:
                self._bus.call_sync(
                    "org.bluez",
                    object_path,
                    "org.bluez.Device1",
                    "ConnectProfile",
                    GLib.Variant("(s)", (NOTHING_SPP_UUID,)),
                    None,
                    Gio.DBusCallFlags.NONE,
                    3000,
                    None,
                )
                if self.state.connected:
                    return True
            except Exception as exc:
                log.debug("ConnectProfile fallback to direct RFCOMM socket: %s", exc)

        channel = self._resolve_rfcomm_channel(address)
        try:
            sock = socket.socket(
                socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM
            )
            sock.settimeout(3.0)
            sock.connect((address, channel))
            self._attach_socket(sock, name)
            return True
        except Exception as exc:
            log.warning("RFCOMM connect failed (%s:%d): %s", address, channel, exc)
            self.state.connected = False
            GLib.idle_add(self._emit_idle)
            return False

    def _poll_battery_tick(self) -> bool:
        if self.state.connected and not self.state.demo_mode:
            self._send_frame(self.encoder.query_battery())
            return True
        return False

    def _read_loop(self) -> None:
        assert self._sock is not None
        while not self._stop_event.is_set():
            try:
                data = self._sock.recv(512)
                if not data:
                    break
                self._parser.feed(data)
            except OSError:
                break
        GLib.idle_add(self._on_disconnect)

    def _on_disconnect(self) -> bool:
        if not self.state.demo_mode:
            self.state.connected = False
            self._emit()
        return False

    def _handle_rx_frame(self, cmd_id: int, seq: int, payload: bytes) -> None:
        if cmd_id == 0xC007 and len(payload) >= 4:
            idx = 1
            while idx + 1 < len(payload):
                unit_id = payload[idx]
                raw_val = payload[idx + 1]
                pct = raw_val & 0x7F
                charging = bool(raw_val & 0x80)
                if unit_id == 0x02:
                    self.state.left_battery = pct
                    self.state.left_charging = charging
                elif unit_id == 0x03:
                    self.state.right_battery = pct
                    self.state.right_charging = charging
                elif unit_id == 0x04:
                    self.state.case_battery = pct
                    self.state.case_charging = charging
                idx += 2
            GLib.idle_add(self._emit_idle)

    def _watch_bluez_properties(self) -> None:
        if not self._bus:
            return
        self._bus.signal_subscribe(
            "org.bluez",
            "org.freedesktop.DBus.Properties",
            "PropertiesChanged",
            None,
            "org.bluez.Device1",
            Gio.DBusSignalFlags.NONE,
            self._on_bluez_props_changed,
        )

    def _on_bluez_props_changed(
        self, _conn, _sender, _path, _iface, _signal, params
    ) -> None:
        iface_name, changed, _invalidated = params.unpack()
        if iface_name == "org.bluez.Device1" and "Connected" in changed:
            if changed["Connected"] and not self.state.connected:
                GLib.idle_add(self.scan_and_connect)
            elif not changed["Connected"] and not self.state.demo_mode:
                GLib.idle_add(self._on_disconnect)

    def _send_frame(self, frame: bytes) -> None:
        self.state.last_tx_hex = format_hex(frame)
        if self._sock is not None and not self.state.demo_mode:
            try:
                self._sock.sendall(frame)
            except OSError as exc:
                log.warning("RFCOMM write failed: %s", exc)

    def _emit_idle(self) -> bool:
        self._emit()
        return False

    def _emit(self) -> None:
        self._on_state_changed(self.state)

    def set_anc_mode(self, mode: AncMode) -> None:
        self.state.anc_mode = mode
        self._send_frame(self.encoder.set_anc(mode))
        self._emit()

    def set_eq(self, preset: EqPreset, bass: int, mid: int, treble: int) -> None:
        self.state.eq_preset = preset
        self.state.eq_bass = bass
        self.state.eq_mid = mid
        self.state.eq_treble = treble
        self._send_frame(self.encoder.set_eq(preset, bass, mid, treble))
        self._emit()

    def set_ultra_bass(self, enabled: bool, level: int) -> None:
        self.state.ultra_bass_enabled = enabled
        self.state.ultra_bass_level = max(1, min(5, level))
        self._send_frame(self.encoder.set_ultra_bass(enabled, self.state.ultra_bass_level))
        self._emit()

    def set_spatial_audio(self, enabled: bool) -> None:
        self.state.spatial_audio = enabled
        self._send_frame(self.encoder.set_spatial_audio(enabled))
        self._emit()

    def set_low_latency(self, enabled: bool) -> None:
        self.state.low_latency = enabled
        self._send_frame(self.encoder.set_low_latency(enabled))
        self._emit()

    def set_in_ear_detection(self, enabled: bool) -> None:
        self.state.in_ear_detection = enabled
        self._send_frame(self.encoder.set_in_ear_detection(enabled))
        self._emit()

    def set_dual_connection(self, enabled: bool) -> None:
        self.state.dual_connection = enabled
        self._send_frame(self.encoder.set_dual_connection(enabled))
        self._emit()

    def set_gesture(self, side: str, slot: str, action: GestureAction) -> None:
        trigger_map = {
            "double_tap": 0x02,
            "triple_tap": 0x03,
            "tap_and_hold": 0x07,
            "double_tap_and_hold": 0x09,
        }
        setattr(self.state.gestures, f"{side}_{slot}", action)
        self._send_frame(self.encoder.set_gesture(side, trigger_map[slot], action))
        self._emit()

    def set_find_my_buds(self, target: Optional[str]) -> None:
        self.state.find_my_buds_target = target
        self._send_frame(self.encoder.set_find_my_buds(target))
        self._emit()
