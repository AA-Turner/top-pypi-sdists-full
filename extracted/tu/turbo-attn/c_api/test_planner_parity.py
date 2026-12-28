# SPDX-License-Identifier: Apache-2.0
"""Bit-for-bit parity test: C++ planner in libtkv.so vs Python turbo-attn planner."""

from __future__ import annotations

import ctypes
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tkv.core import packed_dim  # noqa: E402
from tkv.kernels.cuda_compress_store import fused_cs_layout  # noqa: E402
from tkv.runtime import autotune as at  # noqa: E402
from tkv.runtime._autotune_cache import _VARIANT_SPLITK, _VARIANT_SWA_SPLITK  # noqa: E402
from tkv.runtime._autotune_dispatch import (  # noqa: E402
    mtp_verify_closed_form_splits,
    mtp_verify_most_splits,
    representative_capture_seq_len,
    window_split_cap,
)
from tkv.runtime.decode_plan import balance_enabled, plan_items, plan_rows  # noqa: E402
from tkv.runtime.recent_ring import RingPlan, ring_refusal, ring_serves_widths  # noqa: E402


class TkvLayout(ctypes.Structure):
    _fields_ = [
        ("layout_version", ctypes.c_int32),
        ("head_dim", ctypes.c_int32),
        ("padded_dim", ctypes.c_int32),
        ("lane_dim", ctypes.c_int32),
        ("num_kv_heads", ctypes.c_int32),
        ("k_bits", ctypes.c_int32),
        ("v_bits", ctypes.c_int32),
        ("k_packed_dim", ctypes.c_int32),
        ("v_packed_dim", ctypes.c_int32),
        ("k_packed_off", ctypes.c_int32),
        ("v_packed_off", ctypes.c_int32),
        ("k_norm_off", ctypes.c_int32),
        ("v_norm_off", ctypes.c_int32),
        ("norm_stride", ctypes.c_int32),
        ("code_stride", ctypes.c_int32),
        ("total_bytes", ctypes.c_int32),
        ("page_size", ctypes.c_int32),
        ("page_tail", ctypes.c_int32),
    ]


class TkvAutotuneEntry(ctypes.Structure):
    _fields_ = [
        ("batch", ctypes.c_int32),
        ("seq_len_bucket", ctypes.c_int32),
        ("variant", ctypes.c_int32),
        ("num_splits", ctypes.c_int32),
        ("tile_tokens", ctypes.c_int32),
        ("min_blocks", ctypes.c_int32),
        ("hpw", ctypes.c_int32),
    ]


class TkvDecodePlanReq(ctypes.Structure):
    _fields_ = [
        ("struct_size", ctypes.c_uint32),
        ("batch_size", ctypes.c_int32),
        ("max_seq_len", ctypes.c_int32),
        ("num_q_heads", ctypes.c_int32),
        ("num_kv_heads", ctypes.c_int32),
        ("head_dim", ctypes.c_int32),
        ("k_bits", ctypes.c_int32),
        ("v_bits", ctypes.c_int32),
        ("num_sms", ctypes.c_int32),
        ("sliding_window", ctypes.c_int32),
        ("block_m", ctypes.c_int32),
        ("mma_allowed", ctypes.c_int32),
        ("hpw_override", ctypes.c_int32),
        ("decode_batch_invariant", ctypes.c_int32),
        ("decode_pick_batch", ctypes.c_int32),
        ("accept_invariant", ctypes.c_int32),
        ("tile_width_invariant", ctypes.c_int32),
        ("decode_length_heuristic", ctypes.c_int32),
        ("decode_balance", ctypes.c_int32),
        ("kv_tile_tokens", ctypes.c_int32),
        ("reference_seq_len", ctypes.c_int32),
        ("mtp_target_blocks", ctypes.c_int32),
        ("mtp_decode_splits_pin", ctypes.c_int32),
        ("mtp_window_split_keys", ctypes.c_int32),
        ("warp_reduce_max_splits", ctypes.c_int32),
        ("reduce_nchunk", ctypes.c_int32),
        ("single_final_capable", ctypes.c_int32),
        ("table", ctypes.POINTER(TkvAutotuneEntry)),
        ("table_len", ctypes.c_int32),
    ]


