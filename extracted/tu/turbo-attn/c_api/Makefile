# SPDX-License-Identifier: Apache-2.0
# Standalone Makefile for libtkv.so, test_libtkv_cpp, and sm_89 device-only fatbins.
# ZERO Python, ZERO PyTorch linkage.

CUDA_HOME ?= /usr/local/cuda
NVCC      ?= $(CUDA_HOME)/bin/nvcc
CXX       ?= g++
ARCH      ?= sm_89
ARCH_NUM  := $(subst sm_,,$(ARCH))
GENCODE   := -gencode arch=compute_$(ARCH_NUM),code=$(ARCH)
# Enable --split-compile=0 on CUDA 12.8+ for multi-kernel device fatbins.
NVCC_SPLIT_COMPILE ?= $(shell $(NVCC) --version 2>/dev/null | awk '/release / { split($$5, v, /[.,]/); if (v[1]*100 + v[2] >= 1208) print "--split-compile=0" }')
NVCC_BASE := -fatbin $(GENCODE) -std=c++17 -O3 -compress-mode=none $(NVCC_SPLIT_COMPILE)
NVCC_GLUE := $(NVCC_BASE) -Xptxas -O2

ROOT      := ..
INC_FLAGS := -I$(ROOT)/include -I$(ROOT)/tkv/kernels -I$(ROOT)/tkv/kernels/cuda/prefill -I$(CUDA_HOME)/include
CXXFLAGS  := -O3 -std=c++17 -fPIC -ffp-contract=off -Wall -Wextra -Wno-unused-parameter
LDFLAGS   := -L$(CUDA_HOME)/lib64 -Wl,-rpath,$(CUDA_HOME)/lib64 -lcudart

BUILD_DIR := build
LIBTKV    := $(BUILD_DIR)/libtkv.so
TEST_CPP  := $(BUILD_DIR)/test_libtkv_cpp

CS_FATBIN   := $(BUILD_DIR)/cs_k4v4_d128_h8_$(ARCH).fatbin
DEC_FATBIN  := $(BUILD_DIR)/decode_k4v4_d128_gqa4_$(ARCH).fatbin
RING_FATBIN := $(BUILD_DIR)/ring_stage_$(ARCH).fatbin
TOPK_FATBIN := $(BUILD_DIR)/sparse_topk_$(ARCH).fatbin
MLA_FATBIN  := $(BUILD_DIR)/mla_glue_$(ARCH).fatbin
KDA_FATBIN  := $(BUILD_DIR)/kda_$(ARCH).fatbin
BF16_PF_FB  := $(BUILD_DIR)/prefill_bf16_d128_$(ARCH).fatbin
NI8_PF_FB   := $(BUILD_DIR)/prefill_int8_d128_k4v4_$(ARCH).fatbin

.PHONY: all fatbins clean check-deps

all: $(LIBTKV) $(TEST_CPP)

fatbins: $(CS_FATBIN) $(DEC_FATBIN) $(RING_FATBIN) $(TOPK_FATBIN) $(MLA_FATBIN) $(KDA_FATBIN) $(BF16_PF_FB) $(NI8_PF_FB)

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

LIBTKV_SRCS := tkv_planner.cpp tkv_runtime.cpp tkv_assets.cpp tkv_ring_runtime.cpp tkv_qsa_mla.cpp tkv_kda.cpp tkv_prefill_layer.cpp
LIBTKV_HDRS := tkv_devmod.hpp tkv_codebooks.h tkv_json.hpp tkv_bound.hpp $(ROOT)/include/tkv.h

$(LIBTKV): $(LIBTKV_SRCS) $(LIBTKV_HDRS) | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $(INC_FLAGS) -shared -fvisibility=hidden \
		$(LIBTKV_SRCS) -o $@ $(LDFLAGS)

$(TEST_CPP): test_libtkv_cpp.cpp $(LIBTKV) $(ROOT)/include/tkv.h | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $(INC_FLAGS) test_libtkv_cpp.cpp \
		-L$(BUILD_DIR) -Wl,-rpath,'$$ORIGIN' -ltkv $(LDFLAGS) -o $@

