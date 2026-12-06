"""Cross-platform zero-dependency USB HID Feature Report transport.

- Linux:   Uses libusb-1.0.so.0 via ctypes (USB control transfers SET_REPORT / GET_REPORT
           on Interface 2 with auto-detach kernel driver so mouse movement on Interface 0
           is never interrupted).
- Windows: Uses native setupapi.dll + hid.dll + kernel32.dll via ctypes on Usage Page
           0xFFA0, Usage 0x0001 (MI_02&COL02).
"""

from __future__ import annotations

import ctypes
import sys
from abc import ABC, abstractmethod
from typing import Optional

from .protocol import (
    HID_USAGE,
    HID_USAGE_PAGE,
    PRODUCT_ID,
    USB_INTERFACE,
    VENDOR_ID,
)


class DeviceNotFoundError(RuntimeError):
    """Raised when no Redragon Cobra M711 mouse is detected."""


class TransportError(RuntimeError):
    """Raised when a USB/HID transfer fails."""


class HidTransport(ABC):
    bcd_device: int = 0x0710

    @abstractmethod
    def open(self) -> None:
        ...

    @abstractmethod
    def close(self) -> None:
        ...

    @abstractmethod
    def send_feature_report(self, data: bytes) -> None:
        ...

    @abstractmethod
    def get_feature_report(self, report_id: int, cmd: int, length: int) -> bytes:
        ...

    def __enter__(self) -> "HidTransport":
        self.open()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


# ---------------------------------------------------------------------------
# Linux backend (libusb-1.0 via ctypes — zero pip dependencies)
# ---------------------------------------------------------------------------

class _LibusbDeviceDescriptor(ctypes.Structure):
    _fields_ = [
        ("bLength", ctypes.c_uint8),
        ("bDescriptorType", ctypes.c_uint8),
        ("bcdUSB", ctypes.c_uint16),
        ("bDeviceClass", ctypes.c_uint8),
        ("bDeviceSubClass", ctypes.c_uint8),
        ("bDeviceProtocol", ctypes.c_uint8),
        ("bMaxPacketSize0", ctypes.c_uint8),
        ("idVendor", ctypes.c_uint16),
        ("idProduct", ctypes.c_uint16),
        ("bcdDevice", ctypes.c_uint16),
        ("iManufacturer", ctypes.c_uint8),
        ("iProduct", ctypes.c_uint8),
        ("iSerialNumber", ctypes.c_uint8),
        ("bNumConfigurations", ctypes.c_uint8),
    ]


