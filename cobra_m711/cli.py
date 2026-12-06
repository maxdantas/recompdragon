"""Command-line interface for Redragon Cobra M711 v3 configurator."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from typing import List, Optional

from . import __version__
from .device import CobraM711
from .protocol import (
    DpiStage,
    LED_MODES,
    MouseState,
    ProfileState,
    format_hex_color,
    parse_hex_color,
)
from .transport import DeviceNotFoundError, TransportError


def _format_profile(p: ProfileState, is_active: bool) -> str:
    tag = " [ACTIVE]" if is_active else ""
    lines = [
        f"Profile {p.index + 1}{tag}",
        f"  Polling Rate : {p.poll_rate} Hz",
        f"  RGB Mode     : {p.led.mode} | Color: {format_hex_color(p.led.color)} | Brightness: {p.led.brightness}/3 | Speed: {p.led.speed}/8",
        "  DPI Stages   :",
    ]
    for idx, st in enumerate(p.dpi_stages):
        mark = "*" if idx == p.active_dpi_stage else " "
        state = "ON " if st.enabled else "OFF"
        dpi_str = f"{st.dpi_x} DPI" if st.dpi_x == st.dpi_y else f"X:{st.dpi_x} / Y:{st.dpi_y} DPI"
        lines.append(f"    {mark} Stage {idx + 1}: [{state}] {dpi_str}")
    return "\n".join(lines)


def _state_to_dict(state: MouseState) -> dict:
    return {
        "model": state.model,
        "sensor": state.sensor,
        "bcd_device": f"0x{state.bcd_device:04x}",
        "active_profile": state.active_profile + 1,
        "profiles": [
            {
                "profile": p.index + 1,
                "poll_rate_hz": p.poll_rate,
                "active_dpi_stage": p.active_dpi_stage + 1,
                "dpi_stages": [
                    {"stage": i + 1, "enabled": s.enabled, "dpi_x": s.dpi_x, "dpi_y": s.dpi_y}
                    for i, s in enumerate(p.dpi_stages)
                ],
                "led": {
                    "mode": p.led.mode,
                    "color": format_hex_color(p.led.color),
                    "rgb": list(p.led.color),
                    "brightness": p.led.brightness,
                    "speed": p.led.speed,
                },
            }
            for p in state.profiles
        ],
    }


def _cmd_status(args: argparse.Namespace) -> int:
    with CobraM711() as mouse:
        state = mouse.read_state()

    if args.json:
        print(json.dumps(_state_to_dict(state), indent=2))
        return 0

    print(f"Device : Redragon {state.model}")
    print(f"Sensor : {state.sensor} (USB rev 0x{state.bcd_device:04x})")
    print()
    if args.all_profiles:
        for p in state.profiles:
            print(_format_profile(p, p.index == state.active_profile))
            print()
    else:
        p = state.profiles[state.active_profile]
        print(_format_profile(p, True))
    return 0


def _cmd_dpi(args: argparse.Namespace) -> int:
    with CobraM711() as mouse:
        if args.stages:
            parts = [p.strip() for p in args.stages.split(",")]
            if len(parts) != 5:
                raise ValueError("--stages requires exactly 5 comma-separated DPI values (e.g. 500,1000,1500,2400,3000)")
            stages: List[DpiStage] = []
            for token in parts:
                if token.lower() == "off":
                    stages.append(DpiStage(enabled=False, dpi_x=800, dpi_y=800))
                elif "x" in token.lower():
                    x_s, y_s = token.lower().split("x", 1)
                    stages.append(DpiStage(enabled=True, dpi_x=int(x_s), dpi_y=int(y_s)))
                else:
                    val = int(token)
                    stages.append(DpiStage(enabled=True, dpi_x=val, dpi_y=val))
            prof, updated = mouse.set_all_dpi_stages(
                stages, active_stage=args.active, profile=args.profile
            )
            summary = ", ".join(
                f"{i + 1}:{'OFF' if not s.enabled else (f'{s.dpi_x}' if s.dpi_x == s.dpi_y else f'{s.dpi_x}x{s.dpi_y}')}"
                for i, s in enumerate(updated)
            )
            print(f"Profile {prof} DPI updated -> {summary}")
            if args.active is not None:
                print(f"Profile {prof} active DPI stage -> {args.active}")
            return 0

        if args.stage is not None:
            dpi_x = args.x if args.x is not None else args.value
            dpi_y = args.y if args.y is not None else args.value
            enabled: Optional[bool] = None
            if args.enable:
                enabled = True
            elif args.disable:
                enabled = False
            if dpi_x is None and dpi_y is None and enabled is None and not args.activate:
                raise ValueError("Specify --value / --x / --y / --enable / --disable / --activate with --stage")
            prof, st = mouse.set_dpi_stage(
                args.stage,
                dpi_x=dpi_x,
                dpi_y=dpi_y,
                enabled=enabled,
                activate=args.activate,
                profile=args.profile,
            )
            dpi_str = f"{st.dpi_x} DPI" if st.dpi_x == st.dpi_y else f"X:{st.dpi_x} / Y:{st.dpi_y} DPI"
            print(f"Profile {prof} Stage {args.stage} -> [{'ON' if st.enabled else 'OFF'}] {dpi_str}")
            return 0

        if args.active is not None:
            prof = mouse.set_active_dpi_stage(args.active, profile=args.profile)
            print(f"Profile {prof} active DPI stage -> {args.active}")
            return 0

    raise ValueError("Provide --stages, --stage, or --active. Run 'cobra-m711 dpi --help' for examples.")


def _cmd_rgb(args: argparse.Namespace) -> int:
    if args.mode is None and args.color is None and args.brightness is None and args.speed is None:
        raise ValueError("Provide at least one of --mode, --color, --brightness, or --speed.")
    rgb = parse_hex_color(args.color) if args.color is not None else None
    with CobraM711() as mouse:
        prof, led = mouse.set_led(
            mode=args.mode,
            color=rgb,
            brightness=args.brightness,
            speed=args.speed,
            profile=args.profile,
        )
    print(
        f"Profile {prof} RGB -> mode={led.mode}, color={format_hex_color(led.color)}, "
        f"brightness={led.brightness}/3, speed={led.speed}/8"
    )
    return 0


def _cmd_poll_rate(args: argparse.Namespace) -> int:
    with CobraM711() as mouse:
        prof = mouse.set_poll_rate(args.hz, profile=args.profile)
    print(f"Profile {prof} polling rate -> {args.hz} Hz")
    return 0


def _cmd_profile(args: argparse.Namespace) -> int:
    with CobraM711() as mouse:
        mouse.set_active_profile(args.number)
    print(f"Active profile -> {args.number}")
    return 0


def _cmd_gui(_args: argparse.Namespace) -> int:
    from .gui import launch_gui

    launch_gui()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cobra-m711",
        description="Linux & Windows configurator for Redragon Cobra M711 v3 (PAW3327 / 2710-H) gaming mouse.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # status
    p_status = sub.add_parser("status", help="Read and display current mouse settings")
    p_status.add_argument("--all-profiles", "-a", action="store_true", help="Show all 5 onboard profiles")
    p_status.add_argument("--json", action="store_true", help="Output as JSON")
    p_status.set_defaults(func=_cmd_status)

    # dpi
    p_dpi = sub.add_parser("dpi", help="Configure DPI stages (200-12400 on PAW3327)")
    p_dpi.add_argument("--profile", "-p", type=int, choices=range(1, 6), help="Target profile 1..5 (default: active)")
    p_dpi.add_argument("--stages", help="Set all 5 stages at once, e.g. 500,1000,1500,2400,3000 (or 'off', '1600x1200')")
    p_dpi.add_argument("--stage", "-s", type=int, choices=range(1, 6), help="Edit a single DPI stage (1..5)")
    p_dpi.add_argument("--value", "-v", type=int, help="DPI value for both X and Y axes")
    p_dpi.add_argument("--x", type=int, help="Independent X-axis DPI value")
    p_dpi.add_argument("--y", type=int, help="Independent Y-axis DPI value")
    p_dpi.add_argument("--enable", action="store_true", help="Enable the selected stage")
    p_dpi.add_argument("--disable", action="store_true", help="Disable the selected stage")
    p_dpi.add_argument("--activate", action="store_true", help="Make --stage the active DPI stage")
    p_dpi.add_argument("--active", type=int, choices=range(1, 6), help="Select active DPI stage (1..5)")
    p_dpi.set_defaults(func=_cmd_dpi)

    # rgb
    p_rgb = sub.add_parser("rgb", help="Configure RGB lighting mode, color, brightness, and speed")
    p_rgb.add_argument("--profile", "-p", type=int, choices=range(1, 6), help="Target profile 1..5 (default: active)")
    p_rgb.add_argument(
        "--mode",
        "-m",
        help=f"Lighting effect: {', '.join(LED_MODES.keys())}",
    )
    p_rgb.add_argument("--color", "-c", help="Color as #RRGGBB or R,G,B (e.g. #ff0055 or 255,0,85)")
    p_rgb.add_argument("--brightness", "-b", type=int, choices=(1, 2, 3), help="Brightness level: 1 (low), 2 (medium), 3 (high)")
    p_rgb.add_argument("--speed", type=int, choices=range(1, 9), help="Animation speed: 1 (slowest) .. 8 (fastest)")
    p_rgb.set_defaults(func=_cmd_rgb)

    # poll-rate
    p_poll = sub.add_parser("poll-rate", help="Set USB polling rate (125, 250, 500, or 1000 Hz)")
    p_poll.add_argument("hz", type=int, choices=(125, 250, 500, 1000), help="Polling rate in Hz")
    p_poll.add_argument("--profile", "-p", type=int, choices=range(1, 6), help="Target profile 1..5 (default: active)")
    p_poll.set_defaults(func=_cmd_poll_rate)

    # profile
    p_prof = sub.add_parser("profile", help="Switch active onboard profile (1..5)")
    p_prof.add_argument("number", type=int, choices=range(1, 6), help="Profile number (1..5)")
    p_prof.set_defaults(func=_cmd_profile)

    # gui
    p_gui = sub.add_parser("gui", help="Launch graphical configuration interface")
    p_gui.set_defaults(func=_cmd_gui)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (DeviceNotFoundError, TransportError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
