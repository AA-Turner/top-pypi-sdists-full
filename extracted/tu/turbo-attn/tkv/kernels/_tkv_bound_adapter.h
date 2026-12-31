// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// A step's launches as data: the pipelines run once with their launches held
// back (_tkv_launch.h, ``recording``), and a native runner submits the list on
// its own stream afterwards, with no Python and no torch in the call.
//
// The bind runs inside a throwaway graph capture of the bind stream. A launch
// that does not go through _tkv_launch.h (a Triton kernel, a torch op, a copy)
// then lands in that graph instead of on the card, and one node there refuses
// the bind: a handle never stands for part of a step.
//
// Include after <torch/extension.h>.
#pragma once

#include <c10/cuda/CUDAStream.h>
#include <cuda.h>
#include <cuda_runtime_api.h>

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <deque>
#include <string>
#include <memory>
#include <numeric>
#include <unordered_map>
#include <vector>

#include "_tkv_launch.h"
#include "_tkv_row_shares.h"

namespace tkv_bound {

// Driver entry-point lookup (cached per symbol).
inline void* driver_entry(const char* symbol, unsigned version)
{
    void* p = nullptr;
    cudaDriverEntryPointQueryResult q{};
    const bool ok = cudaGetDriverEntryPointByVersion(symbol, &p, version, cudaEnableDefault, &q)
                        == cudaSuccess
                    && q == cudaDriverEntryPointSuccess;
    cudaGetLastError();
    return ok ? p : nullptr;
}

// A CUDA graph node captured directly from the bind stream (for Triton, ATen, cuBLAS, or
// mixed launches that do not go through _tkv_launch.h).
struct CapturedOp {
    enum class Kind { Kernel, Memcpy, Memset };
    Kind kind = Kind::Kernel;
    // Kernel fields
    CUfunction func = nullptr;
    dim3 grid{}, block{};
    unsigned int smem = 0;
    std::string name;
    bool has_extra = false;
    std::vector<uint64_t> bytes;
    std::vector<size_t> offsets;
    std::vector<size_t> sizes;
    std::vector<uint8_t> extra_buf;
    // Memcpy fields
    cudaMemcpy3DParms memcpy_params{};
    std::vector<uint8_t> host_data;
    // Memset fields
    cudaMemsetParams memset_params{};
};

// Host-side indirection slot for C++ step_bound dispatch: `active` points to the
// tkv_bound::Bound* to run for the current step (updated before LayerPlan::run_eager).
struct BoundSlot {
    void* active = nullptr;
};

// An address among a launch's argument bytes that moves with the first sequence
// and the first query row of the range the step is run over.
struct Moves {
    size_t launch, byte;
    uint64_t base;
    int64_t per_seq, per_row;
};

struct Bound {
    std::vector<tkv_launch::Recorded> launches;
    std::vector<Moves> moves;
    std::vector<CapturedOp> captured;

    void place(int64_t seq, int64_t row)
    {
        for (const Moves& m : moves) {
            const uint64_t at = m.base + seq * m.per_seq + row * m.per_row;
            std::memcpy(reinterpret_cast<char*>(launches[m.launch].bytes.data()) + m.byte, &at,
                        sizeof(at));
        }
    }
};

// Learn what moves from the same step bound one sequence and one row further on, and hold it to a
// third bind, `check`, `seqs` sequences and `rows` rows further on: everything but such addresses must
// be the same launch in all of them.
inline void learn_moves(Bound& b, const Bound& seq, const Bound& row, const Bound& check, int64_t seqs,
                        int64_t rows)
{
    const auto word = [](const tkv_launch::Recorded& r, size_t at) {
        uint64_t v = 0;
        std::memcpy(&v, reinterpret_cast<const char*>(r.bytes.data()) + at, sizeof(v));
        return v;
    };
    std::vector<Moves> moves;
    for (const Bound* o : {&seq, &row, &check})
        TORCH_CHECK(o->launches.size() == b.launches.size(),
                    "tkv bind: the step launches ", b.launches.size(), " kernels at the batch's start and ",
                    o->launches.size(), " further on");
    for (size_t l = 0; l < b.launches.size(); ++l) {
        const auto& r = b.launches[l];
        for (const Bound* o : {&seq, &row, &check}) {
            const auto& t = o->launches[l];
            const auto same = [](dim3 x, dim3 y) { return x.x == y.x && x.y == y.y && x.z == y.z; };
            TORCH_CHECK(t.func == r.func && t.how == r.how && same(t.grid, r.grid)
                            && same(t.block, r.block) && t.smem == r.smem && t.sizes == r.sizes,
                        "tkv bind: ", r.file, " role ", r.role,
                        " launches differently over another range of the batch");
        }
        for (size_t a = 0; a < r.sizes.size(); ++a) {
            // `bytes` is zero past an argument's end, so a short last word compares whole.
            for (size_t at = r.offsets[a]; at < r.offsets[a] + r.sizes[a]; at += sizeof(uint64_t)) {
                const uint64_t v = word(r, at);
                const int64_t ds = word(seq.launches[l], at) - v, dr = word(row.launches[l], at) - v;
                const int64_t dc = word(check.launches[l], at) - v;
                if (ds == 0 && dr == 0 && dc == 0) continue;
                TORCH_CHECK(at + sizeof(uint64_t) <= r.offsets[a] + r.sizes[a] && dc == seqs * ds + rows * dr,
                            "tkv bind: ", r.file, " role ", r.role, " argument ", a,
                            " is not an address that moves with the range");
                moves.push_back({l, at, v, ds, dr});
            }
        }
    }
    b.moves = std::move(moves);
}

// An argument word that is linear in the step's rows. A count of blocks, `each` * ceil(rows * p / q), is a
// grid axis or an int argument.
struct Grows {
    size_t launch, byte;
    uint64_t base, per_row;
};
struct Spread {
    size_t launch;
    int axis;  // of the grid; -1: the int at `byte`
    size_t byte;
    int64_t each, p, q;
    bool more = false;  // blocks the axis has beside those of the spread before it
};

// The launches of a step of `lo` to `hi` rows: the same kernels at every count.
struct Rows {
    std::shared_ptr<Bound> bound;
    int64_t lo = 0, hi = 0;
    std::vector<Grows> grows;
    std::vector<Grows> halves;  // the same for each int of a word by itself
    std::vector<Spread> spreads;  // set after them: an int of `halves` that counts blocks
    int64_t ask = 0;  // a row count to learn from as well, before these launches hold; 0: they do