class TkvDecodePlan(ctypes.Structure):
    _fields_ = [
        ("variant", ctypes.c_int32),
        ("num_splits", ctypes.c_int32),
        ("tile_tokens", ctypes.c_int32),
        ("min_blocks", ctypes.c_int32),
        ("hpw", ctypes.c_int32),
        ("use_mma", ctypes.c_int32),
        ("balance_enabled", ctypes.c_int32),
        ("plan_items", ctypes.c_int32),
        ("plan_rows", ctypes.c_int32),
        ("reduce_kind", ctypes.c_int32),
        ("reduce_nchunk", ctypes.c_int32),
        ("capture_seq_len_bucket", ctypes.c_int32),
        ("mtp_closed_form_splits", ctypes.c_int32),
        ("mtp_most_splits", ctypes.c_int32),
    ]


class TkvRingPlanReq(ctypes.Structure):
    _fields_ = [
        ("struct_size", ctypes.c_uint32),
        ("enabled", ctypes.c_int32),
        ("head_dim", ctypes.c_int32),
        ("d_pad", ctypes.c_int32),
        ("k_bits", ctypes.c_int32),
        ("v_bits", ctypes.c_int32),
        ("num_kv_heads", ctypes.c_int32),
        ("num_layers", ctypes.c_int32),
        ("max_seqs", ctypes.c_int32),
        ("recent_ring_seqs_cap", ctypes.c_int32),
        ("pinned_w", ctypes.c_int32),
        ("drafts", ctypes.c_int32),
        ("max_tokens", ctypes.c_int32),
        ("page_size", ctypes.c_int32),
        ("kv_budget_bytes", ctypes.c_int64),
        ("sibling_bytes", ctypes.c_int64),
    ]


class TkvRingPlan(ctypes.Structure):
    _fields_ = [
        ("active", ctypes.c_int32),
        ("w", ctypes.c_int32),
        ("lanes", ctypes.c_int32),
        ("slot_keyed", ctypes.c_int32),
        ("entries_per_layer", ctypes.c_int64),
        ("total_ring_bytes", ctypes.c_int64),
        ("refusal_reason", ctypes.c_char * 128),
    ]


def load_lib():
    so_path = os.environ.get(
        "LIBTKV_SO",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "libtkv.so"),
    )
    lib = ctypes.CDLL(so_path)
    lib.tkv_compute_layout.argtypes = [
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.POINTER(TkvLayout),
    ]
    lib.tkv_compute_layout.restype = ctypes.c_int
    lib.tkv_plan_decode.argtypes = [ctypes.POINTER(TkvDecodePlanReq), ctypes.POINTER(TkvDecodePlan)]
    lib.tkv_plan_decode.restype = ctypes.c_int
    lib.tkv_plan_ring.argtypes = [ctypes.POINTER(TkvRingPlanReq), ctypes.POINTER(TkvRingPlan)]
    lib.tkv_plan_ring.restype = ctypes.c_int
    return lib


def test_layout_parity(lib):
    cases = 0
    for h_kv in (1, 2, 4, 6, 8, 12, 16):
        for head_dim in (64, 80, 96, 128, 192, 256, 512):
            for k_bw, v_bw in ((2, 2), (3, 3), (4, 4), (4, 2), (5, 4), (6, 4), (8, 4), (8, 8)):
                for ps in (0, 16, 64, 256):
                    py = fused_cs_layout(
                        h_kv,
                        packed_dim(k_bw, head_dim),
                        packed_dim(v_bw, head_dim),
                        page_size=ps if ps > 0 else None,
                    )
                    c_out = TkvLayout()
                    rc = lib.tkv_compute_layout(h_kv, head_dim, k_bw, v_bw, ps, ctypes.byref(c_out))
                    assert rc == 0, f"rc={rc}"
                    assert c_out.k_packed_off == py["k_packed_off"]
                    assert c_out.v_packed_off == py["v_packed_off"]
                    assert c_out.k_norm_off == py["k_norm_off"]
                    assert c_out.v_norm_off == py["v_norm_off"]
                    assert c_out.norm_stride == py["norm_stride"]
                    assert c_out.total_bytes == py["total_bytes"]
                    cases += 1
    print(f"[planner_parity] layout: {cases}/{cases} exact matches")


