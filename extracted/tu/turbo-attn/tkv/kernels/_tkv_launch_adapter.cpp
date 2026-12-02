// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The one torch-side module of the torch-free kernel families
// (tkv/kernels/_devmod.py, ``launch_host``): every family's launch pipeline,
// compiled together once per torch build. A family's variants are device-only
// fatbins built with no torch; its adapter header loads one as a CUDA library
// and binds its entry points with the in-process extension's signatures.
//
// WHY ONE MODULE. Each engine image pins its own torch, so whatever is
// compiled against torch is paid once per engine per torch build. One module
// keeps that a single build however many families run torch-free, and a
// family added later registers here rather than adding a build.
//
// Each family is a submodule (``decode``, ``prefill``, ``compress_store``, ``aux``)
// with its own ``bind`` and ``META_ABI``.
#include <torch/extension.h>

#include "_cuda_compress_store_adapter.h"
#include "_tkv_aux_adapter.h"
#include "_turbo_attn_decode_adapter.h"
#include "_turbo_attn_int8_adapter.h"

PYBIND11_MODULE(TORCH_EXTENSION_NAME, m)
{
    tkv_register_decode(m.def_submodule("decode"));
    tkv_register_prefill(m.def_submodule("prefill"));
    tkv_register_compress_store(m.def_submodule("compress_store"));
    tkv_register_aux(m.def_submodule("aux"));
}
