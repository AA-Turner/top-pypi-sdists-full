"""Optional pure-math teleop helpers: ``AnchorClutch`` and ``OneEuroFilter``.

Zero hardware/VR/CAN/gamepad dependencies: drop into any callable ``teleop(ctx) -> action | None``.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import Any

import numpy as np


class OneEuroFilter:
    """Casiez et al. (2012) adaptive low-pass filter for noisy teleop targets.

    Reduces jitter at low speed while preserving responsiveness during fast motion.
    """

    def __init__(
        self,
        *,
        min_cutoff: float = 1.0,
        beta: float = 0.0,
        d_cutoff: float = 1.0,
    ) -> None:
        if min_cutoff <= 0.0 or d_cutoff <= 0.0 or beta < 0.0:
            raise ValueError("min_cutoff and d_cutoff must be > 0, and beta must be >= 0")
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        self._x_prev: np.ndarray | None = None
        self._dx_prev: np.ndarray | None = None
        self._t_prev: float | None = None

    def reset(self) -> None:
        self._x_prev = None
        self._dx_prev = None
        self._t_prev = None

    @staticmethod
    def _alpha(cutoff: np.ndarray | float, dt: float) -> np.ndarray | float:
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(
        self, value: Sequence[float] | np.ndarray, *, timestamp_s: float
    ) -> tuple[float, ...]:
        x = np.asarray(value, dtype=np.float64)
        if x.ndim != 1 or x.size == 0 or not np.all(np.isfinite(x)):
            raise ValueError("OneEuroFilter input must be a non-empty 1D finite vector")
        t = float(timestamp_s)
        if self._x_prev is None or self._t_prev is None or self._dx_prev is None:
            self._x_prev = x.copy()
            self._dx_prev = np.zeros_like(x)
            self._t_prev = t
            return tuple(float(v) for v in x.tolist())
        dt = t - self._t_prev
        if dt <= 1e-9:
            return tuple(float(v) for v in self._x_prev.tolist())
        dx = (x - self._x_prev) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        dx_hat = a_d * dx + (1.0 - a_d) * self._dx_prev
        cutoff = self.min_cutoff + self.beta * np.abs(dx_hat)
        a_x = self._alpha(cutoff, dt)
        x_hat = a_x * x + (1.0 - a_x) * self._x_prev
        self._x_prev = x_hat
        self._dx_prev = dx_hat
        self._t_prev = t
        return tuple(float(v) for v in x_hat.tolist())


class AnchorClutch:
    """Relative-device teleop wrapper that anchors on ``ctx.last_action`` whenever engaged.

    ``read_device()`` returns the current device reading (same dimensionality as the robot action)
    when the clutch is held, or ``None`` when the clutch is released. On engage
    (``ctx.just_engaged`` or first non-None read), the device reading is anchored to
    ``ctx.last_action`` so relative motion starts smoothly with zero jump. Optional ``limits``
    are *absorbing*: pushing past a limit clamps the output and shifts the anchor so reversing
    direction moves immediately with zero deadband wind-up.
    """

    def __init__(
        self,
        read_device: Callable[[], Sequence[float] | np.ndarray | None],
        *,
        scale: float | Sequence[float] = 1.0,
        limits: tuple[Sequence[float], Sequence[float]] | None = None,
        deadband: float = 0.0,
    ) -> None:
        self._read_device = read_device
        self._scale = scale
        self._limits = limits
        self._deadband = max(0.0, float(deadband))
        self._device_anchor: np.ndarray | None = None
        self._robot_anchor: np.ndarray | None = None

    def reset(self) -> None:
        self._device_anchor = None
        self._robot_anchor = None

    def __call__(self, ctx: Any) -> tuple[float, ...] | None:
        raw = self._read_device()
        if raw is None:
            self.reset()
            return None
        dev = np.asarray(raw, dtype=np.float64)
        if dev.ndim != 1 or dev.size == 0 or not np.all(np.isfinite(dev)):
            raise ValueError("AnchorClutch device reading must be a non-empty 1D finite vector")
        scale_arr = (
            np.full_like(dev, float(self._scale))
            if isinstance(self._scale, (int, float))
            else np.asarray(self._scale, dtype=np.float64)
        )
        if scale_arr.shape != dev.shape:
            raise ValueError("AnchorClutch scale must match device vector length")

        if self._device_anchor is None or self._robot_anchor is None or bool(
            getattr(ctx, "just_engaged", False)
        ):
            anchor_src = getattr(ctx, "last_action", None) or getattr(ctx, "state", None)
            if anchor_src is None:
                raise ValueError("StepContext must provide last_action or state for AnchorClutch")
            self._robot_anchor = np.asarray(anchor_src, dtype=np.float64).copy()
            if self._robot_anchor.shape != dev.shape:
                raise ValueError("AnchorClutch device vector length must match robot action length")
            self._device_anchor = dev.copy()
            return tuple(float(v) for v in self._robot_anchor.tolist())

        delta = dev - self._device_anchor
        if self._deadband > 0.0:
            mag = np.abs(delta)
            delta = np.where(mag <= self._deadband, 0.0, np.sign(delta) * (mag - self._deadband))
        target = self._robot_anchor + scale_arr * delta

        if self._limits is not None:
            lo = np.asarray(self._limits[0], dtype=np.float64)
            hi = np.asarray(self._limits[1], dtype=np.float64)
            clamped = np.clip(target, lo, hi)
            # Absorbing limits: if any axis saturated, shift anchor so reversing responds at once.
            saturated = clamped != target
            if np.any(saturated):
                self._robot_anchor = np.where(saturated, clamped, self._robot_anchor)
                self._device_anchor = np.where(saturated, dev, self._device_anchor)
            target = clamped

        return tuple(float(v) for v in target.tolist())
