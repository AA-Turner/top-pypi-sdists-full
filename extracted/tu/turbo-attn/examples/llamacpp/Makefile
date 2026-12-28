# SPDX-License-Identifier: Apache-2.0
# Standalone Makefile for llama.cpp (ggml-cuda) <-> libtkv.so C++ adapter & test suite.
# ZERO Python, ZERO PyTorch linkage.

CUDA_HOME ?= /usr/local/cuda
NVCC      ?= $(CUDA_HOME)/bin/nvcc
CXX       ?= g++
ARCH      ?= sm_89

ROOT      := ../..
C_API_DIR := $(ROOT)/c_api
BUILD_DIR ?= $(C_API_DIR)/build
FATBIN_DIR ?= $(BUILD_DIR)/fatbins

LIBTKV    := $(BUILD_DIR)/libtkv.so
CS_FB     := $(FATBIN_DIR)/cs_k4v4_d128_h8.fatbin
DEC_FB    := $(FATBIN_DIR)/decode_k4v4_d128_gqa4.fatbin

ADAPTER_O  := $(BUILD_DIR)/tkv_llamacpp_adapter.o
TEST_BIN   := $(BUILD_DIR)/test_llamacpp_tkv
MATRIX_BIN := $(BUILD_DIR)/test_llamacpp_matrix

CXXFLAGS  := -O3 -std=c++17 -fPIC -Wall -Wextra -Wno-unused-parameter -I$(ROOT)/include -I$(CUDA_HOME)/include
NVCCFLAGS := -O3 -std=c++17 -arch=$(ARCH) -Xcompiler -fPIC -I$(ROOT)/include
LDFLAGS   := -L$(BUILD_DIR) -Wl,-rpath,'$$ORIGIN' -ltkv -L$(CUDA_HOME)/lib64 -Wl,-rpath,$(CUDA_HOME)/lib64 -lcudart

.PHONY: all fatbins run run-matrix memcheck check-deps clean

all: $(TEST_BIN) $(MATRIX_BIN)

$(LIBTKV):
	$(MAKE) -C $(C_API_DIR) CUDA_HOME=$(CUDA_HOME) ARCH=$(ARCH) BUILD_DIR=$(BUILD_DIR) $(LIBTKV)

fatbins: $(CS_FB) $(DEC_FB)

$(CS_FB) $(DEC_FB):
	$(C_API_DIR)/build_fatbins.sh --out-dir $(FATBIN_DIR) --archs "$(ARCH)" --cuda-home $(CUDA_HOME)

$(ADAPTER_O): tkv_llamacpp_adapter.cu tkv_llamacpp_adapter.h $(ROOT)/include/tkv.h | $(LIBTKV)
	$(NVCC) $(NVCCFLAGS) -c $< -o $@

$(TEST_BIN): test_llamacpp_tkv.cpp $(ADAPTER_O) $(LIBTKV) tkv_llamacpp_adapter.h
	$(CXX) $(CXXFLAGS) test_llamacpp_tkv.cpp $(ADAPTER_O) $(LDFLAGS) -o $@

$(MATRIX_BIN): test_llamacpp_matrix.cpp $(ADAPTER_O) $(LIBTKV) tkv_llamacpp_adapter.h
	$(CXX) $(CXXFLAGS) test_llamacpp_matrix.cpp $(ADAPTER_O) $(LDFLAGS) -o $@

check-deps: $(TEST_BIN) $(MATRIX_BIN) $(LIBTKV)
	@echo "=== ldd $(LIBTKV) ==="
	ldd $(LIBTKV)
	@echo "=== ldd $(MATRIX_BIN) ==="
	ldd $(MATRIX_BIN)
	@! ldd $(LIBTKV) | grep -iE 'libpython|libtorch|libc10' || (echo "FAIL: forbidden dep in libtkv.so!" && exit 1)
	@! ldd $(TEST_BIN) | grep -iE 'libpython|libtorch|libc10' || (echo "FAIL: forbidden dep in test_llamacpp_tkv!" && exit 1)
	@! ldd $(MATRIX_BIN) | grep -iE 'libpython|libtorch|libc10' || (echo "FAIL: forbidden dep in test_llamacpp_matrix!" && exit 1)
	@echo "PASS: ZERO libpython / libtorch / libc10 dependencies"

run: $(TEST_BIN) $(CS_FB) $(DEC_FB) check-deps
	$(TEST_BIN) $(CS_FB) $(DEC_FB)

run-matrix: $(MATRIX_BIN) fatbins check-deps
	$(MATRIX_BIN) $(FATBIN_DIR)

memcheck: $(MATRIX_BIN) fatbins
	$(CUDA_HOME)/bin/compute-sanitizer --tool memcheck --report-api-errors no --error-exitcode 1 $(MATRIX_BIN) $(FATBIN_DIR)

clean:
	rm -f $(ADAPTER_O) $(TEST_BIN) $(MATRIX_BIN)
