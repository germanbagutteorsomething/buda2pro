"""Adw.Application lifecycle, smart background tray persistence, and GActions."""

from __future__ import annotations

from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, Gtk

from . import __app_id__, __version__
from .bluez import BluezBudsController
from .protocol import BudsState
from .tray import SystemTrayService
from .window import CmfMainWindow


class CmfBudsApplication(Adw.Application):
    """Main Libadwaita application supporting DE-independent close-to-tray mode."""

    def __init__(self, start_in_background: bool = False, demo: bool = False) -> None:
        super().__init__(
            application_id=__app_id__,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self._start_in_background = start_in_background
        self._demo = demo
        self._window: Optional[CmfMainWindow] = None
        self._holding = False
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
        if self.tray.has_watcher() or self._start_in_background:
            self.hold()
            self._holding = True
        self.controller.start(demo=self._demo)

    def do_activate(self) -> None:
        if self._start_in_background:
            self._start_in_background = False
            return
        self.present_main_window()

    def present_main_window(self) -> None:
        if self._window is None:
            self._window = CmfMainWindow(self, self.controller)
            # Only minimize to tray when a StatusNotifierWatcher host (Cutefish, KDE, XFCE, etc.) is active
            self._window.set_hide_on_close(self.tray.has_watcher())
        self._window.present()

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
        if self._holding:
            self._holding = False
            self.release()
        self.quit()