# Device-only fatbin for fused_compress_store (D=128, K4V4, H_kv=8, page_tail=0, w=2)
# Layout for H_kv=8, D=128, K4V4: k_pd=64, v_pd=64 -> kb=512, vb=512, kn=16, vn=16
# v_packed_off=512, k_norm_off=1024, v_norm_off=1040, total_bytes=1056 (page_tail=0)
$(CS_FATBIN): $(ROOT)/tkv/kernels/_cuda_compress_store.cu | $(BUILD_DIR)
	$(NVCC) $(NVCC_BASE) \
		-I$(ROOT)/tkv/kernels -I$(ROOT)/tkv/kernels/cuda/include \
		-DTQ_DEVICE_ONLY=1 \
		-DTKV_CS_HEAD_DIM=128 -DTKV_CS_D_PAD=128 -DTKV_CS_D_STORE=128 -DTKV_CS_LOG_D=7 \
		-DTKV_CS_K_BIT_WIDTH=4 -DTKV_CS_V_BIT_WIDTH=4 \
		-DTKV_CS_K_PACKED_DIM=64 -DTKV_CS_V_PACKED_DIM=64 \
		-DTKV_CS_K_NUM_BOUNDARIES=15 -DTKV_CS_V_NUM_BOUNDARIES=15 \
		-DTKV_CS_K_EPB=2 -DTKV_CS_V_EPB=2 \
		-DTKV_CS_VQ2_LUT_G=256 -DTKV_CS_VQ2_LUT_SIGMAS=4.5f -DTKV_CS_VQ2_LUT_EXACT_SCAN=0xFFFFFFFFu \
		-DTKV_CS_NUM_KV_HEADS=8 \
		-DTKV_CS_V_PACKED_OFF=512 -DTKV_CS_K_NORM_OFF=1024 -DTKV_CS_V_NORM_OFF=1040 \
		-DTKV_CS_TOTAL_BYTES=1056 -DTKV_CS_PAGE_TAIL=0 -DTKV_CS_NORM_STRIDE=0 \
		-DTKV_CS_INV_SQRT_D=0.08838834764831845f -DTKV_CS_EPT=4 \
		-DTKV_CS_K_NORM_CORRECT=0 -DTKV_CS_WARPS_PER_BLOCK=2 \
		-DTKV_CS_K_NUM_CENTROIDS=16 -DTKV_CS_V_NUM_CENTROIDS=16 \
		-DTKV_CS_VQ_MODE_K=0 -DTKV_CS_VQ_MODE_V=0 \
		-DTKV_CS_VQ_NCENT_K=256 -DTKV_CS_VQ_NCENT_V=256 \
		$< -o $@

# Device-only fatbin for unified split-K decode (GQA=4, D=128 -> vec_size=4, K4V4, SIMT tile=4)
$(DEC_FATBIN): $(ROOT)/tkv/kernels/_turbo_attn_decode.cu | $(BUILD_DIR)
	$(NVCC) $(NVCC_BASE) \
		-I$(ROOT)/tkv/kernels -I$(ROOT)/tkv/kernels/cuda/include \
		-DTQ_DEVICE_ONLY=1 \
		-DTQ_GQA_RATIO=4 -DTQ_VEC_SIZE=4 -DTQ_K_BIT_WIDTH=4 -DTQ_V_BIT_WIDTH=4 \
		-DTQ_BLOCK_M=1 -DTQ_EMIT_AGING_SCORES=0 -DTQ_EMIT_LSE=0 \
		-DTQ_FUSE_Q_ROT=0 -DTQ_FUSE_OSCAR_Q=0 -DTQ_FUSE_OSCAR_OUT=0 \
		-DTQ_DECODE_MIN_BLOCKS_PER_SM=2 -DTQ_RANGE_POLICY=0 -DTQ_TILE_TOKENS=4 \
		-DTQ_SMEM_HALF=0 -DTQ_REDUCE_NCHUNK=1 -DTQ_PREFETCH=0 -DTQ_DECODE_HPW=1 \
		-DVQ_MODE_K=0 -DVQ_MODE_V=0 -DTQ_LOGICAL_HEAD_DIM=128 \
		-DTQ_COMPILE_CODEC=1 -DTQ_COMPILE_BYPASS=0 -DTQ_IO_FP16=0 \
		-DTQ_RING=0 -DTQ_HEADPACK=0 \
		$< -o $@

$(RING_FATBIN): kernels/_cuda_ring_stage.cu | $(BUILD_DIR)
	$(NVCC) $(NVCC_GLUE) \
		$< -o $@

