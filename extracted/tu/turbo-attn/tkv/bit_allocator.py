"Byte accounting and supported bit widths for runtime KV-slot layouts."

from __future__ import annotations

from collections.abc import Mapping

__all__ = [
    "bytes_per_token_per_layer",
    "allocation_bytes_per_token",
    "DEFAULT_BITS",
    "EXTENDED_BITS",
]


# Bit widths we support per side. The codec primitives are bit-width-
# agnostic over [2, 8]; byte-aligned widths (2/4/8) are the fast path
# and have specialized kernels everywhere. Odd widths (3/5/6/7) use the
# generic bitstream unpack — correctness is preserved end-to-end but
# unpack is scalar (1 byte per element max, with a 2-byte fetch when an
# element straddles a byte boundary).
DEFAULT_BITS: tuple[int, ...] = (2, 4, 8)
EXTENDED_BITS: tuple[int, ...] = (2, 3, 4, 5, 6, 7, 8)


def bytes_per_token_per_layer(k_bits: int, v_bits: int, head_dim: int, num_kv_heads: int) -> int:
    "Return reserved bytes per token per layer for given bit widths."
    from tkv.runtime.layout import SERVED_PAGE_SIZE, page_layout

    return page_layout(num_kv_heads, head_dim, [(k_bits, v_bits)], SERVED_PAGE_SIZE).stride


def allocation_bytes_per_token(
    allocation_layers: Mapping[str, Mapping[str, int]],
    head_dim: int | Mapping[str, int],
    num_kv_heads: int,
) -> int:
    "Return reserved bytes per token for a concrete layer allocation."
    from tkv.runtime.layout import SERVED_PAGE_SIZE, page_layout

    lids = list(allocation_layers)
    dims = [head_dim[lid] if isinstance(head_dim, Mapping) else head_dim for lid in lids]
    bits = [(allocation_layers[lid]["k_bits"], allocation_layers[lid]["v_bits"]) for lid in lids]
    return page_layout(num_kv_heads, dims, bits, SERVED_PAGE_SIZE).stride
