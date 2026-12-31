// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Ultra-thin CPython C-API shim (_tkv_capi) over standalone libtkv.so.
// ZERO libtorch, ZERO libc10, ZERO pybind11, ZERO CUDA headers.
// - PEP 489 multi-phase module init with Py_MOD_GIL_NOT_USED (free-threaded Python 3.14t safe).
// - Releases the GIL (Py_BEGIN_ALLOW_THREADS / Py_END_ALLOW_THREADS) around pure-C libtkv calls.
// - METH_FASTCALL + PyCapsule handles for minimal (~0.4 us) Python dispatch overhead.

#define PY_SSIZE_T_CLEAN
#include <Python.h>

#include "tkv.h"

#include <cstdint>
#include <cstring>
#include <type_traits>
#include <vector>

namespace {

constexpr const char* kCtxCap = "tkv_context_t";
constexpr const char* kCacheCap = "tkv_cache_t";
constexpr const char* kBoundCap = "tkv_bound_t";
constexpr const char* kRingModCap = "tkv_ring_mod_t";
constexpr const char* kQsaModCap = "tkv_qsa_mod_t";
constexpr const char* kMlaGlueCap = "tkv_mla_glue_mod_t";
constexpr const char* kKdaModCap = "tkv_kda_mod_t";
constexpr const char* kManifestCap = "tkv_manifest_t";
constexpr const char* kAutotuneCap = "tkv_autotune_table_t";
constexpr const char* kCalibCap = "tkv_calibration_t";
constexpr const char* kPrefillBf16Cap = "tkv_prefill_bf16_mod_t";
constexpr const char* kPrefillInt8Cap = "tkv_prefill_int8_mod_t";
constexpr const char* kLayerCap = "tkv_layer_t";

PyObject* g_str_data_ptr = nullptr;

inline bool check_tkv(tkv_status_t st)
{
    if (st == TKV_OK) return true;
    PyErr_Format(PyExc_RuntimeError, "libtkv error %d: %s", (int)st, tkv_last_error());
    return false;
}

inline bool to_ptr(PyObject* obj, void** out)
{
    if (obj == Py_None) {
        *out = nullptr;
        return true;
    }
    if (PyLong_Check(obj)) {
        *out = PyLong_AsVoidPtr(obj);
        return !PyErr_Occurred();
    }
    PyObject* res = PyObject_CallMethodNoArgs(obj, g_str_data_ptr);
    if (!res) return false;
    *out = PyLong_AsVoidPtr(res);
    Py_DECREF(res);
    return !PyErr_Occurred();
}

void del_ctx(PyObject* cap)
{
    if (auto* p = static_cast<tkv_context_t*>(PyCapsule_GetPointer(cap, kCtxCap)))
        tkv_context_destroy(p);
}
void del_cache(PyObject* cap)
{
    if (auto* p = static_cast<tkv_cache_t*>(PyCapsule_GetPointer(cap, kCacheCap)))
        tkv_cache_destroy(p);
}
void del_bound(PyObject* cap)
{
    if (auto* p = static_cast<tkv_bound_t*>(PyCapsule_GetPointer(cap, kBoundCap)))
        tkv_bound_destroy(p);
}
void del_ring_mod(PyObject* cap)
{
    if (auto* p = static_cast<tkv_ring_mod_t*>(PyCapsule_GetPointer(cap, kRingModCap)))
        tkv_ring_mod_destroy(p);
}
void del_qsa_mod(PyObject* cap)
{
    if (auto* p = static_cast<tkv_qsa_mod_t*>(PyCapsule_GetPointer(cap, kQsaModCap)))
        tkv_qsa_mod_destroy(p);
}
void del_mla_glue(PyObject* cap)
{
    if (auto* p = static_cast<tkv_mla_glue_mod_t*>(PyCapsule_GetPointer(cap, kMlaGlueCap)))
        tkv_mla_glue_destroy(p);
}
void del_kda_mod(PyObject* cap)
{
    if (auto* p = static_cast<tkv_kda_mod_t*>(PyCapsule_GetPointer(cap, kKdaModCap)))
        tkv_kda_mod_destroy(p);
}
void del_prefill_bf16(PyObject* cap)
{
    if (auto* p = static_cast<tkv_prefill_bf16_mod_t*>(PyCapsule_GetPointer(cap, kPrefillBf16Cap)))
        tkv_prefill_bf16_mod_destroy(p);
}
void del_prefill_int8(PyObject* cap)
{
    if (auto* p = static_cast<tkv_prefill_int8_mod_t*>(PyCapsule_GetPointer(cap, kPrefillInt8Cap)))
        tkv_prefill_int8_mod_destroy(p);
}
void del_layer(PyObject* cap)
{
    if (auto* p = static_cast<tkv_layer_t*>(PyCapsule_GetPointer(cap, kLayerCap)))
        tkv_layer_destroy(p);
}
void del_manifest(PyObject* cap)
{
    if (auto* p = static_cast<tkv_manifest_t*>(PyCapsule_GetPointer(cap, kManifestCap)))
        tkv_manifest_destroy(p);
}
void del_autotune(PyObject* cap)
{
    if (auto* p = static_cast<tkv_autotune_table_t*>(PyCapsule_GetPointer(cap, kAutotuneCap)))
        tkv_autotune_table_destroy(p);
}
void del_calib(PyObject* cap)
{
    if (auto* p = static_cast<tkv_calibration_t*>(PyCapsule_GetPointer(cap, kCalibCap)))
        tkv_calibration_destroy(p);
}

// ── Pure-C++ Planners (host-only, GIL-free) ──

PyObject* py_compute_layout(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 5) {
        PyErr_SetString(PyExc_TypeError,
                        "compute_layout(num_kv_heads, head_dim, k_bits, v_bits, page_size)");
        return nullptr;
    }
    int32_t h_kv = (int32_t)PyLong_AsLong(args[0]);
    int32_t hd = (int32_t)PyLong_AsLong(args[1]);
    int32_t kb = (int32_t)PyLong_AsLong(args[2]);
    int32_t vb = (int32_t)PyLong_AsLong(args[3]);
    int32_t ps = (int32_t)PyLong_AsLong(args[4]);
    if (PyErr_Occurred()) return nullptr;

    tkv_layout_t lay{};
    tkv_status_t st = tkv_compute_layout(h_kv, hd, kb, vb, ps, &lay);
    if (!check_tkv(st)) return nullptr;
    return Py_BuildValue("(iiiiiiiiiiiiii)",
                         lay.layout_version, lay.k_packed_dim, lay.v_packed_dim,
                         lay.k_packed_off, lay.v_packed_off, lay.k_norm_off, lay.v_norm_off,
                         lay.norm_stride, lay.code_stride, lay.total_bytes,
                         lay.page_size, lay.page_tail, lay.padded_dim, lay.lane_dim);
}

PyObject* py_plan_decode_static(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 15) {
        PyErr_SetString(PyExc_TypeError, "plan_decode_static expects 15 args");
        return nullptr;
    }
    tkv_decode_plan_req_t req{};
    req.struct_size = sizeof(req);
    req.batch_size = (int32_t)PyLong_AsLong(args[0]);
    req.max_seq_len = (int32_t)PyLong_AsLong(args[1]);
    req.num_q_heads = (int32_t)PyLong_AsLong(args[2]);
    req.num_kv_heads = (int32_t)PyLong_AsLong(args[3]);
    req.head_dim = (int32_t)PyLong_AsLong(args[4]);
    req.k_bits = (int32_t)PyLong_AsLong(args[5]);
    req.v_bits = (int32_t)PyLong_AsLong(args[6]);
    req.num_sms = (int32_t)PyLong_AsLong(args[7]);
    req.mma_allowed = (int32_t)PyLong_AsLong(args[8]);
    req.hpw_override = (int32_t)PyLong_AsLong(args[9]);
    req.decode_batch_invariant = (int32_t)PyLong_AsLong(args[10]);
    req.decode_pick_batch = (int32_t)PyLong_AsLong(args[11]);
    req.accept_invariant = (int32_t)PyLong_AsLong(args[12]);
    req.tile_width_invariant = (int32_t)PyLong_AsLong(args[13]);
    req.kv_tile_tokens = (int32_t)PyLong_AsLong(args[14]);
    req.block_m = 1;
    req.decode_length_heuristic = 1;
    req.decode_balance = 1;
    if (PyErr_Occurred()) return nullptr;

    tkv_decode_plan_t out{};
    if (!check_tkv(tkv_plan_decode(&req, &out))) return nullptr;
    return Py_BuildValue("(iiiii)", out.variant, out.num_splits, out.tile_tokens,
                         out.min_blocks, out.hpw);
}

// ── Context & Cache ──

