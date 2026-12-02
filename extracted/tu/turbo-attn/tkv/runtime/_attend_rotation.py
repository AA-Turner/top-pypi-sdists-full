# SPDX-License-Identifier: Apache-2.0
"Q and output rotation methods for TKVCore."

from __future__ import annotations

import torch


class _RotationMixin:
    """Lazy Q/output rotation, delegating to a per-instance ``RotationState``."""

    def rotate_q(self, q_actual: torch.Tensor) -> torch.Tensor:
        """Pre-rotate Q via ``scale·s_k·R_fwd``. Lazy-builds RotationState."""
        if self._rotation_state is None:
            self._build_rotation_state(q_actual.device)
        return self._rotation_state.rotate_q(q_actual)

    def rotate_output(self, out_3d: torch.Tensor) -> torch.Tensor:
        """Post-rotate output via ``R_inv·s_v`` in place. Lazy-builds RotationState."""
        if self._rotation_state is None:
            self._build_rotation_state(out_3d.device)
        return self._rotation_state.rotate_output(out_3d)

    def rotate_output_from(self, rotated: torch.Tensor, out_3d: torch.Tensor) -> torch.Tensor:
        """Un-rotate a ``d_pad``-lane kernel output into ``out_3d`` (padded heads)."""
        if self._rotation_state is None:
            self._build_rotation_state(out_3d.device)
        return self._rotation_state.rotate_output_from(rotated, out_3d)

    def inverse_rotate_output(self, out_3d: torch.Tensor) -> torch.Tensor:
        "Inverse-rotate output from natural to rotated coordinates."
        if self._rotation_state is None:
            self._build_rotation_state(out_3d.device)
        return self._rotation_state.inverse_rotate_output(out_3d)

    def rotate_k_fresh(self, k: torch.Tensor) -> torch.Tensor:
        """Fresh K → stored-K codec basis (fresh-diagonal hybrid prefill)."""
        if self._rotation_state is None:
            self._build_rotation_state(k.device)
        return self._rotation_state.rotate_k_fresh(k)

    def rotate_v_fresh(self, v: torch.Tensor) -> torch.Tensor:
        """Fresh V → stored-V codec basis (fresh-diagonal hybrid prefill)."""
        if self._rotation_state is None:
            self._build_rotation_state(v.device)
        return self._rotation_state.rotate_v_fresh(v)

    def _build_rotation_state(self, device) -> None:
        if self._scale is None:
            raise RuntimeError(
                "TKVCore.rotate_* requires `scale` to be set at "
                "construction (the model softmax scale, "
                "1/sqrt(head_size) typically)."
            )
        from tkv.runtime.rotation import RotationState

        self._rotation_state = RotationState(
            ops=self._ops,
            num_heads=self._num_heads,
            head_size=self._head_size,
            d_pad=self._d_pad,
            scale=self._scale,
            device=device,
            o_proj_folded=self._o_proj_folded,
        )
