//
// SPDX-FileCopyrightText: Copyright 2024-2026 Arm Limited and/or its affiliates <open-source-office@arm.com>
//
// SPDX-License-Identifier: Apache-2.0
//
// Licensed under the Apache License, Version 2.0 (the License); you may
// not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an AS IS BASIS, WITHOUT
// WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.
//

#include "common/common.hpp"

#include "architecture/ethosu85/ethos_u85.hpp"
#include "compiler/scheduler_decompose.hpp"
#include "compiler/shape_util.hpp"
#include "util.hpp"

#include <catch_all.hpp>

#include "regor.h"


using namespace regor;

namespace
{

std::unique_ptr<SchedulerOperation> CreateOperation(OpType opType, const Shape &ifmShape, const Shape &ifm2Shape, const Shape &ofmShape)
{
    auto ifm1 = CreateSchedulerTensor("ifm1", ifmShape, DataType::Int8);
    auto ifm2 = CreateSchedulerTensor("ifm2", ifm2Shape, DataType::Int8);
    auto ofm = CreateSchedulerTensor("ofm", ofmShape, DataType::Int8);

    std::unique_ptr<SchedulerOperation> op = CreateSchedulerOperation(
        opType, TensorUsage::IFM0, ifm1, TensorUsage::IFM1, ifm2, TensorUsage::OFM, ofm);

    return op;
}

std::unique_ptr<SchedulerOperation> CreateOperation(OpType opType, const Shape &ifmShape, const Shape &ofmShape)
{
    auto ifm1 = CreateSchedulerTensor("ifm1", ifmShape, DataType::Int8);
    auto ofm = CreateSchedulerTensor("ofm", ofmShape, DataType::Int8);

    std::unique_ptr<SchedulerOperation> op = CreateSchedulerOperation(opType, TensorUsage::IFM0, ifm1, TensorUsage::OFM, ofm);

    return op;
}

};  // namespace

TEST_CASE("test_scheduler_decompose - partial-depth slices respect effective dimensionality")
{
    auto arch = CreateArchDefault<ArchEthosU85>();
    auto ctx = DecompositionContext(arch.get());

    const auto &[ifmShape, sliceOffset, sliceShape, expectedTensorShape, expectedSliceOffset,
        expectedSliceShape] = GENERATE(table<Shape, Shape, Shape, Shape, Shape, Shape>({
        {Shape(1, 2, 3, 8), Shape(0, 0, 0, 2), Shape(1, 2, 3, 4), Shape(1, 2, 3, 8), Shape(0, 0, 0, 2), Shape(1, 2, 3, 4)},
        {Shape(1, 2, 3, 8), Shape(0, 0, 1, 2), Shape(1, 2, 1, 4), Shape(1, 2, 3, 8), Shape(0, 0, 1, 2), Shape(1, 2, 1, 4)},
        {Shape(1, 2, 3, 8), Shape(0, 0, 1, 2), Shape(1, 1, 2, 4), Shape(1, 2, 3, 8), Shape(0, 0, 1, 2), Shape(1, 1, 2, 4)},
        {Shape(1, 2, 3, 8), Shape(0, 0, 1, 2), Shape(1, 2, 2, 4), Shape(1, 2, 3, 8), Shape(0, 0, 1, 2), Shape(1, 2, 2, 4)},
        {Shape(2, 2, 3, 8), Shape(1, 0, 0, 2), Shape(1, 2, 3, 4), Shape(2, 2, 3, 8), Shape(1, 0, 0, 2), Shape(1, 2, 3, 4)},
        {Shape(2, 2, 3, 8), Shape(1, 0, 1, 2), Shape(1, 2, 1, 4), Shape(2, 2, 3, 8), Shape(1, 0, 1, 2), Shape(1, 2, 1, 4)},
        {Shape(2, 2, 3, 8), Shape(1, 0, 1, 2), Shape(1, 1, 2, 4), Shape(2, 2, 3, 8), Shape(1, 0, 1, 2), Shape(1, 1, 2, 4)},
        {Shape(2, 2, 3, 8), Shape(1, 0, 1, 2), Shape(1, 2, 2, 4), Shape(2, 2, 3, 8), Shape(1, 0, 1, 2), Shape(1, 2, 2, 4)},
        {Shape(4, 2, 3, 8), Shape(1, 0, 0, 2), Shape(2, 2, 3, 4), Shape(1, 24, 8), Shape(0, 6, 2), Shape(1, 12, 4)},
        {Shape({1, 32, 3, 32, 2}), Shape({0, 0, 0, 0, 1}), Shape({1, 32, 3, 32, 1}), Shape(1, 3072, 2), Shape(0, 0, 1), Shape(1, 3072, 1)},
    }));
    CAPTURE(ifmShape, sliceOffset, sliceShape);

    auto ifm = CreateSchedulerTensor("IFM", ifmShape, DataType::Int8);
    auto ofm = CreateSchedulerTensor("OFM", sliceShape, DataType::Int8);
    auto op = CreateSchedulerOperation(OpType::Abs, TensorUsage::IFM0, ifm, TensorUsage::OFM, ofm);
    op->Input(TensorUsage::IFM0)->slice = TensorSlice(sliceOffset, sliceShape);

    auto decomposedOps = DecomposeElementwise(ctx, std::move(op));

    REQUIRE(decomposedOps.size() == 1);
    const auto *ifmConn = decomposedOps[0]->Input(TensorUsage::IFM0);
    const auto *ofmConn = decomposedOps[0]->Output(TensorUsage::OFM);
    REQUIRE(ifmConn->shape == expectedTensorShape);
    REQUIRE(ifmConn->slice.offset == expectedSliceOffset);
    REQUIRE(ifmConn->slice.shape == expectedSliceShape);
    REQUIRE(ofmConn->shape == expectedSliceShape);
}

