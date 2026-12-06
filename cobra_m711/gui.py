"""OpenLogi-inspired modern Qt6 (PySide6) GUI for Recompdragon (Redragon Cobra M711 v3)."""

from __future__ import annotations

import colorsys
import math
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .device import CobraM711
from .protocol import (
    DpiStage,
    LED_MODES,
    LedConfig,
    MouseState,
    ProfileState,
    format_hex_color,
    parse_hex_color,
    supported_dpi_values,
)

def _resolve_assets_dir() -> Path:
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        cand = Path(meipass) / "cobra_m711" / "assets"
        if cand.exists():
            return cand
    return Path(__file__).resolve().parent / "assets"


ASSETS_DIR = _resolve_assets_dir()
MOUSE_PNG = ASSETS_DIR / "cobra_m711.png"
LOGO_PNG = ASSETS_DIR / "logo.png"

CURATED_COLORS: Tuple[Tuple[str, str], ...] = (
    ("Redragon Red", "#e63946"),
    ("Crimson", "#ff1744"),
    ("Amber", "#ff9100"),
    ("Acid Lime", "#76ff03"),
    ("Emerald", "#00e676"),
    ("Cyber Cyan", "#00e5ff"),
    ("Cobalt", "#2979ff"),
    ("Ultraviolet", "#7c4dff"),
    ("Hot Pink", "#ff2e93"),
    ("Pure White", "#ffffff"),
)

MODE_META: Tuple[Tuple[str, str, str], ...] = (
    ("static", "Static", "Solid single color"),
    ("breathing", "Breathing", "Smooth pulse fade"),
    ("wave", "Wave", "Flowing RGB spectrum"),
    ("rainbow", "Rainbow", "Full cycle shift"),
    ("reactive", "Reactive", "Lights on click"),
    ("go_without_trace", "Trace", "Fading trail glow"),
    ("flash", "Flash", "Rhythmic strobe"),
    ("off", "LED Off", "Disable all lighting"),
)


THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "bg": "#0d0e12",
        "sidebar": "#13151b",
        "card": "#171a21",
        "elevated": "#1f232d",
        "hover": "#262b38",
        "border": "#262a35",
        "border_strong": "#353b4a",
        "text": "#f3f4f6",
        "muted": "#8c93a4",
        "subtle": "#5d6475",
        "accent": "#e63946",
        "accent_hover": "#f24c58",
        "accent_soft": "rgba(230, 57, 70, 0.16)",
        "ok": "#22c55e",
        "warn": "#f59e0b",
        "stage_bg": "#101217",
        "dot_grid": "#1e222c",
        "callout_bg": "#181c24",
        "callout_border": "#2d3342",
    },
    "light": {
        "bg": "#f3f4f7",
        "sidebar": "#ffffff",
        "card": "#ffffff",
        "elevated": "#eef0f5",
        "hover": "#e4e7ef",
        "border": "#dfe3ec",
        "border_strong": "#c8cedc",
        "text": "#111318",
        "muted": "#5c6475",
        "subtle": "#8a92a3",
        "accent": "#dc2626",
        "accent_hover": "#ef4444",
        "accent_soft": "rgba(220, 38, 38, 0.11)",
        "ok": "#16a34a",
        "warn": "#d97706",
        "stage_bg": "#f7f8fb",
        "dot_grid": "#e2e6ef",
        "callout_bg": "#ffffff",
        "callout_border": "#d5dbe7",
    },
}


def _build_qss(t: Dict[str, str]) -> str:
    return f"""
    QMainWindow, QWidget#Root {{
        background-color: {t['bg']};
        color: {t['text']};
        font-family: "Segoe UI", "Inter", "Cantarell", "Noto Sans", sans-serif;
        font-size: 13px;
    }}
    QFrame#Sidebar {{
        background-color: {t['sidebar']};
        border-right: 1px solid {t['border']};
    }}
    QFrame#InspectorOuter {{
        background-color: {t['bg']};
        border-left: 1px solid {t['border']};
    }}
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QWidget#ScrollContent {{
        background: transparent;
    }}
    QFrame#Card {{
        background-color: {t['card']};
        border: 1px solid {t['border']};
        border-radius: 12px;
    }}
    QFrame#DeviceCard {{
        background-color: {t['elevated']};
        border: 1px solid {t['border']};
        border-radius: 12px;
    }}
    QFrame#ActionFooter {{
        background-color: {t['sidebar']};
        border-top: 1px solid {t['border']};
    }}
    QLabel {{
        color: {t['text']};
        background: transparent;
    }}
    QLabel#Muted {{
        color: {t['muted']};
        font-size: 12px;
    }}
    QLabel#SectionKicker {{
        color: {t['muted']};
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.8px;
    }}
    QLabel#PageTitle {{
        font-size: 19px;
        font-weight: 700;
        color: {t['text']};
    }}
    QLabel#HeroDpi {{
        font-size: 34px;
        font-weight: 800;
        color: {t['text']};
    }}
    QLabel#PillBadge {{
        background-color: {t['elevated']};
        border: 1px solid {t['border']};
        border-radius: 9px;
        padding: 3px 9px;
        font-size: 11px;
        font-weight: 600;
        color: {t['text']};
    }}
    QLabel#AccentBadge {{
        background-color: {t['accent_soft']};
        border: 1px solid {t['accent']};
        border-radius: 9px;
        padding: 3px 9px;
        font-size: 11px;
        font-weight: 700;
        color: {t['accent']};
    }}
    QPushButton#NavBtn {{
        background-color: transparent;
        color: {t['muted']};
        border: 1px solid transparent;
        border-radius: 9px;
        text-align: left;
        padding: 10px 12px;
        font-size: 13px;
        font-weight: 600;
    }}
    QPushButton#NavBtn:hover {{
        background-color: {t['elevated']};
        color: {t['text']};
    }}
    QPushButton#NavBtn[active="true"] {{
        background-color: {t['elevated']};
        border: 1px solid {t['border_strong']};
        color: {t['text']};
    }}
    QPushButton#SegBtn {{
        background-color: {t['elevated']};
        color: {t['muted']};
        border: 1px solid {t['border']};
        border-radius: 8px;
        padding: 7px 10px;
        font-weight: 600;
        font-size: 12px;
    }}
    QPushButton#SegBtn:hover {{
        background-color: {t['hover']};
        color: {t['text']};
    }}
    QPushButton#SegBtn[active="true"] {{
        background-color: {t['accent']};
        border: 1px solid {t['accent']};
        color: #ffffff;
    }}
    QPushButton#ProfilePill {{
        background-color: transparent;
        color: {t['muted']};
        border: 1px solid transparent;
        border-radius: 13px;
        min-height: 26px;
        padding: 2px 13px;
        font-weight: 700;
        font-size: 12px;
    }}
    QPushButton#ProfilePill:hover {{
        background-color: {t['elevated']};
        color: {t['text']};
    }}
    QPushButton#ProfilePill[active="true"] {{
        background-color: {t['accent']};
        border: 1px solid {t['accent']};
        color: #ffffff;
    }}
    QFrame#ProfileDock {{
        background-color: {t['card']};
        border: 1px solid {t['border']};
        border-radius: 18px;
    }}
    QPushButton#StageBadge {{
        background-color: {t['elevated']};
        color: {t['muted']};
        border: 1px solid {t['border']};
        border-radius: 13px;
        font-weight: 700;
        font-size: 12px;
        min-width: 26px;
        max-width: 26px;
        min-height: 26px;
        max-height: 26px;
    }}
    QPushButton#StageBadge:hover {{
        border-color: {t['accent']};
        color: {t['text']};
    }}
    QPushButton#StageBadge[active="true"] {{
        background-color: {t['accent']};
        border-color: {t['accent']};
        color: #ffffff;
    }}
    QPushButton#ModeCard {{
        background-color: {t['elevated']};
        border: 1px solid {t['border']};
        border-radius: 10px;
        padding: 8px 10px;
        text-align: left;
        color: {t['text']};
        font-weight: 600;
        font-size: 12px;
    }}
    QPushButton#ModeCard:hover {{
        background-color: {t['hover']};
        border-color: {t['border_strong']};
    }}
    QPushButton#ModeCard[active="true"] {{
        background-color: {t['accent_soft']};
        border: 1px solid {t['accent']};
        color: {t['text']};
    }}
    QPushButton#PrimaryBtn {{
        background-color: {t['accent']};
        color: #ffffff;
        border: none;
        border-radius: 9px;
        padding: 9px 18px;
        font-weight: 700;
        font-size: 13px;
    }}
    QPushButton#PrimaryBtn:hover {{
        background-color: {t['accent_hover']};
    }}
    QPushButton#GhostBtn {{
        background-color: {t['elevated']};
        color: {t['text']};
        border: 1px solid {t['border']};
        border-radius: 9px;
        padding: 8px 13px;
        font-weight: 600;
        font-size: 12px;
    }}
    QPushButton#GhostBtn:hover {{
        background-color: {t['hover']};
        border-color: {t['border_strong']};
    }}
    QLineEdit {{
        background-color: {t['elevated']};
        color: {t['text']};
        border: 1px solid {t['border']};
        border-radius: 8px;
        padding: 6px 10px;
        font-family: "Consolas", "JetBrains Mono", monospace;
        font-weight: 600;
    }}
    QLineEdit:focus {{
        border-color: {t['accent']};
    }}
    QCheckBox {{
        color: {t['text']};
        spacing: 6px;
        font-size: 12px;
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid {t['border_strong']};
        background-color: {t['elevated']};
    }}
    QCheckBox::indicator:checked {{
        background-color: {t['accent']};
        border-color: {t['accent']};
    }}
    QSlider::groove:horizontal {{
        height: 5px;
        background: {t['elevated']};
        border-radius: 2px;
    }}
    QSlider::sub-page:horizontal {{
        background: {t['accent']};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        background: #ffffff;
        border: 2px solid {t['accent']};
        width: 14px;
        height: 14px;
        margin: -6px 0;
        border-radius: 8px;
    }}
    QSlider::handle:horizontal:hover {{
        width: 16px;
        height: 16px;
        margin: -7px 0;
        border-radius: 9px;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {t['border_strong']};
        border-radius: 4px;
        min-height: 28px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    """


