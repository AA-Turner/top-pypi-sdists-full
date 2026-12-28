#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# End-to-end RTX 4090 verification script for standalone libtkv.so + tkv.h PoC.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/c_api"

# Auto-detect CUDA toolkit >= 12.8 (needed for cudaLibraryLoadFromFile)
CUDA_HOME="${CUDA_HOME:-}"
if [ -z "$CUDA_HOME" ] || [ ! -x "$CUDA_HOME/bin/nvcc" ]; then
    for d in /usr/local/cuda /usr/local/cuda-12.9 /usr/local/cuda-12.8 /usr/local/cuda-13.0 /usr/local/cuda-13.1; do
        if [ -x "$d/bin/nvcc" ]; then
            CUDA_HOME="$d"
            break
        fi
    done
fi
echo "=== Using CUDA_HOME=$CUDA_HOME ==="
"$CUDA_HOME/bin/nvcc" --version
nvidia-smi --query-gpu=name,compute_cap,memory.total --format=csv,noheader

BUILD_DIR="${BUILD_DIR:-/tmp/libtkv-build}"
export LIBTKV_SO="$BUILD_DIR/libtkv.so"

echo "=== 1. Build libtkv.so, test_libtkv_cpp, _tkv_capi (CPython C-API), and sm_89 fatbins in $BUILD_DIR ==="
rm -rf "$BUILD_DIR"
make CUDA_HOME="$CUDA_HOME" ARCH=sm_89 BUILD_DIR="$BUILD_DIR" all pyshim fatbins -j3

echo "=== 2. Verify ZERO Python/PyTorch deps in libtkv.so & ZERO PyTorch deps in _tkv_capi ==="
make CUDA_HOME="$CUDA_HOME" BUILD_DIR="$BUILD_DIR" check-deps

echo "=== 3. Run pure C++ standalone binary (NO Python, NO PyTorch) ==="
"$BUILD_DIR/test_libtkv_cpp" \
    "$BUILD_DIR/cs_k4v4_d128_h8_sm_89.fatbin" \
    "$BUILD_DIR/decode_k4v4_d128_gqa4_sm_89.fatbin"

echo "=== 4. Run C++ vs Python planner bit-for-bit parity ==="
python3 ./test_planner_parity.py

echo "=== 5. Run Phase 1 full suite (assets, CUDA ring vs Triton, BoundStep, _tkv_capi latency) ==="
BUILD_DIR="$BUILD_DIR" TKV_NO_JIT=0 python3 ./test_phase1.py \
    "$BUILD_DIR/cs_k4v4_d128_h8_sm_89.fatbin" \
    "$BUILD_DIR/decode_k4v4_d128_gqa4_sm_89.fatbin" \
    "$BUILD_DIR/ring_stage_sm_89.fatbin"

echo "=== 6. Run Phase 2 suite (QSA sparse_topk + MLA planner & native CUDA glue) ==="
BUILD_DIR="$BUILD_DIR" python3 ./test_phase2.py \
    "$BUILD_DIR/sparse_topk_sm_89.fatbin" \
    "$BUILD_DIR/mla_glue_sm_89.fatbin"

echo "=== 7. Run Phase 3 suite (KDA planner + native CUDA decode_logits, linear_chain, causal_conv4) ==="
BUILD_DIR="$BUILD_DIR" python3 ./test_phase3.py \
    "$BUILD_DIR/kda_sm_89.fatbin"

echo "=== 8. Run real turbo-attn runtime wiring & free-threaded 3.14t GIL_NOT_USED check ==="
TKV_LIB_DIR="$BUILD_DIR" TKV_FATBIN_DIR="$BUILD_DIR" python3 ./test_runtime_wired.py

echo "=== ALL RTX 4090 POC CHECKS PASSED ==="
