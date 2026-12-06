"""Unit tests for Redragon Cobra M711 v3 protocol and controller (mock transport)."""

from __future__ import annotations

import unittest
from typing import Dict, List

from cobra_m711.device import CobraM711
from cobra_m711.protocol import (
    ADDR_ACTIVE_PROFILE,
    ADDR_LED_BASE,
    ADDR_POLL_RATE_HIGH,
    ADDR_POLL_RATE_LOW,
    CMD_APPLY,
    CMD_LOCK,
    CMD_READ,
    CMD_WRITE,
    DpiStage,
    LED_MODES,
    LedConfig,
    PROFILE_DPI_BASES,
    decode_dpi,
    detect_sensor_from_revision,
    encode_dpi,
    parse_hex_color,
    supported_dpi_values,
)
from cobra_m711.transport import HidTransport


class MockM711Transport(HidTransport):
    """In-memory emulator of the Cobra M711 v3 onboard flash & HID protocol."""

    def __init__(self, bcd_device: int = 0x0710):
        self.bcd_device = bcd_device
        self.mem = bytearray(0x0600)
        self.opened = False
        self.locked = True
        self.applied_masks: List[int] = []
        self._pending_read = (0, 0)

        # Seed realistic M711 v3 state (matching real captured dump)
        self.mem[ADDR_ACTIVE_PROFILE] = 0
        self.mem[ADDR_POLL_RATE_LOW : ADDR_POLL_RATE_LOW + 6] = bytes([1, 0, 2, 0, 2, 0])
        self.mem[ADDR_POLL_RATE_HIGH : ADDR_POLL_RATE_HIGH + 4] = bytes([2, 0, 2, 0])
        for p in range(5):
            self.mem[ADDR_LED_BASE + 8 * p : ADDR_LED_BASE + 8 * p + 7] = bytes([255, 0, 0, 2, 4, 0, 2])
            base = PROFILE_DPI_BASES[p]
            self.mem[base + 2] = 0
            defaults = [500, 1000, 2000, 3000, 6200]
            for st_i, val in enumerate(defaults):
                raw5 = DpiStage(True, val, val).to_wire("PAW3327")
                self.mem[base + 4 + st_i * 6 : base + 4 + st_i * 6 + 5] = raw5

    def open(self) -> None:
        self.opened = True

    def close(self) -> None:
        self.opened = False

    def send_feature_report(self, data: bytes) -> None:
        assert self.opened
        cmd = data[1]
        if cmd == CMD_LOCK:
            self.locked = bool(data[2])
        elif cmd == CMD_READ:
            addr = data[2] | (data[3] << 8)
            length = data[4]
            self._pending_read = (addr, length)
        elif cmd == CMD_WRITE:
            assert not self.locked, "Write attempted while device is locked!"
            addr = data[2] | (data[3] << 8)
            length = data[4]
            self.mem[addr : addr + length] = data[8 : 8 + length]
        elif cmd == CMD_APPLY:
            self.applied_masks.append(data[3])
        else:
            raise AssertionError(f"Unknown command: 0x{cmd:02x}")

    def get_feature_report(self, report_id: int, cmd: int, length: int) -> bytes:
        assert self.opened
        addr, count = self._pending_read
        buf = bytearray(length)
        buf[0] = report_id
        buf[1] = 0x08
        buf[2] = addr & 0xFF
        buf[3] = ((addr >> 8) & 0xFF) | 0x60
        buf[4] = count
        buf[6] = 0xFA
        buf[7] = 0xFA
        buf[8 : 8 + count] = self.mem[addr : addr + count]
        return bytes(buf)


