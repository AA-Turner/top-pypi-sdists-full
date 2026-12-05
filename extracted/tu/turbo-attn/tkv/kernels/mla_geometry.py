# SPDX-License-Identifier: Apache-2.0
"""Geometry shared by the optimized paged MLA kernels."""


def supports_k4_latent(k_bit_width: int, kv_lora_rank: int, rope_dim: int) -> bool:
    """Geometry of the native paged K4 latent gather and store."""
    return (k_bit_width, kv_lora_rank, rope_dim) == (4, 512, 64)