TEST_CASE("test_scheduler_decompose - effectively 3D slices retain their coordinates")
{
    auto arch = CreateArchDefault<ArchEthosU85>();
    auto ctx = DecompositionContext(arch.get());
    const auto opType = GENERATE(OpType::Add, OpType::Mul);
    const auto slicedUsage = GENERATE(TensorUsage::IFM0, TensorUsage::IFM1, TensorUsage::OFM);
    const auto &[fullShape, sliceShape] = GENERATE(table<Shape, Shape>({
        {Shape(3, 8), Shape(3, 4)},
        {Shape(2, 3, 8), Shape(2, 3, 4)},
        {Shape(1, 2, 3, 8), Shape(1, 2, 3, 4)},
        {Shape({1, 1, 2, 3, 8}), Shape({1, 1, 2, 3, 4})},
    }));
    CAPTURE(opType, slicedUsage, fullShape);
    auto op = CreateOperation(opType, slicedUsage == TensorUsage::IFM0 ? fullShape : sliceShape,
        slicedUsage == TensorUsage::IFM1 ? fullShape : sliceShape, slicedUsage == TensorUsage::OFM ? fullShape : sliceShape);
    auto *ifm0 = op->Input(TensorUsage::IFM0);
    auto *ifm1 = op->Input(TensorUsage::IFM1);
    auto *ofm = op->Output(TensorUsage::OFM);
    for ( auto *conn : {ifm0, ifm1, ofm} )
    {
        conn->slice = TensorSlice(conn->shape.WithZeros(), conn->shape);
    }
    const Shape sliceOffset = fullShape.WithZeros().With(-1, 2);
    auto *sliced = slicedUsage == TensorUsage::OFM ? ofm : op->Input(slicedUsage);
    sliced->slice = TensorSlice(sliceOffset, sliceShape);

    auto ops = DecomposeElementwise(ctx, std::move(op));
    REQUIRE(ops.size() == 1);
    ifm0 = ops[0]->Input(TensorUsage::IFM0);
    ifm1 = ops[0]->Input(TensorUsage::IFM1);
    ofm = ops[0]->Output(TensorUsage::OFM);
    sliced = slicedUsage == TensorUsage::OFM ? ofm : ops[0]->Input(slicedUsage);
    REQUIRE(sliced->shape == fullShape);
    REQUIRE(sliced->slice.offset == sliceOffset);
    for ( auto *conn : {ifm0, ifm1, ofm} )
    {
        REQUIRE(conn->slice.shape == sliceShape);
        if ( conn != sliced )
        {
            REQUIRE(conn->shape == sliceShape);
            REQUIRE(conn->slice.offset == sliceShape.WithZeros());
        }
    }
}

