// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// One attention layer bound at boot (tkv/runtime/bound_layer.py): a step's host
// lengths in, its store, attention and rotations out on the caller's stream. No
// Python, no torch and no card memory of its own.
//
// A step in which every sequence brings the same rows and decodes or verifies
// runs the launches held for its shape. Any other step runs the store and the
// rotations of its row count around the launches planned for its lengths: a
// step of whole prompts, up to a length, over its bf16 rows and any other over
// the stored ones: by the int8 planner, or where the bf16 prefill reads them
// (_stored_plan.h) by its own. A step the layer was not bound for is refused by name;
// nothing stands in.
//
// Include after _tkv_planned.h, _prefill_bind.h and _turbo_attn_bf16_adapter.h.
#pragma once

#include <algorithm>
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

#include "_stored_plan.h"
#include "_turbo_attn_bf16_plan.h"

// What a step hands every layer. Lengths are host memory, one per sequence.
struct TkvStep {
    uint64_t size;            // sizeof(TkvStep)
    const int64_t* q_lens;    // rows it brings
    const int64_t* kv_lens;   // keys it attends, its own rows included
    int64_t seqs;
    int64_t verify_seqs;      // the first ones, whose rows verify a draft
    int64_t capturing;        // the launches are recorded and replayed for other lengths
};