    static unsigned& axis(dim3& d, int i) { return i == 0 ? d.x : i == 1 ? d.y : d.z; }

    void fit(int64_t rows)
    {
        for (const Grows& g : grows) {
            const uint64_t v = g.base + (uint64_t)rows * g.per_row;
            std::memcpy(reinterpret_cast<char*>(bound->launches[g.launch].bytes.data()) + g.byte, &v,
                        sizeof(v));
        }
        for (const Grows& g : halves)
            for (int half = 0; half < 2; ++half) {
                const uint32_t v = (uint32_t)(g.base >> 32 * half)
                                   + (uint32_t)rows * (uint32_t)(g.per_row >> 32 * half);
                std::memcpy(reinterpret_cast<char*>(bound->launches[g.launch].bytes.data()) + g.byte + 4 * half,
                            &v, sizeof(v));
            }
        for (const Spread& s : spreads) {
            const unsigned v = (unsigned)(s.each * ((rows * s.p + s.q - 1) / s.q));
            if (s.axis >= 0) {
                unsigned& at = axis(bound->launches[s.launch].grid, s.axis);
                at = s.more ? at + v : v;
            }
            else
                std::memcpy(reinterpret_cast<char*>(bound->launches[s.launch].bytes.data()) + s.byte, &v,
                            sizeof(v));
        }
    }
};

// What differs between two binds of one step, or "".
inline std::string difference(const Bound& a, const Bound& b)
{
    if (a.launches.size() != b.launches.size()) return "another number of launches";
    const auto same = [](dim3 x, dim3 y) { return x.x == y.x && x.y == y.y && x.z == y.z; };
    for (size_t l = 0; l < a.launches.size(); ++l) {
        const auto &x = a.launches[l], &y = b.launches[l];
        const std::string who = x.file + " role " + std::to_string(x.role);
        if (x.func != y.func || x.how != y.how || x.sizes != y.sizes) return who + ": another kernel";
        if (!same(x.grid, y.grid)) return who + ": another grid";
        if (!same(x.block, y.block) || x.smem != y.smem) return who + ": another block";
        for (size_t i = 0; i < x.sizes.size(); ++i)
            if (std::memcmp(x.params[i], y.params[i], x.sizes[i]) != 0)
                return who + ": another argument " + std::to_string(i);
    }
    return "";
}

// Learn how a step's launches follow its rows from binds at several counts, in rising order. A number
// that several formulas give at these counts and not at every other sets `ask` (_tkv_row_shares.h).
inline std::shared_ptr<Rows> learn_rows(const std::vector<std::pair<int64_t, std::shared_ptr<Bound>>>& at)
{
    TORCH_CHECK(!at.empty(), "tkv bind: no row count to learn from");
    auto out = std::make_shared<Rows>();
    const int64_t lo = at.front().first, hi = at.back().first;
    const std::shared_ptr<Bound>& last = at.back().second;
    out->bound = last, out->lo = lo, out->hi = hi;
    if (lo == hi) return out;
    std::vector<int64_t> counts;
    for (const auto& [n, o] : at) counts.push_back(n);
    const auto bound_at = [&](int64_t n) -> const Bound& {
        for (const auto& [m, o] : at)
            if (m == n) return *o;
        return *last;
    };
    for (size_t l = 0; l < last->launches.size(); ++l) {
        const auto& b = last->launches[l];
        const std::string who = b.file + " role " + std::to_string(b.role);
        for (const auto& [n, o] : at)
            TORCH_CHECK(o->launches.at(l).sizes == b.sizes, "tkv bind: ", who,
                        " takes other arguments at another row count");
        // `width` bytes at `byte`, read as an unsigned number.
        const auto read = [&](int64_t n, size_t byte, size_t width) {
            uint64_t v = 0;
            std::memcpy(&v, reinterpret_cast<const char*>(bound_at(n).launches[l].bytes.data()) + byte, width);
            return v;
        };
        // The rise a row, modulo the width, if one fits every count.
        const auto linear = [&](size_t byte, size_t width, uint64_t& per) {
            const uint64_t mask = width == 8 ? ~0ull : (1ull << 8 * width) - 1;
            const uint64_t x = read(lo, byte, width), rise = read(hi, byte, width) - x;
            const int64_t up = width == 8 ? (int64_t)rise : (int64_t)(int32_t)rise;
            if (up % (hi - lo) != 0) return false;
            per = (uint64_t)(up / (hi - lo));
            for (int64_t n : counts)
                if (((x + (uint64_t)(n - lo) * per) & mask) != read(n, byte, width)) return false;
            return true;
        };
        std::vector<tkv_rows::Share> stated;  // what the launch's own arguments count
        const auto learned = [&](const std::vector<int64_t>& values, bool may_be_linear) {
            const auto got = tkv_rows::learn(counts, values, may_be_linear ? std::vector<tkv_rows::Share>{} : stated,
                                             may_be_linear);
            if (got.fits && out->ask == 0) out->ask = got.ask;
            return got;
        };
        const auto ints = [&](size_t byte) {
            std::vector<int64_t> v;
            for (int64_t n : counts) v.push_back((int64_t)(int32_t)read(n, byte, 4));
            return v;
        };
        const auto still = [](const std::vector<int64_t>& v) {
            return std::all_of(v.begin(), v.end(), [&](int64_t x) { return x == v.front(); });
        };
        for (size_t i = 0; i < b.sizes.size(); ++i)
            for (size_t byte = b.offsets[i]; byte < b.offsets[i] + b.sizes[i]; byte += sizeof(uint64_t)) {
                const uint64_t x = read(lo, byte, 8);
                bool moves = false;
                for (int64_t n : counts) moves |= read(n, byte, 8) != x;
                uint64_t per = 0;
                if (!moves) continue;
                if (linear(byte, 8, per)) {
                    for (int half = 0; half < 2; ++half)
                        if (const auto v = ints(byte + 4 * half); !still(v)) learned(v, true);
                    out->grows.push_back({l, byte, x - (uint64_t)lo * per, per});
                    continue;
                }
                // Two ints share the word: rows in one, a count of blocks in the other.
                uint64_t base = 0, slope = 0;
                for (int half = 0; half < 2; ++half) {
                    const size_t at_byte = byte + 4 * half;
                    const auto got = learned(ints(at_byte), true);
                    if (linear(at_byte, 4, per)) {
                        const uint64_t start = read(lo, at_byte, 4) - (uint64_t)lo * per;
                        base |= (start & 0xffffffffull) << 32 * half;
                        slope |= (per & 0xffffffffull) << 32 * half;
                        continue;
                    }
                    TORCH_CHECK(got.fits, "tkv bind: ", who, " argument ", i,
                                " does not follow the step's rows");
                    const tkv_rows::Share& s = got.formula.first;
                    out->spreads.push_back({l, -1, at_byte, s.each, s.p, s.q});
                    stated.push_back(s);
                }
                out->halves.push_back({l, byte, base, slope});
            }
        for (int axis = 0; axis < 3; ++axis) {
            const auto grid = [&](int64_t n) {
                dim3 g = bound_at(n).launches[l].grid;
                return (int64_t)Rows::axis(g, axis);
            };
            bool moves = false;
            for (int64_t n : counts) moves |= grid(n) != grid(hi);
            if (!moves) continue;
            // Two kinds of blocks in one grid, of which an argument counts the first (kv_ctas of
            // tkv_prefill_rotate_compress_kernel), follow the rows each by itself.
            std::vector<int64_t> values;
            for (int64_t n : counts) values.push_back(grid(n));
            const auto got = learned(values, false);
            std::string seen;
            if (!got.fits)
                for (size_t i = 0; i < values.size(); ++i)
                    seen += " " + std::to_string(counts[i]) + ":" + std::to_string(values[i]);
            TORCH_CHECK(got.fits, "tkv bind: ", who, "'s grid does not follow the step's rows on axis ", axis,
                        ", rows:blocks", seen);
            const tkv_rows::Share &first = got.formula.first, &more = got.formula.more;
            out->spreads.push_back({l, axis, 0, first.each, first.p, first.q});
            if (more.each > 0) out->spreads.push_back({l, axis, 0, more.each, more.p, more.q, true});
        }
    }
    return out;
}

// A step over any row count up to the last one's.
struct AnyRows {
    std::vector<std::shared_ptr<Rows>> spans;  // consecutive, from one row
};

struct Bind {
    std::shared_ptr<Bound> bound;
    cudaStream_t stream = nullptr;
    bool capture_graph = false;
};
inline thread_local Bind open_bind;

// `allocates`: a sizing pass, whose scratch comes from the allocator.
// `capture_graph`: capture all CUDA graph nodes on the bind stream (Triton, ATen, cuBLAS, etc.)
// instead of restricting to _tkv_launch.h launches.
inline void begin(bool allocates, bool capture_graph = false)
{
    TORCH_CHECK(open_bind.bound == nullptr, "tkv bind: a bind is already open on this thread");
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
    TORCH_CHECK(stream != nullptr, "tkv bind: needs a stream of its own, not the default stream");
    cudaStreamCaptureStatus status = cudaStreamCaptureStatusNone;
    TORCH_CHECK(cudaStreamIsCapturing(stream, &status) == cudaSuccess
                    && status == cudaStreamCaptureStatusNone,
                "tkv bind: the bind stream is already capturing a graph");
    const cudaError_t err = cudaStreamBeginCapture(
        stream, allocates ? cudaStreamCaptureModeRelaxed : cudaStreamCaptureModeThreadLocal);
    TORCH_CHECK(err == cudaSuccess, "tkv bind: cudaStreamBeginCapture: ", cudaGetErrorString(err));
    open_bind = {std::make_shared<Bound>(), stream, capture_graph};
    tkv_launch::recording = capture_graph ? nullptr : &open_bind.bound->launches;
}

// A kernel node's kernel and grid, read from the driver: the runtime cannot name a kernel that another
// library loaded.
inline std::string kernel_node_name(cudaGraphNode_t node)
{
    using GetParams = CUresult (*)(CUgraphNode, CUDA_KERNEL_NODE_PARAMS*);
    using GetName = CUresult (*)(const char**, CUfunction);
    static const auto params =
        reinterpret_cast<GetParams>(driver_entry("cuGraphKernelNodeGetParams", 12000));
    static const auto name_of =
        reinterpret_cast<GetName>(driver_entry("cuFuncGetName", 12030));
    CUDA_KERNEL_NODE_PARAMS kp{};
    if (params == nullptr || params(node, &kp) != CUDA_SUCCESS) return "a kernel";
    const char* name = nullptr;
    if (name_of == nullptr || kp.func == nullptr || name_of(&name, kp.func) != CUDA_SUCCESS
        || name == nullptr)
        name = "a kernel";
    return std::string(name) + "(" + std::to_string(kp.gridDimX) + " x "
           + std::to_string(kp.gridDimY) + " x " + std::to_string(kp.gridDimZ) + ")";
}

// Extract all nodes of `graph` in topological order into `out`.
inline void extract_graph_nodes(cudaGraph_t graph, std::vector<CapturedOp>& out)
{
    using GetParams = CUresult (*)(CUgraphNode, CUDA_KERNEL_NODE_PARAMS*);
    using GetName = CUresult (*)(const char**, CUfunction);
    using GetParamInfo = CUresult (*)(CUfunction, size_t, size_t*, size_t*);
    static const auto get_params =
        reinterpret_cast<GetParams>(driver_entry("cuGraphKernelNodeGetParams", 12000));
    static const auto get_name =
        reinterpret_cast<GetName>(driver_entry("cuFuncGetName", 12030));
    static const auto get_param_info =
        reinterpret_cast<GetParamInfo>(driver_entry("cuFuncGetParamInfo", 12040));

    size_t num_nodes = 0;
    TORCH_CHECK(cudaGraphGetNodes(graph, nullptr, &num_nodes) == cudaSuccess,
                "tkv bind: cudaGraphGetNodes failed");
    if (num_nodes == 0) return;
    std::vector<cudaGraphNode_t> nodes(num_nodes);
    TORCH_CHECK(cudaGraphGetNodes(graph, nodes.data(), &num_nodes) == cudaSuccess,
                "tkv bind: cudaGraphGetNodes failed");

    std::unordered_map<cudaGraphNode_t, size_t> index_of;
    index_of.reserve(num_nodes);
    for (size_t i = 0; i < num_nodes; ++i) index_of[nodes[i]] = i;

    size_t num_edges = 0;
#if CUDART_VERSION >= 13000
    TORCH_CHECK(cudaGraphGetEdges(graph, nullptr, nullptr, nullptr, &num_edges) == cudaSuccess,
                "tkv bind: cudaGraphGetEdges failed");
#else
    TORCH_CHECK(cudaGraphGetEdges(graph, nullptr, nullptr, &num_edges) == cudaSuccess,
                "tkv bind: cudaGraphGetEdges failed");
#endif
    std::vector<std::vector<size_t>> adj(num_nodes);
    std::vector<size_t> indeg(num_nodes, 0);
    if (num_edges > 0) {
        std::vector<cudaGraphNode_t> from(num_edges), to(num_edges);
#if CUDART_VERSION >= 13000
        TORCH_CHECK(
            cudaGraphGetEdges(graph, from.data(), to.data(), nullptr, &num_edges) == cudaSuccess,
            "tkv bind: cudaGraphGetEdges failed");
#else
        TORCH_CHECK(cudaGraphGetEdges(graph, from.data(), to.data(), &num_edges) == cudaSuccess,
                    "tkv bind: cudaGraphGetEdges failed");
#endif
        for (size_t e = 0; e < num_edges; ++e) {
            const size_t u = index_of.at(from[e]), v = index_of.at(to[e]);
            adj[u].push_back(v);
            ++indeg[v];
        }
    }
    std::deque<size_t> ready;
    for (size_t i = 0; i < num_nodes; ++i)
        if (indeg[i] == 0) ready.push_back(i);
    std::vector<size_t> order;
    order.reserve(num_nodes);
    while (!ready.empty()) {
        const size_t u = ready.front();
        ready.pop_front();
        order.push_back(u);
        for (size_t v : adj[u])
            if (--indeg[v] == 0) ready.push_back(v);
    }
    TORCH_CHECK(order.size() == num_nodes, "tkv bind: captured graph has a cycle");

    out.reserve(num_nodes);
    for (size_t idx : order) {
        cudaGraphNode_t node = nodes[idx];
        cudaGraphNodeType type{};
        TORCH_CHECK(cudaGraphNodeGetType(node, &type) == cudaSuccess,
                    "tkv bind: cudaGraphNodeGetType failed");
        if (type == cudaGraphNodeTypeEmpty) continue;
        if (type == cudaGraphNodeTypeKernel) {
            TORCH_CHECK(get_params != nullptr, "tkv bind: cuGraphKernelNodeGetParams unavailable");
            CUDA_KERNEL_NODE_PARAMS kp{};
            TORCH_CHECK(get_params(node, &kp) == CUDA_SUCCESS,
                        "tkv bind: cuGraphKernelNodeGetParams failed");
            CapturedOp op;
            op.kind = CapturedOp::Kind::Kernel;
            op.func = kp.func;
            op.grid = {kp.gridDimX, kp.gridDimY, kp.gridDimZ};
            op.block = {kp.blockDimX, kp.blockDimY, kp.blockDimZ};
            op.smem = kp.sharedMemBytes;
            const char* nm = nullptr;
            if (get_name != nullptr && kp.func != nullptr && get_name(&nm, kp.func) == CUDA_SUCCESS
                && nm != nullptr)
                op.name = nm;
            else
                op.name = "kernel";
            if (kp.extra != nullptr) {
                const void* buf_ptr = nullptr;
                size_t buf_sz = 0;
                for (size_t i = 0; kp.extra[i] != CU_LAUNCH_PARAM_END; i += 2) {
                    if (kp.extra[i] == CU_LAUNCH_PARAM_BUFFER_POINTER)
                        buf_ptr = kp.extra[i + 1];
                    else if (kp.extra[i] == CU_LAUNCH_PARAM_BUFFER_SIZE)
                        buf_sz = *static_cast<const size_t*>(kp.extra[i + 1]);
                }
                TORCH_CHECK(buf_ptr != nullptr && buf_sz > 0,
                            "tkv bind: unsupported extra launch params for ", op.name);
                op.has_extra = true;
                op.extra_buf.resize(buf_sz);
                std::memcpy(op.extra_buf.data(), buf_ptr, buf_sz);
            } else if (kp.kernelParams != nullptr) {
                TORCH_CHECK(get_param_info != nullptr,
                            "tkv bind: cuFuncGetParamInfo unavailable (CUDA 12.4+ required)");
                size_t total_words = 0;
                for (size_t p = 0;; ++p) {
                    size_t off = 0, sz = 0;
                    if (get_param_info(kp.func, p, &off, &sz) != CUDA_SUCCESS) break;
                    op.offsets.push_back(total_words * sizeof(uint64_t));
                    op.sizes.push_back(sz);
                    total_words += (sz + sizeof(uint64_t) - 1) / sizeof(uint64_t);
                }
                op.bytes.assign(total_words, 0);
                for (size_t p = 0; p < op.sizes.size(); ++p) {
                    if (op.sizes[p] > 0 && kp.kernelParams[p] != nullptr)
                        std::memcpy(reinterpret_cast<char*>(op.bytes.data()) + op.offsets[p],
                                    kp.kernelParams[p], op.sizes[p]);
                }
            }
            out.push_back(std::move(op));
        } else if (type == cudaGraphNodeTypeMemcpy) {
            CapturedOp op;
            op.kind = CapturedOp::Kind::Memcpy;
            TORCH_CHECK(cudaGraphMemcpyNodeGetParams(node, &op.memcpy_params) == cudaSuccess,
                        "tkv bind: cudaGraphMemcpyNodeGetParams failed");
            if (op.memcpy_params.kind == cudaMemcpyHostToDevice
                && op.memcpy_params.srcPtr.ptr != nullptr) {
                const auto& ext = op.memcpy_params.extent;
                const size_t h = ext.height ? ext.height : 1;
                const size_t d = ext.depth ? ext.depth : 1;
                const size_t nbytes = ext.width * h * d;
                op.host_data.resize(nbytes);
                if (h == 1 && d == 1) {
                    std::memcpy(op.host_data.data(), op.memcpy_params.srcPtr.ptr, nbytes);
                } else {
                    const auto* src = static_cast<const uint8_t*>(op.memcpy_params.srcPtr.ptr);
                    const size_t pitch = op.memcpy_params.srcPtr.pitch;
                    for (size_t z = 0; z < d; ++z)
                        for (size_t y = 0; y < h; ++y)
                            std::memcpy(op.host_data.data() + (z * h + y) * ext.width,
                                        src + (z * op.memcpy_params.srcPtr.ysize + y) * pitch,
                                        ext.width);
                    op.memcpy_params.srcPtr.pitch = ext.width;
                    op.memcpy_params.srcPtr.xsize = ext.width;
                    op.memcpy_params.srcPtr.ysize = h;
                }
            }
            out.push_back(std::move(op));
        } else if (type == cudaGraphNodeTypeMemset) {
            CapturedOp op;
            op.kind = CapturedOp::Kind::Memset;
            TORCH_CHECK(cudaGraphMemsetNodeGetParams(node, &op.memset_params) == cudaSuccess,
                        "tkv bind: cudaGraphMemsetNodeGetParams failed");
            out.push_back(std::move(op));
        } else {
            TORCH_CHECK(false, "tkv bind: unsupported captured graph node type ", (int)type);
        }
    }
}

// Close the bind and return its launches. `failed`: the pipelines threw, so
// only clean up.
inline std::shared_ptr<Bound> end(bool failed)
{
    TORCH_CHECK(open_bind.bound != nullptr, "tkv bind: no bind is open on this thread");
    Bind bind = std::move(open_bind);
    open_bind = {};
    tkv_launch::recording = nullptr;
    cudaGraph_t graph = nullptr;
    const cudaError_t err = cudaStreamEndCapture(bind.stream, &graph);
    if (failed) {
        if (graph != nullptr) cudaGraphDestroy(graph);
        cudaGetLastError();
        return nullptr;
    }
    if (err != cudaSuccess) {
        if (graph != nullptr) cudaGraphDestroy(graph);
        TORCH_CHECK(false, "tkv bind: cudaStreamEndCapture: ", cudaGetErrorString(err));
    }
    if (bind.capture_graph) {
        try {
            if (graph != nullptr) extract_graph_nodes(graph, bind.bound->captured);
        } catch (...) {
            if (graph != nullptr) cudaGraphDestroy(graph);
            throw;
        }
        if (graph != nullptr) cudaGraphDestroy(graph);
        return bind.bound;
    }
    size_t nodes = 0;
    std::string kinds;
    if (graph != nullptr) {
        cudaGraphGetNodes(graph, nullptr, &nodes);
        std::vector<cudaGraphNode_t> list(nodes);
        if (nodes) cudaGraphGetNodes(graph, list.data(), &nodes);
        for (cudaGraphNode_t node : list) {
            cudaGraphNodeType type{};
            cudaGraphNodeGetType(node, &type);
            if (type == cudaGraphNodeTypeKernel) {
                kinds += " " + kernel_node_name(node);
            } else {
                kinds += " node type " + std::to_string((int)type);
            }
        }
        cudaGraphDestroy(graph);
    }
    TORCH_CHECK(nodes == 0, "tkv bind: ", nodes, " operations of this step do not go through the "
                "launch pipeline, so a handle would leave them out:", kinds);
    return bind.bound;
}

inline int submit_captured(const std::vector<CapturedOp>& ops, cudaStream_t stream, char* err,
                           size_t err_len)
{
    using LaunchFn = CUresult (*)(CUfunction, unsigned, unsigned, unsigned, unsigned, unsigned,
                                  unsigned, unsigned, CUstream, void**, void**);
    using MemsetD8Fn = CUresult (*)(CUdeviceptr, unsigned char, size_t, CUstream);
    using MemsetD16Fn = CUresult (*)(CUdeviceptr, unsigned short, size_t, CUstream);
    using MemsetD32Fn = CUresult (*)(CUdeviceptr, unsigned int, size_t, CUstream);
    using MemsetD2D8Fn = CUresult (*)(CUdeviceptr, size_t, unsigned char, size_t, size_t, CUstream);
    using MemsetD2D16Fn =
        CUresult (*)(CUdeviceptr, size_t, unsigned short, size_t, size_t, CUstream);
    using MemsetD2D32Fn = CUresult (*)(CUdeviceptr, size_t, unsigned int, size_t, size_t, CUstream);
    static const auto cu_launch =
        reinterpret_cast<LaunchFn>(driver_entry("cuLaunchKernel", 12000));
    static const auto cu_memset8 =
        reinterpret_cast<MemsetD8Fn>(driver_entry("cuMemsetD8Async", 12000));
    static const auto cu_memset16 =
        reinterpret_cast<MemsetD16Fn>(driver_entry("cuMemsetD16Async", 12000));
    static const auto cu_memset32 =
        reinterpret_cast<MemsetD32Fn>(driver_entry("cuMemsetD32Async", 12000));
    static const auto cu_memset2d8 =
        reinterpret_cast<MemsetD2D8Fn>(driver_entry("cuMemsetD2D8Async", 12000));
    static const auto cu_memset2d16 =
        reinterpret_cast<MemsetD2D16Fn>(driver_entry("cuMemsetD2D16Async", 12000));
    static const auto cu_memset2d32 =
        reinterpret_cast<MemsetD2D32Fn>(driver_entry("cuMemsetD2D32Async", 12000));

    void* stack_ptrs[64];
    std::vector<void*> heap_ptrs;
    for (const CapturedOp& op : ops) {
        if (op.kind == CapturedOp::Kind::Kernel) {
            if (cu_launch == nullptr) {
                if (err != nullptr && err_len > 0)
                    std::snprintf(err, err_len, "tkv bound launch: cuLaunchKernel unavailable");
                return (int)cudaErrorNotSupported;
            }
            CUresult cr = CUDA_SUCCESS;
            if (op.has_extra) {
                size_t sz = op.extra_buf.size();
                void* extra[5] = {CU_LAUNCH_PARAM_BUFFER_POINTER,
                                  const_cast<uint8_t*>(op.extra_buf.data()),
                                  CU_LAUNCH_PARAM_BUFFER_SIZE, &sz, CU_LAUNCH_PARAM_END};
                cr = cu_launch(op.func, op.grid.x, op.grid.y, op.grid.z, op.block.x, op.block.y,
                               op.block.z, op.smem, reinterpret_cast<CUstream>(stream), nullptr,
                               extra);
            } else {
                const size_t n = op.offsets.size();
                void** ptrs = stack_ptrs;
                if (n > 64) {
                    heap_ptrs.resize(n);
                    ptrs = heap_ptrs.data();
                }
                char* base = const_cast<char*>(reinterpret_cast<const char*>(op.bytes.data()));
                for (size_t i = 0; i < n; ++i) ptrs[i] = base + op.offsets[i];
                cr = cu_launch(op.func, op.grid.x, op.grid.y, op.grid.z, op.block.x, op.block.y,
                               op.block.z, op.smem, reinterpret_cast<CUstream>(stream),
                               n ? ptrs : nullptr, nullptr);
            }
            if (cr != CUDA_SUCCESS) {
                if (err != nullptr && err_len > 0)
                    std::snprintf(err, err_len, "tkv bound launch: %s: CUresult %d",
                                  op.name.c_str(), (int)cr);
                return (int)cudaErrorLaunchFailure;
            }
        } else if (op.kind == CapturedOp::Kind::Memcpy) {
            cudaMemcpy3DParms mp = op.memcpy_params;
            if (!op.host_data.empty()) mp.srcPtr.ptr = const_cast<uint8_t*>(op.host_data.data());
            const cudaError_t rc = cudaMemcpy3DAsync(&mp, stream);
            if (rc != cudaSuccess) {
                if (err != nullptr && err_len > 0)
                    std::snprintf(err, err_len, "tkv bound memcpy: %s", cudaGetErrorString(rc));
                return (int)rc;
            }
        } else if (op.kind == CapturedOp::Kind::Memset) {
            const auto& ms = op.memset_params;
            const auto dst = reinterpret_cast<CUdeviceptr>(ms.dst);
            const auto cs = reinterpret_cast<CUstream>(stream);
            CUresult cr = CUDA_SUCCESS;
            if (ms.height <= 1) {
                if (ms.elementSize == 1 && cu_memset8 != nullptr)
                    cr = cu_memset8(dst, static_cast<unsigned char>(ms.value), ms.width, cs);
                else if (ms.elementSize == 2 && cu_memset16 != nullptr)
                    cr = cu_memset16(dst, static_cast<unsigned short>(ms.value), ms.width, cs);
                else if (ms.elementSize == 4 && cu_memset32 != nullptr)
                    cr = cu_memset32(dst, ms.value, ms.width, cs);
                else
                    cr = CUDA_ERROR_INVALID_VALUE;
            } else {
                if (ms.elementSize == 1 && cu_memset2d8 != nullptr)
                    cr = cu_memset2d8(dst, ms.pitch, static_cast<unsigned char>(ms.value), ms.width,
                                      ms.height, cs);
                else if (ms.elementSize == 2 && cu_memset2d16 != nullptr)
                    cr = cu_memset2d16(dst, ms.pitch, static_cast<unsigned short>(ms.value),
                                       ms.width, ms.height, cs);
                else if (ms.elementSize == 4 && cu_memset2d32 != nullptr)
                    cr = cu_memset2d32(dst, ms.pitch, ms.value, ms.width, ms.height, cs);
                else
                    cr = CUDA_ERROR_INVALID_VALUE;
            }
            if (cr != CUDA_SUCCESS) {
                if (err != nullptr && err_len > 0)
                    std::snprintf(err, err_len, "tkv bound memset: CUresult %d", (int)cr);
                return (int)cudaErrorLaunchFailure;
            }
        }
    }
    return 0;
}

}  // namespace tkv_bound

