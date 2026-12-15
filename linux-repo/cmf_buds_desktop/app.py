"""Adw.Application lifecycle, background tray persistence, and GActions."""

from __future__ import annotations

from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, Gtk

from . import __app_id__, __version__
from .bluez import BluezBudsController
from .protocol import BudsState
from .tray import GnomeTrayService
from .window import CmfMainWindow


class CmfBudsApplication(Adw.Application):
    """Main Libadwaita application supporting close-to-tray background mode."""

    def __init__(self, start_in_background: bool = False, demo: bool = False) -> None:
        super().__init__(
            application_id=__app_id__,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self._start_in_background = start_in_background
        self._demo = demo
        self._window: Optional[CmfMainWindow] = None
        self.controller = BluezBudsController(self._on_state_changed)
        self.tray = GnomeTrayService(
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
        self.hold()  # Keep app alive in GNOME tray when window is closed
        self.tray.start()
        self.controller.start(demo=self._demo)

    def do_activate(self) -> None:
        if self._start_in_background:
            self._start_in_background = False
            return
        self.present_main_window()

    def present_main_window(self) -> None:
        if self._window is None:
            self._window = CmfMainWindow(self, self.controller)
            self._window.set_hide_on_close(True)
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
        dialog = Adw.AboutDialog(
            application_name="CMF Buds Desktop",
            application_icon=__app_id__,
            developer_name="Open Source Community",
            version=__version__,
            comments=(
                "Native GTK4 & Libadwaita controller for CMF Buds 2 with GNOME "
                "StatusNotifierItem tray integration over BlueZ RFCOMM."
            ),
            license_type=Gtk.License.GPL_3_0,
            website="https://github.com/your-username/cmf-buds-desktop",
        )
        if self._window is not None:
            dialog.present(self._window)

    def quit_application(self) -> None:
        self.controller.stop()
        self.release()
        self.quit()