TEST_CASE("test_scheduler_decompose - compact slices with explicit full-volume counterparts")
{
    auto arch = CreateArchDefault<ArchEthosU85>();
    auto ctx = DecompositionContext(arch.get());
    const auto opType = GENERATE(OpType::Add, OpType::Mul);
    const auto slicedUsage = GENERATE(TensorUsage::IFM0, TensorUsage::IFM1, TensorUsage::OFM);
    const bool explicitFullSlice = GENERATE(false, true);
    const Shape fullShape(2, 2, 3, 8);
    const Shape sliceShape(2, 2, 3, 4);
    auto op = CreateOperation(opType, slicedUsage == TensorUsage::IFM0 ? fullShape : sliceShape,
        slicedUsage == TensorUsage::IFM1 ? fullShape : sliceShape, slicedUsage == TensorUsage::OFM ? fullShape : sliceShape);
    auto *ifm0 = op->Input(TensorUsage::IFM0);
    auto *ifm1 = op->Input(TensorUsage::IFM1);
    auto *ofm = op->Output(TensorUsage::OFM);
    for ( auto *conn : {ifm0, ifm1, ofm} )
    {
        if ( explicitFullSlice ) conn->slice = TensorSlice(conn->shape.WithZeros(), conn->shape);
    }
    auto *sliced = slicedUsage == TensorUsage::OFM ? ofm : op->Input(slicedUsage);
    sliced->slice = TensorSlice(Shape(0, 0, 0, 2), sliceShape);

    auto ops = DecomposeElementwise(ctx, std::move(op));
    REQUIRE(ops.size() == 1);
    ifm0 = ops[0]->Input(TensorUsage::IFM0);
    ifm1 = ops[0]->Input(TensorUsage::IFM1);
    ofm = ops[0]->Output(TensorUsage::OFM);
    sliced = slicedUsage == TensorUsage::OFM ? ofm : ops[0]->Input(slicedUsage);
    REQUIRE(sliced->shape == Shape(1, 12, 8));
    REQUIRE(sliced->slice.offset == Shape(0, 0, 2));
    REQUIRE(sliced->SliceShape() == Shape(1, 12, 4));
    for ( auto *conn : {ifm0, ifm1, ofm} )
    {
        REQUIRE(conn->SliceShape() == Shape(1, 12, 4));
        if ( conn != sliced )
        {
            REQUIRE(conn->shape == Shape(1, 12, 4));
            REQUIRE_FALSE(conn->slice.shape);
            REQUIRE_FALSE(conn->slice.offset);
        }
    }
}

TEST_CASE("test_scheduler_decompose - slice compaction preserves scalar inputs")
{
    auto arch = CreateArchDefault<ArchEthosU85>();
    auto ctx = DecompositionContext(arch.get());
    const bool slicedOutput = GENERATE(false, true);
    const Shape fullShape(2, 2, 3, 8);
    const Shape sliceShape(2, 2, 3, 4);
    const Shape scalarShape(1, 1, 1, 1);
    auto op = CreateOperation(OpType::Add, slicedOutput ? sliceShape : fullShape, scalarShape, slicedOutput ? fullShape : sliceShape);
    auto *sliced = slicedOutput ? op->Output(TensorUsage::OFM) : op->Input(TensorUsage::IFM0);
    sliced->slice = TensorSlice(Shape(0, 0, 0, 2), sliceShape);
    op->Input(TensorUsage::IFM1)->slice = TensorSlice(scalarShape.WithZeros(), scalarShape);
    auto ops = DecomposeElementwise(ctx, std::move(op));
    REQUIRE(ops.size() == 1);
    REQUIRE(ops[0]->Input(TensorUsage::IFM0)->SliceShape() == Shape(1, 12, 4));
    REQUIRE(ops[0]->Output(TensorUsage::OFM)->SliceShape() == Shape(1, 12, 4));
    const auto *scalar = ops[0]->Input(TensorUsage::IFM1);
    REQUIRE(scalar->shape == scalarShape);
    REQUIRE(scalar->slice.shape == scalarShape);
    REQUIRE(scalar->slice.offset == scalarShape.WithZeros());
}

