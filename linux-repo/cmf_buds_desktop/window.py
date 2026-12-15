"""Modern Libadwaita window for controlling CMF Buds 2."""

from __future__ import annotations

import math
from typing import Optional

import cairo
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, Gtk

from .bluez import BluezBudsController
from .protocol import AncMode, BudsState, EqPreset, GestureAction


APP_CSS = """
.cmf-accent-text {
  color: #FF4D00;
}
.cmf-card-surface {
  border-radius: 14px;
}
.cmf-segmented {
  background-color: alpha(currentColor, 0.06);
  border-radius: 10px;
  padding: 4px;
}
.cmf-segmented > togglebutton {
  border-radius: 7px;
  border: none;
  box-shadow: none;
  padding: 6px 12px;
  font-weight: 600;
}
.cmf-segmented > togglebutton:checked {
  background-color: #FF4D00;
  color: #FFFFFF;
}
.cmf-mono-value {
  font-family: monospace;
  font-variant-numeric: tabular-nums;
}
"""


class BatteryRingWidget(Gtk.Box):
    """Draws a crisp radial battery gauge using Gtk.DrawingArea + Cairo."""

    def __init__(self, title: str) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_hexpand(True)
        self.set_halign(Gtk.Align.CENTER)

        self._pct = 0
        self._charging = False
        self._connected = False

        self.drawing = Gtk.DrawingArea()
        self.drawing.set_content_width(88)
        self.drawing.set_content_height(88)
        self.drawing.set_draw_func(self._on_draw)

        self.title_label = Gtk.Label(label=title)
        self.title_label.add_css_class("caption")
        self.title_label.add_css_class("dim-label")

        self.pct_label = Gtk.Label(label="--%")
        self.pct_label.add_css_class("title-3")
        self.pct_label.add_css_class("cmf-mono-value")

        overlay = Gtk.Overlay()
        overlay.set_child(self.drawing)
        overlay.add_overlay(self.pct_label)
        self.pct_label.set_halign(Gtk.Align.CENTER)
        self.pct_label.set_valign(Gtk.Align.CENTER)

        self.append(overlay)
        self.append(self.title_label)

    def update(self, pct: int, charging: bool, connected: bool) -> None:
        self._pct = max(0, min(100, pct))
        self._charging = charging
        self._connected = connected
        if connected:
            suffix = " ⚡" if charging else ""
            self.pct_label.set_text(f"{self._pct}%{suffix}")
        else:
            self.pct_label.set_text("--")
        self.drawing.queue_draw()

    def _on_draw(
        self, _area: Gtk.DrawingArea, cr: cairo.Context, width: int, height: int
    ) -> None:
        cx, cy = width / 2.0, height / 2.0
        radius = min(width, height) / 2.0 - 7.0
        line_w = 6.0

        # Background track
        cr.set_line_width(line_w)
        cr.set_source_rgba(0.5, 0.5, 0.5, 0.18)
        cr.arc(cx, cy, radius, 0, 2 * math.pi)
        cr.stroke()

        if not self._connected:
            return

        # Active ring
        if self._pct <= 15:
            cr.set_source_rgb(0.86, 0.15, 0.15)
        elif self._charging:
            cr.set_source_rgb(0.09, 0.64, 0.29)
        else:
            cr.set_source_rgb(1.0, 0.30, 0.0)  # CMF Orange

        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        start_angle = -math.pi / 2.0
        end_angle = start_angle + (2.0 * math.pi * (self._pct / 100.0))
        cr.arc(cx, cy, radius, start_angle, end_angle)
        cr.stroke()


