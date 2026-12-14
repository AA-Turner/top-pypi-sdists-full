// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Programmatic Dependent Launch (PDL) device primitives for Hopper / Blackwell
// (sm_90, sm_100, sm_120, sm_121). Zero-overhead no-ops on sm_80 / sm_86 / sm_89.
#pragma once

__device__ __forceinline__ void tkv_pdl_wait()
{
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 900
    asm volatile("griddepcontrol.wait;" ::: "memory");
#endif
}

__device__ __forceinline__ void tkv_pdl_launch_dependents()
{
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 900
    asm volatile("griddepcontrol.launch_dependents;" ::: "memory");
#endif
}