PyObject* py_context_create(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs < 9 || nargs > 10) {
        PyErr_SetString(PyExc_TypeError,
                        "context_create(num_q_heads, num_kv_heads, head_dim, k_bits, v_bits, "
                        "page_size, sliding_window, cs_fatbin, dec_fatbin[, device_id])");
        return nullptr;
    }
    tkv_config_t cfg{};
    cfg.struct_size = sizeof(cfg);
    cfg.num_q_heads = (int32_t)PyLong_AsLong(args[0]);
    cfg.num_kv_heads = (int32_t)PyLong_AsLong(args[1]);
    cfg.head_dim = (int32_t)PyLong_AsLong(args[2]);
    cfg.k_bits = (int32_t)PyLong_AsLong(args[3]);
    cfg.v_bits = (int32_t)PyLong_AsLong(args[4]);
    cfg.page_size = (int32_t)PyLong_AsLong(args[5]);
    cfg.sliding_window = (int32_t)PyLong_AsLong(args[6]);
    cfg.compress_store_fatbin = PyUnicode_AsUTF8(args[7]);
    cfg.decode_fatbin = PyUnicode_AsUTF8(args[8]);
    cfg.device_id = nargs == 10 ? (int32_t)PyLong_AsLong(args[9]) : 0;
    if (PyErr_Occurred()) return nullptr;

    tkv_context_t* ctx = nullptr;
    tkv_status_t st;
    Py_BEGIN_ALLOW_THREADS
    st = tkv_context_create(&cfg, &ctx);
    Py_END_ALLOW_THREADS
    if (!check_tkv(st)) return nullptr;
    return PyCapsule_New(ctx, kCtxCap, del_ctx);
}

PyObject* py_cache_wrap(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 5) {
        PyErr_SetString(PyExc_TypeError,
                        "cache_wrap(ctx, kv_ptr_or_tensor, num_pages, page_stride_bytes, token_stride_bytes)");
        return nullptr;
    }
    auto* ctx = static_cast<tkv_context_t*>(PyCapsule_GetPointer(args[0], kCtxCap));
    if (!ctx) return nullptr;
    void* ptr = nullptr;
    if (!to_ptr(args[1], &ptr)) return nullptr;
    int64_t num_pages = PyLong_AsLongLong(args[2]);
    int64_t page_stride = PyLong_AsLongLong(args[3]);
    int64_t token_stride = PyLong_AsLongLong(args[4]);
    if (PyErr_Occurred()) return nullptr;

    tkv_cache_t* cache = nullptr;
    if (!check_tkv(tkv_cache_wrap(ctx, ptr, num_pages, page_stride, token_stride, &cache)))
        return nullptr;
    return PyCapsule_New(cache, kCacheCap, del_cache);
}

// ── Hot-path kernel launches (METH_FASTCALL + GIL released during CUDA launch) ──

PyObject* py_compress_store(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 8) {
        PyErr_SetString(PyExc_TypeError,
                        "compress_store(ctx, cache, key, value, slot_mapping, num_tokens, split_sides, stream)");
        return nullptr;
    }
    auto* ctx = static_cast<tkv_context_t*>(PyCapsule_GetPointer(args[0], kCtxCap));
    auto* cache = static_cast<tkv_cache_t*>(PyCapsule_GetPointer(args[1], kCacheCap));
    if (!ctx || !cache) return nullptr;

    tkv_compress_store_args_t a{};
    a.struct_size = sizeof(a);
    void *kp = nullptr, *vp = nullptr, *sp = nullptr, *st = nullptr;
    if (!to_ptr(args[2], &kp) || !to_ptr(args[3], &vp) || !to_ptr(args[4], &sp) || !to_ptr(args[7], &st))
        return nullptr;
    a.key = kp;
    a.value = vp;
    a.slot_mapping = static_cast<const int64_t*>(sp);
    a.num_tokens = (int32_t)PyLong_AsLong(args[5]);
    a.split_sides = (int32_t)PyLong_AsLong(args[6]);
    a.stream = st;
    if (PyErr_Occurred()) return nullptr;

    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_compress_store(ctx, cache, &a);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_attn_decode(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 11) {
        PyErr_SetString(PyExc_TypeError,
                        "attn_decode(ctx, cache, q, out, page_indices, page_indptr, last_page_len, "
                        "batch_size, max_seq_len, num_splits, stream)");
        return nullptr;
    }
    auto* ctx = static_cast<tkv_context_t*>(PyCapsule_GetPointer(args[0], kCtxCap));
    auto* cache = static_cast<tkv_cache_t*>(PyCapsule_GetPointer(args[1], kCacheCap));
    if (!ctx || !cache) return nullptr;

    tkv_decode_args_t a{};
    a.struct_size = sizeof(a);
    void *qp = nullptr, *op = nullptr, *pi = nullptr, *pind = nullptr, *lpl = nullptr, *st = nullptr;
    if (!to_ptr(args[2], &qp) || !to_ptr(args[3], &op) || !to_ptr(args[4], &pi)
        || !to_ptr(args[5], &pind) || !to_ptr(args[6], &lpl) || !to_ptr(args[10], &st))
        return nullptr;
    a.q = qp;
    a.out = op;
    a.page_indices = static_cast<const int32_t*>(pi);
    a.page_indptr = static_cast<const int32_t*>(pind);
    a.last_page_len = static_cast<const int32_t*>(lpl);
    a.batch_size = (int32_t)PyLong_AsLong(args[7]);
    a.max_seq_len = (int32_t)PyLong_AsLong(args[8]);
    a.num_splits = (int32_t)PyLong_AsLong(args[9]);
    a.stream = st;
    if (PyErr_Occurred()) return nullptr;

    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_attn_decode(ctx, cache, &a);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

// ── BoundStep Recording & Replay ──