// Submit a bound step on `stream`. Returns 0, or the first launch's cudaError_t
// with its message in `err`. No torch, no Python, no allocation: a graph capture
// records these launches as it would the pipelines' own.
extern "C" inline int tkv_bound_run(void* bound, cudaStream_t stream, char* err, size_t err_len)
{
    auto* b = static_cast<tkv_bound::Bound*>(bound);
    for (tkv_launch::Recorded& r : b->launches) {
        const cudaError_t rc =
            tkv_launch::submit(r.how, r.func, r.grid, r.block, r.smem, stream, r.params.data());
        if (rc != cudaSuccess) {
            if (err != nullptr && err_len > 0)
                std::snprintf(err, err_len, "tkv bound launch: %s role %d: %s", r.file.c_str(),
                              r.role, cudaGetErrorString(rc));
            return (int)rc;
        }
    }
    if (!b->captured.empty())
        return tkv_bound::submit_captured(b->captured, stream, err, err_len);
    return 0;
}

// Submit a bound step matching arbi-serve's step_bound.cuh signature:
//   int run(void* bound, const void* step, cudaStream_t stream, char* err, size_t err_len)
// If `step` is a BoundSlot with a non-null `active` pointer, runs `active`; otherwise runs `bound`.
extern "C" inline int tkv_bound_run_step(void* bound, const void* step, cudaStream_t stream,
                                         char* err, size_t err_len)
{
    void* target = bound;
    if (step != nullptr) {
        void* active = static_cast<const tkv_bound::BoundSlot*>(step)->active;
        if (active != nullptr) target = active;
    }
    if (target == nullptr) {
        if (err != nullptr && err_len > 0)
            std::snprintf(err, err_len, "tkv bound step: no active handle in slot");
        return (int)cudaErrorInvalidValue;
    }
    return tkv_bound_run(target, stream, err, err_len);
}

