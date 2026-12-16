"""Desktop-independent Gio.DBus StatusNotifierItem + DBusMenu tray service.

Implements org.kde.StatusNotifierItem and com.canonical.dbusmenu directly over
Gio.DBusConnection so it works on Cutefish, KDE Plasma, XFCE, LXQt, Waybar,
and GNOME (with AppIndicator) without GTK3 dependencies or DE lock-in.
"""

from __future__ import annotations

import logging
from typing import Callable, Dict, Optional, Tuple

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gio, GLib

from .protocol import AncMode, BudsState

log = logging.getLogger(__name__)

SNI_XML = """
<node>
  <interface name="org.kde.StatusNotifierItem">
    <property name="Category" type="s" access="read"/>
    <property name="Id" type="s" access="read"/>
    <property name="Title" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="IconName" type="s" access="read"/>
    <property name="IconThemePath" type="s" access="read"/>
    <property name="Menu" type="o" access="read"/>
    <property name="ItemIsMenu" type="b" access="read"/>
    <property name="ToolTip" type="(sa(iiay)ss)" access="read"/>
    <method name="Activate">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="SecondaryActivate">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <signal name="NewTitle"/>
    <signal name="NewIcon"/>
    <signal name="NewToolTip"/>
    <signal name="NewStatus">
      <arg name="status" type="s"/>
    </signal>
  </interface>
</node>
"""

DBUSMENU_XML = """
<node>
  <interface name="com.canonical.dbusmenu">
    <property name="Version" type="u" access="read"/>
    <property name="Status" type="s" access="read"/>
    <method name="GetLayout">
      <arg name="parentId" type="i" direction="in"/>
      <arg name="recursionDepth" type="i" direction="in"/>
      <arg name="propertyNames" type="as" direction="in"/>
      <arg name="revision" type="u" direction="out"/>
      <arg name="layout" type="(ia{sv}av)" direction="out"/>
    </method>
    <method name="Event">
      <arg name="id" type="i" direction="in"/>
      <arg name="eventId" type="s" direction="in"/>
      <arg name="data" type="v" direction="in"/>
      <arg name="timestamp" type="u" direction="in"/>
    </method>
    <method name="AboutToShow">
      <arg name="id" type="i" direction="in"/>
      <arg name="needUpdate" type="b" direction="out"/>
    </method>
    <signal name="LayoutUpdated">
      <arg name="revision" type="u"/>
      <arg name="parent" type="i"/>
    </signal>
  </interface>
</node>
"""


