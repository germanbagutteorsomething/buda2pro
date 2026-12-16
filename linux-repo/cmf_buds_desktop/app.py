"""Adw.Application lifecycle, immediate window presentation, and tray persistence."""

from __future__ import annotations

import logging
import traceback
from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk

from . import __app_id__, __version__
from .bluez import BluezBudsController
from .protocol import BudsState
from .tray import SystemTrayService
from .window import CmfMainWindow

log = logging.getLogger(__name__)


class CmfBudsApplication(Adw.Application):
    """Main Libadwaita application supporting immediate launch with or without buds."""

    def __init__(self, start_in_background: bool = False, demo: bool = False) -> None:
        super().__init__(
            application_id=__app_id__,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self._start_in_background = start_in_background
        self._demo = demo
        self._window: Optional[CmfMainWindow] = None
        self._holding = False
        self._controller_started = False
        self.controller = BluezBudsController(self._on_state_changed)
        self.tray = SystemTrayService(
            on_show_window=self.present_main_window,
            on_set_anc=self.controller.set_anc_mode,
            on_toggle_ultra_bass=lambda: self.controller.set_ultra_bass(
                not self.controller.state.ultra_bass_enabled,
                self.controller.state.ultra_bass_level,
            ),
            on_toggle_low_latency=lambda: self.controller.set_low_latency(
                not self.controller.state.low_latency
            ),
            on_quit=self.quit_application,
        )

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        self._register_actions()
        self.tray.start()
        if self._start_in_background and self.tray.has_watcher():
            self._ensure_hold()
        GLib.idle_add(self._start_controller_async)

    def _start_controller_async(self) -> bool:
        if not self._controller_started:
            self._controller_started = True
            self.controller.start(demo=self._demo)
        return False

    def _ensure_hold(self) -> None:
        if not self._holding:
            self.hold()
            self._holding = True

    def _release_hold(self) -> None:
        if self._holding:
            self._holding = False
            self.release()

    def do_activate(self) -> None:
        if self._start_in_background:
            self._start_in_background = False
            return
        self.present_main_window()

    def present_main_window(self) -> None:
        try:
            if self._window is None:
                self._window = CmfMainWindow(self, self.controller)
                self._window.connect("close-request", self._on_window_close_request)
            self._window.set_visible(True)
            self._window.present()
        except Exception:
            log.error("Failed to open CMF Buds window:\n%s", traceback.format_exc())
            self.quit_application()

    def _on_window_close_request(self, win: Gtk.Window) -> bool:
        # Only hide to system tray if a StatusNotifierWatcher host is active
        if self.tray.has_watcher():
            self._ensure_hold()
            win.set_visible(False)
            return True
        self._release_hold()
        return False

    def _on_state_changed(self, state: BudsState) -> None:
        self.tray.update_state(state)
        if self._window is not None:
            self._window.render_state(state)

    def _register_actions(self) -> None:
        demo_action = Gio.SimpleAction.new("toggle-demo", None)
        demo_action.connect("activate", self._on_toggle_demo)
        self.add_action(demo_action)

        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self._on_about)
        self.add_action(about_action)

        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit_application())
        self.add_action(quit_action)

    def _on_toggle_demo(self, _action, _param) -> None:
        if self.controller.state.demo_mode:
            self.controller.start(demo=False)
        else:
            self.controller.enable_demo_mode()

    def _on_about(self, _action, _param) -> None:
        about = Adw.AboutWindow(
            transient_for=self._window,
            application_name="CMF Buds Desktop",
            application_icon=__app_id__,
            developer_name="Open Source Community",
            version=__version__,
            comments=(
                "Desktop-independent GTK4 & Libadwaita controller for CMF Buds 2 "
                "with StatusNotifierItem system tray integration over BlueZ RFCOMM."
            ),
            license_type=Gtk.License.GPL_3_0,
            website="https://github.com/germanbagutteorsomething/buda2pro",
        )
        about.present()

    def quit_application(self) -> None:
        self.controller.stop()
        self._release_hold()
        self.quit()