// tkv_bound_run over the range that starts at sequence `seq` and query row `row`
// of the batch the step was bound to move over.
extern "C" inline int tkv_bound_run_at(void* bound, int64_t seq, int64_t row, cudaStream_t stream,
                                       char* err, size_t err_len)
{
    static_cast<tkv_bound::Bound*>(bound)->place(seq, row);
    return tkv_bound_run(bound, stream, err, err_len);
}

// tkv_bound_run of a step of `rows` rows, over a handle of bind_rows.
extern "C" inline int tkv_bound_run_rows(void* any, int64_t rows, cudaStream_t stream, char* err,
                                         size_t err_len)
{
    for (const auto& s : static_cast<tkv_bound::AnyRows*>(any)->spans)
        if (s->lo <= rows && rows <= s->hi) {
            s->fit(rows);
            return tkv_bound_run(s->bound.get(), stream, err, err_len);
        }
    if (err != nullptr && err_len > 0)
        std::snprintf(err, err_len, "tkv bound step: %lld rows were not bound", (long long)rows);
    return (int)cudaErrorInvalidValue;
}

inline void tkv_register_bound(py::module_ m)
{
    using tkv_bound::Bound;
    using tkv_bound::Rows;
    py::class_<Rows, std::shared_ptr<Rows>>(m, "Rows")
        .def_readonly("bound", &Rows::bound)
        .def("fit", &Rows::fit)
        .def_readonly("ask", &Rows::ask)
        .def_property_readonly("steps", [](const Rows& r) {
            // Rows a grid's next block starts after: where a wrong slope would show.
            std::vector<int64_t> q;
            for (const auto& s : r.spreads) q.push_back(s.q);
            return q;
        });
    py::class_<tkv_bound::AnyRows, std::shared_ptr<tkv_bound::AnyRows>>(m, "AnyRows")
        .def(py::init([](std::vector<std::shared_ptr<Rows>> spans) {
            return std::make_shared<tkv_bound::AnyRows>(tkv_bound::AnyRows{std::move(spans)});
        }))
        .def_property_readonly("address", [](tkv_bound::AnyRows& a) {
            return reinterpret_cast<uintptr_t>(static_cast<void*>(&a));
        });
    m.def("learn_rows", &tkv_bound::learn_rows, py::arg("at"));
    m.def("difference", &tkv_bound::difference, py::arg("a"), py::arg("b"));
    m.attr("RUN_ROWS_ADDRESS") = reinterpret_cast<uintptr_t>(&tkv_bound_run_rows);
    py::class_<Bound, std::shared_ptr<Bound>>(m, "Bound")
        .def_property_readonly(
            "address", [](Bound& b) { return reinterpret_cast<uintptr_t>(static_cast<void*>(&b)); })
        .def("describe",
             [](const Bound& b) {
                 py::list out;
                 for (const auto& r : b.launches) {
                     py::list args;
                     for (size_t i = 0; i < r.sizes.size(); ++i)
                         args.append(py::bytes(static_cast<const char*>(r.params[i]), r.sizes[i]));
                     py::dict d;
                     d["module"] = r.file;
                     d["role"] = r.role;
                     d["how"] = (int)r.how;
                     d["grid"] = py::make_tuple(r.grid.x, r.grid.y, r.grid.z);
                     d["block"] = py::make_tuple(r.block.x, r.block.y, r.block.z);
                     d["smem"] = r.smem;
                     d["args"] = args;
                     out.append(d);
                 }
                 for (const auto& op : b.captured) {
                     py::dict d;
                     if (op.kind == tkv_bound::CapturedOp::Kind::Kernel) {
                         d["module"] = op.name;
                         d["role"] = 0;
                         d["how"] = -1;
                         d["grid"] = py::make_tuple(op.grid.x, op.grid.y, op.grid.z);
                         d["block"] = py::make_tuple(op.block.x, op.block.y, op.block.z);
                         d["smem"] = op.smem;
                     } else if (op.kind == tkv_bound::CapturedOp::Kind::Memcpy) {
                         d["module"] = "memcpy";
                         d["role"] = 0;
                         d["how"] = -2;
                     } else {
                         d["module"] = "memset";
                         d["role"] = 0;
                         d["how"] = -3;
                     }
                     out.append(d);
                 }
                 return out;
             })
        .def("place", &Bound::place)
        .def("run", [](Bound& b) {
            char err[512] = {};
            const int rc = tkv_bound_run(&b, c10::cuda::getCurrentCUDAStream(), err, sizeof(err));
            TORCH_CHECK(rc == 0, err);
        });
    py::class_<tkv_bound::BoundSlot, std::shared_ptr<tkv_bound::BoundSlot>>(m, "BoundSlot")
        .def(py::init([]() { return std::make_shared<tkv_bound::BoundSlot>(); }))
        .def_property_readonly("address", [](tkv_bound::BoundSlot& s) {
            return reinterpret_cast<uintptr_t>(static_cast<void*>(&s));
        })
        .def("set", [](tkv_bound::BoundSlot& s, Bound& b) { s.active = static_cast<void*>(&b); })
        .def("clear", [](tkv_bound::BoundSlot& s) { s.active = nullptr; });
    m.def("begin", &tkv_bound::begin, py::arg("allocates"), py::arg("capture_graph") = false);
    m.def("end", &tkv_bound::end, py::arg("failed"));
    m.def("learn_moves", &tkv_bound::learn_moves, py::arg("bound"), py::arg("seq"), py::arg("row"),
          py::arg("check"), py::arg("seqs"), py::arg("rows"));
    m.attr("RUN_AT_ADDRESS") = reinterpret_cast<uintptr_t>(&tkv_bound_run_at);
    m.attr("RUN_ADDRESS") = reinterpret_cast<uintptr_t>(&tkv_bound_run);
    m.attr("RUN_STEP_ADDRESS") = reinterpret_cast<uintptr_t>(&tkv_bound_run_step);
}
