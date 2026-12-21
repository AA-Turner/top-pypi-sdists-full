"""Client-side Savitzky-Golay intra-chunk joint trajectory smoothing.

Filters high-frequency tick-to-tick noise inside predicted absolute-joint action chunks
without adding phase lag or distorting sharp gripper transitions:
- Applies a local least-squares cubic polynomial fit over a ~0.35 s window (auto-scaled
  to the control rate, odd window >= 5).
- Operates strictly on continuous arm joint indices (``contract.joint_indices``), leaving
  grippers and non-joint coordinates bit-for-bit untouched.
- Prepends up to ``(window - 1) // 2`` recently executed commands as left-hand context so
  row 0 of each new chunk is filtered as an interior point without boundary distortion.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite

import numpy as np

from dreamscale.policy.runtime.contract import RuntimeContract

Action = tuple[float, ...]

SAVGOL_WINDOW_S = 0.35
SAVGOL_POLYORDER = 3
SAVGOL_MIN_WINDOW = 5

_ABSOLUTE_JOINT_SPACES = frozenset({"absolute_joint_position", "raw_absolute_joint"})


@dataclass(frozen=True)
class ResolvedSavgol:
    enabled: bool
    window_steps: int | None
    polyorder: int = SAVGOL_POLYORDER
    joint_indices: tuple[int, ...] = ()

    @property
    def half_window(self) -> int:
        if not self.enabled or self.window_steps is None:
            return 0
        return (self.window_steps - 1) // 2


def savgol_window_steps(
    action_hz: float,
    *,
    window_s: float = SAVGOL_WINDOW_S,
    polyorder: int = SAVGOL_POLYORDER,
) -> int:
    """Odd window length covering roughly ``window_s`` seconds at ``action_hz``."""
    hz = float(action_hz)
    if not isfinite(hz) or hz <= 0.0:
        raise ValueError("action_hz must be finite and positive")
    min_odd = polyorder + 2 if polyorder % 2 == 1 else polyorder + 1
    window = max(min_odd, SAVGOL_MIN_WINDOW, int(round(hz * float(window_s))))
    if window % 2 == 0:
        window += 1
    return window


def resolve_savgol(
    requested: bool,
    contract: RuntimeContract,
    *,
    allow_preview: bool = False,
) -> ResolvedSavgol:
    """Validate and resolve Savitzky-Golay settings against ``contract`` (fail closed)."""
    if not isinstance(requested, bool):
        raise ValueError("savgol must be a boolean")
    if not requested:
        return ResolvedSavgol(enabled=False, window_steps=None)
    if contract.action_space not in _ABSOLUTE_JOINT_SPACES:
        raise ValueError(
            "Savitzky-Golay smoothing requires an absolute joint action space "
            "(absolute_joint_position or raw_absolute_joint); "
            f"resolved action space is {contract.action_space!r}"
        )
    window = savgol_window_steps(contract.action_hz)
    if not contract.joint_groups:
        # Deployment preview contracts carry no action_dim or joint layout until connected;
        # the real session contract validates the joint layout once opened.
        if allow_preview and contract.action_dim is None:
            return ResolvedSavgol(enabled=True, window_steps=window, joint_indices=())
        raise ValueError(
            "Savitzky-Golay smoothing requires an explicit joint/gripper layout "
            "(continuous arm joints with known grippers)"
        )
    return ResolvedSavgol(
        enabled=True,
        window_steps=window,
        polyorder=SAVGOL_POLYORDER,
        joint_indices=contract.joint_indices,
    )


@lru_cache(maxsize=64)
def savgol_coefficients(window_steps: int, polyorder: int) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(interior_weights, edge_projection)`` for Savitzky-Golay ``mode='interp'``.

    Matches ``scipy.signal.savgol_filter(y, window_steps, polyorder, mode='interp')`` to
    floating-point precision without requiring SciPy.
    """
    if window_steps < 3 or window_steps % 2 == 0:
        raise ValueError("window_steps must be an odd integer >= 3")
    if polyorder < 0 or polyorder >= window_steps:
        raise ValueError("polyorder must be in [0, window_steps - 1]")
    half = (window_steps - 1) // 2
    x_center = np.arange(-half, half + 1, dtype=np.float64)
    v_center = np.vander(x_center, N=polyorder + 1, increasing=True)
    interior = np.ascontiguousarray(np.linalg.pinv(v_center)[0], dtype=np.float64)

    x_edge = np.arange(window_steps, dtype=np.float64)
    v_edge = np.vander(x_edge, N=polyorder + 1, increasing=True)
    edge_proj = np.ascontiguousarray(v_edge @ np.linalg.pinv(v_edge), dtype=np.float64)
    return interior, edge_proj


def apply_savgol_actions(
    actions: Sequence[Sequence[float]],
    *,
    savgol: ResolvedSavgol,
    executed_history: Sequence[Sequence[float]] = (),
) -> tuple[tuple[Action, ...], int | None]:
    """Filter continuous joint columns of ``actions`` in place of a chunk/queue suffix.

    Returns ``(filtered_actions, effective_window_steps)``. Non-joint columns (e.g. grippers)
    are preserved verbatim. ``executed_history`` is read-only left context and is never
    included in the returned rows.
    """
    rows = tuple(tuple(float(v) for v in row) for row in actions)
    if not savgol.enabled or not rows or not savgol.joint_indices or savgol.window_steps is None:
        return rows, None

    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("all actions must have the same dimension")
    if max(savgol.joint_indices) >= width or min(savgol.joint_indices) < 0:
        raise ValueError("savgol joint indices exceed action dimension")

    max_prefix = savgol.half_window
    prefix_rows: list[Action] = []
    if max_prefix > 0 and executed_history:
        for row in tuple(executed_history)[-max_prefix:]:
            converted = tuple(float(v) for v in row)
            if len(converted) == width and all(isfinite(v) for v in converted):
                prefix_rows.append(converted)
            else:
                prefix_rows.clear()

    prefix_len = len(prefix_rows)
    total_len = prefix_len + len(rows)
    eff_window = min(savgol.window_steps, total_len)
    if eff_window % 2 == 0:
        eff_window -= 1
    if eff_window <= savgol.polyorder:
        return rows, None

    series = np.asarray([*prefix_rows, *rows], dtype=np.float64)
    if not np.isfinite(series).all():
        raise ValueError("actions must contain only finite values")

    joint_idx = np.asarray(savgol.joint_indices, dtype=np.intp)
    joints = series[:, joint_idx]
    interior, edge_proj = savgol_coefficients(eff_window, savgol.polyorder)
    half = (eff_window - 1) // 2

    filtered = np.empty_like(joints)
    filtered[:half] = edge_proj[:half] @ joints[:eff_window]
    filtered[-half:] = edge_proj[-half:] @ joints[-eff_window:]
    if total_len > 2 * half:
        windows = np.lib.stride_tricks.sliding_window_view(joints, eff_window, axis=0)
        filtered[half : total_len - half] = np.einsum("njw,w->nj", windows, interior)

    out = series[prefix_len:].copy()
    out[:, joint_idx] = filtered[prefix_len:]
    return tuple(tuple(float(v) for v in row) for row in out), eff_window