class LibusbTransport(HidTransport):
    """Direct libusb-1.0 control-transfer transport for Linux."""

    HID_REQ_GET_REPORT = 0x01
    HID_REQ_SET_REPORT = 0x09
    HID_REPORT_TYPE_FEATURE = 0x03
    BM_REQ_HOST_TO_DEV = 0x21  # Class | Interface | Out
    BM_REQ_DEV_TO_HOST = 0xA1  # Class | Interface | In
    TIMEOUT_MS = 1000

    def __init__(self, vid: int = VENDOR_ID, pid: int = PRODUCT_ID, interface: int = USB_INTERFACE):
        self.vid = vid
        self.pid = pid
        self.interface = interface
        self._lib = None
        self._ctx = ctypes.c_void_p()
        self._handle = ctypes.c_void_p()
        self._claimed = False
        self.bcd_device = 0x0710

    def _load_libusb(self):
        import ctypes.util

        candidates = [
            "libusb-1.0.so.0",
            "libusb-1.0.so",
            ctypes.util.find_library("usb-1.0"),
        ]
        for cand in candidates:
            if not cand:
                continue
            try:
                lib = ctypes.CDLL(cand)
                break
            except OSError:
                continue
        else:
            raise TransportError(
                "libusb-1.0 not found. Install it with your package manager "
                "(e.g. 'sudo apt install libusb-1.0-0', 'sudo pacman -S libusb', or 'sudo dnf install libusb1')."
            )

        lib.libusb_init.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
        lib.libusb_init.restype = ctypes.c_int
        lib.libusb_exit.argtypes = [ctypes.c_void_p]
        lib.libusb_get_device_list.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))]
        lib.libusb_get_device_list.restype = ctypes.c_ssize_t
        lib.libusb_free_device_list.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_int]
        lib.libusb_get_device_descriptor.argtypes = [ctypes.c_void_p, ctypes.POINTER(_LibusbDeviceDescriptor)]
        lib.libusb_get_device_descriptor.restype = ctypes.c_int
        lib.libusb_open.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        lib.libusb_open.restype = ctypes.c_int
        lib.libusb_close.argtypes = [ctypes.c_void_p]
        lib.libusb_set_auto_detach_kernel_driver.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.libusb_set_auto_detach_kernel_driver.restype = ctypes.c_int
        lib.libusb_claim_interface.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.libusb_claim_interface.restype = ctypes.c_int
        lib.libusb_release_interface.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.libusb_release_interface.restype = ctypes.c_int
        lib.libusb_control_transfer.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint8,
            ctypes.c_uint8,
            ctypes.c_uint16,
            ctypes.c_uint16,
            ctypes.POINTER(ctypes.c_ubyte),
            ctypes.c_uint16,
            ctypes.c_uint,
        ]
        lib.libusb_control_transfer.restype = ctypes.c_int
        lib.libusb_error_name.argtypes = [ctypes.c_int]
        lib.libusb_error_name.restype = ctypes.c_char_p
        return lib

    def _err_str(self, code: int) -> str:
        if self._lib is None:
            return str(code)
        raw = self._lib.libusb_error_name(code)
        return raw.decode("utf-8", errors="replace") if raw else str(code)

    def open(self) -> None:
        self._lib = self._load_libusb()
        rc = self._lib.libusb_init(ctypes.byref(self._ctx))
        if rc < 0:
            raise TransportError(f"libusb_init failed: {self._err_str(rc)}")

        dev_list = ctypes.POINTER(ctypes.c_void_p)()
        count = self._lib.libusb_get_device_list(self._ctx, ctypes.byref(dev_list))
        if count < 0:
            self.close()
            raise TransportError(f"libusb_get_device_list failed: {self._err_str(count)}")

        target_dev = None
        try:
            desc = _LibusbDeviceDescriptor()
            for i in range(count):
                dev = dev_list[i]
                if not dev:
                    break
                if self._lib.libusb_get_device_descriptor(dev, ctypes.byref(desc)) == 0:
                    if desc.idVendor == self.vid and desc.idProduct == self.pid:
                        target_dev = dev
                        self.bcd_device = int(desc.bcdDevice)
                        break

            if target_dev is None:
                raise DeviceNotFoundError(
                    f"Redragon Cobra M711 ({self.vid:04x}:{self.pid:04x}) not found on USB bus."
                )

            rc = self._lib.libusb_open(target_dev, ctypes.byref(self._handle))
            if rc < 0:
                hint = ""
                if rc == -3:  # LIBUSB_ERROR_ACCESS
                    hint = (
                        "\nPermission denied! Install the udev rule:\n"
                        "  sudo cp linux/99-redragon-cobra-m711.rules /etc/udev/rules.d/\n"
                        "  sudo udevadm control --reload-rules && sudo udevadm trigger\n"
                        "Then unplug and replug the mouse (or test with sudo)."
                    )
                raise TransportError(f"libusb_open failed: {self._err_str(rc)}{hint}")
        finally:
            self._lib.libusb_free_device_list(dev_list, 1)

        # Detach usbhid ONLY on Interface 2 (vendor config interface), leaving Interface 0 (mouse) active.
        self._lib.libusb_set_auto_detach_kernel_driver(self._handle, 1)
        rc = self._lib.libusb_claim_interface(self._handle, self.interface)
        if rc < 0:
            self.close()
            raise TransportError(
                f"libusb_claim_interface({self.interface}) failed: {self._err_str(rc)}"
            )
        self._claimed = True

    def close(self) -> None:
        if self._lib is not None:
            if self._handle and self._claimed:
                try:
                    self._lib.libusb_release_interface(self._handle, self.interface)
                except Exception:
                    pass
                self._claimed = False
            if self._handle:
                try:
                    self._lib.libusb_close(self._handle)
                except Exception:
                    pass
                self._handle = ctypes.c_void_p()
            if self._ctx:
                try:
                    self._lib.libusb_exit(self._ctx)
                except Exception:
                    pass
                self._ctx = ctypes.c_void_p()

    def send_feature_report(self, data: bytes) -> None:
        if not self._handle:
            raise TransportError("Device is not open")
        report_id = data[0]
        w_value = (self.HID_REPORT_TYPE_FEATURE << 8) | report_id
        buf = (ctypes.c_ubyte * len(data))(*data)
        rc = self._lib.libusb_control_transfer(
            self._handle,
            self.BM_REQ_HOST_TO_DEV,
            self.HID_REQ_SET_REPORT,
            w_value,
            self.interface,
            buf,
            len(data),
            self.TIMEOUT_MS,
        )
        if rc < 0:
            raise TransportError(
                f"HID SET_REPORT (id=0x{report_id:02x}, len={len(data)}) failed: {self._err_str(rc)}"
            )

    def get_feature_report(self, report_id: int, cmd: int, length: int) -> bytes:
        if not self._handle:
            raise TransportError("Device is not open")
        w_value = (self.HID_REPORT_TYPE_FEATURE << 8) | report_id
        buf = (ctypes.c_ubyte * length)()
        buf[0] = report_id
        buf[1] = cmd
        rc = self._lib.libusb_control_transfer(
            self._handle,
            self.BM_REQ_DEV_TO_HOST,
            self.HID_REQ_GET_REPORT,
            w_value,
            self.interface,
            buf,
            length,
            self.TIMEOUT_MS,
        )
        if rc < 0:
            raise TransportError(
                f"HID GET_REPORT (id=0x{report_id:02x}, len={length}) failed: {self._err_str(rc)}"
            )
        return bytes(buf[:length])