def test_decode_planner_parity(lib):
    cases = 0
    # 1. Static MMA & SIMT fallback heuristics across shapes, batches, lengths, bit widths, SM counts
    for num_sms in (128, 170):  # RTX 4090 (128), RTX 5090 (170)
        for h_kv, gqa in ((2, 8), (4, 8), (8, 4), (8, 8)):
            for k_bw, v_bw in ((2, 2), (4, 4), (5, 4), (6, 4), (8, 4), (4, 8), (8, 8)):
                for batch in (1, 2, 4, 8, 16, 64):
                    for seq_len in (128, 512, 1024, 2048, 8192, 32768, 131072):
                        for mma in (True, False):
                            py_pick = at._static_splits_heuristic(
                                batch * h_kv,
                                num_sms,
                                seq_len,
                                k_bw=k_bw,
                                v_bw=v_bw,
                                h_kv=h_kv,
                                mma=mma,
                            )
                            req = TkvDecodePlanReq(
                                struct_size=ctypes.sizeof(TkvDecodePlanReq),
                                batch_size=batch,
                                max_seq_len=seq_len,
                                num_q_heads=h_kv * gqa,
                                num_kv_heads=h_kv,
                                head_dim=128,
                                k_bits=k_bw,
                                v_bits=v_bw,
                                num_sms=num_sms,
                                sliding_window=0,
                                block_m=1,
                                mma_allowed=1 if mma else 0,
                                hpw_override=-1,
                                decode_length_heuristic=1,
                                decode_balance=1,
                                mtp_target_blocks=2,
                                mtp_window_split_keys=160,
                                warp_reduce_max_splits=8,
                                reduce_nchunk=1,
                                single_final_capable=1,
                            )
                            out = TkvDecodePlan()
                            assert lib.tkv_plan_decode(ctypes.byref(req), ctypes.byref(out)) == 0
                            py_var = 0 if py_pick[0] == _VARIANT_SPLITK else 1
                            assert out.variant == py_var
                            assert out.num_splits == py_pick[1], (
                                f"splits mismatch: C={out.num_splits} Py={py_pick[1]}"
                            )
                            assert out.tile_tokens == py_pick[2]
                            assert out.hpw == (-1 if py_pick[4] is None else py_pick[4])
                            assert out.balance_enabled == int(balance_enabled(batch))
                            assert out.plan_items == plan_items(batch, out.num_splits)
                            assert out.plan_rows == plan_rows(batch, out.num_splits)
                            assert out.capture_seq_len_bucket == representative_capture_seq_len(
                                seq_len
                            )
                            assert out.mtp_closed_form_splits == window_split_cap(
                                mtp_verify_closed_form_splits(batch, h_kv, num_sms), 0
                            )
                            assert out.mtp_most_splits == mtp_verify_most_splits(
                                batch, h_kv, num_sms
                            )
                            cases += 1

    # 2. Autotune table lookup + _bucket_holding_batch + _length_aware_splits
    py_table = {
        (1, 1024): (_VARIANT_SPLITK, 8, 4, 2, 1),
        (4, 1024): (_VARIANT_SPLITK, 4, 4, 2, 1),
        (16, 1024): (_VARIANT_SPLITK, 2, 4, 2, 1),
        (1, 4096): (_VARIANT_SPLITK, 16, 8, 2, 1),
        (4, 4096): (_VARIANT_SPLITK, 8, 16, 2, 8),  # MMA entry
        (1, 16384): (_VARIANT_SPLITK, 64, 16, 2, 8),
        (1, 32768): (_VARIANT_SWA_SPLITK, 16, 4, 2, 1),
    }
    c_entries = (TkvAutotuneEntry * len(py_table))()
    for i, ((bk, sl), (var, ns, tt, mb, hpw)) in enumerate(py_table.items()):
        c_entries[i] = TkvAutotuneEntry(
            batch=bk,
            seq_len_bucket=sl,
            variant=0 if var == _VARIANT_SPLITK else 1,
            num_splits=ns,
            tile_tokens=tt,
            min_blocks=-1 if mb is None else mb,
            hpw=-1 if hpw is None else hpw,
        )
    for batch in (1, 2, 3, 4, 8, 16, 32):
        for seq_len in (512, 1024, 3000, 4096, 12000, 20000, 65536):
            py_pick = at._select_picks(
                py_table,
                batch,
                batch * 8,
                128,
                max_seq_len=seq_len,
                H_kv=8,
                k_bw=4,
                v_bw=4,
                mma=True,
            )
            req = TkvDecodePlanReq(
                struct_size=ctypes.sizeof(TkvDecodePlanReq),
                batch_size=batch,
                max_seq_len=seq_len,
                num_q_heads=32,
                num_kv_heads=8,
                head_dim=128,
                k_bits=4,
                v_bits=4,
                num_sms=128,
                sliding_window=0,
                block_m=1,
                mma_allowed=1,
                hpw_override=-1,
                decode_length_heuristic=1,
                decode_balance=1,
                table=c_entries,
                table_len=len(py_table),
            )
            out = TkvDecodePlan()
            assert lib.tkv_plan_decode(ctypes.byref(req), ctypes.byref(out)) == 0
            py_var = 0 if py_pick[0] == _VARIANT_SPLITK else 1
            assert (out.variant, out.num_splits, out.tile_tokens, out.min_blocks, out.hpw) == (
                py_var,
                py_pick[1],
                py_pick[2],
                -1 if py_pick[3] is None else py_pick[3],
                -1 if py_pick[4] is None else py_pick[4],
            ), (
                f"table mismatch at B={batch} L={seq_len}: C={(out.variant, out.num_splits, out.tile_tokens, out.hpw)} Py={py_pick}"
            )
            cases += 1

    print(f"[planner_parity] decode: {cases}/{cases} exact matches")


