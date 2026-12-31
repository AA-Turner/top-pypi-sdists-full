// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// A layer's int8 prefill bound at boot: the planner's Layer filled from the
// layer's own tensors and builds, with the kernel of every index a plan can
// name. After the bind nothing here touches torch or Python (planned.py says
// what goes in; _prefill_planner.h plans a step of it).
//
// Include after _turbo_attn_int8_adapter.h.
#pragma once

#include <cstring>

#include "_prefill_planner.h"

namespace tkv_prefill_adapter {

struct Planned {
    tkv_prefill::Layer layer{};
    // The layer's own addresses; a step adds its own to a copy.
    tkv_prefill::Buffers buffers{};
    std::vector<const void*> kernels =
        std::vector<const void*>((size_t)tkv_prefill::kKernelCount, nullptr);
    std::vector<std::string> names = std::vector<std::string>((size_t)tkv_prefill::kKernelCount);
    tkv_plan::Limits limits{};
    // Modules and tensors the addresses belong to.
    std::vector<py::object> holds;
};

template <typename T>
T from_bytes(const py::dict& facts, const char* name)
{
    const std::string raw = facts[name].cast<py::bytes>();
    TORCH_CHECK(raw.size() == sizeof(T), "tkv prefill bind: ", name, " is ", raw.size(),
                " bytes, not ", sizeof(T));
    T out;
    std::memcpy(&out, raw.data(), sizeof(T));
    return out;
}

inline c10::optional<torch::Tensor> tensor_or_none(const py::dict& facts, const char* name)
{
    const py::object v = facts[name];
    if (v.is_none()) return c10::nullopt;
    return v.cast<torch::Tensor>();
}

inline std::shared_ptr<Planned> bind_layer(const py::dict& facts, const py::dict& variants,
                                           const py::list& combines)
{
    using namespace tkv_prefill;
    auto out = std::make_shared<Planned>();
    Layer& l = out->layer;
    Ni8HostParams& f = l.fixed;
    auto num = [&](const char* name) { return facts[name].cast<int64_t>(); };
    l.bounds = {num("max_rows"), num("max_seqs"), num("max_keys"), num("max_splits")};
#define TKV_FACT(name) l.name = num(#name);
    TKV_FACT(head_dim) TKV_FACT(k_bits) TKV_FACT(v_bits) TKV_FACT(num_q_heads)
    TKV_FACT(num_kv_heads) TKV_FACT(requant) TKV_FACT(window_left) TKV_FACT(window_right)
    TKV_FACT(causal) TKV_FACT(sink) TKV_FACT(relbias) TKV_FACT(rel_extent)
    TKV_FACT(splits_rows_out) TKV_FACT(fresh_s8) TKV_FACT(window_build) TKV_FACT(pinned_splits)
    TKV_FACT(batch_invariant) TKV_FACT(window_keys) TKV_FACT(widened_window) TKV_FACT(key_bytes)
    TKV_FACT(partials) TKV_FACT(sms)
#undef TKV_FACT
    l.split_budget = facts["split_budget"].cast<double>();
    l.prices = from_bytes<Prices>(facts, "prices");
    l.wide = from_bytes<Costs>(facts, "wide");
    l.rules = from_bytes<Rules>(facts, "rules");
    TORCH_CHECK(l.num_kv_heads > 0 && l.num_q_heads % l.num_kv_heads == 0,
                "tkv prefill bind: ", l.num_q_heads, " query heads over ", l.num_kv_heads);

    const auto kv = facts["kv_cache"].cast<torch::Tensor>();
    ni8_host::cache_params(f, kv, l.num_kv_heads, num("k_packed_off"), num("v_packed_off"),
                           num("k_norm_off"), num("v_norm_off"));
    ni8_host::score_params(f, facts["softmax_scale"].cast<double>(),
                           facts["softcap"].cast<double>(), facts["k_unit"].cast<double>(),
                           facts["v_unit"].cast<double>());
    const auto k_lut = facts["k_lut"].cast<torch::Tensor>(), v_lut = facts["v_lut"].cast<torch::Tensor>();
    const auto k_tab = facts["k_tab"].cast<torch::Tensor>(), v_tab = facts["v_tab"].cast<torch::Tensor>();
    f.k_lut = reinterpret_cast<const uint8_t*>(k_lut.data_ptr());
    f.v_lut = reinterpret_cast<const uint8_t*>(v_lut.data_ptr());
    f.k_tab = reinterpret_cast<const uint32_t*>(k_tab.data_ptr());
    f.v_tab = reinterpret_cast<const uint32_t*>(v_tab.data_ptr());
    const auto alibi = tensor_or_none(facts, "alibi_slopes");
    if (alibi) {
        TORCH_CHECK(alibi->is_cuda() && alibi->dtype() == torch::kFloat32 && alibi->is_contiguous()
                        && alibi->numel() == l.num_q_heads,
                    "alibi_slopes must be (Hq,) fp32 contiguous cuda");
        f.alibi_slopes = alibi->data_ptr<float>();
    }

    Buffers& b = out->buffers;
    b.kv = reinterpret_cast<Address>(kv.data_ptr());
    b.cache_pages = kv.size(0);
    const auto sink = tensor_or_none(facts, "sink_per_head");
    TORCH_CHECK(sink.has_value() == (l.sink == 1), "tkv prefill bind: a sink per head is the layer's own");
    if (sink) {
        TORCH_CHECK(sink->is_cuda() && sink->dtype() == torch::kFloat32 && sink->dim() == 1
                        && sink->is_contiguous() && sink->numel() == l.num_q_heads,
                    "a sink per head must be (Hq,) fp32 contiguous cuda");
        b.sink = reinterpret_cast<Address>(sink->data_ptr());
    }

    bool ring_read = false;
    for (const Variant& want : tkv_prefill::variants(l, num("fresh_chunks") != 0)) {
        const py::object mod = variants[py::int_(want.id())];
        const auto held = mod.attr("_module").cast<std::shared_ptr<Module>>();
        const ni8_host::Variant& v = held->ready();
        const Ni8Meta& m = v.m;
        const bool over_split = want.build == kPredec || want.build == kPredecWide;
        TORCH_CHECK(m.d == l.head_dim && m.tm == kTileM
                        && (m.predec != 0) == over_split
                        && (!m.seqgrid || (want.one_sequence && over_split && m.d == 256 && m.ring && !m.vfold))
                        && !m.pair && !m.sparse && !m.fresh && !m.persist && m.need_qscratch
                        && (m.relbias == l.relbias || (m.relbias == 1 && l.relbias == 3 && !m.predec))
                        && (m.softcap != 0) == (f.softcap_l2 > 0.f)
                        && (m.alibi != 0) == alibi.has_value(),
                    "tkv prefill bind: ", v.file, " is not the layer's build ", want.id());
        ni8_host::check_tables(m, k_lut, v_lut, k_tab, v_tab);
        const auto ring_q = tensor_or_none(facts, "ring_q");
        TORCH_CHECK(ring_q.has_value() == (m.ring != 0), "tkv prefill bind: ", v.file,
                    m.ring ? " reads a recent ring the layer has not" : " reads no recent ring");
        if (m.ring && !ring_read) {
            ni8_host::ring_params(f, m, ring_q, tensor_or_none(facts, "ring_s"),
                                  tensor_or_none(facts, "ring_tag"), num("ring_w"),
                                  num("ring_entries"), l.num_kv_heads);
            ring_read = true;
        }
        // Sets the mainloop's shared memory limit too: a submission sets none.
        const int resident = ni8_host::ctas_per_sm(v, (int)kv.get_device());
        l.loaded[want.id()] = {std::max(1, resident), m};
        for (int role : {kNi8QuantizeQ, kNi8Vmax, kNi8Predecode, kNi8Prefill}) {
            if (v.k.k[role] == nullptr) continue;
            const int32_t at = Planner::kernel_index(kInt8, want.id(), role);
            out->kernels[at] = v.k.k[role];
            out->names[at] = std::string(role_kernel(role)) + " of " + v.file;
        }
        out->holds.push_back(mod);
    }
    TORCH_CHECK(combines.size() == 2, "tkv prefill bind: the split combine has two widths");
    for (int wide = 0; wide < 2; ++wide) {
        const py::object mod = combines[wide];
        const int32_t at = Planner::kernel_index(kCombine, wide, 0);
        out->kernels[at] = reinterpret_cast<const void*>(mod.attr("kernel")().cast<uintptr_t>());
        out->names[at] = "tq_prefill_split_combine_kernel of " + mod.attr("__file__").cast<std::string>();
        out->holds.push_back(mod);
    }
    for (const Launchable& k : kernels(l, num("fresh_chunks") != 0))
        TORCH_CHECK(out->kernels[k.index], "tkv prefill bind: a plan can launch kernel ", k.index,
                    " and no build has it");
    out->limits = limits(l);
    for (const auto& item : facts)
        if (THPVariable_Check(item.second.ptr()))
            out->holds.push_back(py::reinterpret_borrow<py::object>(item.second));
    return out;
}

// A step's own tensors, whole: every sequence and every row of it.
struct StepTensors {
    torch::Tensor q, out, block_table, cu_q, cu_k;
    c10::optional<torch::Tensor> lse_out, fresh_k, fresh_v, cached_len, fresh_off, sink, rel_r, rel_p,
        ancestor;
};

inline tkv_prefill::Buffers buffers_of(const Planned& p, const StepTensors& t, int64_t rows,
                                       int64_t seqs)
{
    using tkv_prefill::Address;
    const auto& l = p.layer;
    const int64_t hq = l.num_q_heads, d = l.head_dim;
    auto at = [](const torch::Tensor& x) { return reinterpret_cast<Address>(x.data_ptr()); };
    auto is = [&](const torch::Tensor& x, torch::Dtype dt, at::IntArrayRef sizes, const char* what) {
        TORCH_CHECK(x.is_cuda() && x.dtype() == dt && x.sizes() == sizes, "tkv prefill: ", what,
                    " must be ", sizes, " ", dt, " on the card, not ", x.sizes(), " ", x.dtype());
    };
    tkv_prefill::Buffers b = p.buffers;
    is(t.q, torch::kBFloat16, {rows, hq, d}, "q");
    is(t.out, torch::kBFloat16, {rows, hq, d}, "out");
    TORCH_CHECK(t.q.is_contiguous() && t.out.is_contiguous(), "tkv prefill: q and out are contiguous");
    b.q = at(t.q), b.out = at(t.out), b.out_stride = hq * d, b.out_head_stride = d;
    TORCH_CHECK(t.block_table.is_cuda() && t.block_table.dtype() == torch::kInt32
                    && t.block_table.dim() == 2 && t.block_table.size(0) == seqs
                    && t.block_table.stride(1) == 1
                    && (seqs == 1 || t.block_table.stride(0) >= t.block_table.size(1)),
                "tkv prefill: block_table must be (sequences, pages) int32 with unit column stride");
    b.block_table = at(t.block_table);
    b.table_pages = t.block_table.size(1), b.table_stride = t.block_table.stride(0);
    is(t.cu_q, torch::kInt32, {seqs + 1}, "cu_q");
    is(t.cu_k, torch::kInt32, {seqs + 1}, "cu_k");
    b.cu_q = at(t.cu_q), b.cu_k = at(t.cu_k);
    if (t.lse_out) {
        is(*t.lse_out, torch::kFloat32, {rows, hq}, "lse_out");
        b.lse_out = at(*t.lse_out);
    }
    if (t.fresh_k) {
        TORCH_CHECK(t.fresh_v && t.cached_len && t.fresh_off, "tkv prefill: a chunk comes with its values, "
                    "its cached lengths and its offsets");
        b.fresh_rows = t.fresh_k->size(0);
        for (const auto* x : {&*t.fresh_k, &*t.fresh_v}) {
            is(*x, torch::kBFloat16, {b.fresh_rows, l.num_kv_heads, d}, "a chunk");
            TORCH_CHECK(x->is_contiguous(), "tkv prefill: a chunk is contiguous");
        }
        is(*t.cached_len, torch::kInt32, {seqs}, "cached_len");
        is(*t.fresh_off, torch::kInt32, {seqs}, "fresh_off");
        b.fresh_k = at(*t.fresh_k), b.fresh_v = at(*t.fresh_v);
        b.cached_len = at(*t.cached_len), b.fresh_off = at(*t.fresh_off);
    }
    TORCH_CHECK(t.sink.has_value() == (l.sink == 2), "tkv prefill: a step brings a sink per token, and only that");
    if (t.sink) {
        is(*t.sink, torch::kFloat32, {rows, hq}, "a sink per token");
        TORCH_CHECK(t.sink->is_contiguous(), "tkv prefill: a sink is contiguous");
        b.sink = at(*t.sink);
    }
    TORCH_CHECK(t.rel_r.has_value() == (l.relbias != 0) && t.rel_p.has_value() == (l.relbias == 1 || l.relbias == 3),
                "tkv prefill: the relative bias is not the one the layer was bound with");
    if (t.rel_r) {
        is(*t.rel_r, torch::kFloat32, {rows, hq, l.relbias == 2 ? l.rel_extent : 16}, "rel_bias rows");
        TORCH_CHECK(t.rel_r->is_contiguous(), "tkv prefill: rel_bias rows are contiguous");
        b.rel_r = at(*t.rel_r);
    }
    if (t.rel_p) {
        is(*t.rel_p, torch::kFloat32, {16, l.rel_extent}, "the rel_bias table");
        TORCH_CHECK(t.rel_p->is_contiguous(), "tkv prefill: the rel_bias table is contiguous");
        b.rel_p = at(*t.rel_p);
    }
    if (t.ancestor) {
        const int64_t m = t.ancestor->size(-1), trees = t.ancestor->size(0);
        is(*t.ancestor, torch::kInt32, {trees, m, m}, "the tree mask");
        TORCH_CHECK(t.ancestor->is_contiguous() && (trees == 1 || trees == seqs) && rows == m * seqs,
                    "tkv prefill: a tree mask is one tree, or one a sequence, as wide as each sequence's rows");
        b.ancestor = at(*t.ancestor), b.ancestor_m = m, b.ancestor_seqs = trees;
    }
    return b;
}

// One planned step on torch's stream. `own` attends the parts the plan leaves
// to the decode and verify kernels: own(verify, first sequence, end, first row,
// end). Returns the parts, as (kind, sequences, rows, launches).
inline std::vector<std::array<int64_t, 4>> attend(
    const Planned& p, const StepTensors& t, const std::vector<int64_t>& q_lens,
    const std::vector<int64_t>& kv_lens, int64_t verify_seqs, int64_t max_keys, int64_t splits,
    const py::object& own)
{
    TORCH_CHECK(q_lens.size() == kv_lens.size() && !q_lens.empty(), "tkv prefill: one length of each a sequence");
    TORCH_CHECK(!tkv_launch::recording, "tkv prefill: a planned step is held as its plan, not as recorded launches");
    int64_t rows = 0;
    for (int64_t n : q_lens) rows += n;
    const auto b = buffers_of(p, t, rows, (int64_t)q_lens.size());
    cudaStream_t stream = at::cuda::getCurrentCUDAStream();
    cudaStreamCaptureStatus capture = cudaStreamCaptureStatusNone;
    TORCH_CHECK(cudaStreamIsCapturing(stream, &capture) == cudaSuccess, "tkv prefill: no stream");
    const tkv_prefill::Step step{q_lens.data(), kv_lens.data(), (int64_t)q_lens.size(), verify_seqs,
                                 max_keys, splits, capture != cudaStreamCaptureStatusNone};
    // The limit counts the longest step. This one's own need is what it is
    // planned to use, wherever its scratch lies.
    static thread_local tkv_plan::Plan plan;
    tkv_prefill::plan_step(p.layer, step, b, tkv_plan::Scratch::kAlign, p.limits.scratch, plan);
    const torch::Tensor scratch = torch::empty({(int64_t)std::max<uint64_t>(plan.scratch_used, 1)},
                                               t.cu_q.options().dtype(torch::kUInt8));
    tkv_prefill::plan_step(p.layer, step, b, reinterpret_cast<tkv_plan::Address>(scratch.data_ptr()),
                           plan.scratch_used, plan);
    std::vector<std::array<int64_t, 4>> done;
    void* args[tkv_prefill::kMaxArgs];
    for (const tkv_plan::Part& part : plan.parts) {
        done.push_back({(int64_t)part.kind, part.seqs, part.rows, part.launches});
        if (part.kind != tkv_plan::PartKind::kLaunches) {
            TORCH_CHECK(!own.is_none(), "tkv prefill: the plan leaves rows to a decode or verify step");
            own(part.kind == tkv_plan::PartKind::kVerify, part.seq, part.seq + part.seqs, part.row,
                part.row + part.rows);
            continue;
        }
        for (uint32_t i = part.first_launch; i < part.first_launch + part.launches; ++i) {
            const tkv_plan::Launch& x = plan.launches[i];
            for (uint32_t a = 0; a < x.args; ++a) args[a] = const_cast<void*>(plan.arg(x, a));
            const cudaError_t rc = tkv_launch::submit(
                static_cast<tkv_launch::How>((int)x.how), p.kernels[x.kernel],
                dim3(x.grid.x, x.grid.y, x.grid.z), dim3(x.block.x, x.block.y, x.block.z), x.smem,
                stream, args);
            TORCH_CHECK(rc == cudaSuccess, "tkv prefill: ", p.names[x.kernel], ": ", cudaGetErrorString(rc));
        }
    }
    return done;
}

inline void register_planned(py::module_ m)
{
    py::class_<Planned, std::shared_ptr<Planned>>(m, "Planned")
        .def_property_readonly("scratch_bytes", [](const Planned& p) { return p.limits.scratch; })
        .def_property_readonly("max_launches", [](const Planned& p) { return p.limits.launches; })
        .def_property_readonly("kernels", [](const Planned& p) {
            py::dict out;
            for (size_t i = 0; i < p.kernels.size(); ++i)
                if (p.kernels[i]) out[py::int_(i)] = p.names[i];
            return out;
        })
        .def("attend", [](const Planned& p, torch::Tensor q, torch::Tensor out, torch::Tensor block_table,
                          torch::Tensor cu_q, torch::Tensor cu_k, const std::vector<int64_t>& q_lens,
                          const std::vector<int64_t>& kv_lens, int64_t verify_seqs, int64_t max_keys,
                          int64_t splits, c10::optional<torch::Tensor> lse_out,
                          c10::optional<torch::Tensor> fresh_key, c10::optional<torch::Tensor> fresh_value,
                          c10::optional<torch::Tensor> fresh_cached_len,
                          c10::optional<torch::Tensor> fresh_off, c10::optional<torch::Tensor> sink,
                          c10::optional<torch::Tensor> rel_r, c10::optional<torch::Tensor> rel_p,
                          c10::optional<torch::Tensor> ancestor_mask, const py::object& own) {
            return attend(p, {q, out, block_table, cu_q, cu_k, lse_out, fresh_key, fresh_value,
                              fresh_cached_len, fresh_off, sink, rel_r, rel_p, ancestor_mask},
                          q_lens, kv_lens, verify_seqs, max_keys, splits, own);
        }, py::arg("q"), py::arg("out"), py::arg("block_table"), py::arg("cu_q"), py::arg("cu_k"),
           py::kw_only(), py::arg("q_lens"), py::arg("kv_lens"), py::arg("verify_seqs") = 0,
           py::arg("max_keys") = 0, py::arg("splits") = 1, py::arg("lse_out") = py::none(),
           py::arg("fresh_key") = py::none(), py::arg("fresh_value") = py::none(),
           py::arg("fresh_cached_len") = py::none(), py::arg("fresh_off") = py::none(),
           py::arg("sink") = py::none(), py::arg("rel_r") = py::none(), py::arg("rel_p") = py::none(),
           py::arg("ancestor_mask") = py::none(), py::arg("own") = py::none());
    m.def("bind_layer", &bind_layer, "A layer's prefill, planned natively (planned.py).",
          py::arg("facts"), py::arg("variants"), py::arg("combines"));
    m.def("variants", [](int64_t head_dim, bool requant, int64_t max_seqs, int64_t max_splits,
                         bool fresh_chunks, bool fresh_s8) {
        tkv_prefill::Layer l{};
        l.head_dim = head_dim, l.requant = requant, l.fresh_s8 = fresh_s8;
        l.bounds.seqs = max_seqs, l.bounds.splits = max_splits;
        std::vector<std::array<int64_t, 4>> out;
        for (const auto& v : tkv_prefill::variants(l, fresh_chunks))
            out.push_back({v.id(), v.build, v.one_sequence, v.hybrid});
        return out;
    }, "The builds a layer loads: (id, build, one sequence, with a bf16 chunk).");
}

}  // namespace tkv_prefill_adapter
