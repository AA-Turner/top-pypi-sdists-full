# SPDX-License-Identifier: Apache-2.0
"Registry fragment defining MTP decode configuration flags."

from __future__ import annotations

from tkv._config_parsers import (
    FlagSpec,
    _parse_bool,
    _parse_int,
    _parse_str_stripped,
    _spec,
)

MTP_FLAG_SPECS: dict[str, FlagSpec] = {
    "mtp_min_blocks_per_sm": _spec(
        "TKV_MTP_MIN_BLOCKS_PER_SM",
        2,
        "int",
        "__launch_bounds__ minBlocks for the MTP decode kernel: caps ptxas "
        "registers so a 2nd CTA co-resides. Pays ONLY together with "
        "mtp_target_blocks and a grid wide enough to supply it. 0 = unhinted.",
        _parse_int,
    ),
    "mtp_target_blocks": _spec(
        "TKV_MTP_TARGET_BLOCKS",
        2,
        "int",
        "Resident CTAs/SM the MTP decode kernel sizes its shared-memory "
        "CARVEOUT for. Without it the driver carves the smallest tier fitting "
        "ONE block, capping residency at 1 whatever the registers do.",
        _parse_int,
    ),
    "mtp_row_tile": _spec(
        "TKV_MTP_ROW_TILE",
        -1,
        "int",
        "Verify rows per CTA in the MTP decode kernel. 0 = one CTA carries "
        "the whole block_m-row block. -1 = shape-derived: the widest divisor "
        "of block_m whose per-row register state fits the launch-bounds "
        "register cap, so the CTA does not spill. >0 = explicit, snapped "
        "down to a divisor of block_m. Rows the CTA does not own belong to "
        "sibling CTAs that rescan the same KV.",
        _parse_int,
    ),
    "mtp_prefill_split": _spec(
        "TKV_MTP_PREFILL_SPLIT",
        -1,
        "int",
        "Route the MTP verify chunk to the Turbo prefill tensor-core mainloop with a "
        "split-KV grid instead of the fp32 SIMT split-K decode kernel. "
        "0 = OFF (split-K owns block_m up to its ceiling). -1 = on, split "
        "count from the table the boot sweep measured for this shape "
        "(tkv.runtime.attend.verify_split_sweep; TKV_MTP_PREFILL_SPLIT_TABLE=0 "
        "is the kill switch), else derived from the SM count and the verify "
        "shape (never from the live seq_len — it is a kernel constexpr and "
        "a grid dim, so it must be CUDAGraph-stable). >0 = on with that "
        "many KV splits, which also skips the sweep. A "
        "sliding-window layer takes the same route: the count is capped by "
        "the blocks its window spans.",
        _parse_int,
    ),
    "mtp_smem_half": _spec(
        "TKV_MTP_SMEM_HALF",
        -1,
        "int",
        "SMEM K/V tile dtype for the MTP verify kernel. -1 (default) FOLLOWS "
        "TKV_DECODE_SMEM_HALF: the two kernels must stage the same dtype or "
        "a verify row cannot be bit-identical to the c=1 decode of its own "
        "token, because fp16 staging changes the values attended to rather "
        "than only the order they are summed in. 0/1 pins it and must EQUAL "
        "the decode flag; a disagreeing pin fails loud at dispatch. See "
        "turbo_attn_decode.shared_smem_half.",
        _parse_int,
    ),
    "mtp_prefill_split_table": _spec(
        "TKV_MTP_PREFILL_SPLIT_TABLE",
        True,
        "bool",
        "Serve the Turbo prefill MTP-verify split count from a table measured "
        "at boot (tkv.runtime.attend.verify_split_sweep) instead of the SM-count "
        "closed form. 0 is the kill switch back to the closed form. "
        "TKV_MTP_AUTOTUNE_SPLITS / TKV_MTP_AUTOTUNE_BOOT_SWEEP gate the table and "
        "the sweep as they do for the decode split-K table.",
        _parse_bool,
    ),
    "mtp_prefill_split_pool": _spec(
        "TKV_MTP_PREFILL_SPLIT_POOL",
        True,
        "bool",
        "Pool the int8 Turbo prefill verify split across the batch: the grid's "
        "slots x splits CTAs of each KV head are shared out in proportion to each "
        "sequence's key tiles, on the device, so a batch of unequal contexts "
        "walks its longest sequence on more CTAs than its shortest "
        "(_turbo_attn_int8.cu, ni8_pool_build). The full-block sequences pool "
        "among themselves, so a ragged verify's one-token rows never move a "
        "speculating row's slices; the rest share what is left. The partial arena "
        "then holds what one sequence can take, up to one wave of the card. 0 = "
        "the fixed count per sequence.",
        _parse_bool,
    ),
    "mtp_autotune_boot_sweep": _spec(
        "TKV_MTP_AUTOTUNE_BOOT_SWEEP",
        True,
        "bool",
        "Measure the MTP verify split tables — the decode split-K table and "
        "the Turbo prefill verify table — for THIS deployment's shape when "
        "the node-local cache misses, at boot, before CUDA-graph capture; "
        "persist it under TKV_TUNE_DIR so later boots read it back and time "
        "nothing. Boot is the only site that can measure it — num_splits is "
        "the grid's z-extent and tile_tokens is a compile key, both frozen "
        "by capture. Off: every shape without a shipped-artifact hit serves "
        "the closed form for the life of the process.",
        _parse_bool,
    ),
    "mtp_tune_artifact": _spec(
        "TKV_MTP_TUNE_ARTIFACT",
        "",
        "str",
        "Offline decode-tune artifact file or directory. Empty → the "
        "artifacts shipped in tkv/data/decode_tune. 'none' disables lookup.",
        _parse_str_stripped,
    ),
}
