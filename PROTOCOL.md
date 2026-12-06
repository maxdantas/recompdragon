# Redragon Cobra M711 v3 (`2710-H`) — USB HID Protocol Specification

Reverse-engineered from `C:\Program Files (x86)\REDRAGON Gaming Mouse\RDCfg.exe` (Qt5/MinGW32 + `hidapi.dll`) and `Config.ini`, and verified live on hardware `VID=0x04D9`, `PID=0xFC30`, `bcdDevice=0x0710`.

---

## 1. USB Device Identity

| Field | Value |
|---|---|
| Vendor ID (VID) | `0x04D9` (1241, Holtek) |
| Product ID (PID) | `0xFC30` (64560) |
| Firmware Revision (`bcdDevice`) | `0x0700`–`0x07FF` (observed: `0x0710` = `1808`) |
| Internal Model Code (`Config.ini`) | `2710-H` |
| Optical Sensor (`0x4314D0`) | **PAW3327** (internal sensor ID `0x0CFF`) |
| LED Protocol Type (`0x431A30`) | Type `3` |
| Control Interface | **USB Interface 2** (Windows: `MI_02&Col02`, HID Usage Page `0xFFA0`, Usage `0x0001`) |

> **Why older M711 Linux tools break DPI on Cobra v3:**
> `Config.ini` maps 4 distinct hardware revisions to the same `04D9:FC30` VID/PID using `bcdDevice`:
> - `0x0001..0x02FF` → `M711` (PMW3325, sensor `0x0CFD`, 50-entry table, max 10000 DPI)
> - `0x0300..0x05FF` → `M711-FPS-1` (PMW3360, sensor `0x0D20`)
> - `0x0600..0x06FF` → `M711-FPS-2` (PMW3389, sensor `0x0D3D`)
> - `0x0700..0x07FF` → `2710-H` (**Cobra M711 v3**, PAW3327, sensor `0x0CFF`, 61-entry table, max 12400 DPI)

---

## 2. USB Transport Layer

All configuration traffic uses **USB HID Feature Reports** on **Interface 2**:

- **SET_REPORT:** Control transfer `bmRequestType = 0x21`, `bRequest = 0x09`, `wValue = (0x03 << 8) | report_id`, `wIndex = 2`
- **GET_REPORT:** Control transfer `bmRequestType = 0xA1`, `bRequest = 0x01`, `wValue = (0x03 << 8) | report_id`, `wIndex = 2`
- **Report ID `0x02`:** 16-byte buffer (commands, small reads/writes up to 8 payload bytes)
- **Report ID `0x03`:** 64-byte buffer (large memory reads up to 56 payload bytes, e.g. DPI tables)

On Linux, using `libusb_set_auto_detach_kernel_driver(handle, 1)` on **Interface 2 only** leaves Interface 0 (mouse movement/buttons) untouched so the cursor never freezes.

---

## 3. Command Framing

Every read/write session is bracketed by an **Unlock** and **Lock** frame (10 ms delay between frames):

| Operation | Report ID | Length | Byte Layout |
|---|---|---|---|
| **Unlock** | `0x02` | 16 | `02 F5 00 00 ...` |
| **Lock** | `0x02` | 16 | `02 F5 01 00 ...` |
| **Seek (Read)** | `0x02` / `0x03` | 16 / 64 | `<rid> F2 <addr_lo> <addr_hi> <len> 00 ...` followed by `GET_REPORT` → payload at `resp[8 : 8+len]` |
| **Write** | `0x02` | 16 | `02 F3 <addr_lo> <addr_hi> <len> 00 00 00 <data[0..len]>` |
| **Apply / Commit** | `0x02` | 16 | `02 F1 02 <mask> 00 ...` |

### Apply Bitmasks (`02 F1 02 <mask>`)
- `0x01` — Apply active profile
- `0x02` — Apply DPI values
- `0x04` — Apply RGB LED settings
- `0x08` — Apply polling rate
- `0x10` — Refresh DPI stage / indicator LED

---

## 4. Onboard Memory Map

### Active Profile (`0x002C`)
- Read 1 byte (`0..4` for Profiles 1..5).
- Write 2 bytes: `[profile_idx, 0x00]`, then Apply `0x01`.

### Polling Rate (`0x0032` and `0x0038`)
- `0x0032` (6 bytes): `[p0, 0x00, p1, 0x00, p2, 0x00]`
- `0x0038` (4 bytes): `[p3, 0x00, p4, 0x00]`
- Encoded as USB HID `bInterval` (ms): `1 = 1000 Hz`, `2 = 500 Hz`, `4 = 250 Hz`, `8 = 125 Hz`.
- Apply `0x08`.

### DPI Stages (Per Profile)
Profile base addresses (`RDCfg.exe @ 0x4BA7F0`):
`[0x0040, 0x0100, 0x01B0, 0x0260, 0x0310]`

- **`base + 2`** (1 byte): Active DPI stage (`0..4`)
- **`base + 4 + stage * 6`** (5 bytes per stage, `stage = 0..4`):
  `[enabled, x_code, x_mult, y_code, y_mult]`
- Reading `0x20` (32) bytes starting at `base + 2` via Report ID `0x03` returns active stage (`resp[8]`) and all 5 stages (`resp[10 + stage*6 : 15 + stage*6]`).
- Apply `0x02`, `0x10`.

#### PAW3327 DPI Lookup Table (`RDCfg.exe @ 0x4BA1A0`, 61 entries)
```text
[4, 6, 9, 11, 13, 15, 18, 20, 22, 24, 27, 29, 31, 33, 36, 38, 40, 43, 45, 47,
 49, 52, 54, 56, 58, 61, 63, 65, 67, 70, 72, 74, 77, 79, 81, 83, 86, 88, 90, 92,
 95, 97, 99, 102, 104, 106, 108, 111, 113, 115, 117, 120, 122, 124, 127, 129,
 131, 133, 135, 138, 140]
```
- **200 – 6200 DPI** (step 100, index `1..61`): `code = TABLE[idx - 1]`, `mult = 0` (`DPI = (idx + 1) * 100`)
- **6400 – 12400 DPI** (step 200, index `62..92`): `code = TABLE[idx - 32]`, `mult = 1` (`DPI = 6200 + (idx - 61) * 200`)

### RGB LED Configuration (`0x0449 + 8 * profile`, 7 bytes)
Byte layout: `[R, G, B, mode1, speed_byte, mode2, brightness]`

- `R, G, B`: `0..255`
- `brightness`: `1` (Low), `2` (Medium), `3` (High)
- `speed_byte`: `9 - speed` where `speed` is `1` (slowest) .. `8` (fastest); `0` for static/off

| Effect Mode | `mode1` | `speed_byte` | `mode2` |
|---|---|---|---|
| `breathing` | `0x01` | `9 - speed` | `0x04` |
| `rainbow` | `0x01` | `9 - speed` | `0x08` |
| `static` (`FULL LIGHTED`) | `0x01` | `0x00` | `0x02` |
| `wave` | `0x02` | `9 - speed` | `0x00` |
| `go_without_trace` | `0x06` | `9 - speed` | `0x00` |
| `reactive` | `0x07` | `9 - speed` | `0x00` |
| `flash` | `0x01` | `9 - speed` | `0x10` |
| `off` | `0x00` | `0x00` | `0x00` |

- Always write all 7 bytes together, then Apply `0x04`.
