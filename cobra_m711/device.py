"""High-level controller for the Redragon Cobra M711 v3 (and v1) mouse."""

from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Iterator, List, Optional, Sequence, Tuple

from .protocol import (
    ADDR_ACTIVE_PROFILE,
    ADDR_LED_BASE,
    ADDR_POLL_RATE_HIGH,
    ADDR_POLL_RATE_LOW,
    APPLY_DPI,
    APPLY_DPI_STAGE,
    APPLY_LED,
    APPLY_POLL_RATE,
    APPLY_PROFILE,
    CMD_READ,
    CODE_TO_POLL_RATE,
    DpiStage,
    LedConfig,
    MouseState,
    NUM_DPI_STAGES,
    NUM_PROFILES,
    POLL_RATE_TO_CODE,
    PROFILE_DPI_BASES,
    ProfileState,
    REPORT_ID_LARGE,
    REPORT_ID_SMALL,
    REPORT_LEN_LARGE,
    REPORT_LEN_SMALL,
    build_apply_packet,
    build_lock_packet,
    build_read_seek_packet,
    build_write_packet,
    detect_sensor_from_revision,
    normalize_led_mode,
)
from .transport import HidTransport, create_default_transport

STEP_DELAY_S = 0.010


class CobraM711:
    """High-level API for reading and configuring onboard settings of Cobra M711."""

    def __init__(self, transport: Optional[HidTransport] = None):
        self._transport = transport or create_default_transport()
        self._owns_transport = transport is None
        self.model = "2710-H (Cobra M711 v3)"
        self.sensor = "PAW3327"

    def open(self) -> None:
        self._transport.open()
        self.model, self.sensor = detect_sensor_from_revision(self._transport.bcd_device)

    def close(self) -> None:
        self._transport.close()

    def __enter__(self) -> "CobraM711":
        self.open()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @contextmanager
    def _transaction(self) -> Iterator[None]:
        self._transport.send_feature_report(build_lock_packet(lock=False))
        time.sleep(STEP_DELAY_S)
        try:
            yield
        finally:
            self._transport.send_feature_report(build_lock_packet(lock=True))
            time.sleep(STEP_DELAY_S)

    def _mem_read(self, addr: int, length: int) -> bytes:
        large = length > 8
        seek = build_read_seek_packet(addr, length, large=large)
        self._transport.send_feature_report(seek)
        time.sleep(STEP_DELAY_S)
        rid = REPORT_ID_LARGE if large else REPORT_ID_SMALL
        rlen = REPORT_LEN_LARGE if large else REPORT_LEN_SMALL
        resp = self._transport.get_feature_report(rid, CMD_READ, rlen)
        time.sleep(STEP_DELAY_S)
        return resp[8 : 8 + length]

    def _mem_write(self, addr: int, payload: bytes) -> None:
        pkt = build_write_packet(addr, payload)
        self._transport.send_feature_report(pkt)
        time.sleep(STEP_DELAY_S)

    def _apply(self, *masks: int) -> None:
        for mask in masks:
            self._transport.send_feature_report(build_apply_packet(mask))
            time.sleep(STEP_DELAY_S)

    @staticmethod
    def _check_profile_idx(profile_1_based: int) -> int:
        if not (1 <= profile_1_based <= NUM_PROFILES):
            raise ValueError(f"Profile must be 1..{NUM_PROFILES}, got {profile_1_based}")
        return profile_1_based - 1

    # --- Read operations ---

    def _read_active_profile_unlocked(self) -> int:
        raw = self._mem_read(ADDR_ACTIVE_PROFILE, 1)
        return min(NUM_PROFILES - 1, raw[0])

    def _read_poll_rates_unlocked(self) -> List[int]:
        lo = self._mem_read(ADDR_POLL_RATE_LOW, 6)
        hi = self._mem_read(ADDR_POLL_RATE_HIGH, 4)
        codes = [lo[0], lo[2], lo[4], hi[0], hi[2]]
        return [CODE_TO_POLL_RATE.get(c, 500) for c in codes]

    def _read_led_unlocked(self, profile_idx: int) -> LedConfig:
        raw = self._mem_read(ADDR_LED_BASE + 8 * profile_idx, 7)
        return LedConfig.from_wire(raw)

    def _read_dpi_unlocked(self, profile_idx: int) -> Tuple[int, List[DpiStage]]:
        base = PROFILE_DPI_BASES[profile_idx]
        raw = self._mem_read(base + 2, 0x20)
        active_stage = min(NUM_DPI_STAGES - 1, raw[0])
        stages: List[DpiStage] = []
        for st in range(NUM_DPI_STAGES):
            off = 2 + st * 6
            stages.append(DpiStage.from_wire(raw[off : off + 5], self.sensor))
        return active_stage, stages

    def read_state(self) -> MouseState:
        """Read the complete onboard configuration across all 5 profiles."""
        with self._transaction():
            active_profile = self._read_active_profile_unlocked()
            poll_rates = self._read_poll_rates_unlocked()
            profiles: List[ProfileState] = []
            for p in range(NUM_PROFILES):
                active_stage, stages = self._read_dpi_unlocked(p)
                led = self._read_led_unlocked(p)
                profiles.append(
                    ProfileState(
                        index=p,
                        poll_rate=poll_rates[p],
                        active_dpi_stage=active_stage,
                        dpi_stages=stages,
                        led=led,
                    )
                )
        return MouseState(
            bcd_device=self._transport.bcd_device,
            model=self.model,
            sensor=self.sensor,
            active_profile=active_profile,
            profiles=profiles,
        )

    # --- Write operations ---

    def set_active_profile(self, profile: int) -> None:
        """Switch active onboard profile (1..5)."""
        p_idx = self._check_profile_idx(profile)
        with self._transaction():
            self._mem_write(ADDR_ACTIVE_PROFILE, bytes([p_idx, 0x00]))
            self._apply(APPLY_PROFILE)

    def set_poll_rate(self, hz: int, profile: Optional[int] = None) -> int:
        """Set USB polling rate (125, 250, 500, or 1000 Hz) for the target or active profile."""
        if hz not in POLL_RATE_TO_CODE:
            raise ValueError(f"Unsupported polling rate {hz}. Choose from: 125, 250, 500, 1000")
        with self._transaction():
            p_idx = self._read_active_profile_unlocked() if profile is None else self._check_profile_idx(profile)
            rates = self._read_poll_rates_unlocked()
            rates[p_idx] = hz
            codes = [POLL_RATE_TO_CODE[r] for r in rates]
            self._mem_write(ADDR_POLL_RATE_LOW, bytes([codes[0], 0, codes[1], 0, codes[2], 0]))
            self._mem_write(ADDR_POLL_RATE_HIGH, bytes([codes[3], 0, codes[4], 0]))
            self._apply(APPLY_POLL_RATE)
        return p_idx + 1

    def set_led(
        self,
        *,
        mode: Optional[str] = None,
        color: Optional[Tuple[int, int, int]] = None,
        brightness: Optional[int] = None,
        speed: Optional[int] = None,
        profile: Optional[int] = None,
    ) -> Tuple[int, LedConfig]:
        """Update RGB LED configuration for the target or active profile.

        Any omitted field preserves its current value stored in mouse memory.
        Always writes the full 7-byte LED block atomically to keep firmware consistent.
        """
        with self._transaction():
            p_idx = self._read_active_profile_unlocked() if profile is None else self._check_profile_idx(profile)
            current = self._read_led_unlocked(p_idx)
            updated = LedConfig(
                mode=normalize_led_mode(mode) if mode is not None else current.mode,
                color=color if color is not None else current.color,
                brightness=brightness if brightness is not None else current.brightness,
                speed=speed if speed is not None else current.speed,
            )
            self._mem_write(ADDR_LED_BASE + 8 * p_idx, updated.to_wire())
            self._apply(APPLY_LED)
        return (p_idx + 1, updated)

    def set_active_dpi_stage(self, stage: int, profile: Optional[int] = None) -> int:
        """Select active DPI stage (1..5) for the target or active profile."""
        if not (1 <= stage <= NUM_DPI_STAGES):
            raise ValueError(f"DPI stage must be 1..{NUM_DPI_STAGES}, got {stage}")
        with self._transaction():
            p_idx = self._read_active_profile_unlocked() if profile is None else self._check_profile_idx(profile)
            base = PROFILE_DPI_BASES[p_idx]
            self._mem_write(base + 2, bytes([stage - 1]))
            self._apply(APPLY_DPI, APPLY_DPI_STAGE)
        return p_idx + 1

    def set_dpi_stage(
        self,
        stage: int,
        *,
        dpi_x: Optional[int] = None,
        dpi_y: Optional[int] = None,
        enabled: Optional[bool] = None,
        activate: bool = False,
        profile: Optional[int] = None,
    ) -> Tuple[int, DpiStage]:
        """Update a single DPI stage (1..5) for the target or active profile."""
        if not (1 <= stage <= NUM_DPI_STAGES):
            raise ValueError(f"DPI stage must be 1..{NUM_DPI_STAGES}, got {stage}")
        st_idx = stage - 1
        with self._transaction():
            p_idx = self._read_active_profile_unlocked() if profile is None else self._check_profile_idx(profile)
            _, stages = self._read_dpi_unlocked(p_idx)
            cur = stages[st_idx]
            new_stage = DpiStage(
                enabled=cur.enabled if enabled is None else enabled,
                dpi_x=cur.dpi_x if dpi_x is None else dpi_x,
                dpi_y=cur.dpi_y if dpi_y is None else dpi_y,
            )
            base = PROFILE_DPI_BASES[p_idx]
            self._mem_write(base + 4 + st_idx * 6, new_stage.to_wire(self.sensor))
            if activate:
                self._mem_write(base + 2, bytes([st_idx]))
            self._apply(APPLY_DPI, APPLY_DPI_STAGE)
            # Re-read snapped value for confirmation
            _, updated_stages = self._read_dpi_unlocked(p_idx)
        return (p_idx + 1, updated_stages[st_idx])

    def set_all_dpi_stages(
        self,
        stages: Sequence[DpiStage],
        *,
        active_stage: Optional[int] = None,
        profile: Optional[int] = None,
    ) -> Tuple[int, List[DpiStage]]:
        """Write all 5 DPI stages (and optionally active stage) in one transaction."""
        if len(stages) != NUM_DPI_STAGES:
            raise ValueError(f"Expected {NUM_DPI_STAGES} DPI stages, got {len(stages)}")
        if active_stage is not None and not (1 <= active_stage <= NUM_DPI_STAGES):
            raise ValueError(f"Active DPI stage must be 1..{NUM_DPI_STAGES}, got {active_stage}")
        with self._transaction():
            p_idx = self._read_active_profile_unlocked() if profile is None else self._check_profile_idx(profile)
            base = PROFILE_DPI_BASES[p_idx]
            for st_idx, st in enumerate(stages):
                self._mem_write(base + 4 + st_idx * 6, st.to_wire(self.sensor))
            if active_stage is not None:
                self._mem_write(base + 2, bytes([active_stage - 1]))
            self._apply(APPLY_DPI, APPLY_DPI_STAGE)
            _, updated = self._read_dpi_unlocked(p_idx)
        return (p_idx + 1, updated)