class EqCurveCanvas(Gtk.DrawingArea):
    """Smooth 3-band EQ frequency response visualizer."""

    def __init__(self) -> None:
        super().__init__()
        self.set_content_height(120)
        self.set_hexpand(True)
        self._bands = (0, 0, 0)
        self.set_draw_func(self._on_draw)

    def set_bands(self, bass: int, mid: int, treble: int) -> None:
        self._bands = (bass, mid, treble)
        self.queue_draw()

    def _on_draw(
        self, _area: Gtk.DrawingArea, cr: cairo.Context, width: int, height: int
    ) -> None:
        pad_x = 18.0
        pad_y = 18.0
        plot_w = max(10.0, width - 2 * pad_x)
        plot_h = max(10.0, height - 2 * pad_y)
        mid_y = pad_y + plot_h / 2.0

        # Zero dB reference line
        cr.set_line_width(1.0)
        cr.set_source_rgba(0.5, 0.5, 0.5, 0.25)
        cr.move_to(pad_x, mid_y)
        cr.line_to(pad_x + plot_w, mid_y)
        cr.stroke()

        bass, mid, treble = self._bands
        pts = [
            (pad_x, mid_y - (bass / 6.0) * (plot_h / 2.0)),
            (pad_x + plot_w * 0.5, mid_y - (mid / 6.0) * (plot_h / 2.0)),
            (pad_x + plot_w, mid_y - (treble / 6.0) * (plot_h / 2.0)),
        ]

        # Fill under curve
        cr.move_to(pts[0][0], pts[0][1])
        cr.curve_to(
            (pts[0][0] + pts[1][0]) / 2,
            pts[0][1],
            (pts[0][0] + pts[1][0]) / 2,
            pts[1][1],
            pts[1][0],
            pts[1][1],
        )
        cr.curve_to(
            (pts[1][0] + pts[2][0]) / 2,
            pts[1][1],
            (pts[1][0] + pts[2][0]) / 2,
            pts[2][1],
            pts[2][0],
            pts[2][1],
        )
        cr.line_to(pts[2][0], height - pad_y)
        cr.line_to(pts[0][0], height - pad_y)
        cr.close_path()
        cr.set_source_rgba(1.0, 0.30, 0.0, 0.14)
        cr.fill()

        # Curve stroke
        cr.set_line_width(2.5)
        cr.set_source_rgb(1.0, 0.30, 0.0)
        cr.move_to(pts[0][0], pts[0][1])
        cr.curve_to(
            (pts[0][0] + pts[1][0]) / 2,
            pts[0][1],
            (pts[0][0] + pts[1][0]) / 2,
            pts[1][1],
            pts[1][0],
            pts[1][1],
        )
        cr.curve_to(
            (pts[1][0] + pts[2][0]) / 2,
            pts[1][1],
            (pts[1][0] + pts[2][0]) / 2,
            pts[2][1],
            pts[2][0],
            pts[2][1],
        )
        cr.stroke()

        # Control points
        for x, y in pts:
            cr.set_source_rgb(1.0, 0.30, 0.0)
            cr.arc(x, y, 4.5, 0, 2 * math.pi)
            cr.fill()


