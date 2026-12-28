#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City
#
# Build device-only libtkv fatbins + manifest.json for llama.cpp (and standalone C++).
# Zero Python, zero PyTorch required.
#
# Usage:
#   ./c_api/build_fatbins.sh [--out-dir DIR] [--archs "sm_89"] [--cuda-home /usr/local/cuda] [--jobs 8] [--minimal]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

CUDA_HOME="${CUDA_HOME:-/usr/local/cuda}"
OUT_DIR="${SCRIPT_DIR}/build/fatbins"
ARCHS="${ARCHS:-sm_89}"
JOBS="${JOBS:-$(nproc)}"
MINIMAL=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --out-dir) OUT_DIR="$2"; shift 2 ;;
        --archs) ARCHS="$2"; shift 2 ;;
        --cuda-home) CUDA_HOME="$2"; shift 2 ;;
        --jobs) JOBS="$2"; shift 2 ;;
        --minimal) MINIMAL=1; shift ;;
        *) echo "Unknown option: $1" >&2; exit 1 ;;
    esac
done

NVCC="${CUDA_HOME}/bin/nvcc"
if [[ ! -x "${NVCC}" ]]; then
    echo "ERROR: nvcc not found at ${NVCC}" >&2
    exit 1
fi

mkdir -p "${OUT_DIR}"

# Build nvcc -gencode flags for single or multi-arch fatbins
GENCODE_FLAGS=()
for arch in ${ARCHS}; do
    sm="${arch#sm_}"
    GENCODE_FLAGS+=("-gencode" "arch=compute_${sm},code=sm_${sm}")
done

# Compute exact layout constants matching tkv_compute_layout (page_tail=0, row slots)
compile_cs() {
    local d="$1" kb="$2" vb="$3" hkv="$4" out="$5"
    local log_d inv_sqrt_d ept k_pd v_pd k_nb v_nb k_epb v_epb
    case "${d}" in
        64)  log_d=6; inv_sqrt_d="0.125f";               ept=2 ;;
        128) log_d=7; inv_sqrt_d="0.08838834764831845f"; ept=4 ;;
        256) log_d=8; inv_sqrt_d="0.0625f";              ept=8 ;;
        *) echo "Unsupported head_dim=${d}" >&2; return 1 ;;
    esac

    k_pd=$(( (d * kb + 7) / 8 ))
    v_pd=$(( (d * vb + 7) / 8 ))
    k_nb=$(( (1 << kb) - 1 ))
    v_nb=$(( (1 << vb) - 1 ))
    k_epb=$(( 8 / kb ))
    v_epb=$(( 8 / vb ))
    # For odd bit widths (3, 5), epb is unused by bit-packer; set >= 1
    [[ ${k_epb} -lt 1 ]] && k_epb=1
    [[ ${v_epb} -lt 1 ]] && v_epb=1

    local kb_bytes=$(( hkv * k_pd ))
    local vb_bytes=$(( hkv * v_pd ))
    local kn_bytes=$(( hkv * 2 ))
    local vn_bytes=$(( hkv * 2 ))

    local v_off=$(( ((kb_bytes + 15) / 16) * 16 ))
    local kn_off=$(( ((v_off + vb_bytes + 15) / 16) * 16 ))
    local vn_off=$(( kn_off + kn_bytes ))
    local total_bytes=$(( ((vn_off + vn_bytes + 15) / 16) * 16 ))
    local k_nc=$(( 1 << kb ))
    local v_nc=$(( 1 << vb ))

    if [[ -f "${out}" ]]; then
        return 0
    fi
    echo "[fatbin] $(basename "${out}") (D=${d} K${kb}V${vb} Hkv=${hkv} total=${total_bytes}B archs='${ARCHS}')"
    "${NVCC}" -fatbin "${GENCODE_FLAGS[@]}" -std=c++17 -O3 -compress-mode=none \
        -I"${ROOT_DIR}/tkv/kernels" -I"${ROOT_DIR}/tkv/kernels/cuda/include" \
        -DTQ_DEVICE_ONLY=1 \
        -DTKV_CS_HEAD_DIM="${d}" -DTKV_CS_D_PAD="${d}" -DTKV_CS_D_STORE="${d}" -DTKV_CS_LOG_D="${log_d}" \
        -DTKV_CS_K_BIT_WIDTH="${kb}" -DTKV_CS_V_BIT_WIDTH="${vb}" \
        -DTKV_CS_K_PACKED_DIM="${k_pd}" -DTKV_CS_V_PACKED_DIM="${v_pd}" \
        -DTKV_CS_K_NUM_BOUNDARIES="${k_nb}" -DTKV_CS_V_NUM_BOUNDARIES="${v_nb}" \
        -DTKV_CS_K_EPB="${k_epb}" -DTKV_CS_V_EPB="${v_epb}" \
        -DTKV_CS_VQ2_LUT_G=256 -DTKV_CS_VQ2_LUT_SIGMAS=4.5f -DTKV_CS_VQ2_LUT_EXACT_SCAN=0xFFFFFFFFu \
        -DTKV_CS_NUM_KV_HEADS="${hkv}" \
        -DTKV_CS_V_PACKED_OFF="${v_off}" -DTKV_CS_K_NORM_OFF="${kn_off}" -DTKV_CS_V_NORM_OFF="${vn_off}" \
        -DTKV_CS_TOTAL_BYTES="${total_bytes}" -DTKV_CS_PAGE_TAIL=0 -DTKV_CS_NORM_STRIDE=0 \
        -DTKV_CS_INV_SQRT_D="${inv_sqrt_d}" -DTKV_CS_EPT="${ept}" \
        -DTKV_CS_K_NORM_CORRECT=0 -DTKV_CS_WARPS_PER_BLOCK=2 \
        -DTKV_CS_K_NUM_CENTROIDS="${k_nc}" -DTKV_CS_V_NUM_CENTROIDS="${v_nc}" \
        -DTKV_CS_VQ_MODE_K=0 -DTKV_CS_VQ_MODE_V=0 \
        -DTKV_CS_VQ_NCENT_K=256 -DTKV_CS_VQ_NCENT_V=256 \
        "${ROOT_DIR}/tkv/kernels/_cuda_compress_store.cu" -o "${out}"
}

