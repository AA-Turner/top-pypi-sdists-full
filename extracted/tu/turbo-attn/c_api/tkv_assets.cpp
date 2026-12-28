// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Manifest fatbin resolver, autotune JSON table loader, and calibration JSON loader
// for standalone libtkv.so (zero Python, zero PyTorch).

#include "tkv.h"
#include "tkv_devmod.hpp"
#include "tkv_json.hpp"

#include <cstdlib>
#include <cstring>
#include <map>
#include <memory>
#include <string>
#include <vector>

struct tkv_manifest {
    std::string base_dir;
    std::map<std::string, std::string> entries;
};

struct tkv_autotune_table {
    std::vector<tkv_autotune_entry_t> entries;
};

struct tkv_calibration {
    // key: (layer_idx, is_v) -> scale_inv vector
    std::map<std::pair<int32_t, int32_t>, std::vector<float>> scale_inv;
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

std::string dirname_of(const std::string& p)
{
    auto pos = p.find_last_of('/');
    return pos == std::string::npos ? "." : p.substr(0, pos);
}

}  // namespace

extern "C" {

TKV_API tkv_status_t tkv_manifest_open(const char* manifest_json_path,
                                       const char* fatbin_dir_override,
                                       tkv_manifest_t** out_manifest)
{
    return guard([&] {
        TKV_CHECK(manifest_json_path && out_manifest, TKV_ERR_INVALID_ARG, "null manifest args");
        auto root = tkv_json::parse_file(manifest_json_path);
        TKV_CHECK(root.is_object(), TKV_ERR_INVALID_ARG, "manifest root must be JSON object");

        auto m = std::make_unique<tkv_manifest>();
        if (fatbin_dir_override && fatbin_dir_override[0] != '\0') {
            m->base_dir = fatbin_dir_override;
        } else if (const char* env_dir = std::getenv("TKV_FATBIN_DIR"); env_dir && env_dir[0]) {
            m->base_dir = env_dir;
        } else {
            m->base_dir = dirname_of(manifest_json_path);
        }

        const tkv_json::Value* kernels = root.get("kernels");
        const tkv_json::Value* map_obj = (kernels && kernels->is_object()) ? kernels : &root;
        for (const auto& [k, v] : map_obj->obj) {
            if (v.is_string()) m->entries[k] = v.as_str();
        }
        *out_manifest = m.release();
    });
}

TKV_API void tkv_manifest_destroy(tkv_manifest_t* manifest) { delete manifest; }

TKV_API tkv_status_t tkv_manifest_resolve(const tkv_manifest_t* manifest, const char* key,
                                          char* out_path, size_t out_path_cap)
{
    return guard([&] {
        TKV_CHECK(manifest && key && out_path && out_path_cap > 0, TKV_ERR_INVALID_ARG,
                  "invalid manifest_resolve args");
        auto it = manifest->entries.find(key);
        TKV_CHECK(it != manifest->entries.end(), TKV_ERR_NOT_FOUND,
                  std::string("manifest key not found: ") + key);
        std::string resolved = it->second;
        if (!resolved.empty() && resolved[0] != '/') {
            resolved = manifest->base_dir + "/" + resolved;
        }
        TKV_CHECK(resolved.size() + 1 <= out_path_cap, TKV_ERR_INVALID_ARG,
                  "out_path buffer too small");
        std::memcpy(out_path, resolved.c_str(), resolved.size() + 1);
    });
}

TKV_API tkv_status_t tkv_autotune_table_load(const char* json_path, int32_t h_kv, int32_t h_q,
                                             int32_t head_dim, int32_t k_bw, int32_t v_bw,
                                             int32_t block_m, tkv_autotune_table_t** out_table)
{
    return guard([&] {
        TKV_CHECK(json_path && out_table, TKV_ERR_INVALID_ARG, "null autotune_table_load args");
        auto root = tkv_json::parse_file(json_path);
        const tkv_json::Value* shapes = root.get("shapes");
        TKV_CHECK(shapes && shapes->is_array(), TKV_ERR_INVALID_ARG,
                  "autotune JSON missing 'shapes' array");

        const tkv_json::Value* matched_shape = nullptr;
        for (const auto& s : shapes->arr) {
            const tkv_json::Value* ax = s.get("axes");
            if (!ax || !ax->is_object()) continue;
            auto match = [&](const char* name, int32_t want) {
                if (want <= 0) return true;
                const tkv_json::Value* v = ax->get(name);
                return v && v->is_number() && v->as_i32() == want;
            };
            if (match("h_kv", h_kv) && match("h_q", h_q) && match("head_dim", head_dim)
                && match("k_bw", k_bw) && match("v_bw", v_bw) && match("block_m", block_m)) {
                matched_shape = &s;
                break;
            }
        }
        TKV_CHECK(matched_shape != nullptr, TKV_ERR_NOT_FOUND,
                  "no matching shape in autotune JSON");

        const tkv_json::Value* cells = matched_shape->get("cells");
        TKV_CHECK(cells && cells->is_array(), TKV_ERR_INVALID_ARG, "shape missing 'cells' array");

        auto tbl = std::make_unique<tkv_autotune_table>();
        for (const auto& c : cells->arr) {
            if (!c.is_object()) continue;
            tkv_autotune_entry_t e{};
            e.batch = c.get("num_seqs") ? c.get("num_seqs")->as_i32(1) : 1;
            e.seq_len_bucket = c.get("seq_len") ? c.get("seq_len")->as_i32(1024) : 1024;
            e.variant = TKV_DECODE_VARIANT_SPLITK;
            e.num_splits = c.get("num_splits") ? c.get("num_splits")->as_i32(1) : 1;
            e.tile_tokens = c.get("tile_tokens") ? c.get("tile_tokens")->as_i32(4) : 4;
            e.min_blocks = c.get("min_blocks") ? c.get("min_blocks")->as_i32(-1) : -1;
            e.hpw = c.get("hpw") ? c.get("hpw")->as_i32(-1) : -1;
            tbl->entries.push_back(e);
        }
        *out_table = tbl.release();
    });
}

TKV_API void tkv_autotune_table_destroy(tkv_autotune_table_t* table) { delete table; }

TKV_API const tkv_autotune_entry_t* tkv_autotune_table_entries(const tkv_autotune_table_t* table,
                                                               int32_t* out_len)
{
    if (!table) {
        if (out_len) *out_len = 0;
        return nullptr;
    }
    if (out_len) *out_len = (int32_t)table->entries.size();
    return table->entries.data();
}

TKV_API tkv_status_t tkv_calibration_load(const char* json_path, tkv_calibration_t** out_calib)
{
    return guard([&] {
        TKV_CHECK(json_path && out_calib, TKV_ERR_INVALID_ARG, "null calibration_load args");
        auto root = tkv_json::parse_file(json_path);
        const tkv_json::Value* cals = root.get("calibrations");
        TKV_CHECK(cals && cals->is_object(), TKV_ERR_INVALID_ARG,
                  "calibration JSON missing 'calibrations' object");

        // Prefer "hadamard/lloyd", else first entry
        const tkv_json::Value* cal = cals->get("hadamard/lloyd");
        if (!cal && !cals->obj.empty()) cal = &cals->obj.begin()->second;
        TKV_CHECK(cal && cal->is_object(), TKV_ERR_NOT_FOUND, "no calibration entry found");

        auto out = std::make_unique<tkv_calibration>();
        if (const tkv_json::Value* pcs = cal->get("per_channel_scales"); pcs && pcs->is_object()) {
            for (int is_v = 0; is_v < 2; ++is_v) {
                const tkv_json::Value* side = pcs->get(is_v ? "v" : "k");
                if (!side || !side->is_object()) continue;
                for (const auto& [layer_str, arr] : side->obj) {
                    if (!arr.is_array()) continue;
                    int32_t layer_idx = std::stoi(layer_str);
                    std::vector<float> inv;
                    inv.reserve(arr.arr.size());
                    for (const auto& v : arr.arr) {
                        double s = v.as_f64(1.0);
                        inv.push_back(s != 0.0 ? (float)(1.0 / s) : 1.0f);
                    }
                    out->scale_inv[{layer_idx, is_v}] = std::move(inv);
                }
            }
        }
        *out_calib = out.release();
    });
}

TKV_API void tkv_calibration_destroy(tkv_calibration_t* calib) { delete calib; }

TKV_API tkv_status_t tkv_calibration_get_scale_inv(const tkv_calibration_t* calib,
                                                   int32_t layer_idx, int32_t is_v,
                                                   float* out_scale_inv, int32_t max_elems,
                                                   int32_t* out_num_elems)
{
    return guard([&] {
        TKV_CHECK(calib && out_num_elems, TKV_ERR_INVALID_ARG, "null calibration args");
        auto it = calib->scale_inv.find({layer_idx, is_v ? 1 : 0});
        TKV_CHECK(it != calib->scale_inv.end(), TKV_ERR_NOT_FOUND,
                  "no per_channel_scales for requested (layer, side)");
        *out_num_elems = (int32_t)it->second.size();
        if (out_scale_inv) {
            TKV_CHECK(max_elems >= *out_num_elems, TKV_ERR_INVALID_ARG, "output buffer too small");
            std::memcpy(out_scale_inv, it->second.data(),
                        (size_t)*out_num_elems * sizeof(float));
        }
    });
}

}  // extern "C"
