"""Standalone executable entry point for Cobra Studio (GUI by default, CLI if args given)."""

from __future__ import annotations

import sys

from cobra_m711.cli import main as cli_main
from cobra_m711.gui import launch_gui


def main() -> int:
    if len(sys.argv) > 1:
        return cli_main(sys.argv[1:])
    launch_gui()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
