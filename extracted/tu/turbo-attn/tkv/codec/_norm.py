# SPDX-License-Identifier: Apache-2.0
"""Norm cast / quantize / dequantize mixin for the Turbo Attention codec."""

from __future__ import annotations

import logging

import torch

from tkv.config import tkv_flags

logger = logging.getLogger(__name__)


class _NormQuantMixin:
    "Provides helpers for storing and restoring vector norms."

    def _cast_norms(self, norms: torch.Tensor) -> torch.Tensor:
        """Cast norms to configured dtype."""
        if self.norm_dtype == "uint8":
            return self._quantize_norms(norms)
        return norms.to(torch.bfloat16)  # default bfloat16

    def _quantize_norms(self, norms: torch.Tensor) -> torch.Tensor:
        "Quantize norms to uint8."
        nf = norms.float()
        if (
            not self._norm_saturation_warned
            and tkv_flags().debug_norm_saturation
            and bool((nf > self.norm_max).any())
        ):
            self._norm_saturation_warned = True
            logger.warning(
                "TKV: uint8 norm quantization saturating — input norm exceeds "
                "norm_max=%.4g (norm_min=%.4g). Call calibrate_norm_range() for a "
                "model-specific range; reconstruction is degraded above norm_max.",
                self.norm_max,
                self.norm_min,
            )
        scale = 255.0 / max(self.norm_max - self.norm_min, 1e-8)
        q = ((nf - self.norm_min) * scale + 0.5).clamp_(0, 255).to(torch.uint8)
        return q

    def _dequantize_norms(self, norms_u8: torch.Tensor) -> torch.Tensor:
        """Dequantize uint8 norms back to float32."""
        scale = (self.norm_max - self.norm_min) / 255.0
        return norms_u8.float() * scale + self.norm_min

    def _resolve_norms(self, norms: torch.Tensor) -> torch.Tensor:
        """Convert stored norms to float32 for dequantization."""
        if norms.dtype == torch.uint8:
            return self._dequantize_norms(norms)
        if norms.dtype == torch.bfloat16:
            return norms.float()
        return norms

    def calibrate_norm_range(self, sample_data: torch.Tensor, margin: float = 0.1):
        "Calibrate the norm range from sample KV data."
        with torch.inference_mode():
            _, norms = self.compress_k(sample_data)
            self.norm_min = float(norms.float().min()) * (1 - margin)
            self.norm_max = float(norms.float().max()) * (1 + margin)
