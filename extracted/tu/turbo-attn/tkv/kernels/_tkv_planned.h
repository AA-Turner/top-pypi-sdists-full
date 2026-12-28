// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Submits a plan (_tkv_plan.h) on the caller's stream: its own launches by the
// kernels the layer was bound with, and its decode and verify parts by the
// handles bound over those rows (_tkv_bound_adapter.h). No torch, no Python.
//
// Include after _tkv_bound_adapter.h.
#pragma once

#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

#include "_tkv_plan.h"

namespace tkv_planned {

// A decode or verify step bound over a range of the batch.
struct Held {
    tkv_plan::PartKind kind;
    int32_t seqs, rows;
    int32_t max_kv;  // the longest KV length it serves
    tkv_bound::Bound* step;
};

struct Layer {
    std::vector<const void*> kernels;  // cudaKernel_t by the planner's index; null: not bound
    std::vector<std::string> names;    // for messages
    std::vector<Held> held;
    std::vector<void*> args;  // sized at bind, so a submission allocates nothing
};

// The handle that attends `p`: the shortest one that reaches its longest KV.
inline const Held* held_for(const Layer& layer, const tkv_plan::Part& p)
{
    const Held* best = nullptr;
    for (const Held& h : layer.held)
        if (h.kind == p.kind && h.seqs == p.seqs && h.rows == p.rows && h.max_kv >= p.max_kv
            && (best == nullptr || h.max_kv < best->max_kv))
            best = &h;
    return best;
}

// Plan::identity with the handle each decode and verify part takes, whose
// kernels and split counts follow its length. 0: a part no handle serves.
inline uint64_t identity(const Layer& layer, const tkv_plan::Plan& plan)
{
    uint64_t id = plan.identity();
    for (const tkv_plan::Part& p : plan.parts) {
        if (p.kind == tkv_plan::PartKind::kLaunches) continue;
        const Held* h = held_for(layer, p);
        if (h == nullptr) return 0;
        id = (id ^ (uint64_t)(h - layer.held.data() + 1)) * 0xff51afd7ed558ccdu;
        id ^= id >> 32;
    }
    return id == 0 ? 1 : id;
}

inline int refuse(char* err, size_t err_len, int rc, const std::string& why)
{
    if (err != nullptr && err_len > 0) std::snprintf(err, err_len, "tkv plan: %s", why.c_str());
    return rc;
}

// 0 when submit() has every kernel and handle the plan names, else as submit().
inline int check(const Layer& layer, const tkv_plan::Plan& plan, char* err, size_t err_len)
{
    using tkv_plan::PartKind;
    const int bad = (int)cudaErrorInvalidValue;
    for (const auto& l : plan.launches) {
        if (l.kernel < 0 || (size_t)l.kernel >= layer.kernels.size()
            || layer.kernels[l.kernel] == nullptr)
            return refuse(err, err_len, bad, "kernel " + std::to_string(l.kernel)
                          + " is not one the layer was bound with");
        if (l.args > layer.args.size())
            return refuse(err, err_len, bad, layer.names[l.kernel] + " takes "
                          + std::to_string(l.args) + " arguments, more than the layer was bound for");
    }
    for (const auto& p : plan.parts) {
        if (p.kind == PartKind::kLaunches) {
            if ((size_t)p.first_launch + p.launches > plan.launches.size())
                return refuse(err, err_len, bad, "a part ends past the plan's launches");
        } else if (held_for(layer, p) == nullptr) {
            return refuse(err, err_len, bad,
                          std::string(p.kind == PartKind::kDecode ? "decode" : "verify") + " of "
                              + std::to_string(p.seqs) + " sequences, " + std::to_string(p.rows)
                              + " rows, KV up to " + std::to_string(p.max_kv) + " was not bound");
        }
    }
    return 0;
}

// 0, or a cudaError_t with its message in `err`. A refusal (check()) comes before
// the first launch, so it leaves no part of a step behind.
inline int submit(Layer& layer, const tkv_plan::Plan& plan, cudaStream_t stream, char* err,
                  size_t err_len)
{
    using tkv_plan::PartKind;
    if (const int rc = check(layer, plan, err, err_len)) return rc;
    for (const auto& p : plan.parts) {
        if (p.kind != PartKind::kLaunches) {
            const int rc = tkv_bound_run_at(held_for(layer, p)->step, p.seq, p.row, stream, err, err_len);
            if (rc != 0) return rc;
            continue;
        }
        for (uint32_t i = p.first_launch; i < p.first_launch + p.launches; ++i) {
            const auto& l = plan.launches[i];
            for (uint32_t a = 0; a < l.args; ++a) layer.args[a] = const_cast<void*>(plan.arg(l, a));
            const cudaError_t rc = tkv_launch::submit(
                static_cast<tkv_launch::How>((int)l.how), layer.kernels[l.kernel],
                dim3(l.grid.x, l.grid.y, l.grid.z), dim3(l.block.x, l.block.y, l.block.z), l.smem,
                stream, layer.args.data());
            if (rc != cudaSuccess)
                return refuse(err, err_len, (int)rc,
                              layer.names[l.kernel] + ": " + cudaGetErrorString(rc));
        }
    }
    return 0;
}

}  // namespace tkv_planned