namespace tkv_layer {

using tkv_bound::AnyRows;
using tkv_bound::Bound;

// Launches of a step of `seqs` sequences of `rows` rows each, for KV up to `max_kv`.
// No launches: the layer plans such a step by its lengths.
struct Whole {
    int64_t seqs, rows, max_kv;
    std::shared_ptr<Bound> bound;
};

// The shortest one that reaches the step's longest KV, or null.
inline const Whole* whole_for(const std::vector<Whole>& held, int64_t seqs, int64_t rows, int64_t max_kv)
{
    const Whole* best = nullptr;
    for (const Whole& w : held)
        if (w.seqs == seqs && w.rows == rows && w.max_kv >= max_kv
            && (best == nullptr || w.max_kv < best->max_kv))
            best = &w;
    return best;
}

struct Shape {
    int64_t rows = 0, max_kv = 0;
    int64_t each = 0;  // rows of every sequence of a decode or verify step; 0: another step
    bool prompts = false;  // no sequence has keys from an earlier step
};

inline Shape shape_of(const TkvStep& s)
{
    Shape out;
    bool same = s.seqs > 0;
    out.prompts = s.seqs > 0 && s.verify_seqs == 0;
    for (int64_t i = 0; i < s.seqs; ++i) {
        out.rows += s.q_lens[i];
        out.max_kv = std::max(out.max_kv, s.kv_lens[i]);
        same &= s.q_lens[i] == s.q_lens[0];
        out.prompts &= s.q_lens[i] == s.kv_lens[i];
    }
    if (same && (s.q_lens[0] == 1 || s.verify_seqs == s.seqs)) out.each = s.q_lens[0];
    return out;
}

// The page lists and decode work lists the layers of one step share.
struct Lists {
    std::vector<Whole> whole;
};

// What runs around a step's planned launches; `after` may be null.
struct Around {
    std::shared_ptr<AnyRows> before, after;
};

// Whole prompts, attended over the bf16 rows the step brings.
struct Prompts {
    tkv_bf16::Layer layer{};
    tkv_bf16::Run run{};
    int64_t below = 0;  // of fewer keys than this
    int64_t rows = 0, seqs = 0;  // the most of a step
    Around around;
    py::object holds;
};

// The bf16 prefill over stored keys.
struct Stored {
    bool verifies_only = false;  // no prefill and no mixed step
    tkv_stored::Layer layer{};
    std::shared_ptr<tkv_stored::Chooser> chooser;  // the layers of a step share one
    py::object holds;
};

struct Layer {
    // Set in a layer that stores a step's rows and attends to nothing. It holds no other launch.
    std::shared_ptr<AnyRows> store;
    std::vector<Whole> whole;
    std::shared_ptr<Prompts> prompts;  // null: they are attended as any other chunk
    // The other steps, by one of these; none in a layer bound for decode and verify alone.
    std::shared_ptr<tkv_prefill_adapter::Planned> prefill;
    std::shared_ptr<Stored> stored;
    tkv_prefill::Buffers buffers{};
    tkv_planned::Layer launches;
    std::vector<std::shared_ptr<Bound>> ranges;  // what `launches.held` points to
    Around around;  // store and Q's rotation; the output's
    tkv_plan::Address scratch = 0;
    uint64_t scratch_bytes = 0;
    tkv_plan::Plan plan;
};

inline std::string words(const TkvStep& s, const Shape& of)
{
    return std::to_string(s.seqs) + " sequences, " + std::to_string(of.rows) + " rows, "
           + std::to_string(s.verify_seqs) + " verifying, KV up to " + std::to_string(of.max_kv);
}

inline int refuse(char* err, size_t err_len, const std::string& why)
{
    return tkv_planned::refuse(err, err_len, (int)cudaErrorInvalidValue, why);
}

inline int run_lists(Lists& l, const TkvStep& s, cudaStream_t stream, char* err, size_t err_len)
{
    const Shape of = shape_of(s);
    if (of.each == 0) return 0;  // a planned part writes its own
    const Whole* w = whole_for(l.whole, s.seqs, of.each, of.max_kv);
    if (w == nullptr) return refuse(err, err_len, "no page lists were bound for " + words(s, of));
    return w->bound == nullptr ? 0 : tkv_bound_run(w->bound.get(), stream, err, err_len);
}

inline bool as_prompts(const Layer& l, const Shape& of)
{
    return l.prompts != nullptr && of.prompts && of.max_kv < l.prompts->below;
}

// The step's plan into `l.plan`; returns what runs around it. `launched`: it is about to be submitted.
inline const Around& plan(Layer& l, const TkvStep& s, const Shape& of, bool launched)
{
    if (as_prompts(l, of)) {
        const Prompts& p = *l.prompts;
        if (of.rows > p.rows || s.seqs > p.seqs)
            throw tkv_plan::Refused(words(s, of) + " pass the layer's limit of "
                                    + std::to_string(p.rows) + " rows of "
                                    + std::to_string(p.seqs) + " sequences");
        tkv_bf16::Run run = p.run;
        run.seqs = (int)s.seqs, run.rows = (int)of.rows;
        l.plan.clear();
        tkv_plan::Scratch scratch(l.scratch, l.scratch_bytes);
        tkv_bf16::attend(l.plan, scratch, p.layer, run);
        l.plan.parts.push_back({tkv_plan::PartKind::kLaunches, 0, (int32_t)s.seqs, 0,
                                (int32_t)of.rows, (int32_t)of.max_kv, 0,
                                (uint32_t)l.plan.launches.size()});
        return p.around;
    }
    if (l.stored != nullptr && (of.each > 0 || !l.stored->verifies_only)) {
        // The offsets that find a step's own rows are written for prefill and mixed steps alone.
        const tkv_stored::Step step{s.q_lens, s.kv_lens, s.seqs, of.each == 0, s.capturing != 0};
        l.plan.clear();
        tkv_plan::Scratch scratch(l.scratch, l.scratch_bytes);
        const auto* chosen =
            tkv_stored::attend(l.plan, scratch, l.stored->layer, *l.stored->chooser, step);
        if (launched && chosen != nullptr) {
            if (chosen->keys_beyond) ++tkv_stored::keys_beyond_scratch;
            if (chosen->partials_beyond) ++tkv_stored::partials_beyond_scratch;
        }
        l.plan.parts.push_back({tkv_plan::PartKind::kLaunches, 0, (int32_t)s.seqs, 0,
                                (int32_t)of.rows, (int32_t)of.max_kv, 0,
                                (uint32_t)l.plan.launches.size()});
        return l.around;
    }
    if (l.prefill == nullptr)
        throw tkv_plan::Refused("the layer was bound for decode and verify steps, not " + words(s, of));
    const tkv_prefill::Step step{s.q_lens, s.kv_lens, s.seqs, s.verify_seqs, 0, 1, s.capturing};
    tkv_prefill::plan_step(l.prefill->layer, step, l.buffers, l.scratch, l.scratch_bytes, l.plan);
    return l.around;
}

inline int run(Layer& l, const TkvStep& s, cudaStream_t stream, char* err, size_t err_len)
{
    const Shape of = shape_of(s);
    if (l.store != nullptr) return tkv_bound_run_rows(l.store.get(), of.rows, stream, err, err_len);
    if (of.each > 0 && !as_prompts(l, of)) {
        const Whole* w = whole_for(l.whole, s.seqs, of.each, of.max_kv);
        if (w == nullptr) return refuse(err, err_len, "nothing was bound for " + words(s, of));
        if (w->bound != nullptr) return tkv_bound_run(w->bound.get(), stream, err, err_len);
    }
    const Around& around = plan(l, s, of, true);
    int rc = tkv_planned::check(l.launches, l.plan, err, err_len);
    if (rc == 0) rc = tkv_bound_run_rows(around.before.get(), of.rows, stream, err, err_len);
    if (rc == 0) rc = tkv_planned::submit(l.launches, l.plan, stream, err, err_len);
    if (rc == 0 && around.after != nullptr)
        rc = tkv_bound_run_rows(around.after.get(), of.rows, stream, err, err_len);
    return rc;
}

// Equal for two steps exactly when a graph that recorded one replays the other with its arguments
// updated. 0: a step the layer was not bound for.
inline uint64_t identity(Layer& l, const TkvStep& s)
{
    const Shape of = shape_of(s);
    if (l.store != nullptr) return (uint64_t)of.rows;
    if (of.each > 0 && !as_prompts(l, of)) {
        const Whole* w = whole_for(l.whole, s.seqs, of.each, of.max_kv);
        if (w == nullptr) return 0;
        if (w->bound != nullptr) return (uint64_t) reinterpret_cast<uintptr_t>(w->bound.get());
    }
    plan(l, s, of, false);
    const uint64_t id = tkv_planned::identity(l.launches, l.plan);
    return id == 0 ? 0 : (id ^ (uint64_t)of.rows * 0x9e3779b97f4a7c15u) | 1;
}

template <typename F>
int guarded(const TkvStep* s, char* err, size_t err_len, F&& go)
{
    try {
        if (s->size != sizeof(TkvStep)) return refuse(err, err_len, "a TkvStep of another version");
        return go();
    } catch (const std::exception& e) {
        return refuse(err, err_len, e.what());
    }
}

}  // namespace tkv_layer