class ProtocolTests(unittest.TestCase):
    def test_revision_detection(self) -> None:
        model, sensor = detect_sensor_from_revision(0x0710)
        self.assertIn("2710-H", model)
        self.assertEqual(sensor, "PAW3327")

        _, sensor_v1 = detect_sensor_from_revision(0x0100)
        self.assertEqual(sensor_v1, "PMW3325")

    def test_paw3327_dpi_roundtrip(self) -> None:
        # Every single supported PAW3327 DPI value must round-trip losslessly
        values = supported_dpi_values("PAW3327")
        self.assertEqual(values[0], 200)
        self.assertEqual(values[-1], 12400)
        self.assertEqual(len(values), 92)
        for dpi in values:
            code, mult, snapped = encode_dpi(dpi, "PAW3327")
            self.assertEqual(snapped, dpi)
            self.assertEqual(decode_dpi(code, mult, "PAW3327"), dpi)

    def test_paw3327_known_hardware_values(self) -> None:
        # Verified directly against live M711 v3 dump
        self.assertEqual(encode_dpi(500, "PAW3327"), (11, 0, 500))
        self.assertEqual(encode_dpi(1000, "PAW3327"), (22, 0, 1000))
        self.assertEqual(encode_dpi(1500, "PAW3327"), (33, 0, 1500))
        self.assertEqual(encode_dpi(2000, "PAW3327"), (45, 0, 2000))
        self.assertEqual(encode_dpi(2400, "PAW3327"), (54, 0, 2400))
        self.assertEqual(encode_dpi(3000, "PAW3327"), (67, 0, 3000))
        self.assertEqual(encode_dpi(6200, "PAW3327"), (140, 0, 6200))
        self.assertEqual(encode_dpi(6400, "PAW3327"), (72, 1, 6400))
        self.assertEqual(encode_dpi(12400, "PAW3327"), (140, 1, 12400))

    def test_pmw3325_dpi_roundtrip(self) -> None:
        for dpi in supported_dpi_values("PMW3325"):
            code, mult, snapped = encode_dpi(dpi, "PMW3325")
            self.assertEqual(snapped, dpi)
            self.assertEqual(decode_dpi(code, mult, "PMW3325"), dpi)

    def test_led_modes_roundtrip(self) -> None:
        for mode_name, spec in LED_MODES.items():
            cfg = LedConfig(mode=mode_name, color=(12, 34, 56), brightness=3, speed=7)
            wire = cfg.to_wire()
            self.assertEqual(len(wire), 7)
            decoded = LedConfig.from_wire(wire)
            self.assertEqual(decoded.mode, mode_name)
            self.assertEqual(decoded.color, (12, 34, 56))
            self.assertEqual(decoded.brightness, 3)
            if spec.uses_speed:
                self.assertEqual(decoded.speed, 7)

    def test_color_parsing(self) -> None:
        self.assertEqual(parse_hex_color("#ff00aa"), (255, 0, 170))
        self.assertEqual(parse_hex_color("00ff88"), (0, 255, 136))
        self.assertEqual(parse_hex_color("10, 20, 30"), (10, 20, 30))

    def test_controller_read_write_flow(self) -> None:
        transport = MockM711Transport()
        with CobraM711(transport=transport) as mouse:
            st = mouse.read_state()
            self.assertEqual(st.sensor, "PAW3327")
            self.assertEqual(st.active_profile, 0)
            self.assertEqual(st.profiles[0].poll_rate, 1000)
            self.assertEqual(st.profiles[0].led.mode, "wave")

            # Change RGB brightness only — should preserve mode & color
            prof, led = mouse.set_led(brightness=1)
            self.assertEqual(prof, 1)
            self.assertEqual(led.mode, "wave")
            self.assertEqual(led.brightness, 1)
            self.assertEqual(led.color, (255, 0, 0))

            # Change RGB mode + color
            prof, led = mouse.set_led(mode="static", color=(0, 255, 128), brightness=3)
            self.assertEqual(led.mode, "static")
            self.assertEqual(led.color, (0, 255, 128))
            self.assertEqual(led.brightness, 3)

            # Change single DPI stage & activate it
            prof, stage = mouse.set_dpi_stage(3, dpi_x=1600, dpi_y=1600, activate=True)
            self.assertEqual(stage.dpi_x, 1600)
            self.assertTrue(stage.enabled)

            # Change polling rate on profile 2 without clobbering profile 1
            mouse.set_poll_rate(250, profile=2)

            st2 = mouse.read_state()
            self.assertEqual(st2.profiles[0].active_dpi_stage, 2)
            self.assertEqual(st2.profiles[0].dpi_stages[2].dpi_x, 1600)
            self.assertEqual(st2.profiles[0].poll_rate, 1000)
            self.assertEqual(st2.profiles[1].poll_rate, 250)
            self.assertEqual(st2.profiles[0].led.mode, "static")
            self.assertEqual(st2.profiles[0].led.color, (0, 255, 128))
            self.assertTrue(transport.locked)


if __name__ == "__main__":
    unittest.main()
