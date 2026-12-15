"""CLI entry point for CMF Buds Desktop."""

from __future__ import annotations

import argparse
import logging
import sys

from . import __version__
from .app import CmfBudsApplication


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cmf-buds-desktop",
        description="GTK4 + Libadwaita companion app for CMF Buds 2",
    )
    parser.add_argument(
        "--background",
        action="store_true",
        help="Start minimized to the GNOME system tray",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run with simulated CMF Buds 2 hardware telemetry",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )

    args, gtk_args = parser.parse_known_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    app = CmfBudsApplication(
        start_in_background=args.background,
        demo=args.demo,
    )
    return app.run([sys.argv[0], *gtk_args])


if __name__ == "__main__":
    raise SystemExit(main())
