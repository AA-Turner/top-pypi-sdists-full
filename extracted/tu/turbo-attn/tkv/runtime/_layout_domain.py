# SPDX-License-Identifier: Apache-2.0
"Behaviour-keyed identity for the packed KV byte layout."

from __future__ import annotations

import hashlib

# The PACKED KV BYTE LAYOUT lives in a third place this tuple does not name:
# ``tkv.kernels.cuda_compress_store.fused_cs_layout``. It decides how many
# bytes-per-token a decode CTA's coalesced load actually spans (via
# its section placement and padding), yet it is NOT byte-hashed here
# for the same reason ``turbo_attn_decode`` is not: it is a small, focused
# module, but the offsets it computes travel into the compiled kernel as
# RUNTIME ARGUMENTS (``k_packed_off`` / ``v_packed_off`` / ...), never as
# template parameters or ``-D`` defines. That means a padding-formula edit
# recomputes different offsets from the SAME fingerprint inputs (num_kv_heads,
# k_bw, v_bw, head_size are already keyed) while producing the exact same
# ``.nv_fatbin`` — ``_decode_artifact_id`` cannot see the change, and neither
# can a byte hash of an unrelated module. Key on what the layout function
# ANSWERS over a fixed probe grid, not on its source bytes or on axes that
# merely feed it.
_LAYOUT_PROBE_NUM_KV_HEADS = (1, 2, 4, 8, 16)
_LAYOUT_PROBE_BIT_WIDTHS = (2, 3, 4, 5, 6, 7, 8)
_LAYOUT_PROBE_HEAD_DIMS = (64, 128, 256, 512)
# None: a row slot; 16 and 256: the page-tail slots of vLLM's and arbi-serve's pages.
_LAYOUT_PROBE_PAGE_SIZES = (None, 16, 256)


def _layout_domain_id() -> str | None:
    "Return a digest of packed-layout outputs over a fixed probe grid, or None if unavailable."
    try:
        from tkv.core import packed_dim
        from tkv.kernels.cuda_compress_store import fused_cs_layout

        h = hashlib.sha256()
        for hkv in _LAYOUT_PROBE_NUM_KV_HEADS:
            for bw in _LAYOUT_PROBE_BIT_WIDTHS:
                for hd in _LAYOUT_PROBE_HEAD_DIMS:
                    pd = packed_dim(bw, hd)
                    for page in _LAYOUT_PROBE_PAGE_SIZES:
                        layout = fused_cs_layout(hkv, pd, pd, page_size=page)
                        h.update(
                            f"{hkv},{bw},{hd},{page},{layout['k_packed_off']},"
                            f"{layout['k_norm_off']},{layout['v_packed_off']},"
                            f"{layout['v_norm_off']},{layout['norm_stride']},"
                            f"{layout['total_bytes']};".encode()
                        )
        return h.hexdigest()[:16]
    except Exception:
        return None
