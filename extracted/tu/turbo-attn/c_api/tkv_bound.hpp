// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Torch-free, Python-free BoundStep replayer for libtkv.so.
#pragma once

#include "tkv_devmod.hpp"

#include <cstdint>
#include <cstring>
#include <vector>

namespace tkv_bound_native {

using Recorded = tkv_internal::RecordedLaunch;

struct Moves {
    size_t launch, byte;
    uint64_t base;
    int64_t per_seq, per_row;
};

struct BoundStep {
    std::vector<Recorded> launches;
    std::vector<Moves> moves;

    void place(int64_t seq, int64_t row)
    {
        for (const Moves& m : moves) {
            const uint64_t at = m.base + (uint64_t)(seq * m.per_seq + row * m.per_row);
            std::memcpy(reinterpret_cast<char*>(launches[m.launch].bytes.data()) + m.byte, &at,
                        sizeof(at));
        }
    }

    void run(cudaStream_t stream) const
    {
        for (const Recorded& r : launches) {
            TKV_CUDA_CHECK(tkv_internal::submit_raw(r.how, r.func, r.grid, r.block, r.smem, stream,
                                                    const_cast<void**>(r.params.data())));
        }
    }
};

}  // namespace tkv_bound_native