# ---------------------------------------------------------------------------
# Windows backend (native hid.dll + setupapi.dll via ctypes)
# ---------------------------------------------------------------------------

class WinHidTransport(HidTransport):
    """Native Windows HID Feature Report transport (for testing on Windows)."""

    def __init__(self, vid: int = VENDOR_ID, pid: int = PRODUCT_ID):
        self.vid = vid
        self.pid = pid
        self._handle: Optional[int] = None
        self.bcd_device = 0x0710

    def open(self) -> None:
        from ctypes import wintypes

        setupapi = ctypes.windll.setupapi
        hid = ctypes.windll.hid
        kernel32 = ctypes.windll.kernel32

        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8),
            ]

        class SP_DEVICE_INTERFACE_DATA(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("InterfaceClassGuid", GUID),
                ("Flags", wintypes.DWORD),
                ("Reserved", ctypes.POINTER(ctypes.c_ulong)),
            ]

        class HIDD_ATTRIBUTES(ctypes.Structure):
            _fields_ = [
                ("Size", wintypes.ULONG),
                ("VendorID", wintypes.USHORT),
                ("ProductID", wintypes.USHORT),
                ("VersionNumber", wintypes.USHORT),
            ]

        class HIDP_CAPS(ctypes.Structure):
            _fields_ = [
                ("Usage", wintypes.USHORT),
                ("UsagePage", wintypes.USHORT),
                ("InputReportByteLength", wintypes.USHORT),
                ("OutputReportByteLength", wintypes.USHORT),
                ("FeatureReportByteLength", wintypes.USHORT),
                ("Reserved", wintypes.USHORT * 17),
                ("NumberLinkCollectionNodes", wintypes.USHORT),
                ("NumberInputButtonCaps", wintypes.USHORT),
                ("NumberInputValueCaps", wintypes.USHORT),
                ("NumberInputDataIndices", wintypes.USHORT),
                ("NumberOutputButtonCaps", wintypes.USHORT),
                ("NumberOutputValueCaps", wintypes.USHORT),
                ("NumberOutputDataIndices", wintypes.USHORT),
                ("NumberFeatureButtonCaps", wintypes.USHORT),
                ("NumberFeatureValueCaps", wintypes.USHORT),
                ("NumberFeatureDataIndices", wintypes.USHORT),
            ]

        hid.HidD_GetHidGuid.argtypes = [ctypes.POINTER(GUID)]
        setupapi.SetupDiGetClassDevsW.argtypes = [ctypes.POINTER(GUID), wintypes.LPCWSTR, wintypes.HWND, wintypes.DWORD]
        setupapi.SetupDiGetClassDevsW.restype = ctypes.c_void_p
        setupapi.SetupDiEnumDeviceInterfaces.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(GUID), wintypes.DWORD, ctypes.POINTER(SP_DEVICE_INTERFACE_DATA)]
        setupapi.SetupDiEnumDeviceInterfaces.restype = wintypes.BOOL
        setupapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [ctypes.c_void_p, ctypes.POINTER(SP_DEVICE_INTERFACE_DATA), ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        setupapi.SetupDiGetDeviceInterfaceDetailW.restype = wintypes.BOOL
        setupapi.SetupDiDestroyDeviceInfoList.argtypes = [ctypes.c_void_p]
        kernel32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
        kernel32.CreateFileW.restype = ctypes.c_void_p
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        hid.HidD_GetAttributes.argtypes = [ctypes.c_void_p, ctypes.POINTER(HIDD_ATTRIBUTES)]
        hid.HidD_GetAttributes.restype = wintypes.BOOL
        hid.HidD_GetPreparsedData.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        hid.HidD_GetPreparsedData.restype = wintypes.BOOL
        hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
        hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.POINTER(HIDP_CAPS)]
        hid.HidP_GetCaps.restype = ctypes.c_long
        hid.HidD_SetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG]
        hid.HidD_SetFeature.restype = wintypes.BOOL
        hid.HidD_GetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG]
        hid.HidD_GetFeature.restype = wintypes.BOOL

        self._hid = hid
        self._kernel32 = kernel32

        INVALID_HANDLE = ctypes.c_void_p(-1).value
        guid = GUID()
        hid.HidD_GetHidGuid(ctypes.byref(guid))
        hdev = setupapi.SetupDiGetClassDevsW(ctypes.byref(guid), None, None, 0x02 | 0x10)
        try:
            idx = 0
            while True:
                did = SP_DEVICE_INTERFACE_DATA()
                did.cbSize = ctypes.sizeof(did)
                if not setupapi.SetupDiEnumDeviceInterfaces(hdev, None, ctypes.byref(guid), idx, ctypes.byref(did)):
                    break
                idx += 1
                req = wintypes.DWORD(0)
                setupapi.SetupDiGetDeviceInterfaceDetailW(hdev, ctypes.byref(did), None, 0, ctypes.byref(req), None)
                buf = ctypes.create_string_buffer(req.value)
                cb = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6
                ctypes.memmove(buf, ctypes.byref(wintypes.DWORD(cb)), 4)
                if not setupapi.SetupDiGetDeviceInterfaceDetailW(hdev, ctypes.byref(did), buf, req.value, None, None):
                    continue
                path = ctypes.wstring_at(ctypes.addressof(buf) + 4)
                h = kernel32.CreateFileW(path, 0xC0000000, 0x03, None, 3, 0, None)
                if not h or h == INVALID_HANDLE:
                    h = kernel32.CreateFileW(path, 0, 0x03, None, 3, 0, None)
                if not h or h == INVALID_HANDLE:
                    continue
                attr = HIDD_ATTRIBUTES()
                attr.Size = ctypes.sizeof(attr)
                if hid.HidD_GetAttributes(h, ctypes.byref(attr)):
                    if attr.VendorID == self.vid and attr.ProductID == self.pid:
                        ppd = ctypes.c_void_p()
                        caps = HIDP_CAPS()
                        if hid.HidD_GetPreparsedData(h, ctypes.byref(ppd)):
                            hid.HidP_GetCaps(ppd, ctypes.byref(caps))
                            hid.HidD_FreePreparsedData(ppd)
                        if caps.UsagePage == HID_USAGE_PAGE and caps.Usage == HID_USAGE:
                            self._handle = h
                            self.bcd_device = int(attr.VersionNumber)
                            return
                kernel32.CloseHandle(h)
        finally:
            setupapi.SetupDiDestroyDeviceInfoList(hdev)

        raise DeviceNotFoundError(
            f"Redragon Cobra M711 ({self.vid:04x}:{self.pid:04x}, UsagePage 0x{HID_USAGE_PAGE:04x}) not found."
        )

    def close(self) -> None:
        if self._handle:
            self._kernel32.CloseHandle(self._handle)
            self._handle = None

    def send_feature_report(self, data: bytes) -> None:
        if not self._handle:
            raise TransportError("Device is not open")
        buf = (ctypes.c_ubyte * len(data))(*data)
        if not self._hid.HidD_SetFeature(self._handle, buf, len(data)):
            raise TransportError(f"HidD_SetFeature failed (Win32 error {self._kernel32.GetLastError()})")

    def get_feature_report(self, report_id: int, cmd: int, length: int) -> bytes:
        if not self._handle:
            raise TransportError("Device is not open")
        buf = (ctypes.c_ubyte * length)()
        buf[0] = report_id
        buf[1] = cmd
        if not self._hid.HidD_GetFeature(self._handle, buf, length):
            raise TransportError(f"HidD_GetFeature failed (Win32 error {self._kernel32.GetLastError()})")
        return bytes(buf)


def create_default_transport() -> HidTransport:
    """Select the appropriate native HID/USB transport for the current OS."""
    if sys.platform.startswith("win"):
        return WinHidTransport()
    if sys.platform.startswith("linux"):
        return LibusbTransport()
    raise TransportError(f"Unsupported platform: {sys.platform}")