class SystemTrayService:
    """Exports StatusNotifierItem + DBusMenu onto the session D-Bus."""

    SNI_PATH = "/StatusNotifierItem"
    MENU_PATH = "/StatusNotifierMenu"

    def __init__(
        self,
        on_show_window: Callable[[], None],
        on_set_anc: Callable[[AncMode], None],
        on_toggle_ultra_bass: Callable[[], None],
        on_toggle_low_latency: Callable[[], None],
        on_quit: Callable[[], None],
    ) -> None:
        self._on_show_window = on_show_window
        self._on_set_anc = on_set_anc
        self._on_toggle_ultra_bass = on_toggle_ultra_bass
        self._on_toggle_low_latency = on_toggle_low_latency
        self._on_quit = on_quit

        self._bus: Optional[Gio.DBusConnection] = None
        self._revision = 1
        self._state = BudsState()
        self._reg_ids: list[int] = []

    def has_watcher(self) -> bool:
        """Return True if a StatusNotifierWatcher host (Cutefish, KDE, XFCE, Waybar, etc.) is active."""
        try:
            bus = self._bus or Gio.bus_get_sync(Gio.BusType.SESSION, None)
            res = bus.call_sync(
                "org.freedesktop.DBus",
                "/org/freedesktop/DBus",
                "org.freedesktop.DBus",
                "NameHasOwner",
                GLib.Variant("(s)", ("org.kde.StatusNotifierWatcher",)),
                GLib.VariantType("(b)"),
                Gio.DBusCallFlags.NONE,
                1000,
                None,
            )
            return bool(res.unpack()[0])
        except Exception:
            return False

    def start(self) -> None:
        try:
            self._bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            sni_info = Gio.DBusNodeInfo.new_for_xml(SNI_XML)
            menu_info = Gio.DBusNodeInfo.new_for_xml(DBUSMENU_XML)

            self._reg_ids.append(
                self._bus.register_object(
                    self.SNI_PATH,
                    sni_info.interfaces[0],
                    self._handle_sni_call,
                    self._handle_sni_prop,
                    None,
                )
            )
            self._reg_ids.append(
                self._bus.register_object(
                    self.MENU_PATH,
                    menu_info.interfaces[0],
                    self._handle_menu_call,
                    self._handle_menu_prop,
                    None,
                )
            )

            bus_name = f"org.kde.StatusNotifierItem-{id(self)}-1"
            Gio.bus_own_name_on_connection(
                self._bus,
                bus_name,
                Gio.BusNameOwnerFlags.NONE,
                lambda conn, name: self._register_watcher(name),
                None,
            )
        except Exception as exc:
            log.warning("Could not initialize D-Bus tray item: %s", exc)

    def _register_watcher(self, service_name: str) -> None:
        if not self._bus:
            return
        try:
            self._bus.call(
                "org.kde.StatusNotifierWatcher",
                "/StatusNotifierWatcher",
                "org.kde.StatusNotifierWatcher",
                "RegisterStatusNotifierItem",
                GLib.Variant("(s)", (service_name,)),
                None,
                Gio.DBusCallFlags.NONE,
                1500,
                None,
                None,
            )
        except Exception as exc:
            log.debug("StatusNotifierWatcher registration skipped: %s", exc)

    def update_state(self, state: BudsState) -> None:
        self._state = state
        self._revision += 1
        if not self._bus:
            return
        try:
            self._bus.emit_signal(
                None,
                self.SNI_PATH,
                "org.kde.StatusNotifierItem",
                "NewToolTip",
                None,
            )
            self._bus.emit_signal(
                None,
                self.MENU_PATH,
                "com.canonical.dbusmenu",
                "LayoutUpdated",
                GLib.Variant("(ui)", (self._revision, 0)),
            )
        except Exception:
            pass

    def _tooltip_text(self) -> Tuple[str, str]:
        if not self._state.connected:
            return ("CMF Buds 2", "Disconnected — waiting for Bluetooth")
        subtitle = (
            f"L {self._state.left_battery}% · R {self._state.right_battery}% "
            f"· Case {self._state.case_battery}% · {self._state.anc_mode.short_label}"
        )
        return (self._state.device_name, subtitle)

    def _handle_sni_prop(self, _conn, _sender, _path, _iface, prop_name: str):
        title, body = self._tooltip_text()
        mapping = {
            "Category": GLib.Variant("s", "Hardware"),
            "Id": GLib.Variant("s", "cmf-buds-desktop"),
            "Title": GLib.Variant("s", f"{title} — {body}"),
            "Status": GLib.Variant("s", "Active"),
            "IconName": GLib.Variant("s", "audio-headphones"),
            "IconThemePath": GLib.Variant("s", "/usr/share/icons/hicolor"),
            "Menu": GLib.Variant("o", self.MENU_PATH),
            "ItemIsMenu": GLib.Variant("b", False),
            "ToolTip": GLib.Variant(
                "(sa(iiay)ss)",
                ("audio-headphones", [], title, body),
            ),
        }
        return mapping.get(prop_name)

    def _handle_sni_call(
        self, _conn, _sender, _path, _iface, method_name: str, _params, invocation
    ) -> None:
        if method_name in ("Activate", "SecondaryActivate"):
            GLib.idle_add(self._idle_call, self._on_show_window)
        invocation.return_value(None)

    def _handle_menu_prop(self, _conn, _sender, _path, _iface, prop_name: str):
        if prop_name == "Version":
            return GLib.Variant("u", 3)
        if prop_name == "Status":
            return GLib.Variant("s", "normal")
        return None

    def _menu_item(
        self, item_id: int, props: Dict[str, GLib.Variant]
    ) -> GLib.Variant:
        return GLib.Variant("(ia{sv}av)", (item_id, props, []))

    def _build_menu_children(self) -> list[GLib.Variant]:
        st = self._state
        battery_label = (
            f"L {st.left_battery}%  ·  R {st.right_battery}%  ·  Case {st.case_battery}%"
            if st.connected
            else "CMF Buds 2 — Disconnected"
        )
        items = [
            self._menu_item(
                1,
                {
                    "label": GLib.Variant("s", battery_label),
                    "enabled": GLib.Variant("b", False),
                },
            ),
            self._menu_item(2, {"type": GLib.Variant("s", "separator")}),
            self._menu_item(
                10,
                {
                    "label": GLib.Variant("s", "Adaptive ANC"),
                    "toggle-type": GLib.Variant("s", "radio"),
                    "toggle-state": GLib.Variant(
                        "i", 1 if st.anc_mode == AncMode.ANC_ADAPTIVE else 0
                    ),
                    "enabled": GLib.Variant("b", st.connected),
                },
            ),
            self._menu_item(
                11,
                {
                    "label": GLib.Variant("s", "Noise Cancellation (High)"),
                    "toggle-type": GLib.Variant("s", "radio"),
                    "toggle-state": GLib.Variant(
                        "i", 1 if st.anc_mode == AncMode.ANC_HIGH else 0
                    ),
                    "enabled": GLib.Variant("b", st.connected),
                },
            ),
            self._menu_item(
                12,
                {
                    "label": GLib.Variant("s", "Transparency"),
                    "toggle-type": GLib.Variant("s", "radio"),
                    "toggle-state": GLib.Variant(
                        "i", 1 if st.anc_mode == AncMode.TRANSPARENCY else 0
                    ),
                    "enabled": GLib.Variant("b", st.connected),
                },
            ),
            self._menu_item(
                13,
                {
                    "label": GLib.Variant("s", "Noise Control Off"),
                    "toggle-type": GLib.Variant("s", "radio"),
                    "toggle-state": GLib.Variant(
                        "i", 1 if st.anc_mode == AncMode.OFF else 0
                    ),
                    "enabled": GLib.Variant("b", st.connected),
                },
            ),
            self._menu_item(20, {"type": GLib.Variant("s", "separator")}),
            self._menu_item(
                21,
                {
                    "label": GLib.Variant(
                        "s", f"Ultra Bass (Level {st.ultra_bass_level})"
                    ),
                    "toggle-type": GLib.Variant("s", "checkmark"),
                    "toggle-state": GLib.Variant(
                        "i", 1 if st.ultra_bass_enabled else 0
                    ),
                    "enabled": GLib.Variant("b", st.connected),
                },
            ),
            self._menu_item(
                22,
                {
                    "label": GLib.Variant("s", "Low Latency Mode"),
                    "toggle-type": GLib.Variant("s", "checkmark"),
                    "toggle-state": GLib.Variant("i", 1 if st.low_latency else 0),
                    "enabled": GLib.Variant("b", st.connected),
                },
            ),
            self._menu_item(30, {"type": GLib.Variant("s", "separator")}),
            self._menu_item(31, {"label": GLib.Variant("s", "Open CMF Buds")}),
            self._menu_item(32, {"label": GLib.Variant("s", "Quit")}),
        ]
        return items

    def _handle_menu_call(
        self, _conn, _sender, _path, _iface, method_name: str, params, invocation
    ) -> None:
        if method_name == "GetLayout":
            root = GLib.Variant(
                "(ia{sv}av)",
                (0, {"children-display": GLib.Variant("s", "submenu")}, self._build_menu_children()),
            )
            invocation.return_value(GLib.Variant("(u(ia{sv}av))", (self._revision, root.unpack())))
        elif method_name == "AboutToShow":
            invocation.return_value(GLib.Variant("(b)", (False,)))
        elif method_name == "Event":
            item_id, event_id, _data, _ts = params.unpack()
            if event_id == "clicked":
                self._dispatch_menu_click(item_id)
            invocation.return_value(None)
        else:
            invocation.return_value(None)

    def _dispatch_menu_click(self, item_id: int) -> None:
        anc_map = {
            10: AncMode.ANC_ADAPTIVE,
            11: AncMode.ANC_HIGH,
            12: AncMode.TRANSPARENCY,
            13: AncMode.OFF,
        }
        if item_id in anc_map:
            GLib.idle_add(self._idle_call, lambda: self._on_set_anc(anc_map[item_id]))
        elif item_id == 21:
            GLib.idle_add(self._idle_call, self._on_toggle_ultra_bass)
        elif item_id == 22:
            GLib.idle_add(self._idle_call, self._on_toggle_low_latency)
        elif item_id == 31:
            GLib.idle_add(self._idle_call, self._on_show_window)
        elif item_id == 32:
            GLib.idle_add(self._idle_call, self._on_quit)

    def _idle_call(self, fn: Callable[[], None]) -> bool:
        fn()
        return False