$(TOPK_FATBIN): $(ROOT)/tkv/kernels/_cuda_sparse_topk.cu | $(BUILD_DIR)
	$(NVCC) $(NVCC_GLUE) \
		-I$(ROOT)/tkv/kernels -I$(ROOT)/tkv/kernels/cuda/include \
		-DTQ_DEVICE_ONLY=1 \
		$< -o $@

$(MLA_FATBIN): kernels/_cuda_mla_glue.cu | $(BUILD_DIR)
	$(NVCC) $(NVCC_BASE) \
		$< -o $@

$(KDA_FATBIN): kernels/_cuda_kda.cu | $(BUILD_DIR)
	$(NVCC) $(NVCC_BASE) \
		$< -o $@

$(BF16_PF_FB): $(ROOT)/tkv/kernels/cuda/prefill/_turbo_attn_bf16_paged.cu | $(BUILD_DIR)
	$(NVCC) $(NVCC_BASE) \
		-I$(ROOT)/tkv/kernels -I$(ROOT)/tkv/kernels/cuda/include -I$(ROOT)/tkv/kernels/cuda/prefill \
		-DTQ_DEVICE_ONLY=1 -DBF16_HEAD_DIM=128 -DBF16_KV_FMT=0 \
		-DBF16_SOFTCAP=0 -DBF16_ALIBI=0 -DBF16_RELBIAS=0 \
		$< -o $@

$(NI8_PF_FB): $(ROOT)/tkv/kernels/cuda/prefill/_turbo_attn_int8.cu | $(BUILD_DIR)
	$(NVCC) $(NVCC_BASE) \
		-I$(ROOT)/tkv/kernels -I$(ROOT)/tkv/kernels/cuda/include -I$(ROOT)/tkv/kernels/cuda/prefill \
		-DTQ_DEVICE_ONLY=1 -DNI8_HEAD_DIM=128 -DNI8_K_BIT_WIDTH=4 -DNI8_V_BIT_WIDTH=4 \
		$< -o $@

PYTHON    ?= python3
PY_INC    := $(shell $(PYTHON) -c "import sysconfig; print(sysconfig.get_path('include'))")
PY_EXT    := $(shell $(PYTHON) -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX') or '.so')")
PY_SHIM   := $(BUILD_DIR)/_tkv_capi$(PY_EXT)

.PHONY: pyshim install-pkg
pyshim: $(PY_SHIM)

install-pkg: $(LIBTKV) $(PY_SHIM)
	mkdir -p $(ROOT)/tkv/_c_api/include $(ROOT)/tkv/_c_api/lib
	cp -f $(ROOT)/include/tkv.h $(ROOT)/tkv/_c_api/include/tkv.h
	cp -f $(LIBTKV) $(PY_SHIM) $(ROOT)/tkv/_c_api/lib/

$(PY_SHIM): _tkv_capi.cpp $(LIBTKV) $(ROOT)/include/tkv.h | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) -I$(ROOT)/include -I$(PY_INC) -shared \
		_tkv_capi.cpp -L$(BUILD_DIR) -Wl,-rpath,'$$ORIGIN' -ltkv -o $@

check-deps: $(LIBTKV) $(TEST_CPP)
	@echo "=== ldd $(LIBTKV) ==="
	ldd $(LIBTKV)
	@echo "=== ldd $(TEST_CPP) ==="
	ldd $(TEST_CPP)
	@! ldd $(LIBTKV) | grep -iE 'libpython|libtorch|libc10' || (echo "FAIL: forbidden dep in libtkv.so!" && exit 1)
	@! ldd $(TEST_CPP) | grep -iE 'libpython|libtorch|libc10' || (echo "FAIL: forbidden dep in test_libtkv_cpp!" && exit 1)
	@if [ -f "$(PY_SHIM)" ]; then \
		echo "=== ldd $(PY_SHIM) ==="; \
		ldd $(PY_SHIM); \
		! ldd $(PY_SHIM) | grep -iE 'libtorch|libc10' || (echo "FAIL: forbidden torch dep in _tkv_capi!" && exit 1); \
	fi
	@echo "PASS: ZERO Python/PyTorch deps in libtkv.so & test_libtkv_cpp, ZERO PyTorch deps in _tkv_capi"

clean:
	rm -rf $(BUILD_DIR)