compile_dec() {
    local d="$1" kb="$2" vb="$3" gqa="$4" swa="$5" out="$6"
    local vec=$(( d / 32 ))
    if [[ -f "${out}" ]]; then
        return 0
    fi
    echo "[fatbin] $(basename "${out}") (D=${d} K${kb}V${vb} GQA=${gqa} SWA=${swa} archs='${ARCHS}')"
    "${NVCC}" -fatbin "${GENCODE_FLAGS[@]}" -std=c++17 -O3 -compress-mode=none \
        -I"${ROOT_DIR}/tkv/kernels" -I"${ROOT_DIR}/tkv/kernels/cuda/include" \
        -DTQ_DEVICE_ONLY=1 \
        -DTQ_GQA_RATIO="${gqa}" -DTQ_VEC_SIZE="${vec}" \
        -DTQ_K_BIT_WIDTH="${kb}" -DTQ_V_BIT_WIDTH="${vb}" \
        -DTQ_BLOCK_M=1 -DTQ_EMIT_AGING_SCORES=0 -DTQ_EMIT_LSE=0 \
        -DTQ_FUSE_Q_ROT=0 -DTQ_FUSE_OSCAR_Q=0 -DTQ_FUSE_OSCAR_OUT=0 \
        -DTQ_DECODE_MIN_BLOCKS_PER_SM=2 -DTQ_RANGE_POLICY="${swa}" -DTQ_TILE_TOKENS=4 \
        -DTQ_SMEM_HALF=0 -DTQ_REDUCE_NCHUNK=1 -DTQ_PREFETCH=0 -DTQ_DECODE_HPW=1 \
        -DVQ_MODE_K=0 -DVQ_MODE_V=0 -DTQ_LOGICAL_HEAD_DIM="${d}" \
        -DTQ_COMPILE_CODEC=1 -DTQ_COMPILE_BYPASS=0 -DTQ_IO_FP16=0 \
        -DTQ_RING=0 -DTQ_HEADPACK=0 \
        "${ROOT_DIR}/tkv/kernels/_turbo_attn_decode.cu" -o "${out}"
}

export -f compile_cs compile_dec
export NVCC ROOT_DIR ARCHS

# Build list of (type args...) specs
CS_SPECS=(
    "128 4 4 8 cs_k4v4_d128_h8.fatbin"
    "128 3 5 8 cs_k3v5_d128_h8.fatbin"
)
DEC_SPECS=(
    "128 4 4 4 0 decode_k4v4_d128_gqa4.fatbin"
    "128 3 5 4 0 decode_k3v5_d128_gqa4.fatbin"
)