TEST_CASE("test_scheduler_decompose - sliced batch broadcast retains all output batches")
{
    auto arch = CreateArchDefault<ArchEthosU85>();
    auto ctx = DecompositionContext(arch.get());
    const auto slicedUsage = GENERATE(TensorUsage::IFM0, TensorUsage::IFM1);
    const Shape fullShape(9, 5, 33, 17);
    const Shape sliceShape(1, 5, 33, 17);
    auto op = CreateOperation(OpType::Add, fullShape, fullShape, fullShape);
    op->Input(slicedUsage)->slice = TensorSlice(Shape(4, 0, 0, 0), sliceShape);
    auto ops = DecomposeElementwise(ctx, std::move(op));
    REQUIRE(ops.size() == 9);
    for ( int i = 0; i < int(ops.size()); ++i )
    {
        REQUIRE(ops[i]->Output(TensorUsage::OFM)->slice.offset == Shape(i, 0, 0, 0));
        REQUIRE(ops[i]->Output(TensorUsage::OFM)->SliceShape() == sliceShape);
        REQUIRE(ops[i]->Input(slicedUsage)->slice.offset == Shape(4, 0, 0, 0));
        REQUIRE(ops[i]->Input(slicedUsage)->SliceShape() == sliceShape);
    }
}

TEST_CASE("test_scheduler_decompose - multiple partial slices remain unmodified")
{
    auto arch = CreateArchDefault<ArchEthosU85>();
    auto ctx = DecompositionContext(arch.get());
    const bool slicedOutput = GENERATE(false, true);
    const Shape fullShape(2, 2, 3, 8);
    const Shape sliceShape(2, 2, 3, 4);
    auto op = CreateOperation(OpType::Add, fullShape, slicedOutput ? sliceShape : fullShape, slicedOutput ? fullShape : sliceShape);
    op->Input(TensorUsage::IFM0)->slice = TensorSlice(Shape(0, 0, 0, 2), sliceShape);
    auto *second = slicedOutput ? op->Output(TensorUsage::OFM) : op->Input(TensorUsage::IFM1);
    second->slice = TensorSlice(Shape(0, 0, 0, 2), sliceShape);
    auto ops = DecomposeElementwise(ctx, std::move(op));
    REQUIRE(ops.size() == 2);
    for ( int i = 0; i < int(ops.size()); ++i )
    {
        const auto *ifm0 = ops[i]->Input(TensorUsage::IFM0);
        REQUIRE(ifm0->shape == fullShape);
        REQUIRE(ifm0->slice.offset == Shape(i, 0, 0, 2));
        REQUIRE(ifm0->slice.shape == sliceShape.WithBatch(1));
        second = slicedOutput ? ops[i]->Output(TensorUsage::OFM) : ops[i]->Input(TensorUsage::IFM1);
        REQUIRE(second->shape == fullShape);
        REQUIRE(second->slice.offset == Shape(i, 0, 0, 2));
        REQUIRE(second->slice.shape == sliceShape.WithBatch(1));
    }
}

TEST_CASE("test_scheduler_decompose - sliced Rescale retains spatial and channel axes")
{
    auto arch = CreateArchDefault<ArchEthosU85>();
    auto ctx = DecompositionContext(arch.get());
    const Shape fullShape(3, 14, 9, 9);
    const Shape sliceShape(2, 14, 9, 9);
    auto op = CreateOperation(OpType::Rescale, sliceShape, fullShape);
    op->Input(TensorUsage::IFM0)->slice = TensorSlice(sliceShape.WithZeros(), sliceShape);
    op->Output(TensorUsage::OFM)->slice = TensorSlice(Shape(1, 0, 0, 0), sliceShape);
    auto ops = DecomposeElementwise(ctx, std::move(op));
    REQUIRE(ops.size() == 2);
    for ( int i = 0; i < int(ops.size()); ++i )
    {
        const auto *ifm0 = ops[i]->Input(TensorUsage::IFM0);
        const auto *ofm = ops[i]->Output(TensorUsage::OFM);
        REQUIRE(ifm0->shape == sliceShape);
        REQUIRE(ifm0->slice.shape == sliceShape.WithBatch(1));
        REQUIRE(ifm0->slice.offset == Shape(i, 0, 0, 0));
        REQUIRE(ofm->shape == fullShape);
        REQUIRE(ofm->slice.shape == sliceShape.WithBatch(1));
        REQUIRE(ofm->slice.offset == Shape(i + 1, 0, 0, 0));
    }
}

