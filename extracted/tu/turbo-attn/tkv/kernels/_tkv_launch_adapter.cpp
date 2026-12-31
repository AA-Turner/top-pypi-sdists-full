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
// Each family is a submodule (``decode``, ``prefill``, ``bf16``, ``compress_store``,
// ``aux``) with its own ``bind`` and ``META_ABI``. ``bound`` holds a step's launches back and
// replays them (_tkv_bound_adapter.h); ``layer`` runs a whole layer of them (_tkv_layer.h).
//
// ZERO-LIBTORCH MIGRATION STATUS:
//   * ``prefill`` (int8) and ``bf16`` (plain, paged, and stored-codec kv_fmt==3) direct
//     dispatch are routed through standalone zero-libtorch ``libtkv.so`` + ``_tkv_capi``
//     by default in ``tkv/kernels/_devmod.py`` whenever bundled under ``tkv/_c_api/``.
//     Their submodules stay registered here only as a pure-Python fallback (when
//     ``libtkv.so`` is absent or ``TKV_NATIVE_LIBTKV=0``) and for legacy C++ interop
//     (``_prefill_bind.h`` / ``_tkv_layer.h`` reading ``._module``).
//   * ``decode``, ``compress_store``, ``aux``, ``bound``, and ``layer`` remain served here
//     until their full option matrices are migrated to standalone ``libtkv.so``.
#include <torch/extension.h>

#include "_cuda_compress_store_adapter.h"
#include "_prefill_choice_c.h"
#include "_tkv_aux_adapter.h"
#include "_tkv_bound_adapter.h"
#include "_tkv_planned.h"
#include "_turbo_attn_bf16_adapter.h"
#include "_turbo_attn_decode_adapter.h"
#include "_turbo_attn_int8_adapter.h"
#include "_tkv_layer.h"

#if defined(PYBIND11_VERSION_HEX) && PYBIND11_VERSION_HEX >= 0x020D0000 && defined(Py_MOD_GIL_NOT_USED)
PYBIND11_MODULE(TORCH_EXTENSION_NAME, m, py::mod_gil_not_used())
#else
PYBIND11_MODULE(TORCH_EXTENSION_NAME, m)
#endif
{
#if defined(Py_MOD_GIL_NOT_USED) && defined(Py_GIL_DISABLED)
    PyUnstable_Module_SetGIL(m.ptr(), Py_MOD_GIL_NOT_USED);
#endif
    tkv_register_decode(m.def_submodule("decode"));
    tkv_register_prefill(m.def_submodule("prefill"));
    tkv_register_bf16(m.def_submodule("bf16"));
    tkv_register_compress_store(m.def_submodule("compress_store"));
    tkv_register_aux(m.def_submodule("aux"));
    tkv_register_bound(m.def_submodule("bound"));
    tkv_register_layer(m.def_submodule("layer"));
}