if [[ ${MINIMAL} -eq 0 ]]; then
    CS_SPECS+=(
        "64 4 4 8 cs_k4v4_d64_h8.fatbin"
        "64 4 4 4 cs_k4v4_d64_h4.fatbin"
        "128 4 4 4 cs_k4v4_d128_h4.fatbin"
        "256 4 4 4 cs_k4v4_d256_h4.fatbin"
        "256 4 4 8 cs_k4v4_d256_h8.fatbin"
    )
    DEC_SPECS+=(
        "64 4 4 1 0 decode_k4v4_d64_gqa1.fatbin"
        "64 4 4 2 0 decode_k4v4_d64_gqa2.fatbin"
        "64 4 4 4 0 decode_k4v4_d64_gqa4.fatbin"
        "64 4 4 6 0 decode_k4v4_d64_gqa6.fatbin"
        "64 4 4 8 0 decode_k4v4_d64_gqa8.fatbin"
        "128 4 4 1 0 decode_k4v4_d128_gqa1.fatbin"
        "128 4 4 2 0 decode_k4v4_d128_gqa2.fatbin"
        "128 4 4 6 0 decode_k4v4_d128_gqa6.fatbin"
        "128 4 4 8 0 decode_k4v4_d128_gqa8.fatbin"
        "128 4 4 4 1 decode_k4v4_d128_gqa4_swa.fatbin"
        "256 4 4 1 0 decode_k4v4_d256_gqa1.fatbin"
        "256 4 4 2 0 decode_k4v4_d256_gqa2.fatbin"
        "256 4 4 4 0 decode_k4v4_d256_gqa4.fatbin"
        "256 4 4 6 0 decode_k4v4_d256_gqa6.fatbin"
        "256 4 4 8 0 decode_k4v4_d256_gqa8.fatbin"
    )
fi

# Launch builds in parallel with bounded concurrency
pids=()
wait_slot() {
    while [[ ${#pids[@]} -ge ${JOBS} ]]; do
        wait -n
        local alive=()
        for p in "${pids[@]}"; do
            if kill -0 "${p}" 2>/dev/null; then alive+=("${p}"); fi
        done
        pids=("${alive[@]}")
    done
}

for spec in "${CS_SPECS[@]}"; do
    read -r d kb vb hkv fname <<< "${spec}"
    wait_slot
    compile_cs "${d}" "${kb}" "${vb}" "${hkv}" "${OUT_DIR}/${fname}" &
    pids+=($!)
done

for spec in "${DEC_SPECS[@]}"; do
    read -r d kb vb gqa swa fname <<< "${spec}"
    wait_slot
    compile_dec "${d}" "${kb}" "${vb}" "${gqa}" "${swa}" "${OUT_DIR}/${fname}" &
    pids+=($!)
done

fail=0
for p in "${pids[@]}"; do
    if ! wait "${p}"; then fail=1; fi
done
if [[ ${fail} -ne 0 ]]; then
    echo "ERROR: one or more fatbin compilations failed" >&2
    exit 1
fi

# Generate manifest.json compatible with tkv_manifest_open / tkv_manifest_resolve
MANIFEST="${OUT_DIR}/manifest.json"
{
    echo '{'
    echo '  "schema_version": 1,'
    echo "  \"archs\": \"${ARCHS}\","
    echo '  "kernels": {'
    entries=()
    for spec in "${CS_SPECS[@]}"; do
        read -r d kb vb hkv fname <<< "${spec}"
        entries+=("    \"compress_store:d${d}_k${kb}_v${vb}_h${hkv}\": \"${fname}\"")
    done
    for spec in "${DEC_SPECS[@]}"; do
        read -r d kb vb gqa swa fname <<< "${spec}"
        if [[ "${swa}" -eq 1 ]]; then
            entries+=("    \"decode:d${d}_k${kb}_v${vb}_gqa${gqa}_swa\": \"${fname}\"")
        else
            entries+=("    \"decode:d${d}_k${kb}_v${vb}_gqa${gqa}\": \"${fname}\"")
        fi
    done
    last=$(( ${#entries[@]} - 1 ))
    for i in "${!entries[@]}"; do
        if [[ ${i} -lt ${last} ]]; then
            echo "${entries[$i]},"
        else
            echo "${entries[$i]}"
        fi
    done
    echo '  }'
    echo '}'
} > "${MANIFEST}"

echo "[fatbin] built ${#CS_SPECS[@]} compress-store + ${#DEC_SPECS[@]} decode fatbins -> ${MANIFEST}"
