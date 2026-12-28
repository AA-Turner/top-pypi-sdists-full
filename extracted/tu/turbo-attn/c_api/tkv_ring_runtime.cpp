// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Native CUDA Recent Ring Staging runtime + BoundStep recording/replay C API.
// Zero Python, zero PyTorch.

#include "tkv.h"
#include "tkv_bound.hpp"
#include "tkv_devmod.hpp"

#include <atomic>
#include <memory>
#include <string>

struct tkv_ring_mod {
    tkv_internal::Library lib;
    const void* k_stage_claim = nullptr;
    const void* k_stage_tag = nullptr;
    const void* k_invalidate = nullptr;
    std::atomic<bool> checked_claim{false};
    std::atomic<bool> checked_tag{false};
    std::atomic<bool> checked_inv{false};
};

struct tkv_bound {
    tkv_bound_native::BoundStep step;
};

namespace {

template <typename Fn>
tkv_status_t guard(Fn&& fn)
{
    tkv_internal::clear_error();
    try {
        fn();
        return TKV_OK;
    } catch (const tkv_internal::Error& e) {
        tkv_internal::set_error(e.what());
        return e.code;
    } catch (const std::exception& e) {
        tkv_internal::set_error(e.what());
        return TKV_ERR_INTERNAL;
    }
}

}  // namespace

extern "C" {

TKV_API tkv_status_t tkv_ring_mod_load(const char* ring_stage_fatbin_path,
                                       tkv_ring_mod_t** out_mod)
{
    return guard([&] {
        TKV_CHECK(ring_stage_fatbin_path && out_mod, TKV_ERR_INVALID_ARG,
                  "null ring_mod_load args");
        auto m = std::make_unique<tkv_ring_mod>();
        m->lib.load(ring_stage_fatbin_path);
        auto find_exact = [&](const char* name) {
            return m->lib.find([&](const std::string& nm) { return nm == name; }, name);
        };
        m->k_stage_claim = find_exact("tkv_ring_stage_claim_kernel");
        m->k_stage_tag = find_exact("tkv_ring_stage_tag_kernel");
        m->k_invalidate = find_exact("tkv_ring_invalidate_kernel");
        *out_mod = m.release();
    });
}

TKV_API void tkv_ring_mod_destroy(tkv_ring_mod_t* mod) { delete mod; }

TKV_API tkv_status_t tkv_ring_stage_claim(tkv_ring_mod_t* mod, const int64_t* slot_ptr,
                                          const int64_t* pos_ptr, const int64_t* end_ptr,
                                          const int64_t* lane_ptr, int32_t* tag_ptr,
                                          int64_t* claim_ptr, int64_t* row_ptr, int32_t n,
                                          int64_t rows, int64_t w, int64_t k_chunks, int64_t lanes,
                                          tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod, TKV_ERR_INVALID_ARG, "null ring mod");
        if (n <= 0) return;
        constexpr int kBlock = 128;
        int grid = (n + kBlock - 1) / kBlock;
        int32_t has_lane = lane_ptr != nullptr ? 1 : 0;
        tkv_internal::launch_kernel(
            mod->k_stage_claim, mod->checked_claim, mod->lib.file.c_str(), 0,
            dim3(grid), dim3(kBlock), 0, static_cast<cudaStream_t>(stream),
            slot_ptr, pos_ptr, end_ptr, lane_ptr, tag_ptr, claim_ptr, row_ptr,
            n, rows, w, k_chunks, lanes, has_lane);
    });
}

TKV_API tkv_status_t tkv_ring_stage_tag(tkv_ring_mod_t* mod, const int64_t* slot_ptr,
                                        int32_t* tag_ptr, int64_t* claim_ptr, int64_t* row_ptr,
                                        int32_t n, tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod, TKV_ERR_INVALID_ARG, "null ring mod");
        if (n <= 0) return;
        constexpr int kBlock = 128;
        int grid = (n + kBlock - 1) / kBlock;
        tkv_internal::launch_kernel(
            mod->k_stage_tag, mod->checked_tag, mod->lib.file.c_str(), 1,
            dim3(grid), dim3(kBlock), 0, static_cast<cudaStream_t>(stream),
            slot_ptr, tag_ptr, claim_ptr, row_ptr, n);
    });
}

TKV_API tkv_status_t tkv_ring_invalidate(tkv_ring_mod_t* mod, const int64_t* slot_ptr,
                                         int32_t* tag_ptr, int32_t n, int64_t rows,
                                         tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(mod, TKV_ERR_INVALID_ARG, "null ring mod");
        if (n <= 0) return;
        constexpr int kBlock = 128;
        int grid = (n + kBlock - 1) / kBlock;
        tkv_internal::launch_kernel(
            mod->k_invalidate, mod->checked_inv, mod->lib.file.c_str(), 2,
            dim3(grid), dim3(kBlock), 0, static_cast<cudaStream_t>(stream),
            slot_ptr, tag_ptr, n, rows);
    });
}

// ── BoundStep recording & replay ──

namespace {
thread_local std::unique_ptr<std::vector<tkv_bound_native::Recorded>> g_active_record;
}

TKV_API tkv_status_t tkv_bound_begin_record(void)
{
    return guard([&] {
        TKV_CHECK(tkv_internal::g_recording == nullptr, TKV_ERR_INVALID_ARG,
                  "tkv_bound_begin_record: already recording on this thread");
        g_active_record = std::make_unique<std::vector<tkv_bound_native::Recorded>>();
        tkv_internal::g_recording = g_active_record.get();
    });
}

TKV_API tkv_status_t tkv_bound_end_record(tkv_bound_t** out_bound)
{
    return guard([&] {
        TKV_CHECK(out_bound != nullptr, TKV_ERR_INVALID_ARG, "null out_bound");
        TKV_CHECK(tkv_internal::g_recording != nullptr && g_active_record != nullptr,
                  TKV_ERR_INVALID_ARG, "tkv_bound_end_record: not recording");
        tkv_internal::g_recording = nullptr;
        auto b = std::make_unique<tkv_bound>();
        b->step.launches = std::move(*g_active_record);
        g_active_record.reset();
        *out_bound = b.release();
    });
}

TKV_API int32_t tkv_bound_num_launches(const tkv_bound_t* bound)
{
    return bound ? (int32_t)bound->step.launches.size() : 0;
}

TKV_API tkv_status_t tkv_bound_run(const tkv_bound_t* bound, tkv_stream_t stream)
{
    return guard([&] {
        TKV_CHECK(bound != nullptr, TKV_ERR_INVALID_ARG, "null bound handle");
        bound->step.run(static_cast<cudaStream_t>(stream));
    });
}

TKV_API void tkv_bound_destroy(tkv_bound_t* bound) { delete bound; }

}  // extern "C"