class CmfMainWindow(Adw.ApplicationWindow):
    """Primary Libadwaita desktop window for CMF Buds 2."""

    def __init__(
        self, app: Adw.Application, controller: BluezBudsController
    ) -> None:
        super().__init__(application=app, title="CMF Buds 2")
        self.controller = controller
        self._syncing = False

        self.set_default_size(760, 680)
        self.set_size_request(420, 520)

        provider = Gtk.CssProvider()
        provider.load_from_string(APP_CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar_view = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar_view)

        # HeaderBar + ViewSwitcher
        header = Adw.HeaderBar()
        self.view_stack = Adw.ViewStack()
        switcher = Adw.ViewSwitcher()
        switcher.set_stack(self.view_stack)
        switcher.set_policy(Adw.ViewSwitcherPolicy.WIDE)
        header.set_title_widget(switcher)

        reconnect_btn = Gtk.Button(icon_name="view-refresh-symbolic")
        reconnect_btn.set_tooltip_text("Scan & Reconnect Bluetooth")
        reconnect_btn.connect("clicked", self._on_reconnect_clicked)
        header.pack_start(reconnect_btn)

        menu_btn = Gtk.MenuButton(icon_name="open-menu-symbolic")
        menu_btn.set_menu_model(self._build_app_menu())
        header.pack_end(menu_btn)

        toolbar_view.add_top_bar(header)
        toolbar_view.set_content(self.view_stack)

        self._build_overview_page()
        self._build_sound_page()
        self._build_controls_page()
        self._build_device_page()

        self.render_state(self.controller.state)

    def _build_app_menu(self) -> Gio.Menu:
        menu = Gio.Menu()
        menu.append("Toggle Demo Mode", "app.toggle-demo")
        menu.append("About CMF Buds Desktop", "app.about")
        menu.append("Quit", "app.quit")
        return menu

    def _build_overview_page(self) -> None:
        page = Adw.PreferencesPage()

        # Connection banner / header group
        status_group = Adw.PreferencesGroup()
        self.device_row = Adw.ActionRow(
            title="CMF Buds 2",
            subtitle="Searching for paired Bluetooth device...",
        )
        self.device_row.add_prefix(Gtk.Image.new_from_icon_name("audio-headphones-symbolic"))
        self.demo_btn = Gtk.Button(label="Preview Demo")
        self.demo_btn.set_valign(Gtk.Align.CENTER)
        self.demo_btn.connect("clicked", lambda _b: self.controller.enable_demo_mode())
        self.device_row.add_suffix(self.demo_btn)
        status_group.add(self.device_row)
        page.add(status_group)

        # Battery gauges
        battery_group = Adw.PreferencesGroup(title="Battery Telemetry")
        battery_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=24)
        battery_box.set_margin_top(16)
        battery_box.set_margin_bottom(16)
        battery_box.set_halign(Gtk.Align.FILL)

        self.left_ring = BatteryRingWidget("Left Bud")
        self.right_ring = BatteryRingWidget("Right Bud")
        self.case_ring = BatteryRingWidget("Charging Case")
        battery_box.append(self.left_ring)
        battery_box.append(self.right_ring)
        battery_box.append(self.case_ring)

        battery_card = Adw.Bin()
        battery_card.add_css_class("card")
        battery_card.set_child(battery_box)
        battery_group.add(battery_card)
        page.add(battery_group)

        # Noise Control
        anc_group = Adw.PreferencesGroup(
            title="Noise Control",
            description="48 dB Hybrid Active Noise Cancellation & Environmental Adaptive mode",
        )
        seg_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        seg_box.add_css_class("cmf-segmented")
        seg_box.set_homogeneous(True)

        self._anc_buttons: dict[AncMode, Gtk.ToggleButton] = {}
        primary_modes = [
            (AncMode.ANC_ADAPTIVE, "Adaptive"),
            (AncMode.ANC_HIGH, "Noise Cancel"),
            (AncMode.TRANSPARENCY, "Transparency"),
            (AncMode.OFF, "Off"),
        ]
        first_btn: Optional[Gtk.ToggleButton] = None
        for mode, label in primary_modes:
            btn = Gtk.ToggleButton(label=label)
            if first_btn is None:
                first_btn = btn
            else:
                btn.set_group(first_btn)
            btn.connect("toggled", self._on_anc_toggled, mode)
            seg_box.append(btn)
            self._anc_buttons[mode] = btn

        anc_seg_row = Adw.ActionRow()
        anc_seg_row.set_child(seg_box)
        anc_group.add(anc_seg_row)

        self.anc_strength_row = Adw.ComboRow(
            title="ANC Depth Level",
            subtitle="Adjust attenuation intensity when Noise Cancel is active",
        )
        strength_model = Gtk.StringList.new(["High (48 dB)", "Mid", "Low", "Adaptive"])
        self.anc_strength_row.set_model(strength_model)
        self.anc_strength_row.connect("notify::selected", self._on_anc_strength_changed)
        anc_group.add(self.anc_strength_row)
        page.add(anc_group)

        # Quick Audio & Gaming toggles
        quick_group = Adw.PreferencesGroup(title="Quick Features")
        self.spatial_row = Adw.SwitchRow(
            title="Spatial Audio",
            subtitle="360° Dirac-calibrated soundstage",
        )
        self.spatial_row.connect("notify::active", self._on_spatial_toggled)
        quick_group.add(self.spatial_row)

        self.low_latency_row = Adw.SwitchRow(
            title="Low Latency Mode",
            subtitle="Minimize Bluetooth audio delay for gaming",
        )
        self.low_latency_row.connect("notify::active", self._on_low_latency_toggled)
        quick_group.add(self.low_latency_row)
        page.add(quick_group)

        self.view_stack.add_titled_with_icon(
            page, "overview", "Overview", "audio-headphones-symbolic"
        )

    def _build_sound_page(self) -> None:
        page = Adw.PreferencesPage()

        eq_group = Adw.PreferencesGroup(
            title="Dirac Opteo™ & Equalizer",
            description="Select a tuned profile or dial in a custom 3-band EQ curve",
        )

        self.eq_preset_row = Adw.ComboRow(title="Sound Profile")
        presets = [p.label for p in EqPreset]
        self.eq_preset_row.set_model(Gtk.StringList.new(presets))
        self.eq_preset_row.connect("notify::selected", self._on_eq_preset_changed)
        eq_group.add(self.eq_preset_row)

        self.eq_canvas = EqCurveCanvas()
        canvas_card = Adw.Bin()
        canvas_card.add_css_class("card")
        canvas_card.set_child(self.eq_canvas)
        eq_group.add(canvas_card)

        self.bass_scale = self._make_eq_slider("Bass", eq_group)
        self.mid_scale = self._make_eq_slider("Mid", eq_group)
        self.treble_scale = self._make_eq_slider("Treble", eq_group)
        page.add(eq_group)

        ub_group = Adw.PreferencesGroup(
            title="Ultra Bass Technology",
            description="Dynamic real-time low-frequency enhancement (Levels 1–5)",
        )
        self.ub_switch = Adw.SwitchRow(title="Enable Ultra Bass")
        self.ub_switch.connect("notify::active", self._on_ultra_bass_changed)
        ub_group.add(self.ub_switch)

        self.ub_level_row = Adw.SpinRow.new_with_range(1, 5, 1)
        self.ub_level_row.set_title("Bass Intensity Level")
        self.ub_level_row.connect("notify::value", self._on_ultra_bass_changed)
        ub_group.add(self.ub_level_row)
        page.add(ub_group)

        self.view_stack.add_titled_with_icon(
            page, "sound", "Sound & EQ", "multimedia-equalizer-symbolic"
        )

    def _make_eq_slider(self, title: str, group: Adw.PreferencesGroup) -> Gtk.Scale:
        row = Adw.ActionRow(title=title)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -6, 6, 1)
        scale.set_hexpand(True)
        scale.set_size_request(220, -1)
        scale.set_draw_value(True)
        scale.set_value_pos(Gtk.PositionType.RIGHT)
        scale.connect("value-changed", self._on_eq_slider_changed)
        row.add_suffix(scale)
        group.add(row)
        return scale

    def _build_controls_page(self) -> None:
        page = Adw.PreferencesPage()
        actions = list(GestureAction)
        action_labels = [a.label for a in actions]

        self._gesture_rows: dict[tuple[str, str], Adw.ComboRow] = {}
        for side, title in (("left", "Left Earbud Gestures"), ("right", "Right Earbud Gestures")):
            group = Adw.PreferencesGroup(title=title)
            for slot, label in (
                ("double_tap", "Double Tap"),
                ("triple_tap", "Triple Tap"),
                ("tap_and_hold", "Tap & Hold"),
                ("double_tap_and_hold", "Double Tap & Hold"),
            ):
                row = Adw.ComboRow(title=label)
                row.set_model(Gtk.StringList.new(action_labels))
                row.connect("notify::selected", self._on_gesture_changed, side, slot)
                group.add(row)
                self._gesture_rows[(side, slot)] = row
            page.add(group)

        self.view_stack.add_titled_with_icon(
            page, "controls", "Gestures", "input-touchpad-symbolic"
        )

    def _build_device_page(self) -> None:
        page = Adw.PreferencesPage()

        smart_group = Adw.PreferencesGroup(title="Smart Behavior")
        self.in_ear_row = Adw.SwitchRow(
            title="In-Ear Detection",
            subtitle="Automatically pause playback when earbuds are removed",
        )
        self.in_ear_row.connect("notify::active", self._on_in_ear_toggled)
        smart_group.add(self.in_ear_row)

        self.dual_row = Adw.SwitchRow(
            title="Dual Connection (Multipoint)",
            subtitle="Stay simultaneously connected to two Bluetooth devices",
        )
        self.dual_row.connect("notify::active", self._on_dual_toggled)
        smart_group.add(self.dual_row)
        page.add(smart_group)

        find_group = Adw.PreferencesGroup(
            title="Find My Earbuds",
            description="Play a high-pitched chime to locate misplaced earbuds",
        )
        find_row = Adw.ActionRow(title="Ring Earbuds")
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_valign(Gtk.Align.CENTER)
        for label, target in (("Ring Left", "left"), ("Ring Right", "right"), ("Stop", None)):
            b = Gtk.Button(label=label)
            if target is None:
                b.add_css_class("destructive-action")
            b.connect("clicked", self._on_find_clicked, target)
            btn_box.append(b)
        find_row.add_suffix(btn_box)
        find_group.add(find_row)
        page.add(find_group)

        diag_group = Adw.PreferencesGroup(title="Hardware & Wire Protocol")
        self.info_row = Adw.ActionRow(title="Device Identity", subtitle="--")
        diag_group.add(self.info_row)
        self.tx_row = Adw.ActionRow(title="Last RFCOMM Frame", subtitle="None")
        self.tx_row.add_css_class("cmf-mono-value")
        diag_group.add(self.tx_row)
        page.add(diag_group)

        self.view_stack.add_titled_with_icon(
            page, "device", "Device", "preferences-system-symbolic"
        )

    def render_state(self, st: BudsState) -> None:
        self._syncing = True
        try:
            if st.connected:
                mode_tag = "Demo Preview" if st.demo_mode else f"Connected · {st.codec}"
                self.device_row.set_title(st.device_name)
                self.device_row.set_subtitle(f"{st.mac_address} · {mode_tag}")
                self.demo_btn.set_visible(not st.demo_mode)
            else:
                self.device_row.set_title("No CMF Buds Connected")
                self.device_row.set_subtitle(
                    "Pair via GNOME Bluetooth settings or click Preview Demo"
                )
                self.demo_btn.set_visible(True)

            self.left_ring.update(st.left_battery, st.left_charging, st.connected)
            self.right_ring.update(st.right_battery, st.right_charging, st.connected)
            self.case_ring.update(st.case_battery, st.case_charging, st.connected)

            # ANC button highlight
            target_btn = st.anc_mode
            if target_btn in (AncMode.ANC_MID, AncMode.ANC_LOW):
                target_btn = AncMode.ANC_HIGH
            if target_btn in self._anc_buttons:
                self._anc_buttons[target_btn].set_active(True)

            strength_idx = {
                AncMode.ANC_HIGH: 0,
                AncMode.ANC_MID: 1,
                AncMode.ANC_LOW: 2,
                AncMode.ANC_ADAPTIVE: 3,
            }.get(st.anc_mode, 0)
            self.anc_strength_row.set_selected(strength_idx)

            self.spatial_row.set_active(st.spatial_audio)
            self.low_latency_row.set_active(st.low_latency)

            preset_idx = list(EqPreset).index(st.eq_preset)
            self.eq_preset_row.set_selected(preset_idx)
            self.bass_scale.set_value(st.eq_bass)
            self.mid_scale.set_value(st.eq_mid)
            self.treble_scale.set_value(st.eq_treble)
            self.eq_canvas.set_bands(st.eq_bass, st.eq_mid, st.eq_treble)

            self.ub_switch.set_active(st.ultra_bass_enabled)
            self.ub_level_row.set_value(st.ultra_bass_level)
            self.ub_level_row.set_sensitive(st.ultra_bass_enabled)

            actions = list(GestureAction)
            for (side, slot), row in self._gesture_rows.items():
                current_act = getattr(st.gestures, f"{side}_{slot}")
                row.set_selected(actions.index(current_act))

            self.in_ear_row.set_active(st.in_ear_detection)
            self.dual_row.set_active(st.dual_connection)

            self.info_row.set_subtitle(
                f"Model {st.model_id} · Firmware {st.firmware_version} · SPP aeac4a03"
            )
            self.tx_row.set_subtitle(st.last_tx_hex or "Awaiting command")
        finally:
            self._syncing = False

    # Signal handlers
    def _on_reconnect_clicked(self, _btn: Gtk.Button) -> None:
        ok = self.controller.scan_and_connect()
        msg = "Connected to CMF Buds 2" if ok else "No paired CMF Buds found on BlueZ"
        self.toast_overlay.add_toast(Adw.Toast.new(msg))

    def _on_anc_toggled(self, btn: Gtk.ToggleButton, mode: AncMode) -> None:
        if not self._syncing and btn.get_active():
            self.controller.set_anc_mode(mode)

    def _on_anc_strength_changed(self, row: Adw.ComboRow, _pspec) -> None:
        if self._syncing:
            return
        idx_map = [AncMode.ANC_HIGH, AncMode.ANC_MID, AncMode.ANC_LOW, AncMode.ANC_ADAPTIVE]
        self.controller.set_anc_mode(idx_map[row.get_selected()])

    def _on_spatial_toggled(self, row: Adw.SwitchRow, _pspec) -> None:
        if not self._syncing:
            self.controller.set_spatial_audio(row.get_active())

    def _on_low_latency_toggled(self, row: Adw.SwitchRow, _pspec) -> None:
        if not self._syncing:
            self.controller.set_low_latency(row.get_active())

    def _on_eq_preset_changed(self, row: Adw.ComboRow, _pspec) -> None:
        if self._syncing:
            return
        preset = list(EqPreset)[row.get_selected()]
        b, m, t = preset.default_bands
        self.controller.set_eq(preset, b, m, t)

    def _on_eq_slider_changed(self, _scale: Gtk.Scale) -> None:
        if self._syncing:
            return
        self.controller.set_eq(
            EqPreset.CUSTOM,
            int(self.bass_scale.get_value()),
            int(self.mid_scale.get_value()),
            int(self.treble_scale.get_value()),
        )

    def _on_ultra_bass_changed(self, _widget, _pspec) -> None:
        if not self._syncing:
            self.controller.set_ultra_bass(
                self.ub_switch.get_active(), int(self.ub_level_row.get_value())
            )

    def _on_gesture_changed(
        self, row: Adw.ComboRow, _pspec, side: str, slot: str
    ) -> None:
        if not self._syncing:
            action = list(GestureAction)[row.get_selected()]
            self.controller.set_gesture(side, slot, action)

    def _on_in_ear_toggled(self, row: Adw.SwitchRow, _pspec) -> None:
        if not self._syncing:
            self.controller.set_in_ear_detection(row.get_active())

    def _on_dual_toggled(self, row: Adw.SwitchRow, _pspec) -> None:
        if not self._syncing:
            self.controller.set_dual_connection(row.get_active())

    def _on_find_clicked(self, _btn: Gtk.Button, target: Optional[str]) -> None:
        self.controller.set_find_my_buds(target)
        msg = f"Ringing {target} earbud..." if target else "Stopped Find My Earbuds chime"
        self.toast_overlay.add_toast(Adw.Toast.new(msg))