def _import_pyside6():
    try:
        from PySide6 import QtCore, QtGui, QtWidgets
        return QtCore, QtGui, QtWidgets
    except ImportError as exc:
        raise ImportError(
            "PySide6 is required for the Recompdragon GUI. Install it with:\n"
            "  pip install PySide6"
        ) from exc


def _create_studio_window(initial_state: Optional[MouseState] = None):
    QtCore, QtGui, QtWidgets = _import_pyside6()
    from PySide6.QtCore import Qt, QPointF, QRectF, QTimer, Signal
    from PySide6.QtGui import (
        QColor,
        QFont,
        QIcon,
        QLinearGradient,
        QPainter,
        QPainterPath,
        QPen,
        QPixmap,
        QRadialGradient,
    )
    from PySide6.QtWidgets import (
        QCheckBox,
        QColorDialog,
        QFrame,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QSlider,
        QStackedWidget,
        QVBoxLayout,
        QWidget,
    )

    class MouseStageWidget(QWidget):
        """Interactive center stage showing the real Cobra M711 v3 with live RGB glow & callouts."""

        hotspot_clicked = Signal(int)  # 0 = Pointer/DPI, 1 = Lighting/RGB

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setMinimumSize(450, 480)
            self.setMouseTracking(True)
            self.theme_name = "dark"
            self.led = LedConfig(mode="wave", color=(230, 57, 70), brightness=2, speed=5)
            self.active_dpi_value = 2400
            self.active_stage_num = 4
            self.poll_rate = 1000
            self.sensor_name = "PAW3327"
            self._hovered_hotspot: Optional[int] = None
            self._dpi_callout_rect = QRectF()
            self._rgb_callout_rect = QRectF()
            self._t0 = time.monotonic()

            self._pixmap = QPixmap(str(MOUSE_PNG)) if MOUSE_PNG.exists() else QPixmap()

            self._timer = QTimer(self)
            self._timer.timeout.connect(self.update)
            self._timer.start(33)  # ~30 FPS smooth glow animation

        def set_theme(self, theme_name: str) -> None:
            self.theme_name = theme_name
            self.update()

        def set_preview(self, led: LedConfig, dpi_val: int, stage_num: int, poll_rate: int, sensor: str) -> None:
            self.led = led
            self.active_dpi_value = dpi_val
            self.active_stage_num = stage_num
            self.poll_rate = poll_rate
            self.sensor_name = sensor
            self.update()

        def _animated_glow_colors(self) -> Tuple[QColor, QColor, float]:
            """Compute primary glow color, secondary glow color, and intensity (0..1)."""
            mode = self.led.mode
            if mode == "off":
                return QColor(0, 0, 0, 0), QColor(0, 0, 0, 0), 0.0

            bright_scale = {1: 0.42, 2: 0.72, 3: 1.0}.get(self.led.brightness, 0.72)
            elapsed = time.monotonic() - self._t0
            # Speed 1..8 -> frequency factor
            freq = 0.22 + (self.led.speed - 1) * 0.14
            r, g, b = self.led.color
            base = QColor(r, g, b)

            if mode == "static":
                return base, base, bright_scale

            if mode == "breathing":
                wave = 0.20 + 0.80 * (0.5 + 0.5 * math.sin(elapsed * freq * math.pi * 2.0))
                return base, base, bright_scale * wave

            if mode in ("wave", "rainbow"):
                h1 = (elapsed * freq * 0.45) % 1.0
                h2 = (h1 + (0.28 if mode == "wave" else 0.12)) % 1.0
                r1, g1, b1 = [int(c * 255) for c in colorsys.hsv_to_rgb(h1, 0.92, 1.0)]
                r2, g2, b2 = [int(c * 255) for c in colorsys.hsv_to_rgb(h2, 0.92, 1.0)]
                return QColor(r1, g1, b1), QColor(r2, g2, b2), bright_scale * 0.95

            if mode == "flash":
                pulse = 1.0 if math.sin(elapsed * freq * math.pi * 3.0) > 0 else 0.15
                return base, base, bright_scale * pulse

            # reactive / go_without_trace
            phase = (elapsed * freq * 1.1) % 1.0
            pulse = max(0.25, math.exp(-((phase - 0.25) ** 2) / 0.03))
            return base, base, bright_scale * pulse

        def mouseMoveEvent(self, event) -> None:
            pos = event.position()
            prev = self._hovered_hotspot
            if self._dpi_callout_rect.contains(pos):
                self._hovered_hotspot = 0
                self.setCursor(Qt.PointingHandCursor)
            elif self._rgb_callout_rect.contains(pos):
                self._hovered_hotspot = 1
                self.setCursor(Qt.PointingHandCursor)
            else:
                self._hovered_hotspot = None
                self.setCursor(Qt.ArrowCursor)
            if prev != self._hovered_hotspot:
                self.update()

        def mousePressEvent(self, event) -> None:
            pos = event.position()
            if self._dpi_callout_rect.contains(pos):
                self.hotspot_clicked.emit(0)
            elif self._rgb_callout_rect.contains(pos):
                self.hotspot_clicked.emit(1)

        def paintEvent(self, _event) -> None:
            t = THEMES[self.theme_name]
            w, h = self.width(), self.height()
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setRenderHint(QPainter.SmoothPixmapTransform, True)

            # 1. Stage surface + subtle studio dot grid
            p.fillRect(0, 0, w, h, QColor(t["stage_bg"]))
            dot_color = QColor(t["dot_grid"])
            p.setPen(Qt.NoPen)
            p.setBrush(dot_color)
            step = 24
            for x in range(12, w, step):
                for y in range(12, h, step):
                    p.drawEllipse(QPointF(x, y), 1.1, 1.1)

            cx, cy = w * 0.5, h * 0.50

            # 2. Live animated RGB underglow halo behind the mouse (smooth zero-clip bloom)
            c1, c2, intensity = self._animated_glow_colors()
            if intensity > 0.01:
                r1 = min(w, h) * 0.44
                g1 = QRadialGradient(cx, cy - 18, r1)
                col_a = QColor(c1)
                col_a.setAlpha(int(115 * intensity))
                col_b = QColor(c1)
                col_b.setAlpha(int(42 * intensity))
                col_c = QColor(c1)
                col_c.setAlpha(0)
                g1.setColorAt(0.0, col_a)
                g1.setColorAt(0.45, col_b)
                g1.setColorAt(0.82, QColor(c1.red(), c1.green(), c1.blue(), int(8 * intensity)))
                g1.setColorAt(1.0, col_c)
                p.setBrush(g1)
                p.drawEllipse(QPointF(cx, cy - 18), r1, r1)

                # Lower/rim lobe (simulates the Cobra bottom RGB light bar with zero edge clip)
                r2 = min(w, h) * 0.34
                g2 = QRadialGradient(cx, cy + 78, r2)
                l1 = QColor(c2)
                l1.setAlpha(int(130 * intensity))
                l2 = QColor(c2)
                l2.setAlpha(int(36 * intensity))
                l3 = QColor(c2)
                l3.setAlpha(0)
                g2.setColorAt(0.0, l1)
                g2.setColorAt(0.48, l2)
                g2.setColorAt(0.84, QColor(c2.red(), c2.green(), c2.blue(), int(6 * intensity)))
                g2.setColorAt(1.0, l3)
                p.setBrush(g2)
                p.drawEllipse(QPointF(cx, cy + 78), r2, r2)
            else:
                # Subtle matte studio shadow when LEDs are off
                r_sh = 170.0
                sh = QRadialGradient(cx, cy + 12, r_sh)
                sh.setColorAt(0.0, QColor(0, 0, 0, 85 if self.theme_name == "dark" else 30))
                sh.setColorAt(1.0, QColor(0, 0, 0, 0))
                p.setBrush(sh)
                p.drawEllipse(QPointF(cx, cy + 12), r_sh, r_sh)

            # 3. Draw real Cobra M711 v3 product render
            target_h = min(int(h * 0.66), 340)
            if not self._pixmap.isNull():
                scaled = self._pixmap.scaledToHeight(target_h, Qt.SmoothTransformation)
                mx = int(cx - scaled.width() / 2)
                my = int(cy - scaled.height() / 2)
                p.drawPixmap(mx, my, scaled)
                mouse_rect = QRectF(mx, my, scaled.width(), scaled.height())
            else:
                mouse_rect = QRectF(cx - 95, cy - 150, 190, 300)
                p.setBrush(QColor(t["elevated"]))
                p.setPen(QPen(QColor(t["border_strong"]), 1.5))
                p.drawRoundedRect(mouse_rect, 85, 85)

            # 4. OpenLogi-style interactive callouts with leader lines
            pin_dpi = QPointF(mouse_rect.left() + mouse_rect.width() * 0.50, mouse_rect.top() + mouse_rect.height() * 0.42)
            pin_rgb = QPointF(mouse_rect.left() + mouse_rect.width() * 0.50, mouse_rect.top() + mouse_rect.height() * 0.76)

            card_w, card_h = 132, 48
            # Left callout (DPI)
            lx = max(14.0, min(mouse_rect.left() - card_w - 22.0, 26.0))
            ly = max(56.0, pin_dpi.y() - card_h * 0.5 - 38.0)
            self._dpi_callout_rect = QRectF(lx, ly, card_w, card_h)
            self._draw_callout(
                p,
                t,
                self._dpi_callout_rect,
                pin_dpi,
                title="DPI BUTTONS",
                subtitle=f"{self.active_dpi_value} DPI · S{self.active_stage_num}",
                dot_color=QColor(t["accent"]),
                hovered=(self._hovered_hotspot == 0),
                from_left=True,
            )

            # Right callout (RGB)
            rx = min(w - card_w - 14.0, max(mouse_rect.right() + 22.0, w - card_w - 26.0))
            ry = min(h - card_h - 24.0, pin_rgb.y() - card_h * 0.5 + 18.0)
            self._rgb_callout_rect = QRectF(rx, ry, card_w, card_h)
            rgb_dot = c1 if intensity > 0.01 else QColor(t["subtle"])
            mode_label = self.led.mode.replace("_", " ").title()
            bright_txt = {1: "Low", 2: "Med", 3: "High"}.get(self.led.brightness, "Med")
            sub_rgb = "Off" if self.led.mode == "off" else f"{mode_label} · {bright_txt}"
            self._draw_callout(
                p,
                t,
                self._rgb_callout_rect,
                pin_rgb,
                title="RGB LIGHTING",
                subtitle=sub_rgb,
                dot_color=rgb_dot,
                hovered=(self._hovered_hotspot == 1),
                from_left=False,
            )

            # 5. Top subtle hardware pill (Sensor + Polling Rate)
            pill_text = f"{self.sensor_name}  ·  {self.poll_rate} Hz"
            font_pill = QFont("Segoe UI", 9, QFont.DemiBold)
            p.setFont(font_pill)
            fm = p.fontMetrics()
            pw = fm.horizontalAdvance(pill_text) + 26
            ph = 26
            pill_rect = QRectF(cx - pw / 2, 16, pw, ph)
            p.setBrush(QColor(t["callout_bg"]))
            p.setPen(QPen(QColor(t["callout_border"]), 1.0))
            p.drawRoundedRect(pill_rect, 13, 13)
            p.setPen(QColor(t["muted"]))
            p.drawText(pill_rect, Qt.AlignCenter, pill_text)

            p.end()

        def _draw_callout(
            self,
            p: QPainter,
            t: Dict[str, str],
            rect: QRectF,
            pin: QPointF,
            *,
            title: str,
            subtitle: str,
            dot_color: QColor,
            hovered: bool,
            from_left: bool,
        ) -> None:
            # Leader line from card edge to mouse hotspot pin
            anchor = QPointF(rect.right() if from_left else rect.left(), rect.center().y())
            mid_x = (anchor.x() + pin.x()) * 0.5
            path = QPainterPath(anchor)
            path.lineTo(mid_x, anchor.y())
            path.lineTo(pin)

            line_col = QColor(t["accent"]) if hovered else QColor(t["border_strong"])
            p.setPen(QPen(line_col, 1.5 if hovered else 1.2))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

            # Hotspot pin ring on mouse
            p.setBrush(QColor(t["callout_bg"]))
            p.setPen(QPen(dot_color, 2.0))
            p.drawEllipse(pin, 5.0 if hovered else 4.2, 5.0 if hovered else 4.2)

            # Callout card
            p.setBrush(QColor(t["hover"] if hovered else t["callout_bg"]))
            p.setPen(QPen(QColor(t["accent"]) if hovered else QColor(t["callout_border"]), 1.2))
            p.drawRoundedRect(rect, 10, 10)

            # Colored status dot
            p.setPen(Qt.NoPen)
            p.setBrush(dot_color)
            p.drawEllipse(QPointF(rect.left() + 13, rect.top() + 16), 3.6, 3.6)

            # Title
            f_title = QFont("Segoe UI", 8, QFont.Bold)
            p.setFont(f_title)
            p.setPen(QColor(t["muted"]))
            p.drawText(QRectF(rect.left() + 23, rect.top() + 7, rect.width() - 28, 16), Qt.AlignVCenter | Qt.AlignLeft, title)

            # Subtitle
            f_sub = QFont("Segoe UI", 9, QFont.DemiBold)
            p.setFont(f_sub)
            p.setPen(QColor(t["text"]))
            p.drawText(QRectF(rect.left() + 12, rect.top() + 23, rect.width() - 20, 18), Qt.AlignVCenter | Qt.AlignLeft, subtitle)

    class RecompdragonWindow(QMainWindow):
        def __init__(self, preloaded_state: Optional[MouseState] = None):
            super().__init__()
            self.setWindowTitle("Recompdragon — Redragon Cobra M711 v3")
            if LOGO_PNG.exists():
                self.setWindowIcon(QIcon(str(LOGO_PNG)))
            self.resize(1180, 710)
            self.setMinimumSize(1080, 640)

            self.theme_name = "dark"
            self.state: Optional[MouseState] = preloaded_state
            self.dpi_values: List[int] = supported_dpi_values("PAW3327")
            self.current_profile_idx: int = 0  # 0..4
            self.dirty = False
            self._updating_ui = False

            # Working copy of currently edited profile
            self._edit_poll_rate = 1000
            self._edit_active_stage = 0
            self._edit_stages: List[DpiStage] = [
                DpiStage(True, 500, 500),
                DpiStage(True, 1000, 1000),
                DpiStage(True, 1500, 1500),
                DpiStage(True, 2400, 2400),
                DpiStage(True, 3000, 3000),
            ]
            self._edit_led = LedConfig(mode="wave", color=(230, 57, 70), brightness=2, speed=5)

            self._build_ui()
            self._apply_theme()

            if self.state is not None:
                self._populate_from_state(self.state)
            else:
                QTimer.singleShot(80, self.refresh_from_mouse)

        def _build_ui(self) -> None:
            root = QWidget()
            root.setObjectName("Root")
            self.setCentralWidget(root)
            main_row = QHBoxLayout(root)
            main_row.setContentsMargins(0, 0, 0, 0)
            main_row.setSpacing(0)

            # ================= 1. LEFT SIDEBAR =================
            sidebar = QFrame()
            sidebar.setObjectName("Sidebar")
            sidebar.setFixedWidth(238)
            sb_lay = QVBoxLayout(sidebar)
            sb_lay.setContentsMargins(16, 18, 16, 16)
            sb_lay.setSpacing(14)

            # Brand header with real Recompdragon logo
            brand_row = QHBoxLayout()
            brand_row.setSpacing(10)
            brand_logo = QLabel()
            if LOGO_PNG.exists():
                brand_logo.setPixmap(
                    QPixmap(str(LOGO_PNG)).scaled(28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
            else:
                brand_logo.setText("●")
                brand_logo.setStyleSheet("color: #e63946; font-size: 16px;")
            brand_txt = QLabel("RECOMPDRAGON")
            brand_txt.setStyleSheet("font-size: 14px; font-weight: 800; letter-spacing: 1.0px;")
            brand_row.addWidget(brand_logo)
            brand_row.addWidget(brand_txt)
            brand_row.addStretch()
            sb_lay.addLayout(brand_row)

            # Connected Device Card (OpenLogi style)
            dev_card = QFrame()
            dev_card.setObjectName("DeviceCard")
            dc_lay = QVBoxLayout(dev_card)
            dc_lay.setContentsMargins(12, 12, 12, 12)
            dc_lay.setSpacing(6)

            conn_row = QHBoxLayout()
            self.conn_dot = QLabel("●")
            self.conn_dot.setStyleSheet("color: #22c55e; font-size: 10px;")
            self.conn_label = QLabel("Connected")
            self.conn_label.setObjectName("Muted")
            conn_row.addWidget(self.conn_dot)
            conn_row.addWidget(self.conn_label)
            conn_row.addStretch()
            dc_lay.addLayout(conn_row)

            self.dev_name_lbl = QLabel("Redragon Cobra M711 v3")
            self.dev_name_lbl.setStyleSheet("font-weight: 700; font-size: 13px;")
            dc_lay.addWidget(self.dev_name_lbl)

            self.dev_sub_lbl = QLabel("USB Wired · PAW3327 · 0x0710")
            self.dev_sub_lbl.setObjectName("Muted")
            dc_lay.addWidget(self.dev_sub_lbl)

            metrics_row = QHBoxLayout()
            metrics_row.setSpacing(6)
            self.dev_dpi_pill = QLabel("2400 DPI")
            self.dev_dpi_pill.setObjectName("AccentBadge")
            self.dev_poll_pill = QLabel("1000 Hz")
            self.dev_poll_pill.setObjectName("PillBadge")
            metrics_row.addWidget(self.dev_dpi_pill)
            metrics_row.addWidget(self.dev_poll_pill)
            metrics_row.addStretch()
            dc_lay.addLayout(metrics_row)
            sb_lay.addWidget(dev_card)

            # Navigation section
            nav_kicker = QLabel("CONFIGURE")
            nav_kicker.setObjectName("SectionKicker")
            sb_lay.addWidget(nav_kicker)

            self.nav_buttons: List[QPushButton] = []
            nav_items = [
                ("◎   Pointer && DPI", 0),
                ("✦   Lighting && RGB", 1),
                ("▤   Onboard Profiles", 2),
            ]
            for label, idx in nav_items:
                btn = QPushButton(label)
                btn.setObjectName("NavBtn")
                btn.setCursor(Qt.PointingHandCursor)
                btn.clicked.connect(lambda _checked=False, i=idx: self._switch_tab(i))
                sb_lay.addWidget(btn)
                self.nav_buttons.append(btn)

            sb_lay.addStretch()

            # Sidebar footer controls
            self.theme_btn = QPushButton("☀  Light Mode")
            self.theme_btn.setObjectName("GhostBtn")
            self.theme_btn.setCursor(Qt.PointingHandCursor)
            self.theme_btn.clicked.connect(self._toggle_theme)
            sb_lay.addWidget(self.theme_btn)

            refresh_btn = QPushButton("↻  Reload from Mouse")
            refresh_btn.setObjectName("GhostBtn")
            refresh_btn.setCursor(Qt.PointingHandCursor)
            refresh_btn.clicked.connect(self.refresh_from_mouse)
            sb_lay.addWidget(refresh_btn)

            main_row.addWidget(sidebar)

            # ================= 2. CENTER INTERACTIVE MOUSE STAGE =================
            center_wrap = QWidget()
            center_lay = QVBoxLayout(center_wrap)
            center_lay.setContentsMargins(0, 0, 0, 16)
            center_lay.setSpacing(8)

            self.stage = MouseStageWidget()
            self.stage.hotspot_clicked.connect(self._switch_tab)
            center_lay.addWidget(self.stage, stretch=1)

            # Profile switcher pills inside floating rounded dock beneath the mouse
            prof_bar = QHBoxLayout()
            prof_bar.addStretch()
            prof_dock = QFrame()
            prof_dock.setObjectName("ProfileDock")
            dock_lay = QHBoxLayout(prof_dock)
            dock_lay.setContentsMargins(6, 4, 6, 4)
            dock_lay.setSpacing(4)
            self.profile_pills: List[QPushButton] = []
            for p_idx in range(5):
                pill = QPushButton(f"P{p_idx + 1}")
                pill.setObjectName("ProfilePill")
                pill.setCursor(Qt.PointingHandCursor)
                pill.clicked.connect(lambda _c=False, idx=p_idx: self._select_profile(idx))
                dock_lay.addWidget(pill)
                self.profile_pills.append(pill)
            prof_bar.addWidget(prof_dock)
            prof_bar.addStretch()
            center_lay.addLayout(prof_bar)

            main_row.addWidget(center_wrap, stretch=1)

            # ================= 3. RIGHT INSPECTOR PANEL =================
            inspector_outer = QFrame()
            inspector_outer.setObjectName("InspectorOuter")
            inspector_outer.setFixedWidth(460)
            insp_lay = QVBoxLayout(inspector_outer)
            insp_lay.setContentsMargins(0, 0, 0, 0)
            insp_lay.setSpacing(0)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll_content = QWidget()
            scroll_content.setObjectName("ScrollContent")
            sc_lay = QVBoxLayout(scroll_content)
            sc_lay.setContentsMargins(18, 18, 18, 18)
            sc_lay.setSpacing(12)

            self.stack = QStackedWidget()
            self.stack.addWidget(self._build_pointer_tab())
            self.stack.addWidget(self._build_lighting_tab())
            self.stack.addWidget(self._build_profiles_tab())
            sc_lay.addWidget(self.stack)
            sc_lay.addStretch()

            scroll.setWidget(scroll_content)
            insp_lay.addWidget(scroll, stretch=1)

            # Sticky bottom action bar
            footer = QFrame()
            footer.setObjectName("ActionFooter")
            ft_lay = QHBoxLayout(footer)
            ft_lay.setContentsMargins(18, 12, 18, 12)
            ft_lay.setSpacing(10)

            self.status_lbl = QLabel("Ready")
            self.status_lbl.setObjectName("Muted")
            ft_lay.addWidget(self.status_lbl, stretch=1)

            self.revert_btn = QPushButton("Revert")
            self.revert_btn.setObjectName("GhostBtn")
            self.revert_btn.setCursor(Qt.PointingHandCursor)
            self.revert_btn.clicked.connect(self._revert_current_profile)
            ft_lay.addWidget(self.revert_btn)

            self.apply_btn = QPushButton("Apply to Mouse")
            self.apply_btn.setObjectName("PrimaryBtn")
            self.apply_btn.setCursor(Qt.PointingHandCursor)
            self.apply_btn.clicked.connect(self.apply_to_mouse)
            ft_lay.addWidget(self.apply_btn)

            insp_lay.addWidget(footer)
            main_row.addWidget(inspector_outer)

            self._switch_tab(0)

        # ---------------- Tab 0: Pointer & DPI ----------------

        def _build_pointer_tab(self) -> QWidget:
            w = QWidget()
            lay = QVBoxLayout(w)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(14)

            title = QLabel("Pointer & DPI")
            title.setObjectName("PageTitle")
            sub = QLabel("Configure PAW3327 sensor stages (200–12400 DPI) and USB polling rate.")
            sub.setObjectName("Muted")
            sub.setWordWrap(True)
            lay.addWidget(title)
            lay.addWidget(sub)

            # Hero DPI Card
            hero = QFrame()
            hero.setObjectName("Card")
            h_lay = QHBoxLayout(hero)
            h_lay.setContentsMargins(16, 14, 16, 14)

            left_col = QVBoxLayout()
            left_col.setSpacing(2)
            kicker = QLabel("ACTIVE SENSITIVITY")
            kicker.setObjectName("SectionKicker")
            self.hero_dpi_lbl = QLabel("2400")
            self.hero_dpi_lbl.setObjectName("HeroDpi")
            left_col.addWidget(kicker)
            left_col.addWidget(self.hero_dpi_lbl)
            h_lay.addLayout(left_col)
            h_lay.addStretch()

            right_col = QVBoxLayout()
            right_col.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            right_col.setSpacing(6)
            self.hero_stage_badge = QLabel("Stage 4 Active")
            self.hero_stage_badge.setObjectName("AccentBadge")
            self.link_xy_cb = QCheckBox("Link X / Y axes")
            self.link_xy_cb.setChecked(True)
            self.link_xy_cb.toggled.connect(self._on_link_xy_toggled)
            right_col.addWidget(self.hero_stage_badge, alignment=Qt.AlignRight)
            right_col.addWidget(self.link_xy_cb, alignment=Qt.AlignRight)
            h_lay.addLayout(right_col)
            lay.addWidget(hero)

            # Polling Rate Card
            poll_card = QFrame()
            poll_card.setObjectName("Card")
            p_lay = QVBoxLayout(poll_card)
            p_lay.setContentsMargins(16, 14, 16, 14)
            p_lay.setSpacing(10)

            p_hdr = QHBoxLayout()
            p_kicker = QLabel("USB POLLING RATE")
            p_kicker.setObjectName("SectionKicker")
            p_hint = QLabel("Report interval")
            p_hint.setObjectName("Muted")
            p_hdr.addWidget(p_kicker)
            p_hdr.addStretch()
            p_hdr.addWidget(p_hint)
            p_lay.addLayout(p_hdr)

            seg_row = QHBoxLayout()
            seg_row.setSpacing(8)
            self.poll_buttons: Dict[int, QPushButton] = {}
            for hz in (125, 250, 500, 1000):
                btn = QPushButton(f"{hz} Hz")
                btn.setObjectName("SegBtn")
                btn.setCursor(Qt.PointingHandCursor)
                btn.clicked.connect(lambda _c=False, v=hz: self._set_edit_poll(v))
                seg_row.addWidget(btn)
                self.poll_buttons[hz] = btn
            p_lay.addLayout(seg_row)
            lay.addWidget(poll_card)

            # DPI Stages Card
            dpi_card = QFrame()
            dpi_card.setObjectName("Card")
            d_lay = QVBoxLayout(dpi_card)
            d_lay.setContentsMargins(16, 14, 16, 14)
            d_lay.setSpacing(10)

            d_hdr = QHBoxLayout()
            d_kicker = QLabel("DPI STAGES")
            d_kicker.setObjectName("SectionKicker")
            d_hint = QLabel("Click number to set active")
            d_hint.setObjectName("Muted")
            d_hdr.addWidget(d_kicker)
            d_hdr.addStretch()
            d_hdr.addWidget(d_hint)
            d_lay.addLayout(d_hdr)

            self.stage_badges: List[QPushButton] = []
            self.stage_checks: List[QCheckBox] = []
            self.stage_sliders_x: List[QSlider] = []
            self.stage_sliders_y: List[QSlider] = []
            self.stage_y_rows: List[QWidget] = []
            self.stage_val_labels: List[QLabel] = []
            self.stage_y_labels: List[QLabel] = []

            for i in range(5):
                block = QVBoxLayout()
                block.setSpacing(4)

                row = QHBoxLayout()
                row.setSpacing(8)

                badge = QPushButton(str(i + 1))
                badge.setObjectName("StageBadge")
                badge.setCursor(Qt.PointingHandCursor)
                badge.clicked.connect(lambda _c=False, idx=i: self._set_edit_active_stage(idx))
                row.addWidget(badge)
                self.stage_badges.append(badge)

                chk = QCheckBox()
                chk.setChecked(True)
                chk.setToolTip(f"Enable/Disable DPI Stage {i + 1}")
                chk.toggled.connect(lambda checked, idx=i: self._on_stage_enabled(idx, checked))
                row.addWidget(chk)
                self.stage_checks.append(chk)

                sx = QSlider(Qt.Horizontal)
                sx.setRange(0, len(self.dpi_values) - 1)
                sx.valueChanged.connect(lambda val, idx=i: self._on_stage_x_changed(idx, val))
                row.addWidget(sx, stretch=1)
                self.stage_sliders_x.append(sx)

                val_lbl = QLabel("1000")
                val_lbl.setFixedWidth(48)
                val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                val_lbl.setStyleSheet("font-family: Consolas, monospace; font-weight: 700;")
                row.addWidget(val_lbl)
                self.stage_val_labels.append(val_lbl)

                block.addLayout(row)

                # Optional independent Y-axis row (hidden when X/Y linked)
                y_wrap = QWidget()
                y_lay = QHBoxLayout(y_wrap)
                y_lay.setContentsMargins(36, 0, 0, 4)
                y_lay.setSpacing(8)
                y_tag = QLabel("Y:")
                y_tag.setObjectName("Muted")
                sy = QSlider(Qt.Horizontal)
                sy.setRange(0, len(self.dpi_values) - 1)
                sy.valueChanged.connect(lambda val, idx=i: self._on_stage_y_changed(idx, val))
                y_val = QLabel("1000")
                y_val.setFixedWidth(48)
                y_val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                y_val.setStyleSheet("font-family: Consolas, monospace; font-size: 11px;")
                y_lay.addWidget(y_tag)
                y_lay.addWidget(sy, stretch=1)
                y_lay.addWidget(y_val)
                y_wrap.setVisible(False)
                block.addWidget(y_wrap)

                self.stage_sliders_y.append(sy)
                self.stage_y_rows.append(y_wrap)
                self.stage_y_labels.append(y_val)

                d_lay.addLayout(block)

            lay.addWidget(dpi_card)
            lay.addStretch()
            return w

        # ---------------- Tab 1: Lighting & RGB ----------------

        def _build_lighting_tab(self) -> QWidget:
            w = QWidget()
            lay = QVBoxLayout(w)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(14)

            title = QLabel("Lighting & RGB")
            title.setObjectName("PageTitle")
            sub = QLabel("Choose onboard lighting effects, custom color, brightness, and animation speed.")
            sub.setObjectName("Muted")
            sub.setWordWrap(True)
            lay.addWidget(title)
            lay.addWidget(sub)

            # Effect Mode 2x4 Grid Card
            mode_card = QFrame()
            mode_card.setObjectName("Card")
            m_lay = QVBoxLayout(mode_card)
            m_lay.setContentsMargins(16, 14, 16, 14)
            m_lay.setSpacing(10)

            m_kicker = QLabel("EFFECT MODE")
            m_kicker.setObjectName("SectionKicker")
            m_lay.addWidget(m_kicker)

            grid = QGridLayout()
            grid.setSpacing(8)
            self.mode_buttons: Dict[str, QPushButton] = {}
            for i, (key, name, desc) in enumerate(MODE_META):
                btn = QPushButton(f"{name}\n{desc}")
                btn.setObjectName("ModeCard")
                btn.setCursor(Qt.PointingHandCursor)
                btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
                btn.clicked.connect(lambda _c=False, k=key: self._set_edit_mode(k))
                grid.addWidget(btn, i // 2, i % 2)
                self.mode_buttons[key] = btn
            m_lay.addLayout(grid)
            lay.addWidget(mode_card)

            # Color Card
            self.color_card = QFrame()
            self.color_card.setObjectName("Card")
            c_lay = QVBoxLayout(self.color_card)
            c_lay.setContentsMargins(16, 14, 16, 14)
            c_lay.setSpacing(10)

            c_hdr = QHBoxLayout()
            c_kicker = QLabel("COLOR")
            c_kicker.setObjectName("SectionKicker")
            self.color_note_lbl = QLabel("Custom RGB")
            self.color_note_lbl.setObjectName("Muted")
            c_hdr.addWidget(c_kicker)
            c_hdr.addStretch()
            c_hdr.addWidget(self.color_note_lbl)
            c_lay.addLayout(c_hdr)

            # Curated circular swatches (2 rows x 5 or clean compact single row)
            sw_row = QHBoxLayout()
            sw_row.setSpacing(8)
            self.swatch_buttons: List[Tuple[str, QPushButton]] = []
            for label, hex_c in CURATED_COLORS:
                sw = QPushButton()
                sw.setFixedSize(26, 26)
                sw.setToolTip(f"{label} ({hex_c})")
                sw.setCursor(Qt.PointingHandCursor)
                sw.clicked.connect(lambda _c=False, hx=hex_c: self._set_edit_color_hex(hx))
                sw_row.addWidget(sw)
                self.swatch_buttons.append((hex_c, sw))
            sw_row.addStretch()
            c_lay.addLayout(sw_row)

            # Hex input + native color picker
            hex_row = QHBoxLayout()
            hex_row.setSpacing(8)
            self.color_chip = QFrame()
            self.color_chip.setFixedSize(32, 32)
            self.hex_input = QLineEdit("#e63946")
            self.hex_input.setMaxLength(7)
            self.hex_input.editingFinished.connect(self._on_hex_edited)
            pick_btn = QPushButton("Color Picker…")
            pick_btn.setObjectName("GhostBtn")
            pick_btn.setCursor(Qt.PointingHandCursor)
            pick_btn.clicked.connect(self._open_color_dialog)
            hex_row.addWidget(self.color_chip)
            hex_row.addWidget(self.hex_input, stretch=1)
            hex_row.addWidget(pick_btn)
            c_lay.addLayout(hex_row)
            lay.addWidget(self.color_card)

            # Brightness & Speed Card
            bs_card = QFrame()
            bs_card.setObjectName("Card")
            bs_lay = QVBoxLayout(bs_card)
            bs_lay.setContentsMargins(16, 14, 16, 14)
            bs_lay.setSpacing(12)

            b_kicker = QLabel("BRIGHTNESS")
            b_kicker.setObjectName("SectionKicker")
            bs_lay.addWidget(b_kicker)

            b_row = QHBoxLayout()
            b_row.setSpacing(8)
            self.bright_buttons: Dict[int, QPushButton] = {}
            for val, txt in ((1, "Low"), (2, "Medium"), (3, "High")):
                btn = QPushButton(txt)
                btn.setObjectName("SegBtn")
                btn.setCursor(Qt.PointingHandCursor)
                btn.clicked.connect(lambda _c=False, v=val: self._set_edit_brightness(v))
                b_row.addWidget(btn)
                self.bright_buttons[val] = btn
            bs_lay.addLayout(b_row)

            s_hdr = QHBoxLayout()
            s_kicker = QLabel("ANIMATION SPEED")
            s_kicker.setObjectName("SectionKicker")
            self.speed_val_badge = QLabel("5 / 8")
            self.speed_val_badge.setObjectName("PillBadge")
            s_hdr.addWidget(s_kicker)
            s_hdr.addStretch()
            s_hdr.addWidget(self.speed_val_badge)
            bs_lay.addLayout(s_hdr)

            s_row = QHBoxLayout()
            s_slow = QLabel("Slow")
            s_slow.setObjectName("Muted")
            self.speed_slider = QSlider(Qt.Horizontal)
            self.speed_slider.setRange(1, 8)
            self.speed_slider.setValue(5)
            self.speed_slider.valueChanged.connect(self._on_speed_changed)
            s_fast = QLabel("Fast")
            s_fast.setObjectName("Muted")
            s_row.addWidget(s_slow)
            s_row.addWidget(self.speed_slider, stretch=1)
            s_row.addWidget(s_fast)
            bs_lay.addLayout(s_row)

            lay.addWidget(bs_card)
            return w

        # ---------------- Tab 2: Profiles ----------------

        def _build_profiles_tab(self) -> QWidget:
            w = QWidget()
            lay = QVBoxLayout(w)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(12)

            title = QLabel("Onboard Profiles")
            title.setObjectName("PageTitle")
            sub = QLabel("All 5 profiles are stored directly in the mouse's internal flash memory.")
            sub.setObjectName("Muted")
            sub.setWordWrap(True)
            lay.addWidget(title)
            lay.addWidget(sub)

            self.profile_card_summaries: List[QLabel] = []
            self.profile_card_badges: List[QLabel] = []
            for p_idx in range(5):
                card = QFrame()
                card.setObjectName("Card")
                c_lay = QHBoxLayout(card)
                c_lay.setContentsMargins(14, 12, 14, 12)
                c_lay.setSpacing(10)

                info_col = QVBoxLayout()
                info_col.setSpacing(3)
                top_r = QHBoxLayout()
                p_lbl = QLabel(f"Profile {p_idx + 1}")
                p_lbl.setStyleSheet("font-weight: 700; font-size: 13px;")
                badge = QLabel("ACTIVE")
                badge.setObjectName("AccentBadge")
                badge.setVisible(p_idx == 0)
                top_r.addWidget(p_lbl)
                top_r.addWidget(badge)
                top_r.addStretch()
                info_col.addLayout(top_r)

                summ = QLabel("1000 Hz · 2400 DPI · Wave")
                summ.setObjectName("Muted")
                info_col.addWidget(summ)
                c_lay.addLayout(info_col, stretch=1)

                edit_btn = QPushButton("Edit")
                edit_btn.setObjectName("GhostBtn")
                edit_btn.setCursor(Qt.PointingHandCursor)
                edit_btn.clicked.connect(lambda _c=False, idx=p_idx: self._open_profile_for_edit(idx))
                c_lay.addWidget(edit_btn)

                act_btn = QPushButton("Activate")
                act_btn.setObjectName("SegBtn")
                act_btn.setCursor(Qt.PointingHandCursor)
                act_btn.clicked.connect(lambda _c=False, idx=p_idx: self._activate_profile_now(idx))
                c_lay.addWidget(act_btn)

                lay.addWidget(card)
                self.profile_card_summaries.append(summ)
                self.profile_card_badges.append(badge)

            lay.addStretch()
            return w

        # ---------------- State & UI Synchronization ----------------

        def _apply_theme(self) -> None:
            t = THEMES[self.theme_name]
            self.setStyleSheet(_build_qss(t))
            self.stage.set_theme(self.theme_name)
            self.theme_btn.setText("☀  Light Mode" if self.theme_name == "dark" else "☾  Dark Mode")
            self._refresh_swatches()

        def _toggle_theme(self) -> None:
            self.theme_name = "light" if self.theme_name == "dark" else "dark"
            self._apply_theme()

        def _switch_tab(self, idx: int) -> None:
            self.stack.setCurrentIndex(idx)
            for i, btn in enumerate(self.nav_buttons):
                btn.setProperty("active", i == idx)
                btn.style().unpolish(btn)
                btn.style().polish(btn)

        def _mark_dirty(self, is_dirty: bool = True) -> None:
            self.dirty = is_dirty
            if is_dirty:
                self.status_lbl.setText(f"Unsaved changes on Profile {self.current_profile_idx + 1}")
            else:
                self.status_lbl.setText(f"Synced with mouse (Profile {self.current_profile_idx + 1})")

        def _sync_widgets_from_edit_state(self) -> None:
            self._updating_ui = True
            try:
                # Profile pills
                for i, pill in enumerate(self.profile_pills):
                    pill.setProperty("active", i == self.current_profile_idx)
                    pill.style().unpolish(pill)
                    pill.style().polish(pill)

                # Polling buttons
                for hz, btn in self.poll_buttons.items():
                    btn.setProperty("active", hz == self._edit_poll_rate)
                    btn.style().unpolish(btn)
                    btn.style().polish(btn)

                # X/Y link check
                any_split = any(st.dpi_x != st.dpi_y for st in self._edit_stages)
                self.link_xy_cb.setChecked(not any_split)

                # DPI stages
                for i, st in enumerate(self._edit_stages):
                    badge = self.stage_badges[i]
                    badge.setProperty("active", i == self._edit_active_stage)
                    badge.style().unpolish(badge)
                    badge.style().polish(badge)

                    self.stage_checks[i].setChecked(st.enabled)
                    ix = min(range(len(self.dpi_values)), key=lambda k: abs(self.dpi_values[k] - st.dpi_x))
                    iy = min(range(len(self.dpi_values)), key=lambda k: abs(self.dpi_values[k] - st.dpi_y))
                    self.stage_sliders_x[i].setValue(ix)
                    self.stage_sliders_y[i].setValue(iy)
                    self.stage_sliders_x[i].setEnabled(st.enabled)
                    self.stage_sliders_y[i].setEnabled(st.enabled)
                    self.stage_val_labels[i].setText(str(self.dpi_values[ix]))
                    self.stage_y_labels[i].setText(str(self.dpi_values[iy]))
                    self.stage_y_rows[i].setVisible(not self.link_xy_cb.isChecked())

                # Hero DPI + sidebar pills
                cur_dpi = self._edit_stages[self._edit_active_stage].dpi_x
                self.hero_dpi_lbl.setText(f"{cur_dpi} DPI")
                self.hero_stage_badge.setText(f"Stage {self._edit_active_stage + 1} Active")
                self.dev_dpi_pill.setText(f"{cur_dpi} DPI")
                self.dev_poll_pill.setText(f"{self._edit_poll_rate} Hz")

                # RGB mode cards
                for key, btn in self.mode_buttons.items():
                    btn.setProperty("active", key == self._edit_led.mode)
                    btn.style().unpolish(btn)
                    btn.style().polish(btn)

                # Color UI
                hex_c = format_hex_color(self._edit_led.color)
                self.hex_input.setText(hex_c)
                self.color_chip.setStyleSheet(
                    f"background-color: {hex_c}; border-radius: 8px; border: 1px solid rgba(255,255,255,0.22);"
                )
                spec = LED_MODES[self._edit_led.mode]
                self.color_note_lbl.setText("Custom RGB" if spec.uses_color else "Effect uses preset palette")
                self._refresh_swatches()

                # Brightness & speed
                for val, btn in self.bright_buttons.items():
                    btn.setProperty("active", val == self._edit_led.brightness)
                    btn.style().unpolish(btn)
                    btn.style().polish(btn)
                self.speed_slider.setValue(self._edit_led.speed)
                self.speed_slider.setEnabled(spec.uses_speed)
                self.speed_val_badge.setText(f"{self._edit_led.speed} / 8" if spec.uses_speed else "N/A")

                # Center stage live preview
                sensor = self.state.sensor if self.state else "PAW3327"
                self.stage.set_preview(
                    self._edit_led,
                    cur_dpi,
                    self._edit_active_stage + 1,
                    self._edit_poll_rate,
                    sensor,
                )
            finally:
                self._updating_ui = False

        def _refresh_swatches(self) -> None:
            t = THEMES[self.theme_name]
            cur_hex = format_hex_color(self._edit_led.color).lower()
            for hx, btn in self.swatch_buttons:
                selected = hx.lower() == cur_hex
                ring = f"2px solid {t['text']}" if selected else f"1px solid {t['border_strong']}"
                btn.setStyleSheet(
                    f"QPushButton {{ background-color: {hx}; border: {ring}; border-radius: 13px; }}"
                    f"QPushButton:hover {{ border: 2px solid {t['text']}; }}"
                )

        def _populate_from_state(self, state: MouseState) -> None:
            self.state = state
            self.dpi_values = supported_dpi_values(state.sensor)
            for i in range(5):
                self.stage_sliders_x[i].setRange(0, len(self.dpi_values) - 1)
                self.stage_sliders_y[i].setRange(0, len(self.dpi_values) - 1)

            self.conn_dot.setStyleSheet("color: #22c55e; font-size: 10px;")
            self.conn_label.setText("Connected")
            display_model = "Cobra M711 v3" if "2710-H" in state.model else state.model
            self.dev_name_lbl.setText(f"Redragon {display_model}")
            self.dev_sub_lbl.setText(f"USB Wired · {state.sensor} · rev 0x{state.bcd_device:04x}")

            self._update_profile_cards()
            self._load_profile_to_editor(state.active_profile)

        def _update_profile_cards(self) -> None:
            if not self.state:
                return
            for i, p in enumerate(self.state.profiles):
                self.profile_card_badges[i].setVisible(i == self.state.active_profile)
                act_dpi = p.dpi_stages[p.active_dpi_stage].dpi_x
                mode_lbl = p.led.mode.replace("_", " ").title()
                self.profile_card_summaries[i].setText(
                    f"{p.poll_rate} Hz  ·  {act_dpi} DPI (S{p.active_dpi_stage + 1})  ·  {mode_lbl} {format_hex_color(p.led.color).upper()}"
                )

        def _load_profile_to_editor(self, p_idx: int) -> None:
            self.current_profile_idx = p_idx
            if self.state:
                p = self.state.profiles[p_idx]
                self._edit_poll_rate = p.poll_rate
                self._edit_active_stage = p.active_dpi_stage
                self._edit_stages = [DpiStage(s.enabled, s.dpi_x, s.dpi_y) for s in p.dpi_stages]
                self._edit_led = LedConfig(
                    mode=p.led.mode,
                    color=p.led.color,
                    brightness=p.led.brightness,
                    speed=p.led.speed,
                )
            self._sync_widgets_from_edit_state()
            self._mark_dirty(False)

        # ---------------- User Interaction Handlers ----------------

        def _select_profile(self, p_idx: int) -> None:
            self._load_profile_to_editor(p_idx)

        def _open_profile_for_edit(self, p_idx: int) -> None:
            self._load_profile_to_editor(p_idx)
            self._switch_tab(0)

        def _set_edit_poll(self, hz: int) -> None:
            self._edit_poll_rate = hz
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _set_edit_active_stage(self, idx: int) -> None:
            self._edit_active_stage = idx
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _on_stage_enabled(self, idx: int, enabled: bool) -> None:
            if self._updating_ui:
                return
            self._edit_stages[idx].enabled = enabled
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _on_stage_x_changed(self, idx: int, pos: int) -> None:
            if self._updating_ui:
                return
            val = self.dpi_values[pos]
            self._edit_stages[idx].dpi_x = val
            if self.link_xy_cb.isChecked():
                self._edit_stages[idx].dpi_y = val
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _on_stage_y_changed(self, idx: int, pos: int) -> None:
            if self._updating_ui:
                return
            self._edit_stages[idx].dpi_y = self.dpi_values[pos]
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _on_link_xy_toggled(self, linked: bool) -> None:
            if self._updating_ui:
                return
            if linked:
                for st in self._edit_stages:
                    st.dpi_y = st.dpi_x
            for i in range(5):
                self.stage_y_rows[i].setVisible(not linked)
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _set_edit_mode(self, mode_key: str) -> None:
            self._edit_led = LedConfig(
                mode=mode_key,
                color=self._edit_led.color,
                brightness=self._edit_led.brightness,
                speed=self._edit_led.speed,
            )
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _set_edit_color_hex(self, hex_str: str) -> None:
            try:
                rgb = parse_hex_color(hex_str)
            except ValueError:
                return
            self._edit_led = LedConfig(
                mode=self._edit_led.mode,
                color=rgb,
                brightness=self._edit_led.brightness,
                speed=self._edit_led.speed,
            )
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _on_hex_edited(self) -> None:
            if self._updating_ui:
                return
            self._set_edit_color_hex(self.hex_input.text())

        def _open_color_dialog(self) -> None:
            r, g, b = self._edit_led.color
            chosen = QColorDialog.getColor(QColor(r, g, b), self, "Select RGB Color")
            if chosen.isValid():
                self._set_edit_color_hex(chosen.name())

        def _set_edit_brightness(self, val: int) -> None:
            self._edit_led = LedConfig(
                mode=self._edit_led.mode,
                color=self._edit_led.color,
                brightness=val,
                speed=self._edit_led.speed,
            )
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _on_speed_changed(self, val: int) -> None:
            if self._updating_ui:
                return
            self._edit_led = LedConfig(
                mode=self._edit_led.mode,
                color=self._edit_led.color,
                brightness=self._edit_led.brightness,
                speed=val,
            )
            self._sync_widgets_from_edit_state()
            self._mark_dirty(True)

        def _revert_current_profile(self) -> None:
            self._load_profile_to_editor(self.current_profile_idx)

        # ---------------- Hardware I/O ----------------

        def refresh_from_mouse(self) -> None:
            try:
                with CobraM711() as mouse:
                    state = mouse.read_state()
                self._populate_from_state(state)
            except Exception as exc:
                self.conn_dot.setStyleSheet("color: #f59e0b; font-size: 10px;")
                self.conn_label.setText("Disconnected")
                self.status_lbl.setText("Mouse not detected (offline preview)")
                QMessageBox.warning(self, "Mouse Not Found", str(exc))

        def _activate_profile_now(self, p_idx: int) -> None:
            try:
                with CobraM711() as mouse:
                    mouse.set_active_profile(p_idx + 1)
                    state = mouse.read_state()
                self._populate_from_state(state)
                self.status_lbl.setText(f"Switched active profile to Profile {p_idx + 1}")
            except Exception as exc:
                QMessageBox.critical(self, "Error", str(exc))

        def apply_to_mouse(self) -> None:
            prof_num = self.current_profile_idx + 1
            try:
                with CobraM711() as mouse:
                    mouse.set_active_profile(prof_num)
                    mouse.set_poll_rate(self._edit_poll_rate, profile=prof_num)
                    mouse.set_all_dpi_stages(
                        self._edit_stages,
                        active_stage=self._edit_active_stage + 1,
                        profile=prof_num,
                    )
                    mouse.set_led(
                        mode=self._edit_led.mode,
                        color=self._edit_led.color,
                        brightness=self._edit_led.brightness,
                        speed=self._edit_led.speed,
                        profile=prof_num,
                    )
                    state = mouse.read_state()
                self._populate_from_state(state)
                self.status_lbl.setText(f"Saved to Profile {prof_num} onboard memory ✓")
            except Exception as exc:
                QMessageBox.critical(self, "Apply Failed", str(exc))

    return RecompdragonWindow(preloaded_state=initial_state)


def launch_gui() -> None:
    _, QtGui, QtWidgets = _import_pyside6()
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    app.setApplicationName("Recompdragon")
    if LOGO_PNG.exists():
        app.setWindowIcon(QtGui.QIcon(str(LOGO_PNG)))
    win = _create_studio_window()
    win.show()
    app.exec()
