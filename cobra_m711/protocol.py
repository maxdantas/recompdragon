"""USB HID protocol for Redragon Cobra M711 v3 (2710-H, PAW3327) and M711 v1 (PMW3325).

Reverse-engineered from C:\\Program Files (x86)\\REDRAGON Gaming Mouse\\RDCfg.exe
and verified live against hardware VID=0x04D9, PID=0xFC30, bcdDevice=0x0710.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

VENDOR_ID = 0x04D9
PRODUCT_ID = 0xFC30
USB_INTERFACE = 2
HID_USAGE_PAGE = 0xFFA0
HID_USAGE = 0x0001

REPORT_ID_SMALL = 0x02
REPORT_LEN_SMALL = 16
REPORT_ID_LARGE = 0x03
REPORT_LEN_LARGE = 64

CMD_APPLY = 0xF1
CMD_READ = 0xF2
CMD_WRITE = 0xF3
CMD_LOCK = 0xF5

# Apply command bitmasks (02 F1 02 <mask>)
APPLY_PROFILE = 0x01
APPLY_DPI = 0x02
APPLY_LED = 0x04
APPLY_POLL_RATE = 0x08
APPLY_DPI_STAGE = 0x10

# Onboard memory map
ADDR_ACTIVE_PROFILE = 0x002C
ADDR_POLL_RATE_LOW = 0x0032   # Profiles 0, 1, 2 (6 bytes: p0, 0, p1, 0, p2, 0)
ADDR_POLL_RATE_HIGH = 0x0038  # Profiles 3, 4    (4 bytes: p3, 0, p4, 0)
ADDR_LED_BASE = 0x0449        # Profile p -> 0x0449 + 8 * p (7 bytes)
PROFILE_DPI_BASES = (0x0040, 0x0100, 0x01B0, 0x0260, 0x0310)

NUM_PROFILES = 5
NUM_DPI_STAGES = 5

POLL_RATE_TO_CODE: Dict[int, int] = {
    1000: 1,
    500: 2,
    250: 4,
    125: 8,
}
CODE_TO_POLL_RATE: Dict[int, int] = {v: k for k, v in POLL_RATE_TO_CODE.items()}

# PAW3327 (sensor 0x0CFF -> Cobra M711 v3 / 2710-H, rev 0x0700..0x07FF)
# Extracted verbatim from RDCfg.exe @ 0x4BA1A0 (61 entries, indices 1..61).
#   idx 1..61  -> DPI = (idx + 1) * 100  (200..6200, step 100), mult = 0, code = table[idx - 1]
#   idx 62..92 -> DPI = (idx - 61) * 200 + 6200 (6400..12400, step 200), mult = 1, code = table[idx - 32]
PAW3327_CODES: Tuple[int, ...] = (
    4, 6, 9, 11, 13, 15, 18, 20, 22, 24,
    27, 29, 31, 33, 36, 38, 40, 43, 45, 47,
    49, 52, 54, 56, 58, 61, 63, 65, 67, 70,
    72, 74, 77, 79, 81, 83, 86, 88, 90, 92,
    95, 97, 99, 102, 104, 106, 108, 111, 113, 115,
    117, 120, 122, 124, 127, 129, 131, 133, 135, 138,
    140,
)

# PMW3325 (sensor 0x0CFD -> original Cobra M711 v1, rev 0x0001..0x02FF)
# Extracted verbatim from RDCfg.exe @ 0x4BA2A0 (50 entries, indices 1..50).
#   idx 1..50  -> DPI = idx * 100 (100..5000, step 100), mult = 0, code = table[idx - 1]
#   idx 51..75 -> DPI = (idx - 50) * 200 + 5000 (5200..10000, step 200), mult = 1, code = table[idx - 26]
PMW3325_CODES: Tuple[int, ...] = (
    2, 4, 6, 8, 11, 13, 15, 18, 20, 22,
    25, 27, 29, 32, 34, 36, 39, 41, 43, 46,
    48, 50, 52, 55, 57, 59, 62, 64, 66, 69,
    71, 73, 76, 78, 80, 83, 85, 87, 90, 92,
    94, 97, 99, 101, 104, 106, 108, 111, 113, 115,
)


@dataclass(frozen=True)
class LedModeSpec:
    name: str
    mode1: int
    mode2: int
    uses_color: bool
    uses_speed: bool
    uses_brightness: bool
    aliases: Tuple[str, ...] = ()


# LED type 3 (all M711 revisions including 2710-H / Cobra v3)
LED_MODES: Dict[str, LedModeSpec] = {
    "breathing": LedModeSpec("breathing", mode1=1, mode2=0x04, uses_color=True, uses_speed=True, uses_brightness=True, aliases=("breath",)),
    "rainbow": LedModeSpec("rainbow", mode1=1, mode2=0x08, uses_color=False, uses_speed=True, uses_brightness=True),
    "static": LedModeSpec("static", mode1=1, mode2=0x02, uses_color=True, uses_speed=False, uses_brightness=True, aliases=("full_lighted", "full", "solid")),
    "wave": LedModeSpec("wave", mode1=2, mode2=0x00, uses_color=False, uses_speed=True, uses_brightness=True),
    "go_without_trace": LedModeSpec("go_without_trace", mode1=6, mode2=0x00, uses_color=True, uses_speed=True, uses_brightness=True, aliases=("trace", "trail")),
    "reactive": LedModeSpec("reactive", mode1=7, mode2=0x00, uses_color=True, uses_speed=True, uses_brightness=True),
    "flash": LedModeSpec("flash", mode1=1, mode2=0x10, uses_color=True, uses_speed=True, uses_brightness=True),
    "off": LedModeSpec("off", mode1=0, mode2=0x00, uses_color=False, uses_speed=False, uses_brightness=False),
}

LED_MODE_ALIAS_MAP: Dict[str, str] = {}
for _name, _spec in LED_MODES.items():
    LED_MODE_ALIAS_MAP[_name] = _name
    for _alias in _spec.aliases:
        LED_MODE_ALIAS_MAP[_alias] = _name


def normalize_led_mode(name: str) -> str:
    key = name.strip().lower().replace("-", "_").replace(" ", "_")
    if key not in LED_MODE_ALIAS_MAP:
        valid = ", ".join(LED_MODES.keys())
        raise ValueError(f"Unknown LED mode {name!r}. Valid modes: {valid}")
    return LED_MODE_ALIAS_MAP[key]


def detect_sensor_from_revision(bcd_device: int) -> Tuple[str, str]:
    """Return (model_code, sensor_name) from USB bcdDevice revision (Config.ini)."""
    if 0x0700 <= bcd_device <= 0x07FF:
        return ("2710-H (Cobra M711 v3)", "PAW3327")
    if 0x0600 <= bcd_device <= 0x06FF:
        return ("M711-FPS-2", "PMW3389")
    if 0x0300 <= bcd_device <= 0x05FF:
        return ("M711-FPS-1", "PMW3360")
    if 0x0001 <= bcd_device <= 0x02FF:
        return ("M711 (Cobra v1)", "PMW3325")
    # Default to PAW3327 for newer unknown revisions
    return (f"Unknown (rev 0x{bcd_device:04x})", "PAW3327")


def supported_dpi_values(sensor: str = "PAW3327") -> List[int]:
    """Return all exact DPI values supported by the sensor."""
    if sensor == "PAW3327":
        low = [(i + 1) * 100 for i in range(1, 62)]          # 200..6200 (step 100)
        high = [6200 + (i - 61) * 200 for i in range(62, 93)]  # 6400..12400 (step 200)
        return low + high
    if sensor == "PMW3325":
        low = [i * 100 for i in range(1, 51)]               # 100..5000 (step 100)
        high = [5000 + (i - 50) * 200 for i in range(51, 76)]  # 5200..10000 (step 200)
        return low + high
    raise ValueError(f"Unsupported sensor: {sensor}")


def encode_dpi(dpi: int, sensor: str = "PAW3327") -> Tuple[int, int, int]:
    """Encode a DPI value into (code, mult, snapped_dpi)."""
    if sensor == "PAW3327":
        if dpi < 200 or dpi > 12400:
            raise ValueError(f"DPI {dpi} out of range for PAW3327 (200..12400)")
        if dpi <= 6200:
            idx = round(dpi / 100) - 1
            idx = max(1, min(61, idx))
            return (PAW3327_CODES[idx - 1], 0, (idx + 1) * 100)
        idx = 61 + round((dpi - 6200) / 200)
        idx = max(62, min(92, idx))
        return (PAW3327_CODES[idx - 32], 1, 6200 + (idx - 61) * 200)

    if sensor == "PMW3325":
        if dpi < 100 or dpi > 10000:
            raise ValueError(f"DPI {dpi} out of range for PMW3325 (100..10000)")
        if dpi <= 5000:
            idx = max(1, min(50, round(dpi / 100)))
            return (PMW3325_CODES[idx - 1], 0, idx * 100)
        idx = 50 + round((dpi - 5000) / 200)
        idx = max(51, min(75, idx))
        return (PMW3325_CODES[idx - 26], 1, 5000 + (idx - 50) * 200)

    raise ValueError(f"Unsupported sensor: {sensor}")


def decode_dpi(code: int, mult: int, sensor: str = "PAW3327") -> int:
    """Decode raw (code, mult) from mouse memory into real DPI."""
    if sensor == "PAW3327":
        if code in PAW3327_CODES:
            pos = PAW3327_CODES.index(code)  # 0..60
            idx = pos + 1                    # 1..61
            if mult == 0:
                return (idx + 1) * 100
            if mult == 1:
                # idx in 31..61 maps to 62..92 -> (idx + 31 - 61)*200 + 6200 = (idx + 1)*200
                return (idx + 1) * 200
            if mult == 4:
                return (idx + 1) * 300
        # Fallback approximation if firmware holds an unlisted code
        scale = 1 if mult == 0 else (2 if mult == 1 else 3)
        return int(round(code * (6200.0 / 140.0) * scale / 100.0)) * 100

    if sensor == "PMW3325":
        if code in PMW3325_CODES:
            idx = PMW3325_CODES.index(code) + 1
            return idx * 100 if mult == 0 else idx * 200
        scale = 1 if mult == 0 else 2
        return int(round(code * (5000.0 / 115.0) * scale / 100.0)) * 100

    raise ValueError(f"Unsupported sensor: {sensor}")


def parse_hex_color(value: str) -> Tuple[int, int, int]:
    """Parse '#RRGGBB', 'RRGGBB', or 'R,G,B' into an (r, g, b) tuple."""
    s = value.strip()
    if "," in s:
        parts = [int(p.strip()) for p in s.split(",")]
        if len(parts) != 3 or any(not (0 <= c <= 255) for c in parts):
            raise ValueError(f"Invalid RGB color: {value!r}")
        return (parts[0], parts[1], parts[2])
    if s.startswith("#"):
        s = s[1:]
    if len(s) != 6:
        raise ValueError(f"Expected 6 hex digits for color, got: {value!r}")
    r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    return (r, g, b)


def format_hex_color(rgb: Tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


@dataclass
class DpiStage:
    enabled: bool
    dpi_x: int
    dpi_y: int

    def to_wire(self, sensor: str = "PAW3327") -> bytes:
        cx, mx, _ = encode_dpi(self.dpi_x, sensor)
        cy, my, _ = encode_dpi(self.dpi_y, sensor)
        return bytes([1 if self.enabled else 0, cx, mx, cy, my])

    @classmethod
    def from_wire(cls, raw5: bytes, sensor: str = "PAW3327") -> "DpiStage":
        return cls(
            enabled=bool(raw5[0]),
            dpi_x=decode_dpi(raw5[1], raw5[2], sensor),
            dpi_y=decode_dpi(raw5[3], raw5[4], sensor),
        )


@dataclass
class LedConfig:
    mode: str = "wave"
    color: Tuple[int, int, int] = (255, 0, 0)
    brightness: int = 2  # 1..3
    speed: int = 5       # 1..8 (1 = slowest, 8 = fastest)

    def to_wire(self) -> bytes:
        mode_key = normalize_led_mode(self.mode)
        spec = LED_MODES[mode_key]
        r, g, b = self.color
        if not (0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255):
            raise ValueError(f"RGB out of range: {self.color}")
        if not (1 <= self.brightness <= 3):
            raise ValueError(f"Brightness must be 1..3, got {self.brightness}")
        if not (1 <= self.speed <= 8):
            raise ValueError(f"Speed must be 1..8, got {self.speed}")

        speed_byte = (9 - self.speed) if spec.uses_speed else 0
        return bytes([r, g, b, spec.mode1, speed_byte, spec.mode2, self.brightness])

    @classmethod
    def from_wire(cls, raw7: bytes) -> "LedConfig":
        r, g, b, m1, spd_byte, m2, bright = raw7[:7]
        mode_name = "off"
        for name, spec in LED_MODES.items():
            if spec.mode1 == m1 and spec.mode2 == m2:
                mode_name = name
                break
        if m1 == 0:
            mode_name = "off"
        speed = max(1, min(8, 9 - spd_byte)) if spd_byte > 0 else 5
        brightness = max(1, min(3, bright)) if bright > 0 else 2
        return cls(mode=mode_name, color=(r, g, b), brightness=brightness, speed=speed)


@dataclass
class ProfileState:
    index: int  # 0..4
    poll_rate: int
    active_dpi_stage: int  # 0..4
    dpi_stages: List[DpiStage] = field(default_factory=list)
    led: LedConfig = field(default_factory=LedConfig)


@dataclass
class MouseState:
    bcd_device: int
    model: str
    sensor: str
    active_profile: int  # 0..4
    profiles: List[ProfileState]


# --- Low-level packet builders ---

def build_lock_packet(lock: bool) -> bytes:
    """02 F5 00 (unlock) or 02 F5 01 (lock)."""
    buf = bytearray(REPORT_LEN_SMALL)
    buf[0] = REPORT_ID_SMALL
    buf[1] = CMD_LOCK
    buf[2] = 0x01 if lock else 0x00
    return bytes(buf)


def build_read_seek_packet(addr: int, length: int, large: bool = False) -> bytes:
    """Build 0xF2 memory seek packet prior to GET_REPORT."""
    rid = REPORT_ID_LARGE if large else REPORT_ID_SMALL
    size = REPORT_LEN_LARGE if large else REPORT_LEN_SMALL
    buf = bytearray(size)
    buf[0] = rid
    buf[1] = CMD_READ
    buf[2] = addr & 0xFF
    buf[3] = (addr >> 8) & 0xFF
    buf[4] = length & 0xFF
    return bytes(buf)


def build_write_packet(addr: int, payload: bytes) -> bytes:
    """Build 0xF3 memory write packet (16-byte Report ID 2, payload <= 8 bytes)."""
    if len(payload) > 8:
        raise ValueError(f"Small write payload max is 8 bytes, got {len(payload)}")
    buf = bytearray(REPORT_LEN_SMALL)
    buf[0] = REPORT_ID_SMALL
    buf[1] = CMD_WRITE
    buf[2] = addr & 0xFF
    buf[3] = (addr >> 8) & 0xFF
    buf[4] = len(payload)
    buf[8 : 8 + len(payload)] = payload
    return bytes(buf)


def build_apply_packet(mask: int) -> bytes:
    """Build 02 F1 02 <mask> commit/refresh packet."""
    buf = bytearray(REPORT_LEN_SMALL)
    buf[0] = REPORT_ID_SMALL
    buf[1] = CMD_APPLY
    buf[2] = 0x02
    buf[3] = mask & 0xFF
    return bytes(buf)