// Each returns 0, or a cudaError_t with its message in `err`; nothing reaches the
// stream when the step is refused.
extern "C" inline int tkv_lists_run(void* lists, const TkvStep* step, cudaStream_t stream, char* err,
                                    size_t err_len)
{
    return tkv_layer::guarded(step, err, err_len, [&] {
        return tkv_layer::run_lists(*static_cast<tkv_layer::Lists*>(lists), *step, stream, err, err_len);
    });
}

extern "C" inline int tkv_layer_run(void* layer, const TkvStep* step, cudaStream_t stream, char* err,
                                    size_t err_len)
{
    return tkv_layer::guarded(step, err, err_len, [&] {
        return tkv_layer::run(*static_cast<tkv_layer::Layer*>(layer), *step, stream, err, err_len);
    });
}

// The step's identity in `*id`: what a caller compares before it replays a graph.
extern "C" inline int tkv_layer_identity(void* layer, const TkvStep* step, uint64_t* id, char* err,
                                         size_t err_len)
{
    return tkv_layer::guarded(step, err, err_len, [&] {
        *id = tkv_layer::identity(*static_cast<tkv_layer::Layer*>(layer), *step);
        return 0;
    });
}

inline void tkv_register_layer(py::module_ m)
{
    using namespace tkv_layer;
    using tkv_prefill_adapter::StepTensors;
    using OptT = c10::optional<torch::Tensor>;
    using Held = std::vector<std::tuple<int64_t, int64_t, int64_t, std::shared_ptr<Bound>>>;
    const auto wholes = [](const Held& held) {
        std::vector<Whole> out;
        for (const auto& [seqs, rows, max_kv, b] : held) out.push_back({seqs, rows, max_kv, b});
        return out;
    };
    py::class_<Lists, std::shared_ptr<Lists>>(m, "Lists")
        .def(py::init([wholes](const Held& held) {
            return std::make_shared<Lists>(Lists{wholes(held)});
        }))
        .def_property_readonly("address", [](Lists& l) {
            return reinterpret_cast<uintptr_t>(static_cast<void*>(&l));
        });
    py::class_<Layer, std::shared_ptr<Layer>>(m, "Layer")
        .def(py::init([wholes](const Held& held) {
            auto l = std::make_shared<Layer>();
            l->whole = wholes(held);
            return l;
        }))
        .def(py::init([](std::shared_ptr<AnyRows> store) {
            TORCH_CHECK(store != nullptr, "tkv layer: no launches to store with");
            auto l = std::make_shared<Layer>();
            l->store = std::move(store);
            return l;
        }))
        // `ranges`: decode and verify steps over part of a batch, as (sequences, rows each, KV, handle).
        .def("plan_with", [](Layer& l, std::shared_ptr<tkv_prefill_adapter::Planned> p,
                             const tkv_prefill_adapter::StepTensors& t, int64_t rows, int64_t seqs,
                             const Held& ranges, std::shared_ptr<AnyRows> before,
                             std::shared_ptr<AnyRows> after, const torch::Tensor& scratch) {
            l.buffers = tkv_prefill_adapter::buffers_of(*p, t, rows, seqs);
            TORCH_CHECK(l.prefill == nullptr && l.stored == nullptr && l.prompts == nullptr,
                        "tkv layer: plan a layer once");
            l.launches.kernels = p->kernels, l.launches.names = p->names;
            l.launches.args.resize(tkv_prefill::kMaxArgs);
            for (const auto& [n, each, max_kv, b] : ranges) {
                l.launches.held.push_back({each == 1 ? tkv_plan::PartKind::kDecode
                                                     : tkv_plan::PartKind::kVerify,
                                           (int32_t)n, (int32_t)(n * each), (int32_t)max_kv, b.get()});
                l.ranges.push_back(b);
            }
            TORCH_CHECK(scratch.is_cuda() && scratch.dtype() == torch::kUInt8 && scratch.is_contiguous()
                            && (uint64_t)scratch.numel() >= p->limits.scratch,
                        "tkv layer: a planned step takes ", p->limits.scratch, " scratch bytes, not ",
                        scratch.numel());
            l.scratch = reinterpret_cast<tkv_plan::Address>(scratch.data_ptr());
            l.scratch_bytes = (uint64_t)scratch.numel();
            l.around = {std::move(before), std::move(after)}, l.prefill = std::move(p);
        })
        // Prefill, mixed and wide verify steps by the bf16 prefill over stored keys. `plain` and `coded` are
        // its builds (turbo_attn_bf16_paged.py); `codes` are the arguments its launcher takes for them.
        .def("stored_with", [](Layer& l, const py::object& plain, const py::object& coded,
                               const py::list& combines, const tkv_prefill_adapter::StepTensors& t,
                               const torch::Tensor& k, const torch::Tensor& v,
                               const std::vector<OptT>& codes, std::shared_ptr<tkv_stored::Chooser> chooser,
                               double scale, bool causal, int64_t window_left, int64_t window_right,
                               double softcap, OptT sink, OptT alibi_slopes, int64_t max_rows,
                               int64_t max_seqs,
                               int64_t max_keys, bool verifies_only, uint64_t need,
                               std::shared_ptr<AnyRows> before, std::shared_ptr<AnyRows> after,
                               const torch::Tensor& scratch) {
            using tkv_plan::Address;
            const auto at = [](const torch::Tensor& x) { return reinterpret_cast<Address>(x.data_ptr()); };
            TORCH_CHECK(l.prefill == nullptr && l.stored == nullptr && l.prompts == nullptr,
                        "tkv layer: plan a layer once");
            TORCH_CHECK(codes.size() == 6 && combines.size() == 2 && chooser != nullptr,
                        "tkv layer: stored keys come with their norms, tables and levels, two combines "
                        "and the choice");
            const int64_t hq = t.q.size(1), hkv = k.size(2), d = t.q.size(2);
            for (const auto* x : {&t.q, &t.out})
                TORCH_CHECK(x->is_cuda() && x->is_contiguous() && x->dtype() == torch::kBFloat16
                                && x->size(0) >= max_rows,
                            "tkv layer: q and out are contiguous bf16 tensors of the longest step");
            for (const auto* x : {&t.block_table, &t.cu_q, &t.cu_k})
                TORCH_CHECK(x->is_cuda() && x->dtype() == torch::kInt32 && x->size(0) >= max_seqs,
                            "tkv layer: a step's page table and offsets are int32 on the card");
            TORCH_CHECK(scratch.is_cuda() && scratch.dtype() == torch::kUInt8 && scratch.is_contiguous()
                            && (uint64_t)scratch.numel() >= need,
                        "tkv layer: a step over stored keys takes ", need, " scratch bytes, not ",
                        scratch.numel());
            const auto& a = chooser->shape;
            TORCH_CHECK(a.num_q_heads == hq && a.num_kv_heads == hkv && a.window_left == window_left,
                        "tkv layer: the choice is another layer's");
            const auto module = [](const py::object& build) -> const tkv_bf16::Variant& {
                return build.attr("_module").cast<std::shared_ptr<tkv_bf16_adapter::Module>>()->ready();
            };
            const tkv_bf16::Variant &flat = module(plain), &paged = module(coded);
            TORCH_CHECK(paged.m.kv_fmt == 3 && flat.m.kv_fmt == 0 && flat.m.tile_m == paged.m.tile_m
                            && flat.m.tile_n == a.key_tile,
                        "tkv layer: ", paged.file, " and ", flat.file, " are not the builds of one plan");
            auto s = std::make_shared<Stored>();
            auto& to = s->layer;
            const OptT rel_r = t.rel_r, rel_p = t.rel_p;
            const auto facts = [&](const tkv_bf16::Variant& mod, const torch::Tensor& keys,
                                   const torch::Tensor& values, OptT table,
                                   const tkv_bf16::StoredArgs& stored) {
                return tkv_bf16::params_of(mod, t.q, keys, values, table, t.cu_q, t.cu_k, t.out,
                                           c10::nullopt, scale, causal, window_left, window_right, sink,
                                           c10::nullopt, 1, c10::nullopt, c10::nullopt, softcap,
                                           alibi_slopes, rel_r, rel_p, 1.0, 1.0, stored, {});
            };
            // The shape of rows decoded into the scratch; a step sets where they are.
            const auto rows = scratch.narrow(0, 0, 2 * hkv * d).view(torch::kBFloat16).view({1, hkv, d});
            to.plain_facts = facts(flat, rows, rows, c10::nullopt, {});
            to.coded_facts = facts(paged, k, v, t.block_table,
                                   {codes[0], codes[1], codes[2], codes[3], codes[4], codes[5],
                                    t.fresh_k, t.fresh_v, t.cached_len, t.fresh_off, c10::nullopt,
                                    c10::nullopt});
            const auto hold = [&](const void* kernel, const std::string& name) {
                l.launches.kernels.push_back(kernel);
                l.launches.names.push_back(name);
                return (int32_t)l.launches.kernels.size() - 1;
            };
            const int device = (int)t.q.get_device();
            tkv_bf16::allow_smem(flat, kBf16Flat, device);
            tkv_bf16::allow_smem(paged, kBf16Paged, device);
            to.plain = {hold(flat.k[kBf16Flat], "the flat bf16 prefill of " + flat.file), flat.m.threads,
                        (uint32_t)flat.m.smem};
            to.coded = {hold(paged.k[kBf16Paged], "the paged bf16 prefill of " + paged.file),
                        paged.m.threads, (uint32_t)paged.m.smem};
            to.decode = {hold(paged.k[kBf16Decode], "the decode of a step's keys of " + paged.file),
                         tkv_bf16::shape_of((int)d).threads, (uint32_t)tkv_bf16::decode_smem(paged)};
            int32_t* const merges[2] = {&to.combine, &to.combine_wide};
            for (size_t wide = 0; wide < 2; ++wide)
                *merges[wide] = hold(reinterpret_cast<const void*>(
                                         combines[wide].attr("kernel")().cast<uintptr_t>()),
                                     "the merge of " + combines[wide].attr("__file__").cast<std::string>());
            l.launches.args.resize(tkv_prefill::kMaxArgs);
            TORCH_CHECK(flat.m.alibi == paged.m.alibi && flat.m.relbias == paged.m.relbias,
                        "tkv layer: ", paged.file, " and ", flat.file, " are not the builds of one plan");
            to.build = {flat.m.alibi != 0, flat.m.relbias};
            to.head_dim = (int)d, to.tile_m = flat.m.tile_m, to.sms = a.sms;
            to.max_rows = max_rows, to.max_seqs = max_seqs, to.max_keys = max_keys;
            if (t.fresh_k.has_value()) {
                TORCH_CHECK(t.fresh_k->is_contiguous() && t.fresh_v->is_contiguous(),
                            "tkv layer: a step's own rows are contiguous");
                to.own_k = at(*t.fresh_k), to.own_v = at(*t.fresh_v);
            }
            s->verifies_only = verifies_only, s->chooser = std::move(chooser);
            s->holds = py::make_tuple(plain, coded, combines, t, k, v, codes, sink, alibi_slopes, scratch);
            l.scratch = at(scratch), l.scratch_bytes = (uint64_t)scratch.numel();
            l.around = {std::move(before), std::move(after)}, l.stored = std::move(s);
        }, py::arg("plain"), py::arg("coded"), py::arg("combines"), py::arg("step"), py::kw_only(),
           py::arg("k"), py::arg("v"), py::arg("codes"), py::arg("chooser"), py::arg("scale"),
           py::arg("causal"), py::arg("window_left"), py::arg("window_right"), py::arg("softcap") = 0.0,
           py::arg("sink") = py::none(), py::arg("alibi_slopes") = py::none(), py::arg("max_rows"), py::arg("max_seqs"),
           py::arg("max_keys"), py::arg("verifies_only"), py::arg("need"), py::arg("before"), py::arg("after") = py::none(),
           py::arg("scratch"))
        // Whole prompts shorter than `below`, by a bf16 prefill build (turbo_attn_bf16_paged.py) over
        // the step's tensors, each whole. After plan_with() or stored_with().
        .def("prompts_with", [](Layer& l, const py::object& build, const torch::Tensor& q,
                                const torch::Tensor& k, const torch::Tensor& v, const torch::Tensor& cu,
                                const torch::Tensor& out, double scale, bool causal, int64_t window_left,
                                int64_t window_right, double softcap, OptT sink, OptT alibi_slopes,
                                OptT rel_r, OptT rel_p, int64_t below, std::shared_ptr<AnyRows> before,
                                std::shared_ptr<AnyRows> after) {
            using tkv_plan::Address;
            TORCH_CHECK((l.prefill != nullptr || l.stored != nullptr) && l.prompts == nullptr,
                        "tkv layer: whole prompts join a planned layer, once");
            const auto held = build.attr("_module").cast<std::shared_ptr<tkv_bf16_adapter::Module>>();
            const tkv_bf16::Variant& mod = held->ready();
            for (const auto* x : {&q, &k, &v, &out})
                TORCH_CHECK(x->is_contiguous() && x->dtype() == torch::kBFloat16 && x->size(0) == q.size(0),
                            "tkv layer: a step's rows are contiguous bf16 tensors of one length");
            TORCH_CHECK(cu.is_cuda() && cu.dtype() == torch::kInt32 && cu.is_contiguous(),
                        "tkv layer: a step's offsets are contiguous int32 on the card");
            auto p = std::make_shared<Prompts>();
            p->layer.facts = tkv_bf16::params_of(mod, q, k, v, c10::nullopt, cu, cu, out, c10::nullopt,
                                                 scale, causal, window_left, window_right, sink,
                                                 c10::nullopt, 1, c10::nullopt, c10::nullopt, softcap,
                                                 alibi_slopes, rel_r, rel_p, 1.0, 1.0);
            p->layer.head_dim = mod.m.head_dim, p->layer.combine = -1;
            p->layer.build = {mod.m.alibi != 0, mod.m.relbias};
            tkv_bf16::check(p->layer);
            const auto shape = tkv_bf16::shape_of(mod.m.head_dim);
            TORCH_CHECK(shape.tile_m == mod.m.tile_m && shape.threads == mod.m.threads
                            && (int)shape.smem == mod.m.smem,
                        "tkv layer: ", mod.file, " is not the build a plan launches at head dim ",
                        mod.m.head_dim);
            tkv_bf16::allow_smem(mod, kBf16Flat, (int)q.get_device());
            p->layer.attend = (int32_t)l.launches.kernels.size();
            l.launches.kernels.push_back(mod.k[kBf16Flat]);
            l.launches.names.push_back("the flat bf16 prefill of " + mod.file);
            const auto at = [](const torch::Tensor& x) { return reinterpret_cast<Address>(x.data_ptr()); };
            p->run = {at(q), at(k), at(v), 0, at(cu), at(cu), at(out), 0, 0, 0, 0, 1};
            p->below = below, p->rows = q.size(0), p->seqs = cu.size(0) - 1;
            p->around = {std::move(before), std::move(after)};
            p->holds = py::make_tuple(build, q, k, v, cu, out, sink, alibi_slopes, rel_r, rel_p);
            l.prompts = std::move(p);
        }, py::arg("build"), py::kw_only(), py::arg("q"), py::arg("k"), py::arg("v"), py::arg("cu"),
           py::arg("out"), py::arg("scale"), py::arg("causal"), py::arg("window_left"),
           py::arg("window_right"), py::arg("softcap") = 0.0, py::arg("sink") = py::none(),
           py::arg("alibi_slopes") = py::none(), py::arg("rel_r") = py::none(),
           py::arg("rel_p") = py::none(), py::arg("below"), py::arg("before"),
           py::arg("after") = py::none())
        .def_property_readonly("address", [](Layer& l) {
            return reinterpret_cast<uintptr_t>(static_cast<void*>(&l));
        });
    py::class_<StepTensors>(m, "StepTensors")
        .def(py::init([](torch::Tensor q, torch::Tensor out, torch::Tensor block_table,
                         torch::Tensor cu_q, torch::Tensor cu_k, OptT fresh_k, OptT fresh_v,
                         OptT cached_len, OptT fresh_off, OptT sink, OptT rel_r, OptT rel_p) {
            return StepTensors{q, out, block_table, cu_q, cu_k, c10::nullopt, fresh_k, fresh_v,
                               cached_len, fresh_off, sink, rel_r, rel_p, c10::nullopt};
        }), py::arg("q"), py::arg("out"), py::arg("block_table"), py::arg("cu_q"), py::arg("cu_k"),
            py::kw_only(), py::arg("fresh_k") = py::none(), py::arg("fresh_v") = py::none(),
            py::arg("cached_len") = py::none(), py::arg("fresh_off") = py::none(),
            py::arg("sink") = py::none(), py::arg("rel_r") = py::none(), py::arg("rel_p") = py::none());
    // `ask` and `prices`: the bytes of choice.py's StoredAsk and StoredPrices; None: this card has none.
    py::class_<tkv_stored::Chooser, std::shared_ptr<tkv_stored::Chooser>>(m, "StoredChooser")
        .def(py::init([](const std::string& ask, const c10::optional<std::string>& prices,
                         int64_t most_rows) {
            auto c = std::make_shared<tkv_stored::Chooser>();
            TORCH_CHECK(ask.size() == sizeof(c->shape)
                            && (!prices.has_value() || prices->size() == sizeof(c->prices)),
                        "tkv layer: a choice of another version");
            std::memcpy(&c->shape, ask.data(), sizeof(c->shape));
            if (prices.has_value()) std::memcpy(&c->prices, prices->data(), sizeof(c->prices));
            c->most_rows = most_rows;
            return c;
        }), py::arg("ask"), py::arg("prices"), py::arg("most_rows"));
    // Launches whose keys, and whose best choice's partials, the reserved scratch did not hold.
    m.def("stored_beyond_scratch", [] {
        return std::make_pair(tkv_stored::keys_beyond_scratch.load(),
                              tkv_stored::partials_beyond_scratch.load());
    });
    m.attr("RUN_LISTS") = reinterpret_cast<uintptr_t>(&tkv_lists_run);
    m.attr("RUN_LAYER") = reinterpret_cast<uintptr_t>(&tkv_layer_run);
    m.attr("IDENTITY") = reinterpret_cast<uintptr_t>(&tkv_layer_identity);
}
