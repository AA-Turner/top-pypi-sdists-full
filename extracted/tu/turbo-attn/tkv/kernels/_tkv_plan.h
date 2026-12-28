// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The launches of a step whose kernels and grids depend on its lengths, as
// data. A planner computes them on the host from lengths and fixed facts of the
// layer; whoever owns the stream submits them (_tkv_launch.h). Plain C++: no
// torch, no Python and no CUDA, so a planner runs wherever a compiler does.
//
// A planner reads no card memory. It is given the addresses a launch passes on
// as integers, and writes each argument with the kernel's exact parameter bytes.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>

namespace tkv_plan {

using Address = uint64_t;  // of card memory; 0: none

struct Grid {
    uint32_t x = 1, y = 1, z = 1;
};

// The values are tkv_launch::How's.
enum class How : int32_t { kPlain = 0, kCooperative = 1, kPdl = 2 };

// One kernel a planner may launch: a build of a family, and the role in it. A
// planner states every one it can pick for a layer when the layer is bound; a
// launch names its kernel by the index in that list.
struct Kernel {
    int32_t family;
    int32_t build;
    int32_t role;
};

struct Arg {
    uint32_t offset;  // into Plan::bytes
    uint32_t size;
};

struct Launch {
    int32_t kernel;  // index into the layer's kernels
    How how;
    Grid grid, block;
    uint32_t smem;  // dynamic shared memory, bytes
    uint32_t first_arg, args;
};

// Consecutive launches that attend the sequences [seq, seq + seqs), whose query
// rows are [row, row + rows). kDecode and kVerify have no launches of their
// own: the layer's decode or verify step attends those sequences.
enum class PartKind : int32_t { kLaunches = 0, kDecode = 1, kVerify = 2 };
struct Part {
    PartKind kind;
    int32_t seq, seqs;
    int32_t row, rows;
    int32_t max_kv;  // the longest KV length among them
    uint32_t first_launch, launches;
};

// Bytes in units the strictest kernel parameter is aligned to.
struct alignas(16) Block16 {
    unsigned char b[16];
};

struct Plan {
    std::vector<Part> parts;  // in launch order
    std::vector<Launch> launches;
    std::vector<Arg> args;
    std::vector<Block16> bytes;
    uint64_t scratch_used = 0;  // bytes from the start of the caller's scratch

    // Keeps the capacity, so a warm plan allocates nothing.
    void clear()
    {
        parts.clear();
        launches.clear();
        args.clear();
        bytes.clear();
        scratch_used = 0;
    }

    // Two plans of one layer with the same identity differ in argument values
    // alone, so a graph that recorded one replays the other once its arguments
    // are updated. A kDecode or kVerify part counts by its range: the launches
    // that attend it, and what they depend on, are its owner's to compare.
    uint64_t identity() const
    {
        uint64_t h = 0x9e3779b97f4a7c15u;
        auto mix = [&h](uint64_t v) {
            h = (h ^ v) * 0xff51afd7ed558ccdu;
            h ^= h >> 32;
        };
        mix(parts.size());
        for (const Part& p : parts) {
            mix((uint64_t)p.kind);
            mix((uint64_t)p.seq << 32 | (uint32_t)p.seqs);
            mix((uint64_t)p.row << 32 | (uint32_t)p.rows);
            mix((uint64_t)p.first_launch << 32 | p.launches);
        }
        mix(launches.size());
        for (const Launch& l : launches) {
            mix((uint64_t)(uint32_t)l.kernel << 32 | (uint32_t)l.how);
            mix((uint64_t)l.grid.x << 32 | l.grid.y);
            mix((uint64_t)l.grid.z << 32 | l.block.x);
            mix((uint64_t)l.block.y << 32 | l.block.z);
            mix((uint64_t)l.smem << 32 | l.args);
            for (uint32_t i = 0; i < l.args; ++i) mix(args[l.first_arg + i].size);
        }
        return h;
    }

    const void* arg(const Launch& l, uint32_t i) const
    {
        return reinterpret_cast<const unsigned char*>(bytes.data()) + args[l.first_arg + i].offset;
    }

    template <typename... A>
    void launch(int32_t kernel, How how, Grid grid, Grid block, uint32_t smem, const A&... a)
    {
        static_assert((std::is_trivially_copyable_v<A> && ...), "an argument is copied by bytes");
        static_assert(((!std::is_same_v<A, std::nullptr_t> && !std::is_same_v<A, bool>) && ...),
                      "pass each argument as the kernel's exact parameter type");
        launches.push_back({kernel, how, grid, block, smem, (uint32_t)args.size(),
                            (uint32_t)sizeof...(A)});
        (push(&a, sizeof(A)), ...);
    }

  private:
    void push(const void* src, size_t size)
    {
        const size_t at = bytes.size();
        bytes.resize(at + (size + sizeof(Block16) - 1) / sizeof(Block16));
        std::memcpy(bytes.data() + at, src, size);
        args.push_back({(uint32_t)(at * sizeof(Block16)), (uint32_t)size});
    }
};

// What a planner may ask for within the lengths a layer is bound for.
struct Limits {
    uint64_t scratch;  // bytes
    int64_t launches;
};

// A step the planner cannot serve; the message names why, or the limit it passes.
struct Refused : std::runtime_error {
    using std::runtime_error::runtime_error;
};

// Refuses `launch` when it is told to read or write `what` and has no address
// for it: on the card that is an illegal access, reported by a later call.
inline void need(bool told, Address at, const char* launch, const char* what)
{
    if (told && at == 0)
        throw Refused(std::string(launch) + " needs " + what + " and was given no address for it");
}
inline void need(bool told, const void* at, const char* launch, const char* what)
{
    need(told, reinterpret_cast<Address>(at), launch, what);
}

// Carves a step's buffers from one scratch block, front to back.
class Scratch {
  public:
    static constexpr uint64_t kAlign = 256;

    Scratch(Address base, uint64_t bytes) : base_(base), bytes_(bytes) {}

    Address take(uint64_t bytes, const char* what)
    {
        const uint64_t at = used_;
        used_ += (bytes + kAlign - 1) / kAlign * kAlign;
        if (used_ > bytes_)
            throw Refused(std::string("the step's ") + what + " ends at scratch byte "
                          + std::to_string(used_) + ", past the " + std::to_string(bytes_)
                          + " it was given");
        return base_ + at;
    }

    uint64_t mark() const { return used_; }
    // Everything taken since `mark` is free again: its last reader is planned.
    void release(uint64_t mark) { used_ = mark; }

  private:
    Address base_;
    uint64_t bytes_;
    uint64_t used_ = 0;
};

}  // namespace tkv_plan