TEST_CASE("test_scheduler_decompose")
{
    auto arch = CreateArchDefault<ArchEthosU85>(1024);
    auto ctx = DecompositionContext(arch.get());

    SECTION("Decompose matmul in height dimension")
    {
        Shape ifmShape(1, 100, 3, 2);  // ifm2 is transposed by graphIR optimiser to same shape as ifm1
        Shape ofmShape(1, 100, 3, 3);
        auto op = CreateOperation(OpType::MatMul, ifmShape, ifmShape, ofmShape);
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeMatmul(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 100);
        for ( size_t i = 0; i < decomposedOps.size(); i++ )
        {
            auto &subOp = decomposedOps[i];
            auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
            auto &ifm2Slice = subOp->Input(TensorUsage::IFM1)->slice;
            auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
            REQUIRE(ifmSlice.shape == ifmShape.WithHeight(1));
            REQUIRE(ifm2Slice.shape == ifmShape.WithHeight(1));
            REQUIRE(ofmSlice.shape == ofmShape.WithHeight(1));
            REQUIRE(ifmSlice.offset == Shape(0, i, 0, 0));
            REQUIRE(ifm2Slice.offset == Shape(0, i, 0, 0));
            REQUIRE(ofmSlice.offset == Shape(0, i, 0, 0));
        }
    }
    SECTION("Decompose matmul in height dimension with input/output slice")
    {
        Shape ifmShape(1, 100, 3, 2);  // ifm2 is transposed by graphIR optimiser to same shape as ifm1
        Shape ofmShape(1, 100, 3, 3);
        Shape ifmSliceOffset(0, 1, 0, 0);
        Shape ifmSliceShape(1, 98, 3, 2);
        Shape ofmSliceOffset(0, 1, 0, 0);
        Shape ofmSliceShape(1, 98, 3, 3);
        auto op = CreateOperation(OpType::MatMul, ifmShape, ifmShape, ofmShape);
        op->Input(TensorUsage::IFM0)->slice = {ifmSliceOffset, ifmSliceShape};
        op->Input(TensorUsage::IFM1)->slice = {ifmSliceOffset, ifmSliceShape};
        op->Output(TensorUsage::OFM)->slice = {ofmSliceOffset, ofmSliceShape};
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeMatmul(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 98);
        for ( size_t i = 0; i < decomposedOps.size(); i++ )
        {
            auto &subOp = decomposedOps[i];
            auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
            auto &ifm2Slice = subOp->Input(TensorUsage::IFM1)->slice;
            auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
            REQUIRE(ifmSlice.shape == ifmSliceShape.WithHeight(1));
            REQUIRE(ifm2Slice.shape == ifmSliceShape.WithHeight(1));
            REQUIRE(ofmSlice.shape == ofmSliceShape.WithHeight(1));
            REQUIRE(ifmSlice.offset == Shape(0, i, 0, 0) + ifmSliceOffset);
            REQUIRE(ifm2Slice.offset == Shape(0, i, 0, 0) + ifmSliceOffset);
            REQUIRE(ofmSlice.offset == Shape(0, i, 0, 0) + ofmSliceOffset);
        }
    }
    SECTION("Decompose matmul in batch dimension")
    {
        Shape ifmShape(100, 1, 3, 2);
        Shape ofmShape(100, 1, 3, 3);
        auto op = CreateOperation(OpType::MatMul, ifmShape, ifmShape, ofmShape);
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeMatmul(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 100);
        for ( size_t i = 0; i < decomposedOps.size(); i++ )
        {
            auto &subOp = decomposedOps[i];
            auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
            auto &ifm2Slice = subOp->Input(TensorUsage::IFM1)->slice;
            auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
            REQUIRE(ifmSlice.shape == ifmShape.WithBatch(1));
            REQUIRE(ifm2Slice.shape == ifmShape.WithBatch(1));
            REQUIRE(ofmSlice.shape == ofmShape.WithBatch(1));
            REQUIRE(ifmSlice.offset == Shape(i, 0, 0, 0));
            REQUIRE(ifm2Slice.offset == Shape(i, 0, 0, 0));
            REQUIRE(ofmSlice.offset == Shape(i, 0, 0, 0));
        }
    }
    SECTION("Decompose matmul in batch dimension with input/output slice")
    {
        Shape ifmShape(100, 1, 3, 2);
        Shape ofmShape(100, 1, 3, 3);
        Shape ifmSliceOffset(1, 0, 0, 0);
        Shape ifmSliceShape(98, 1, 3, 2);
        Shape ofmSliceOffset(1, 0, 0, 0);
        Shape ofmSliceShape(98, 1, 3, 3);
        auto op = CreateOperation(OpType::MatMul, ifmShape, ifmShape, ofmShape);
        op->Input(TensorUsage::IFM0)->slice = {ifmSliceOffset, ifmSliceShape};
        op->Input(TensorUsage::IFM1)->slice = {ifmSliceOffset, ifmSliceShape};
        op->Output(TensorUsage::OFM)->slice = {ofmSliceOffset, ofmSliceShape};
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeMatmul(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 98);
        for ( size_t i = 0; i < decomposedOps.size(); i++ )
        {
            auto &subOp = decomposedOps[i];
            auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
            auto &ifm2Slice = subOp->Input(TensorUsage::IFM1)->slice;
            auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
            REQUIRE(ifmSlice.shape == ifmSliceShape.WithBatch(1));
            REQUIRE(ifm2Slice.shape == ifmSliceShape.WithBatch(1));
            REQUIRE(ofmSlice.shape == ofmSliceShape.WithBatch(1));
            REQUIRE(ifmSlice.offset == (Shape(i, 0, 0, 0) + ifmSliceOffset));
            REQUIRE(ifm2Slice.offset == Shape(i, 0, 0, 0) + ifmSliceOffset);
            REQUIRE(ofmSlice.offset == Shape(i, 0, 0, 0) + ofmSliceOffset);
        }
    }
    SECTION("Decompose matmul in height and batch")
    {
        Shape ifmShape(10, 10, 3, 2);
        Shape ofmShape(10, 10, 3, 3);
        auto op = CreateOperation(OpType::MatMul, ifmShape, ifmShape, ofmShape);
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeMatmul(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 100);
        for ( size_t i = 0; i < decomposedOps.size(); i++ )
        {
            auto &subOp = decomposedOps[i];
            auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
            auto &ifm2Slice = subOp->Input(TensorUsage::IFM1)->slice;
            auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
            REQUIRE(ifmSlice.shape == ifmShape.WithHeight(1).WithBatch(1));
            REQUIRE(ifm2Slice.shape == ifmShape.WithHeight(1).WithBatch(1));
            REQUIRE(ofmSlice.shape == ofmShape.WithHeight(1).WithBatch(1));

            int expectedHeightOffset = i / 10;
            int expectedBatchOffset = i % 10;
            REQUIRE(ifmSlice.offset.Height() == expectedHeightOffset);
            REQUIRE(ifmSlice.offset.Batch() == expectedBatchOffset);
            REQUIRE(ifm2Slice.offset.Height() == expectedHeightOffset);
            REQUIRE(ifm2Slice.offset.Batch() == expectedBatchOffset);
            REQUIRE(ofmSlice.offset.Height() == expectedHeightOffset);
            REQUIRE(ofmSlice.offset.Batch() == expectedBatchOffset);
        }
    }
    SECTION("Decompose matmul in height and batch with input/output slice")
    {
        Shape ifmShape(10, 10, 3, 2);
        Shape ofmShape(10, 10, 3, 3);
        Shape ifmSliceOffset(1, 1, 0, 0);
        Shape ifmSliceShape(8, 8, 3, 2);
        Shape ofmSliceOffset(1, 1, 0, 0);
        Shape ofmSliceShape(8, 8, 3, 3);
        auto op = CreateOperation(OpType::MatMul, ifmShape, ifmShape, ofmShape);
        op->Input(TensorUsage::IFM0)->slice = {ifmSliceOffset, ifmSliceShape};
        op->Input(TensorUsage::IFM1)->slice = {ifmSliceOffset, ifmSliceShape};
        op->Output(TensorUsage::OFM)->slice = {ofmSliceOffset, ofmSliceShape};
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeMatmul(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 64);
        for ( size_t i = 0; i < decomposedOps.size(); i++ )
        {
            auto &subOp = decomposedOps[i];
            auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
            auto &ifm2Slice = subOp->Input(TensorUsage::IFM1)->slice;
            auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
            REQUIRE(ifmSlice.shape == ifmSliceShape.WithHeight(1).WithBatch(1));
            REQUIRE(ifm2Slice.shape == ifmSliceShape.WithHeight(1).WithBatch(1));
            REQUIRE(ofmSlice.shape == ofmSliceShape.WithHeight(1).WithBatch(1));

            int expectedHeightOffset = i / 8;
            int expectedBatchOffset = i % 8;
            REQUIRE(ifmSlice.offset.Height() == ifmSliceOffset.Height() + expectedHeightOffset);
            REQUIRE(ifmSlice.offset.Batch() == ifmSliceOffset.Height() + expectedBatchOffset);
            REQUIRE(ifm2Slice.offset.Height() == ifmSliceOffset.Height() + expectedHeightOffset);
            REQUIRE(ifm2Slice.offset.Batch() == ifmSliceOffset.Height() + expectedBatchOffset);
            REQUIRE(ofmSlice.offset.Height() == ofmSliceOffset.Height() + expectedHeightOffset);
            REQUIRE(ofmSlice.offset.Batch() == ofmSliceOffset.Height() + expectedBatchOffset);
        }
    }
    SECTION("Decompose valid matmul")
    {
        // Expect no change when calling DecomposeMatmul
        Shape ifmShape(1, 1, 3, 2);
        Shape ofmShape(1, 1, 3, 3);
        auto op = CreateOperation(OpType::MatMul, ifmShape, ifmShape, ofmShape);
        SchedulerOperation *orig = op.get();
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeMatmul(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 1);
        REQUIRE(orig == decomposedOps[0].get());
    }
    SECTION("Decompose reduce large axis (non-reduced axis)")
    {
        uint32_t maxSize = (1UL << 16);
        uint32_t shapeSize = maxSize * 10 + 5;
        Shape ifmShape(1, 1, shapeSize, 5);
        Shape ofmShape(1, 1, shapeSize, 5);
        auto op = CreateOperation(OpType::ReduceMax, ifmShape, ofmShape);
        op->Attribute<axis_attr_t>()->axis = 1;  // H
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeReduce(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 11);
        for ( size_t i = 0; i < decomposedOps.size(); i++ )
        {
            auto &subOp = decomposedOps[i];
            auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
            auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
            int expectedWidth = i < (decomposedOps.size() - 1) ? maxSize : 5;
            REQUIRE(ifmSlice.shape == ifmShape.WithWidth(expectedWidth));
            REQUIRE(ofmSlice.shape == ofmShape.WithWidth(expectedWidth));
        }
    }
    SECTION("Decompose reduce large axis (non-reduced axis, sliced)")
    {
        uint32_t maxSize = (1UL << 16);
        uint32_t shapeSize = maxSize * 10 + 5;
        Shape ifmShape(1, 1, shapeSize, 50);
        Shape ofmShape(1, 1, shapeSize, 50);
        // slice IFM/OFM into
        // W = 2 * maxSize + 7
        // C = 10
        // expect 3 decomposed ops
        //     two with w = maxSize
        //     one with w = 7
        Shape ifmSliceOffset(0, 0, maxSize, 10);
        Shape ofmSliceOffset(0, 0, 0, 10);
        Shape ifmSliceShape(1, 1, maxSize * 2 + 7, 10);
        Shape ofmSliceShape(1, 1, maxSize * 2 + 7, 10);
        auto op = CreateOperation(OpType::ReduceMax, ifmShape, ofmShape);
        op->Attribute<axis_attr_t>()->axis = 1;  // H
        op->Input(TensorUsage::IFM0)->slice = {ifmSliceOffset, ifmSliceShape};
        op->Output(TensorUsage::OFM)->slice = {ofmSliceOffset, ofmSliceShape};
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeReduce(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 3);
        for ( size_t i = 0; i < decomposedOps.size(); i++ )
        {
            auto &subOp = decomposedOps[i];
            auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
            auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
            int expectedWidth = i < (decomposedOps.size() - 1) ? maxSize : 7;
            REQUIRE(ifmSlice.shape == ifmSliceShape.WithWidth(expectedWidth));
            REQUIRE(ofmSlice.shape == ofmSliceShape.WithWidth(expectedWidth));
            REQUIRE(ofmSlice.offset == (ofmSliceOffset + Shape(0, 0, i * maxSize, 0)));
            REQUIRE(ifmSlice.offset == (ifmSliceOffset + Shape(0, 0, i * maxSize, 0)));
        }
    }
    SECTION("Decompose reduce large axis (reduced axis)")
    {
        int maxSize = (1UL << 16);
        int shapeSize = maxSize * 10 + 5;
        Shape ifmShape(1, 1, shapeSize, 5);
        Shape ofmShape(1, 1, 1, 5);
        auto op = CreateOperation(OpType::ReduceMax, ifmShape, ofmShape);
        op->Attribute<axis_attr_t>()->axis = 2;  // W
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeReduce(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 12);
        for ( int i = 0; i < int(decomposedOps.size()) - 1; i++ )
        {
            // Check each block
            auto &subOp = decomposedOps[i];
            auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
            auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
            int blockSize = std::min(maxSize, shapeSize - i * maxSize);
            REQUIRE(ifmSlice.shape == ifmShape.WithWidth(blockSize));
            REQUIRE(ofmSlice.shape == ofmShape.WithWidth(1));
            REQUIRE(ifmSlice.offset == ifmShape.WithZeros().WithWidth(i * maxSize));
            REQUIRE(ofmSlice.offset == ofmShape.WithZeros().WithWidth(i));
        }
        // Check final reduce
        auto &subOp = decomposedOps.back();
        auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
        auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
        int blockCount = decomposedOps.size() - 1;
        REQUIRE(ifmSlice.shape == ifmShape.WithWidth(blockCount));
        REQUIRE(ofmSlice.shape == ofmShape);
        REQUIRE(ifmSlice.offset == ifmShape.WithZeros());
        REQUIRE(ofmSlice.offset == ofmShape.WithZeros());
    }
    SECTION("Decompose reduce with batch dimension")
    {
        Shape ifmShape(3, 7, 11, 13);
        Shape ofmShape(3, 7, 11, 1);
        auto op = CreateOperation(OpType::ReduceMax, ifmShape, ofmShape);
        op->Attribute<axis_attr_t>()->axis = 3;  // C
        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeReduce(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 1);
        auto &subOp = decomposedOps[0];
        auto &ifmSlice = subOp->Input(TensorUsage::IFM0)->slice;
        auto &ofmSlice = subOp->Output(TensorUsage::OFM)->slice;
        REQUIRE(ifmSlice.shape == Shape(3 * 7 * 11, 13, 1));
        REQUIRE(ofmSlice.shape == Shape(3 * 7 * 11, 1, 1));
        REQUIRE(ifmSlice.offset == Shape(0, 0, 0));
        REQUIRE(ofmSlice.offset == Shape(0, 0, 0));
    }
    SECTION("Decompose 2D Int64 Transpose")
    {
        Shape ifmShape(10, 20);
        Shape ofmShape(20, 10);
        auto ifm = CreateSchedulerTensor("ifm", ifmShape, DataType::Int64);
        auto ofm = CreateSchedulerTensor("ofm", ofmShape, DataType::Int64);
        std::unique_ptr<SchedulerOperation> op = CreateSchedulerOperation(OpType::Transpose, TensorUsage::IFM, ifm, TensorUsage::OFM, ofm);
        op->Output(TensorUsage::OFM)->transpose = TransposeTypeFromShape(Shape(1, 0));

        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeTranspose(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 1);
        auto &subOp = decomposedOps[0];
        auto ifmConn = subOp->Input(TensorUsage::IFM);
        auto ofmConn = subOp->Output(TensorUsage::OFM);
        REQUIRE(ifmConn->Type() == DataType::Int32);
        REQUIRE(ifmConn->shape == Shape(10, 20, 2));
        REQUIRE(ofmConn->Type() == DataType::Int32);
        REQUIRE(ofmConn->shape == Shape(20, 10, 2));
    }
    SECTION("Decompose 3D Int64 Transpose")
    {
        Shape ifmShape(2, 3, 16);
        Shape ofmShape(3, 2, 16);
        auto ifm = CreateSchedulerTensor("ifm", ifmShape, DataType::Int64);
        auto ofm = CreateSchedulerTensor("ofm", ofmShape, DataType::Int64);
        std::unique_ptr<SchedulerOperation> op = CreateSchedulerOperation(OpType::Transpose, TensorUsage::IFM, ifm, TensorUsage::OFM, ofm);
        op->Output(TensorUsage::OFM)->transpose = TransposeTypeFromShape(Shape(1, 0, 2));

        std::vector<std::unique_ptr<SchedulerOperation>> decomposedOps = DecomposeTranspose(ctx, std::move(op));
        REQUIRE(decomposedOps.size() == 1);
        auto &subOp = decomposedOps[0];
        auto ifmConn = subOp->Input(TensorUsage::IFM);
        auto ofmConn = subOp->Output(TensorUsage::OFM);
        // The new shapes should have an extra dimension of size 2 at the end
        // H and W are also squished into one due to reshaping the tensors as 3D
        REQUIRE(ifmConn->Type() == DataType::Int32);
        REQUIRE(ifmConn->shape == Shape(1, 2 * 3, 16, 2));
        REQUIRE(ofmConn->Type() == DataType::Int32);
        REQUIRE(ofmConn->shape == Shape(1, 3 * 2, 16, 2));
    }
}