PyObject* py_bound_begin_record(PyObject*, PyObject*)
{
    if (!check_tkv(tkv_bound_begin_record())) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_bound_end_record(PyObject*, PyObject*)
{
    tkv_bound_t* b = nullptr;
    if (!check_tkv(tkv_bound_end_record(&b))) return nullptr;
    return PyCapsule_New(b, kBoundCap, del_bound);
}

PyObject* py_bound_num_launches(PyObject*, PyObject* arg)
{
    auto* b = static_cast<tkv_bound_t*>(PyCapsule_GetPointer(arg, kBoundCap));
    if (!b) return nullptr;
    return PyLong_FromLong(tkv_bound_num_launches(b));
}

PyObject* py_bound_run(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 2) {
        PyErr_SetString(PyExc_TypeError, "bound_run(bound, stream)");
        return nullptr;
    }
    auto* b = static_cast<tkv_bound_t*>(PyCapsule_GetPointer(args[0], kBoundCap));
    if (!b) return nullptr;
    void* st = nullptr;
    if (!to_ptr(args[1], &st)) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_bound_run(b, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

// ── Native CUDA Ring Staging ──

PyObject* py_ring_mod_load(PyObject*, PyObject* arg)
{
    const char* path = PyUnicode_AsUTF8(arg);
    if (!path) return nullptr;
    tkv_ring_mod_t* mod = nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_ring_mod_load(path, &mod);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyCapsule_New(mod, kRingModCap, del_ring_mod);
}

PyObject* py_ring_stage_claim(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 14) {
        PyErr_SetString(PyExc_TypeError, "ring_stage_claim expects 14 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_ring_mod_t*>(PyCapsule_GetPointer(args[0], kRingModCap));
    if (!mod) return nullptr;
    void *sp = nullptr, *pp = nullptr, *ep = nullptr, *lp = nullptr, *tp = nullptr, *cp = nullptr,
         *rp = nullptr, *st = nullptr;
    if (!to_ptr(args[1], &sp) || !to_ptr(args[2], &pp) || !to_ptr(args[3], &ep)
        || !to_ptr(args[4], &lp) || !to_ptr(args[5], &tp) || !to_ptr(args[6], &cp)
        || !to_ptr(args[7], &rp) || !to_ptr(args[13], &st))
        return nullptr;
    int32_t n = (int32_t)PyLong_AsLong(args[8]);
    int64_t rows = PyLong_AsLongLong(args[9]);
    int64_t w = PyLong_AsLongLong(args[10]);
    int64_t k_chunks = PyLong_AsLongLong(args[11]);
    int64_t lanes = PyLong_AsLongLong(args[12]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_ring_stage_claim(mod, static_cast<const int64_t*>(sp), static_cast<const int64_t*>(pp),
                              static_cast<const int64_t*>(ep), static_cast<const int64_t*>(lp),
                              static_cast<int32_t*>(tp), static_cast<int64_t*>(cp),
                              static_cast<int64_t*>(rp), n, rows, w, k_chunks, lanes, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_ring_stage_tag(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 7) {
        PyErr_SetString(PyExc_TypeError, "ring_stage_tag expects 7 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_ring_mod_t*>(PyCapsule_GetPointer(args[0], kRingModCap));
    if (!mod) return nullptr;
    void *sp = nullptr, *tp = nullptr, *cp = nullptr, *rp = nullptr, *st = nullptr;
    if (!to_ptr(args[1], &sp) || !to_ptr(args[2], &tp) || !to_ptr(args[3], &cp)
        || !to_ptr(args[4], &rp) || !to_ptr(args[6], &st))
        return nullptr;
    int32_t n = (int32_t)PyLong_AsLong(args[5]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_ring_stage_tag(mod, static_cast<const int64_t*>(sp), static_cast<int32_t*>(tp),
                            static_cast<int64_t*>(cp), static_cast<int64_t*>(rp), n, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

// ── Assets: Manifest, Autotune JSON, Calibration JSON ──

PyObject* py_manifest_open(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs < 1 || nargs > 2) {
        PyErr_SetString(PyExc_TypeError, "manifest_open(json_path[, fatbin_dir])");
        return nullptr;
    }
    const char* path = PyUnicode_AsUTF8(args[0]);
    const char* dir = (nargs == 2 && args[1] != Py_None) ? PyUnicode_AsUTF8(args[1]) : nullptr;
    if (PyErr_Occurred()) return nullptr;
    tkv_manifest_t* m = nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_manifest_open(path, dir, &m);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyCapsule_New(m, kManifestCap, del_manifest);
}

PyObject* py_manifest_resolve(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 2) {
        PyErr_SetString(PyExc_TypeError, "manifest_resolve(manifest, key)");
        return nullptr;
    }
    auto* m = static_cast<tkv_manifest_t*>(PyCapsule_GetPointer(args[0], kManifestCap));
    const char* key = PyUnicode_AsUTF8(args[1]);
    if (!m || !key) return nullptr;
    char buf[4096];
    if (!check_tkv(tkv_manifest_resolve(m, key, buf, sizeof(buf)))) return nullptr;
    return PyUnicode_FromString(buf);
}

PyObject* py_autotune_table_load(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 7) {
        PyErr_SetString(PyExc_TypeError,
                        "autotune_table_load(json_path, h_kv, h_q, head_dim, k_bw, v_bw, block_m)");
        return nullptr;
    }
    const char* path = PyUnicode_AsUTF8(args[0]);
    int32_t h_kv = (int32_t)PyLong_AsLong(args[1]);
    int32_t h_q = (int32_t)PyLong_AsLong(args[2]);
    int32_t hd = (int32_t)PyLong_AsLong(args[3]);
    int32_t k_bw = (int32_t)PyLong_AsLong(args[4]);
    int32_t v_bw = (int32_t)PyLong_AsLong(args[5]);
    int32_t bm = (int32_t)PyLong_AsLong(args[6]);
    if (PyErr_Occurred()) return nullptr;
    tkv_autotune_table_t* t = nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_autotune_table_load(path, h_kv, h_q, hd, k_bw, v_bw, bm, &t);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyCapsule_New(t, kAutotuneCap, del_autotune);
}

PyObject* py_autotune_table_len(PyObject*, PyObject* arg)
{
    auto* t = static_cast<tkv_autotune_table_t*>(PyCapsule_GetPointer(arg, kAutotuneCap));
    if (!t) return nullptr;
    int32_t len = 0;
    (void)tkv_autotune_table_entries(t, &len);
    return PyLong_FromLong(len);
}

PyObject* py_calibration_load(PyObject*, PyObject* arg)
{
    const char* path = PyUnicode_AsUTF8(arg);
    if (!path) return nullptr;
    tkv_calibration_t* c = nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_calibration_load(path, &c);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyCapsule_New(c, kCalibCap, del_calib);
}

PyObject* py_calibration_scale_inv_len(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 3) {
        PyErr_SetString(PyExc_TypeError, "calibration_scale_inv_len(calib, layer_idx, is_v)");
        return nullptr;
    }
    auto* c = static_cast<tkv_calibration_t*>(PyCapsule_GetPointer(args[0], kCalibCap));
    if (!c) return nullptr;
    int32_t layer = (int32_t)PyLong_AsLong(args[1]);
    int32_t is_v = (int32_t)PyLong_AsLong(args[2]);
    if (PyErr_Occurred()) return nullptr;
    int32_t n = 0;
    if (!check_tkv(tkv_calibration_get_scale_inv(c, layer, is_v, nullptr, 0, &n))) return nullptr;
    return PyLong_FromLong(n);
}

// ── Phase 2: QSA + MLA ──

PyObject* py_qsa_mod_load(PyObject*, PyObject* arg)
{
    const char* path = PyUnicode_AsUTF8(arg);
    if (!path) return nullptr;
    tkv_qsa_mod_t* mod = nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_qsa_mod_load(path, &mod);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyCapsule_New(mod, kQsaModCap, del_qsa_mod);
}

PyObject* py_qsa_sparse_topk_ids(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 15) {
        PyErr_SetString(PyExc_TypeError, "qsa_sparse_topk_ids expects 15 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_qsa_mod_t*>(PyCapsule_GetPointer(args[0], kQsaModCap));
    if (!mod) return nullptr;
    void *sp = nullptr, *vp = nullptr, *lp = nullptr, *op = nullptr, *st = nullptr;
    if (!to_ptr(args[1], &sp) || !to_ptr(args[2], &vp) || !to_ptr(args[3], &lp)
        || !to_ptr(args[4], &op) || !to_ptr(args[14], &st))
        return nullptr;
    int32_t rows = (int32_t)PyLong_AsLong(args[5]);
    int32_t entries = (int32_t)PyLong_AsLong(args[6]);
    int64_t ss = PyLong_AsLongLong(args[7]);
    int64_t vs = PyLong_AsLongLong(args[8]);
    int64_t os = PyLong_AsLongLong(args[9]);
    int32_t k = (int32_t)PyLong_AsLong(args[10]);
    int64_t base = PyLong_AsLongLong(args[11]);
    int32_t idx_ord = (int32_t)PyLong_AsLong(args[12]);
    int32_t live64 = (int32_t)PyLong_AsLong(args[13]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_qsa_sparse_topk_ids(mod, static_cast<const float*>(sp),
                                 static_cast<const uint8_t*>(vp), lp,
                                 static_cast<int64_t*>(op), rows, entries, ss, vs, os, k, base,
                                 idx_ord, live64, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_plan_mla_decode(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 8) {
        PyErr_SetString(PyExc_TypeError, "plan_mla_decode expects 8 args");
        return nullptr;
    }
    tkv_mla_plan_req_t req{};
    req.struct_size = sizeof(req);
    req.batch_size = (int32_t)PyLong_AsLong(args[0]);
    req.max_seq_len = (int32_t)PyLong_AsLong(args[1]);
    req.num_heads = (int32_t)PyLong_AsLong(args[2]);
    req.gqa_ratio = (int32_t)PyLong_AsLong(args[3]);
    req.num_sms = (int32_t)PyLong_AsLong(args[4]);
    req.wide_ready = (int32_t)PyLong_AsLong(args[5]);
    req.streamk_ready = (int32_t)PyLong_AsLong(args[6]);
    req.latent_mma = (int32_t)PyLong_AsLong(args[7]);
    if (PyErr_Occurred()) return nullptr;
    tkv_mla_plan_t out{};
    if (!check_tkv(tkv_plan_mla_decode(&req, &out))) return nullptr;
    return Py_BuildValue("(iii)", out.body, out.num_splits, out.tile_tokens);
}

PyObject* py_mla_glue_load(PyObject*, PyObject* arg)
{
    const char* path = PyUnicode_AsUTF8(arg);
    if (!path) return nullptr;
    tkv_mla_glue_mod_t* mod = nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_mla_glue_load(path, &mod);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyCapsule_New(mod, kMlaGlueCap, del_mla_glue);
}

PyObject* py_mla_output_gate_bf16(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 15) {
        PyErr_SetString(PyExc_TypeError, "mla_output_gate_bf16 expects 15 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_mla_glue_mod_t*>(PyCapsule_GetPointer(args[0], kMlaGlueCap));
    if (!mod) return nullptr;
    void *vp = nullptr, *lp = nullptr, *op = nullptr, *st = nullptr;
    if (!to_ptr(args[1], &vp) || !to_ptr(args[2], &lp) || !to_ptr(args[3], &op) || !to_ptr(args[14], &st))
        return nullptr;
    int32_t t = (int32_t)PyLong_AsLong(args[4]), h = (int32_t)PyLong_AsLong(args[5]),
            w = (int32_t)PyLong_AsLong(args[6]), hw = (int32_t)PyLong_AsLong(args[13]);
    int64_t vt = PyLong_AsLongLong(args[7]), vh = PyLong_AsLongLong(args[8]),
            vl = PyLong_AsLongLong(args[9]), gt = PyLong_AsLongLong(args[10]),
            gh = PyLong_AsLongLong(args[11]), gl = PyLong_AsLongLong(args[12]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_mla_output_gate_bf16(mod, vp, lp, op, t, h, w, vt, vh, vl, gt, gh, gl, hw, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_mla_prepare_query_bf16(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 18) {
        PyErr_SetString(PyExc_TypeError, "mla_prepare_query_bf16 expects 18 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_mla_glue_mod_t*>(PyCapsule_GetPointer(args[0], kMlaGlueCap));
    if (!mod) return nullptr;
    void *xp = nullptr, *pep = nullptr, *sp = nullptr, *scp = nullptr, *rp = nullptr, *st = nullptr;
    if (!to_ptr(args[1], &xp) || !to_ptr(args[2], &pep) || !to_ptr(args[3], &sp)
        || !to_ptr(args[4], &scp) || !to_ptr(args[5], &rp) || !to_ptr(args[17], &st))
        return nullptr;
    int32_t b = (int32_t)PyLong_AsLong(args[6]), h = (int32_t)PyLong_AsLong(args[7]),
            w = (int32_t)PyLong_AsLong(args[8]), rw = (int32_t)PyLong_AsLong(args[9]);
    int64_t xs0 = PyLong_AsLongLong(args[10]), xs1 = PyLong_AsLongLong(args[11]),
            xs2 = PyLong_AsLongLong(args[12]), ps0 = PyLong_AsLongLong(args[13]),
            ps1 = PyLong_AsLongLong(args[14]), ps2 = PyLong_AsLongLong(args[15]),
            ss = PyLong_AsLongLong(args[16]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_mla_prepare_query_bf16(mod, xp, pep, static_cast<const float*>(sp),
                                    static_cast<float*>(scp), rp, b, h, w, rw,
                                    xs0, xs1, xs2, ps0, ps1, ps2, ss, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_mla_rope_bf16(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 22) {
        PyErr_SetString(PyExc_TypeError, "mla_rope_bf16 expects 22 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_mla_glue_mod_t*>(PyCapsule_GetPointer(args[0], kMlaGlueCap));
    if (!mod) return nullptr;
    void *qp = nullptr, *kp = nullptr, *pp = nullptr, *cp = nullptr, *sp = nullptr,
         *oqp = nullptr, *okp = nullptr, *st = nullptr;
    if (!to_ptr(args[1], &qp) || !to_ptr(args[2], &kp) || !to_ptr(args[3], &pp)
        || !to_ptr(args[4], &cp) || !to_ptr(args[5], &sp) || !to_ptr(args[6], &oqp)
        || !to_ptr(args[7], &okp) || !to_ptr(args[21], &st))
        return nullptr;
    int32_t n = (int32_t)PyLong_AsLong(args[8]), h = (int32_t)PyLong_AsLong(args[9]),
            w = (int32_t)PyLong_AsLong(args[10]), r = (int32_t)PyLong_AsLong(args[11]),
            il = (int32_t)PyLong_AsLong(args[19]), p64 = (int32_t)PyLong_AsLong(args[20]);
    int64_t tr = PyLong_AsLongLong(args[12]), qr = PyLong_AsLongLong(args[13]),
            qh = PyLong_AsLongLong(args[14]), kr = PyLong_AsLongLong(args[15]),
            pr = PyLong_AsLongLong(args[16]), cr = PyLong_AsLongLong(args[17]),
            sr = PyLong_AsLongLong(args[18]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_mla_rope_bf16(mod, qp, kp, pp, static_cast<const float*>(cp),
                           static_cast<const float*>(sp), oqp, okp, n, h, w, r, tr,
                           qr, qh, kr, pr, cr, sr, il, p64, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

// ── Phase 3: KDA ──

PyObject* py_plan_kda_step(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 5) {
        PyErr_SetString(PyExc_TypeError, "plan_kda_step expects 5 args");
        return nullptr;
    }
    tkv_kda_plan_req_t req{};
    req.struct_size = sizeof(req);
    req.batch_size = (int32_t)PyLong_AsLong(args[0]);
    req.max_tokens_per_seq = (int32_t)PyLong_AsLong(args[1]);
    req.key_dim = (int32_t)PyLong_AsLong(args[2]);
    req.value_dim = (int32_t)PyLong_AsLong(args[3]);
    req.is_speculative = (int32_t)PyLong_AsLong(args[4]);
    if (PyErr_Occurred()) return nullptr;
    tkv_kda_plan_t out{};
    if (!check_tkv(tkv_plan_kda_step(&req, &out))) return nullptr;
    return Py_BuildValue("(iiii)", out.mode, out.token_tile, out.num_chunks,
                         out.supports_fast_decode_logits);
}

PyObject* py_kda_mod_load(PyObject*, PyObject* arg)
{
    const char* path = PyUnicode_AsUTF8(arg);
    if (!path) return nullptr;
    tkv_kda_mod_t* mod = nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_kda_mod_load(path, &mod);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyCapsule_New(mod, kKdaModCap, del_kda_mod);
}

PyObject* py_kda_decode_logits_bf16(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 29) {
        PyErr_SetString(PyExc_TypeError, "kda_decode_logits_bf16 expects 29 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_kda_mod_t*>(PyCapsule_GetPointer(args[0], kKdaModCap));
    if (!mod) return nullptr;
    void *qp = nullptr, *kp = nullptr, *vp = nullptr, *gp = nullptr, *bp = nullptr,
         *ap = nullptr, *dp = nullptr, *stp = nullptr, *slp = nullptr, *op = nullptr, *str = nullptr;
    if (!to_ptr(args[1], &qp) || !to_ptr(args[2], &kp) || !to_ptr(args[3], &vp)
        || !to_ptr(args[4], &gp) || !to_ptr(args[5], &bp) || !to_ptr(args[6], &ap)
        || !to_ptr(args[7], &dp) || !to_ptr(args[8], &stp) || !to_ptr(args[9], &slp)
        || !to_ptr(args[10], &op) || !to_ptr(args[28], &str))
        return nullptr;
    int32_t b = (int32_t)PyLong_AsLong(args[11]), h = (int32_t)PyLong_AsLong(args[12]),
            hv = (int32_t)PyLong_AsLong(args[13]), dk = (int32_t)PyLong_AsLong(args[14]),
            dv = (int32_t)PyLong_AsLong(args[15]), hl = (int32_t)PyLong_AsLong(args[24]),
            un = (int32_t)PyLong_AsLong(args[26]), s64 = (int32_t)PyLong_AsLong(args[27]);
    int64_t qr = PyLong_AsLongLong(args[16]), kr = PyLong_AsLongLong(args[17]),
            vr = PyLong_AsLongLong(args[18]), gr = PyLong_AsLongLong(args[19]),
            br = PyLong_AsLongLong(args[20]), bh = PyLong_AsLongLong(args[21]),
            ss = PyLong_AsLongLong(args[22]), sr = PyLong_AsLongLong(args[23]);
    float lb = (float)PyFloat_AsDouble(args[25]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_kda_decode_logits_bf16(
        mod, qp, kp, vp, gp, bp, static_cast<const float*>(ap), static_cast<const float*>(dp),
        static_cast<float*>(stp), slp, op, b, h, hv, dk, dv,
        qr, kr, vr, gr, br, bh, ss, sr, hl, lb, un, s64, str);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_kda_linear_chain_bf16(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 35) {
        PyErr_SetString(PyExc_TypeError, "kda_linear_chain_bf16 expects 35 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_kda_mod_t*>(PyCapsule_GetPointer(args[0], kKdaModCap));
    if (!mod) return nullptr;
    void *qp = nullptr, *kp = nullptr, *vp = nullptr, *gp = nullptr, *bp = nullptr,
         *ap = nullptr, *dp = nullptr, *stp = nullptr, *slp = nullptr, *op = nullptr, *str = nullptr;
    if (!to_ptr(args[1], &qp) || !to_ptr(args[2], &kp) || !to_ptr(args[3], &vp)
        || !to_ptr(args[4], &gp) || !to_ptr(args[5], &bp) || !to_ptr(args[6], &ap)
        || !to_ptr(args[7], &dp) || !to_ptr(args[8], &stp) || !to_ptr(args[9], &slp)
        || !to_ptr(args[10], &op) || !to_ptr(args[34], &str))
        return nullptr;
    int32_t b = (int32_t)PyLong_AsLong(args[11]), ts = (int32_t)PyLong_AsLong(args[12]),
            h = (int32_t)PyLong_AsLong(args[13]), hv = (int32_t)PyLong_AsLong(args[14]),
            dk = (int32_t)PyLong_AsLong(args[15]), dv = (int32_t)PyLong_AsLong(args[16]),
            hl = (int32_t)PyLong_AsLong(args[29]), un = (int32_t)PyLong_AsLong(args[31]),
            wb = (int32_t)PyLong_AsLong(args[32]), s64 = (int32_t)PyLong_AsLong(args[33]);
    int64_t qs = PyLong_AsLongLong(args[17]), qt = PyLong_AsLongLong(args[18]),
            ks = PyLong_AsLongLong(args[19]), kt = PyLong_AsLongLong(args[20]),
            vs = PyLong_AsLongLong(args[21]), vt = PyLong_AsLongLong(args[22]),
            gs = PyLong_AsLongLong(args[23]), gt = PyLong_AsLongLong(args[24]),
            bs = PyLong_AsLongLong(args[25]), bt = PyLong_AsLongLong(args[26]),
            ss = PyLong_AsLongLong(args[27]), sr = PyLong_AsLongLong(args[28]);
    float lb = (float)PyFloat_AsDouble(args[30]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_kda_linear_chain_bf16(
        mod, qp, kp, vp, gp, bp, static_cast<const float*>(ap), static_cast<const float*>(dp),
        static_cast<float*>(stp), slp, op, b, ts, h, hv, dk, dv,
        qs, qt, ks, kt, vs, vt, gs, gt, bs, bt, ss, sr, hl, lb, un, wb, s64, str);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_kda_causal_conv4_bf16(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 16) {
        PyErr_SetString(PyExc_TypeError, "kda_causal_conv4_bf16 expects 16 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_kda_mod_t*>(PyCapsule_GetPointer(args[0], kKdaModCap));
    if (!mod) return nullptr;
    void *xp = nullptr, *wp = nullptr, *pp = nullptr, *cup = nullptr, *slp = nullptr,
         *hip = nullptr, *op = nullptr, *str = nullptr;
    if (!to_ptr(args[1], &xp) || !to_ptr(args[2], &wp) || !to_ptr(args[3], &pp)
        || !to_ptr(args[4], &cup) || !to_ptr(args[5], &slp) || !to_ptr(args[6], &hip)
        || !to_ptr(args[7], &op) || !to_ptr(args[15], &str))
        return nullptr;
    int32_t b = (int32_t)PyLong_AsLong(args[8]), tt = (int32_t)PyLong_AsLong(args[9]),
            ch = (int32_t)PyLong_AsLong(args[10]);
    int64_t sxt = PyLong_AsLongLong(args[11]), swc = PyLong_AsLongLong(args[12]),
            spb = PyLong_AsLongLong(args[13]), spc = PyLong_AsLongLong(args[14]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_kda_causal_conv4_bf16(
        mod, xp, wp, pp, static_cast<const int32_t*>(cup), static_cast<const int32_t*>(slp),
        static_cast<const uint8_t*>(hip), op, b, tt, ch, sxt, swc, spb, spc, str);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_kda_varlen_prefill(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 31) {
        PyErr_SetString(PyExc_TypeError, "kda_varlen_prefill expects 31 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_kda_mod_t*>(PyCapsule_GetPointer(args[0], kKdaModCap));
    if (!mod) return nullptr;
    void *qp = nullptr, *kp = nullptr, *vp = nullptr, *gp = nullptr, *bp = nullptr,
         *ap = nullptr, *dp = nullptr, *stp = nullptr, *slp = nullptr, *cup = nullptr,
         *op = nullptr, *etp = nullptr, *eop = nullptr, *str = nullptr;
    if (!to_ptr(args[1], &qp) || !to_ptr(args[2], &kp) || !to_ptr(args[3], &vp)
        || !to_ptr(args[4], &gp) || !to_ptr(args[5], &bp) || !to_ptr(args[6], &ap)
        || !to_ptr(args[7], &dp) || !to_ptr(args[8], &stp) || !to_ptr(args[9], &slp)
        || !to_ptr(args[10], &cup) || !to_ptr(args[11], &op) || !to_ptr(args[12], &etp)
        || !to_ptr(args[13], &eop) || !to_ptr(args[30], &str))
        return nullptr;
    int32_t b = (int32_t)PyLong_AsLong(args[14]), h = (int32_t)PyLong_AsLong(args[15]),
            hv = (int32_t)PyLong_AsLong(args[16]), dk = (int32_t)PyLong_AsLong(args[17]),
            dv = (int32_t)PyLong_AsLong(args[18]), er = (int32_t)PyLong_AsLong(args[20]),
            el = (int32_t)PyLong_AsLong(args[22]), hl = (int32_t)PyLong_AsLong(args[23]),
            un = (int32_t)PyLong_AsLong(args[25]), iod = (int32_t)PyLong_AsLong(args[26]),
            bd = (int32_t)PyLong_AsLong(args[27]), s64 = (int32_t)PyLong_AsLong(args[28]),
            c64 = (int32_t)PyLong_AsLong(args[29]);
    int64_t sr = PyLong_AsLongLong(args[19]), es = PyLong_AsLongLong(args[21]);
    float lb = (float)PyFloat_AsDouble(args[24]);
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_kda_varlen_prefill(
        mod, qp, kp, vp, gp, bp, static_cast<const float*>(ap), static_cast<const float*>(dp),
        static_cast<float*>(stp), slp, cup, op, static_cast<const int32_t*>(etp),
        static_cast<float*>(eop), b, h, hv, dk, dv, sr, er, es, el, hl, lb, un, iod, bd,
        s64, c64, str);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

// ── Prefill (BF16 + INT8) & BoundLayer ──

PyObject* py_prefill_bf16_mod_load(PyObject*, PyObject* arg)
{
    const char* path = PyUnicode_AsUTF8(arg);
    if (!path) return nullptr;
    tkv_prefill_bf16_mod_t* mod = nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_prefill_bf16_mod_load(path, &mod);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyCapsule_New(mod, kPrefillBf16Cap, del_prefill_bf16);
}

PyObject* py_prefill_bf16_get_meta(PyObject*, PyObject* arg)
{
    auto* mod = static_cast<tkv_prefill_bf16_mod_t*>(PyCapsule_GetPointer(arg, kPrefillBf16Cap));
    if (!mod) return nullptr;
    tkv_prefill_bf16_meta_t m{};
    if (!check_tkv(tkv_prefill_bf16_get_meta(mod, &m))) return nullptr;
    PyObject* d = PyDict_New();
    if (!d) return nullptr;
    auto set = [&](const char* k, int32_t v) {
        PyObject* o = PyLong_FromLong(v);
        if (!o || PyDict_SetItemString(d, k, o) < 0) {
            Py_XDECREF(o);
            return false;
        }
        Py_DECREF(o);
        return true;
    };
    if (!set("abi", m.abi) || !set("head_dim", m.head_dim) || !set("kv_fmt", m.kv_fmt)
        || !set("tile_m", m.tile_m) || !set("tile_n", m.tile_n) || !set("threads", m.threads)
        || !set("smem", m.smem) || !set("softcap", m.softcap) || !set("alibi", m.alibi)
        || !set("relbias", m.relbias) || !set("params_bytes", m.params_bytes)
        || !set("bw_k", m.bw_k) || !set("bw_v", m.bw_v) || !set("pair_k", m.pair_k)
        || !set("pair_v", m.pair_v)) {
        Py_DECREF(d);
        return nullptr;
    }
    return d;
}

PyObject* py_attn_prefill_bf16(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 47 && nargs != 48) {
        PyErr_SetString(PyExc_TypeError, "attn_prefill_bf16 expects 47 or 48 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_prefill_bf16_mod_t*>(PyCapsule_GetPointer(args[0], kPrefillBf16Cap));
    if (!mod) return nullptr;
    tkv_prefill_bf16_args_t a{};
    a.struct_size = sizeof(a);
    void *qp = nullptr, *kp = nullptr, *vp = nullptr, *btp = nullptr, *cuqp = nullptr,
         *cukp = nullptr, *op = nullptr, *lsep = nullptr, *oap = nullptr, *lap = nullptr,
         *sinkp = nullptr, *ancp = nullptr, *alip = nullptr, *rrp = nullptr, *rpp = nullptr,
         *st = nullptr;
    if (!to_ptr(args[1], &qp) || !to_ptr(args[2], &kp) || !to_ptr(args[3], &vp)
        || !to_ptr(args[4], &btp) || !to_ptr(args[5], &cuqp) || !to_ptr(args[6], &cukp)
        || !to_ptr(args[7], &op) || !to_ptr(args[8], &lsep) || !to_ptr(args[9], &oap)
        || !to_ptr(args[10], &lap) || !to_ptr(args[35], &sinkp) || !to_ptr(args[37], &ancp)
        || !to_ptr(args[40], &alip) || !to_ptr(args[41], &rrp) || !to_ptr(args[42], &rpp)
        || !to_ptr(args[46], &st))
        return nullptr;
    a.q = qp;
    a.k = kp;
    a.v = vp;
    a.block_table = static_cast<const int32_t*>(btp);
    a.cu_q = static_cast<const int32_t*>(cuqp);
    a.cu_k = static_cast<const int32_t*>(cukp);
    a.out = op;
    a.lse = static_cast<float*>(lsep);
    a.o_accum = static_cast<float*>(oap);
    a.lse_accum = static_cast<float*>(lap);
    a.q_tok_bytes = PyLong_AsLongLong(args[11]);
    a.q_head_bytes = PyLong_AsLongLong(args[12]);
    a.k_page_bytes = PyLong_AsLongLong(args[13]);
    a.k_tok_bytes = PyLong_AsLongLong(args[14]);
    a.k_head_bytes = PyLong_AsLongLong(args[15]);
    a.v_page_bytes = PyLong_AsLongLong(args[16]);
    a.v_tok_bytes = PyLong_AsLongLong(args[17]);
    a.v_head_bytes = PyLong_AsLongLong(args[18]);
    a.out_tok_bytes = PyLong_AsLongLong(args[19]);
    a.out_head_bytes = PyLong_AsLongLong(args[20]);
    a.bt_row_stride = (int32_t)PyLong_AsLong(args[21]);
    a.page_size = (int32_t)PyLong_AsLong(args[22]);
    a.total_q = (int32_t)PyLong_AsLong(args[23]);
    a.num_q_heads = (int32_t)PyLong_AsLong(args[24]);
    a.num_kv_heads = (int32_t)PyLong_AsLong(args[25]);
    a.num_seqs = (int32_t)PyLong_AsLong(args[26]);
    a.num_splits = (int32_t)PyLong_AsLong(args[27]);
    a.softmax_scale = (float)PyFloat_AsDouble(args[28]);
    a.causal = (int32_t)PyLong_AsLong(args[29]);
    a.window_left = (int32_t)PyLong_AsLong(args[30]);
    a.window_right = (int32_t)PyLong_AsLong(args[31]);
    a.softcap = (float)PyFloat_AsDouble(args[32]);
    a.k_scale = (float)PyFloat_AsDouble(args[33]);
    a.v_scale = (float)PyFloat_AsDouble(args[34]);
    a.sink = static_cast<const float*>(sinkp);
    a.sink_tok = (int32_t)PyLong_AsLong(args[36]);
    a.ancestor_mask = static_cast<const int32_t*>(ancp);
    a.ancestor_m = (int32_t)PyLong_AsLong(args[38]);
    a.ancestor_seq_stride = (int32_t)PyLong_AsLong(args[39]);
    a.alibi_slopes = static_cast<const float*>(alip);
    a.rel_r = static_cast<const float*>(rrp);
    a.rel_p = static_cast<const float*>(rpp);
    a.rel_e = (int32_t)PyLong_AsLong(args[43]);
    a.key_first = PyLong_AsLongLong(args[44]);
    a.key_count = PyLong_AsLongLong(args[45]);
    uint32_t k_tab_buf[8] = {};
    uint32_t v_tab_buf[8] = {};
    if (nargs == 48 && args[47] != Py_None) {
        if (!PyDict_Check(args[47])) {
            PyErr_SetString(PyExc_TypeError, "attn_prefill_bf16 codec arg must be a dict or None");
            return nullptr;
        }
        PyObject* cd = args[47];
        auto get_ptr = [&](const char* k, void** out) -> bool {
            PyObject* v = PyDict_GetItemString(cd, k);
            if (!v || v == Py_None) {
                *out = nullptr;
                return true;
            }
            return to_ptr(v, out);
        };
        auto get_i64 = [&](const char* k, int64_t def = 0) -> int64_t {
            PyObject* v = PyDict_GetItemString(cd, k);
            return (!v || v == Py_None) ? def : PyLong_AsLongLong(v);
        };
        auto get_p = [&](const char* k, auto& dst) -> bool {
            void* p = nullptr;
            if (!get_ptr(k, &p)) return false;
            dst = static_cast<std::remove_reference_t<decltype(dst)>>(p);
            return true;
        };
        auto get_tab = [&](const char* k, uint32_t dst[8], const uint32_t*& out_ptr) -> bool {
            PyObject* v = PyDict_GetItemString(cd, k);
            if (!v || v == Py_None) {
                out_ptr = nullptr;
                return true;
            }
            PyObject* seq = PySequence_Fast(v, "expected sequence of uint32 words for codec tab");
            if (!seq) return false;
            Py_ssize_t n = PySequence_Fast_GET_SIZE(seq);
            if (n > 8) n = 8;
            PyObject** items = PySequence_Fast_ITEMS(seq);
            for (Py_ssize_t i = 0; i < n; ++i) {
                dst[i] = static_cast<uint32_t>(PyLong_AsUnsignedLong(items[i]));
                if (PyErr_Occurred()) {
                    Py_DECREF(seq);
                    return false;
                }
            }
            Py_DECREF(seq);
            out_ptr = dst;
            return true;
        };
        if (!get_p("k_norm", a.k_norm) || !get_p("v_norm", a.v_norm)
            || !get_p("k_lut", a.k_lut) || !get_p("v_lut", a.v_lut)
            || !get_tab("k_tab_host", k_tab_buf, a.k_tab_host)
            || !get_tab("v_tab_host", v_tab_buf, a.v_tab_host)
            || !get_p("fresh_k", a.fresh_k) || !get_p("fresh_v", a.fresh_v)
            || !get_p("cached_len", a.cached_len) || !get_p("fresh_off", a.fresh_off)
            || !get_p("keys_out", a.keys_out) || !get_p("values_out", a.values_out))
            return nullptr;
        a.k_norm_page_bytes = get_i64("k_norm_page_bytes");
        a.k_norm_tok_bytes = get_i64("k_norm_tok_bytes");
        a.k_norm_head_bytes = get_i64("k_norm_head_bytes");
        a.v_norm_page_bytes = get_i64("v_norm_page_bytes");
        a.v_norm_tok_bytes = get_i64("v_norm_tok_bytes");
        a.v_norm_head_bytes = get_i64("v_norm_head_bytes");
        a.fresh_tok_bytes = get_i64("fresh_tok_bytes");
        a.fresh_head_bytes = get_i64("fresh_head_bytes");
        a.decode_rows = get_i64("decode_rows");
    }
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_attn_prefill_bf16(mod, &a, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_prefill_int8_mod_load(PyObject*, PyObject* arg)
{
    const char* path = PyUnicode_AsUTF8(arg);
    if (!path) return nullptr;
    tkv_prefill_int8_mod_t* mod = nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_prefill_int8_mod_load(path, &mod);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyCapsule_New(mod, kPrefillInt8Cap, del_prefill_int8);
}

PyObject* py_prefill_int8_get_meta(PyObject*, PyObject* arg)
{
    auto* mod = static_cast<tkv_prefill_int8_mod_t*>(PyCapsule_GetPointer(arg, kPrefillInt8Cap));
    if (!mod) return nullptr;
    tkv_prefill_int8_meta_t m{};
    if (!check_tkv(tkv_prefill_int8_get_meta(mod, &m))) return nullptr;
    PyObject* d = PyDict_New();
    if (!d) return nullptr;
    auto set = [&](const char* k, int32_t v) {
        PyObject* o = PyLong_FromLong(v);
        if (!o || PyDict_SetItemString(d, k, o) < 0) {
            Py_XDECREF(o);
            return false;
        }
        Py_DECREF(o);
        return true;
    };
    if (!set("abi", m.abi) || !set("d", m.d) || !set("tm", m.tm) || !set("tn", m.tn)
        || !set("tnf", m.tnf) || !set("nthreads", m.nthreads) || !set("smem_bytes", m.smem_bytes)
        || !set("bwk", m.bwk) || !set("bwv", m.bwv) || !set("prmt_k", m.prmt_k)
        || !set("prmt_v", m.prmt_v) || !set("ent_k", m.ent_k) || !set("ent_v", m.ent_v)
        || !set("lut_elem_k", m.lut_elem_k) || !set("lut_elem_v", m.lut_elem_v)
        || !set("need_qscratch", m.need_qscratch) || !set("need_vmax", m.need_vmax)
        || !set("ring", m.ring) || !set("ring_idx", m.ring_idx)
        || !set("vmax_ring_idx", m.vmax_ring_idx) || !set("ring_map", m.ring_map)
        || !set("predec", m.predec) || !set("softcap", m.softcap) || !set("alibi", m.alibi)
        || !set("relbias", m.relbias) || !set("persist", m.persist) || !set("sched", m.sched)
        || !set("pair", m.pair) || !set("seqgrid", m.seqgrid) || !set("fresh", m.fresh)
        || !set("rq_k", m.rq_k) || !set("rq_v", m.rq_v) || !set("sparse", m.sparse)
        || !set("codec_only", m.codec_only)) {
        Py_DECREF(d);
        return nullptr;
    }
    return d;
}

PyObject* py_prefill_int8_ctas_per_sm(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 2) {
        PyErr_SetString(PyExc_TypeError, "prefill_int8_ctas_per_sm expects 2 args");
        return nullptr;
    }
    auto* mod = static_cast<tkv_prefill_int8_mod_t*>(PyCapsule_GetPointer(args[0], kPrefillInt8Cap));
    if (!mod) return nullptr;
    int32_t dev = (int32_t)PyLong_AsLong(args[1]);
    if (PyErr_Occurred()) return nullptr;
    int32_t out = 0;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_prefill_int8_ctas_per_sm(mod, dev, &out);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    return PyLong_FromLong(out);
}

PyObject* py_attn_prefill_int8(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 3) {
        PyErr_SetString(PyExc_TypeError, "attn_prefill_int8 expects (mod, cfg_dict, stream)");
        return nullptr;
    }
    auto* mod = static_cast<tkv_prefill_int8_mod_t*>(PyCapsule_GetPointer(args[0], kPrefillInt8Cap));
    if (!mod) return nullptr;
    if (!PyDict_Check(args[1])) {
        PyErr_SetString(PyExc_TypeError, "cfg_dict must be a dict");
        return nullptr;
    }
    void* st = nullptr;
    if (!to_ptr(args[2], &st)) return nullptr;
    PyObject* d = args[1];
    tkv_prefill_int8_args_t a{};
    a.struct_size = sizeof(a);

    auto get_ptr = [&](const char* k, void** out) -> bool {
        PyObject* v = PyDict_GetItemString(d, k);
        if (!v || v == Py_None) {
            *out = nullptr;
            return true;
        }
        return to_ptr(v, out);
    };
    auto get_i64 = [&](const char* k, int64_t def = 0) -> int64_t {
        PyObject* v = PyDict_GetItemString(d, k);
        return (!v || v == Py_None) ? def : PyLong_AsLongLong(v);
    };
    auto get_f32 = [&](const char* k, float def = 0.0f) -> float {
        PyObject* v = PyDict_GetItemString(d, k);
        return (!v || v == Py_None) ? def : (float)PyFloat_AsDouble(v);
    };

    auto get_p = [&](const char* k, auto& dst) -> bool {
        void* p = nullptr;
        if (!get_ptr(k, &p)) return false;
        dst = static_cast<std::remove_reference_t<decltype(dst)>>(p);
        return true;
    };
    if (!get_p("q", a.q) || !get_p("q_i8", a.q_i8) || !get_p("q_scale", a.q_scale)
        || !get_p("kv_cache", a.kv_cache) || !get_p("block_table", a.block_table)
        || !get_p("cu_q", a.cu_q) || !get_p("cu_k", a.cu_k) || !get_p("k_lut", a.k_lut)
        || !get_p("v_lut", a.v_lut) || !get_p("k_tab", a.k_tab) || !get_p("v_tab", a.v_tab)
        || !get_p("vmax", a.vmax) || !get_p("fresh_k", a.fresh_k) || !get_p("fresh_v", a.fresh_v)
        || !get_p("cached_len", a.cached_len) || !get_p("fresh_off", a.fresh_off)
        || !get_p("out", a.out) || !get_p("lse", a.lse) || !get_p("sink", a.sink)
        || !get_p("ancestor_mask", a.ancestor_mask) || !get_p("o_accum", a.o_accum)
        || !get_p("lse_accum", a.lse_accum) || !get_p("prof", a.prof)
        || !get_p("tile_counter", a.tile_counter) || !get_p("pd_scratch", a.pd_scratch)
        || !get_p("ring_q", a.ring_q) || !get_p("ring_s", a.ring_s)
        || !get_p("ring_tag", a.ring_tag) || !get_p("ring_idx", a.ring_idx)
        || !get_p("alibi_slopes", a.alibi_slopes) || !get_p("rel_r", a.rel_r)
        || !get_p("rel_p", a.rel_p) || !get_p("norm_q", a.norm_q) || !get_p("norm_k", a.norm_k)
        || !get_p("rope_cos", a.rope_cos) || !get_p("rope_sin", a.rope_sin)
        || !get_p("sp_ids", a.sp_ids))
        return nullptr;

    a.total_q = (int32_t)get_i64("total_q");
    a.num_q_heads = (int32_t)get_i64("num_q_heads");
    a.num_kv_heads = (int32_t)get_i64("num_kv_heads");
    a.num_seqs = (int32_t)get_i64("num_seqs");
    a.page_size = (int32_t)get_i64("page_size", 1);
    a.bt_row_stride = (int32_t)get_i64("bt_row_stride");
    a.table_pages = (int32_t)get_i64("table_pages");
    a.cache_pages = (int32_t)get_i64("cache_pages");
    a.kv_row_stride = get_i64("kv_row_stride");
    a.kv_page_stride = get_i64("kv_page_stride");
    a.k_packed_off = (int32_t)get_i64("k_packed_off");
    a.v_packed_off = (int32_t)get_i64("v_packed_off");
    a.k_norm_off = (int32_t)get_i64("k_norm_off");
    a.v_norm_off = (int32_t)get_i64("v_norm_off");
    a.page_tail = (int32_t)get_i64("page_tail");
    a.q_tok_stride = get_i64("q_tok_stride");
    a.out_tok_stride = get_i64("out_tok_stride");
    a.kv_tok_stride = get_i64("kv_tok_stride");
    a.fresh_rows = (int32_t)get_i64("fresh_rows");
    a.fresh_s8 = (int32_t)get_i64("fresh_s8");
    a.k_unit = get_f32("k_unit");
    a.v_unit = get_f32("v_unit");
    a.softmax_scale = get_f32("softmax_scale");
    a.softcap = get_f32("softcap");
    a.causal = (int32_t)get_i64("causal", 1);
    a.window_left = (int32_t)get_i64("window_left", -1);
    a.window_right = (int32_t)get_i64("window_right", -1);
    a.sink_tok = (int32_t)get_i64("sink_tok");
    a.ancestor_m = (int32_t)get_i64("ancestor_m");
    a.ancestor_seq_stride = (int32_t)get_i64("ancestor_seq_stride");
    a.num_splits = (int32_t)get_i64("num_splits", 1);
    a.pool_splits = (int32_t)get_i64("pool_splits");
    a.max_seqlen_k_bound = get_i64("max_seqlen_k_bound");
    a.pd_scratch_bytes = get_i64("pd_scratch_bytes");
    a.kv_lo = get_i64("kv_lo");
    a.kv_hi = get_i64("kv_hi");
    a.carry = get_i64("carry");
    a.phases = get_i64("phases", 7);
    a.mb_part = get_i64("mb_part");
    a.ring_w = (int32_t)get_i64("ring_w");
    a.ring_entries = (int32_t)get_i64("ring_entries");
    a.rel_e = (int32_t)get_i64("rel_e");
    a.norm_eps = get_f32("norm_eps", 1e-6f);
    a.rope_tok = get_i64("rope_tok");
    a.rope_pair = (int32_t)get_i64("rope_pair");
    a.sp_k = get_i64("sp_k");
    a.sp_stride = get_i64("sp_stride");
    a.sp_bs = get_i64("sp_bs");
    if (PyErr_Occurred()) return nullptr;
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_attn_prefill_int8(mod, &a, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_layer_create(PyObject*, PyObject*)
{
    tkv_layer_t* layer = nullptr;
    if (!check_tkv(tkv_layer_create(&layer))) return nullptr;
    return PyCapsule_New(layer, kLayerCap, del_layer);
}

PyObject* py_layer_add_whole(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 5) {
        PyErr_SetString(PyExc_TypeError, "layer_add_whole expects 5 args");
        return nullptr;
    }
    auto* layer = static_cast<tkv_layer_t*>(PyCapsule_GetPointer(args[0], kLayerCap));
    if (!layer) return nullptr;
    int64_t seqs = PyLong_AsLongLong(args[1]);
    int64_t rows = PyLong_AsLongLong(args[2]);
    int64_t max_kv = PyLong_AsLongLong(args[3]);
    tkv_bound_t* bound = nullptr;
    if (args[4] != Py_None) {
        bound = static_cast<tkv_bound_t*>(PyCapsule_GetPointer(args[4], kBoundCap));
        if (!bound) return nullptr;
    }
    if (PyErr_Occurred()) return nullptr;
    if (!check_tkv(tkv_layer_add_whole(layer, seqs, rows, max_kv, bound))) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_layer_set_store(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 2) {
        PyErr_SetString(PyExc_TypeError, "layer_set_store expects 2 args");
        return nullptr;
    }
    auto* layer = static_cast<tkv_layer_t*>(PyCapsule_GetPointer(args[0], kLayerCap));
    if (!layer) return nullptr;
    tkv_bound_t* bound = nullptr;
    if (args[1] != Py_None) {
        bound = static_cast<tkv_bound_t*>(PyCapsule_GetPointer(args[1], kBoundCap));
        if (!bound) return nullptr;
    }
    if (!check_tkv(tkv_layer_set_store(layer, bound))) return nullptr;
    Py_RETURN_NONE;
}

bool parse_i64_seq(PyObject* obj, std::vector<int64_t>& out)
{
    PyObject* seq = PySequence_Fast(obj, "expected sequence of ints");
    if (!seq) return false;
    Py_ssize_t n = PySequence_Fast_GET_SIZE(seq);
    PyObject** items = PySequence_Fast_ITEMS(seq);
    out.resize((size_t)n);
    for (Py_ssize_t i = 0; i < n; ++i) {
        out[(size_t)i] = PyLong_AsLongLong(items[i]);
        if (PyErr_Occurred()) {
            Py_DECREF(seq);
            return false;
        }
    }
    Py_DECREF(seq);
    return true;
}

PyObject* py_layer_run(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 6) {
        PyErr_SetString(PyExc_TypeError, "layer_run expects 6 args");
        return nullptr;
    }
    auto* layer = static_cast<tkv_layer_t*>(PyCapsule_GetPointer(args[0], kLayerCap));
    if (!layer) return nullptr;
    std::vector<int64_t> q_lens, kv_lens;
    if (!parse_i64_seq(args[1], q_lens) || !parse_i64_seq(args[2], kv_lens)) return nullptr;
    if (q_lens.size() != kv_lens.size()) {
        PyErr_SetString(PyExc_ValueError, "q_lens and kv_lens length mismatch");
        return nullptr;
    }
    int64_t verify_seqs = PyLong_AsLongLong(args[3]);
    int64_t capturing = PyLong_AsLongLong(args[4]);
    void* st = nullptr;
    if (!to_ptr(args[5], &st) || PyErr_Occurred()) return nullptr;
    tkv_step_t step{sizeof(tkv_step_t), q_lens.data(), kv_lens.data(),
                    (int64_t)q_lens.size(), verify_seqs, capturing};
    tkv_status_t rc;
    Py_BEGIN_ALLOW_THREADS
    rc = tkv_layer_run(layer, &step, st);
    Py_END_ALLOW_THREADS
    if (!check_tkv(rc)) return nullptr;
    Py_RETURN_NONE;
}

PyObject* py_layer_identity(PyObject*, PyObject* const* args, Py_ssize_t nargs)
{
    if (nargs != 5) {
        PyErr_SetString(PyExc_TypeError, "layer_identity expects 5 args");
        return nullptr;
    }
    auto* layer = static_cast<tkv_layer_t*>(PyCapsule_GetPointer(args[0], kLayerCap));
    if (!layer) return nullptr;
    std::vector<int64_t> q_lens, kv_lens;
    if (!parse_i64_seq(args[1], q_lens) || !parse_i64_seq(args[2], kv_lens)) return nullptr;
    if (q_lens.size() != kv_lens.size()) {
        PyErr_SetString(PyExc_ValueError, "q_lens and kv_lens length mismatch");
        return nullptr;
    }
    int64_t verify_seqs = PyLong_AsLongLong(args[3]);
    int64_t capturing = PyLong_AsLongLong(args[4]);
    if (PyErr_Occurred()) return nullptr;
    tkv_step_t step{sizeof(tkv_step_t), q_lens.data(), kv_lens.data(),
                    (int64_t)q_lens.size(), verify_seqs, capturing};
    uint64_t id = 0;
    if (!check_tkv(tkv_layer_identity(layer, &step, &id))) return nullptr;
    return PyLong_FromUnsignedLongLong(id);
}

#define TKV_FASTCALL(fn) reinterpret_cast<PyCFunction>(reinterpret_cast<void (*)(void)>(fn))

PyMethodDef kMethods[] = {
    {"compute_layout", TKV_FASTCALL(py_compute_layout), METH_FASTCALL, nullptr},
    {"plan_decode_static", TKV_FASTCALL(py_plan_decode_static), METH_FASTCALL, nullptr},
    {"context_create", TKV_FASTCALL(py_context_create), METH_FASTCALL, nullptr},
    {"cache_wrap", TKV_FASTCALL(py_cache_wrap), METH_FASTCALL, nullptr},
    {"compress_store", TKV_FASTCALL(py_compress_store), METH_FASTCALL, nullptr},
    {"attn_decode", TKV_FASTCALL(py_attn_decode), METH_FASTCALL, nullptr},
    {"bound_begin_record", py_bound_begin_record, METH_NOARGS, nullptr},
    {"bound_end_record", py_bound_end_record, METH_NOARGS, nullptr},
    {"bound_num_launches", py_bound_num_launches, METH_O, nullptr},
    {"bound_run", TKV_FASTCALL(py_bound_run), METH_FASTCALL, nullptr},
    {"ring_mod_load", py_ring_mod_load, METH_O, nullptr},
    {"ring_stage_claim", TKV_FASTCALL(py_ring_stage_claim), METH_FASTCALL, nullptr},
    {"ring_stage_tag", TKV_FASTCALL(py_ring_stage_tag), METH_FASTCALL, nullptr},
    {"manifest_open", TKV_FASTCALL(py_manifest_open), METH_FASTCALL, nullptr},
    {"manifest_resolve", TKV_FASTCALL(py_manifest_resolve), METH_FASTCALL, nullptr},
    {"autotune_table_load", TKV_FASTCALL(py_autotune_table_load), METH_FASTCALL, nullptr},
    {"autotune_table_len", py_autotune_table_len, METH_O, nullptr},
    {"calibration_load", py_calibration_load, METH_O, nullptr},
    {"calibration_scale_inv_len", TKV_FASTCALL(py_calibration_scale_inv_len), METH_FASTCALL, nullptr},
    {"qsa_mod_load", py_qsa_mod_load, METH_O, nullptr},
    {"qsa_sparse_topk_ids", TKV_FASTCALL(py_qsa_sparse_topk_ids), METH_FASTCALL, nullptr},
    {"plan_mla_decode", TKV_FASTCALL(py_plan_mla_decode), METH_FASTCALL, nullptr},
    {"mla_glue_load", py_mla_glue_load, METH_O, nullptr},
    {"mla_output_gate_bf16", TKV_FASTCALL(py_mla_output_gate_bf16), METH_FASTCALL, nullptr},
    {"mla_prepare_query_bf16", TKV_FASTCALL(py_mla_prepare_query_bf16), METH_FASTCALL, nullptr},
    {"mla_rope_bf16", TKV_FASTCALL(py_mla_rope_bf16), METH_FASTCALL, nullptr},
    {"plan_kda_step", TKV_FASTCALL(py_plan_kda_step), METH_FASTCALL, nullptr},
    {"kda_mod_load", py_kda_mod_load, METH_O, nullptr},
    {"kda_decode_logits_bf16", TKV_FASTCALL(py_kda_decode_logits_bf16), METH_FASTCALL, nullptr},
    {"kda_linear_chain_bf16", TKV_FASTCALL(py_kda_linear_chain_bf16), METH_FASTCALL, nullptr},
    {"kda_causal_conv4_bf16", TKV_FASTCALL(py_kda_causal_conv4_bf16), METH_FASTCALL, nullptr},
    {"kda_varlen_prefill", TKV_FASTCALL(py_kda_varlen_prefill), METH_FASTCALL, nullptr},
    {"prefill_bf16_mod_load", py_prefill_bf16_mod_load, METH_O, nullptr},
    {"prefill_bf16_get_meta", py_prefill_bf16_get_meta, METH_O, nullptr},
    {"attn_prefill_bf16", TKV_FASTCALL(py_attn_prefill_bf16), METH_FASTCALL, nullptr},
    {"prefill_int8_mod_load", py_prefill_int8_mod_load, METH_O, nullptr},
    {"prefill_int8_get_meta", py_prefill_int8_get_meta, METH_O, nullptr},
    {"prefill_int8_ctas_per_sm", TKV_FASTCALL(py_prefill_int8_ctas_per_sm), METH_FASTCALL, nullptr},
    {"attn_prefill_int8", TKV_FASTCALL(py_attn_prefill_int8), METH_FASTCALL, nullptr},
    {"layer_create", py_layer_create, METH_NOARGS, nullptr},
    {"layer_add_whole", TKV_FASTCALL(py_layer_add_whole), METH_FASTCALL, nullptr},
    {"layer_set_store", TKV_FASTCALL(py_layer_set_store), METH_FASTCALL, nullptr},
    {"layer_run", TKV_FASTCALL(py_layer_run), METH_FASTCALL, nullptr},
    {"layer_identity", TKV_FASTCALL(py_layer_identity), METH_FASTCALL, nullptr},
    {nullptr, nullptr, 0, nullptr},
};

int mod_exec(PyObject* m)
{
    if (!g_str_data_ptr) {
        g_str_data_ptr = PyUnicode_InternFromString("data_ptr");
        if (!g_str_data_ptr) return -1;
    }
#ifdef Py_MOD_GIL_NOT_USED
    if (PyModule_AddIntConstant(m, "GIL_NOT_USED", 1) < 0) return -1;
#else
    if (PyModule_AddIntConstant(m, "GIL_NOT_USED", 0) < 0) return -1;
#endif
    return 0;
}

PyModuleDef_Slot kSlots[] = {
    {Py_mod_exec, reinterpret_cast<void*>(mod_exec)},
#ifdef Py_MOD_GIL_NOT_USED
    {Py_mod_gil, Py_MOD_GIL_NOT_USED},
#endif
    {0, nullptr},
};

PyModuleDef kModDef = {
    PyModuleDef_HEAD_INIT,
    "_tkv_capi",
    "Ultra-thin free-threaded CPython C-API shim over standalone libtkv.so (zero libtorch)",
    0,
    kMethods,
    kSlots,
    nullptr,
    nullptr,
    nullptr,
};

}  // namespace

PyMODINIT_FUNC PyInit__tkv_capi(void) { return PyModuleDef_Init(&kModDef); }