def test_ring_planner_parity(lib):
    cases = 0
    for head_dim in (64, 80, 128, 256, 512):
        for k_bw, v_bw in ((2, 2), (4, 4), (8, 8)):
            for page_size in (16, 24, 256):
                for budget in (0, 2 * 1024**3, 16 * 1024**3):
                    refused = ring_refusal(
                        head_size=head_dim
                    ) is not None or not ring_serves_widths(k_bw, v_bw)
                    req = TkvRingPlanReq(
                        struct_size=ctypes.sizeof(TkvRingPlanReq),
                        enabled=1,
                        head_dim=head_dim,
                        d_pad=head_dim,
                        k_bits=k_bw,
                        v_bits=v_bw,
                        num_kv_heads=8,
                        num_layers=32,
                        max_seqs=32,
                        recent_ring_seqs_cap=0,
                        pinned_w=0,
                        drafts=4,
                        max_tokens=2048,
                        page_size=page_size,
                        kv_budget_bytes=budget,
                        sibling_bytes=0,
                    )
                    out = TkvRingPlan()
                    assert lib.tkv_plan_ring(ctypes.byref(req), ctypes.byref(out)) == 0
                    if refused:
                        assert out.active == 0 and len(out.refusal_reason) > 0
                    else:
                        shapes = {i: (8, head_dim) for i in range(32)}
                        py_plan = RingPlan.for_engine(
                            max_seqs=32,
                            max_tokens=2048,
                            shapes=shapes,
                            drafts=4,
                            page_size=page_size,
                            kv_budget_bytes=budget if budget > 0 else None,
                        )
                        assert out.active == 1
                        assert out.w == py_plan.w, f"w mismatch: C={out.w} Py={py_plan.w}"
                        assert out.lanes == py_plan.lanes
                        assert out.slot_keyed == int(py_plan.slot_keyed)
                        assert out.entries_per_layer == py_plan.rows
                        assert out.total_ring_bytes == py_plan.nbytes, (
                            f"bytes mismatch: C={out.total_ring_bytes} Py={py_plan.nbytes}"
                        )
                    cases += 1
    print(f"[planner_parity] ring:   {cases}/{cases} exact matches")


if __name__ == "__main__":
    lib = load_lib()
    test_layout_parity(lib)
    test_decode_planner_parity(lib)
    test_ring_planner_parity(lib)
    print("[planner_parity] ALL PASS")
