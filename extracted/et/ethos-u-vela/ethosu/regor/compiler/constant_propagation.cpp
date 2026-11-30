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

#include "compiler/constant_propagation.hpp"

#include "operation_util.hpp"
#include "tensor.hpp"

#include <vector>

namespace regor
{

namespace
{

constexpr int TABLE_SIZE = 256;

template<typename T>
static T Scale(int64_t v, const Quantization &quant, RoundMode rounding = RoundMode::AUTO, int64_t ofmZp = 0, int doubleRound = 0)
{
    assert(doubleRound >= 0 && doubleRound < 31 && "Illegal double round");
    if ( !quant.IsUnitScale() )
    {
        // TODO MLBEDSW-11390: Support per-channel quantization
        const auto &qs = quant.scales.front();
        assert(qs.shift >= 0 && qs.shift <= 63);

        v *= qs.scale;
        if ( qs.shift != 0 )
        {
            int64_t round = 1ll << (qs.shift - 1);                                            // Natural round
            const int64_t D = (qs.shift > 31 - doubleRound) ? 1ll << (30 - doubleRound) : 0;  // Double round
            switch ( rounding )
            {
                case RoundMode::AUTO:
                case RoundMode::NATURAL:
                    break;
                case RoundMode::SYMMETRIC:
                    if ( v < 0 ) round -= 1;
                    break;
                case RoundMode::TRUNCATE:
                    round = v >= 0 ? 0 : (1ll << qs.shift) - 1;
                    break;
                case RoundMode::TRUNCATE_TO_LOWER:
                    round = 0;
                    break;
                case RoundMode::DBL:
                    round += (v >= 0 ? D : -D);
                    break;
                case RoundMode::DOUBLE_ASYMMETRIC:
                    round += D;
                    break;
                default:
                    assert(false && "Unsupported rounding");
            }
            v = (v + round) >> qs.shift;
        }
    }
    v = v + ofmZp;
    if ( quant.quantMin.size() )
    {
        v = std::max<int64_t>(v, quant.quantMin[0]);
    }
    if ( quant.quantMax.size() )
    {
        v = std::min<int64_t>(v, quant.quantMax[0]);
    }
    return T(v);
}

struct EwShl
{
    int64_t operator()(int32_t a, int32_t b)
    {
        assert(b >= 0);
        return int64_t(uint64_t(a) << uint32_t(b));
    }
};

struct EwMul
{
    int64_t operator()(int32_t a, int32_t b) { return int64_t(a) * int64_t(b); }
};

struct EwMemoryCopy
{
    int64_t operator()(int32_t a) { return int64_t(a); }
};

template<typename T>
static std::vector<T> BroadcastValues(const Tensor *in, const Shape &iShape, const Shape &oShape)
{
    const auto &iData = in->View().Values<T>(in->Type());
    const int elementCnt = oShape.Elements();

    std::vector<T> ret(elementCnt);
    auto opos = oShape.WithZeros();
    auto ipos = opos;

    auto posIncr = [&]()
    {
        for ( int i = opos.Size() - 1; i >= 0; i-- )
        {
            opos[i]++;
            if ( iShape[i] == oShape[i] )
            {
                ipos[i]++;
            }

            if ( opos[i] < oShape[i] )
            {
                return false;
            }

            opos[i] = 0;
            ipos[i] = 0;
        }
        return true;
    };

    for ( int i = 0; i < elementCnt; i++ )
    {
        ret[i] = iData[ipos];
        bool done = posIncr();
        UNUSED(done);
        assert(done == (i == (elementCnt - 1)));
    }

    return ret;
}

// Compute the output for a binary elementwise operation with constant inputs
template<typename F, typename T>
std::shared_ptr<Buffer> ConstPropBinEw(Operation *const operation)
{
    auto ifmConn0 = operation->Input(TensorUsage::IFM);
    auto ifmConn1 = operation->Input(TensorUsage::IFM1);
    auto ofmConn = operation->Output(TensorUsage::OFM);
    const auto &oShape = ofmConn->SliceShape();
    const auto &iShape0 = ifmConn0->SliceShape();
    const auto &iShape1 = ifmConn1->SliceShape();
    auto *ifm0 = ifmConn0->tensor.get();
    auto *ifm1 = ifmConn1->tensor.get();

    assert(ofmConn->quantization.zeroPoints.size() <= 1);
    const auto zpIfm0 = ifmConn0->quantization.zeroPoints.size() ? ifmConn0->quantization.zeroPoints[0] : 0;
    const auto zpIfm1 = ifmConn1->quantization.zeroPoints.size() ? ifmConn1->quantization.zeroPoints[0] : 0;
    const auto zpOfm = ofmConn->quantization.zeroPoints.size() ? ofmConn->quantization.zeroPoints[0] : 0;

    auto v0 = BroadcastValues<T>(ifm0, iShape0, oShape);
    auto v1 = BroadcastValues<T>(ifm1, iShape1, oShape);
    std::vector<T> c(oShape.Elements());

    for ( int i = 0; i < oShape.Elements(); i++ )
    {
        c[i] = Scale<T>(F()(int32_t(v0[i] - zpIfm0), int32_t(v1[i] - zpIfm1)), ofmConn->quantization, ofmConn->rounding, zpOfm);
    }

    return std::make_shared<Buffer>(std::move(c));
}

// Compute the output for a binary elementwise operation with constant inputs
template<typename F>
std::shared_ptr<Buffer> ConstPropBinEw(Operation *const operation)
{
    auto dataType = operation->Output(TensorUsage::OFM)->tensor->Type();

    switch ( dataType )
    {
        case DataType::Int8:
            return ConstPropBinEw<F, int8_t>(operation);
        case DataType::Int16:
            return ConstPropBinEw<F, int16_t>(operation);
        case DataType::Int32:
            return ConstPropBinEw<F, int32_t>(operation);
        default:
            return {};
    }
}

// Compute the output for a unary elementwise operation with constant input
template<typename F, typename T>
std::shared_ptr<Buffer> ConstPropUnEw(Operation *const operation)
{
    auto ifmConn = operation->Input(TensorUsage::IFM);
    auto ofmConn = operation->Output(TensorUsage::OFM);
    const auto &oShape = ofmConn->SliceShape();
    const auto &iShape = ifmConn->SliceShape();
    auto *ifm0 = ifmConn->tensor.get();

    assert(ofmConn->quantization.zeroPoints.size() <= 1);
    const auto zpIfm = ifmConn->quantization.zeroPoints.size() ? ifmConn->quantization.zeroPoints[0] : 0;
    const auto zpOfm = ofmConn->quantization.zeroPoints.size() ? ofmConn->quantization.zeroPoints[0] : 0;

    auto v0 = BroadcastValues<T>(ifm0, iShape, oShape);
    std::vector<T> c(oShape.Elements());

    for ( int i = 0; i < oShape.Elements(); i++ )
    {
        c[i] = Scale<T>(F()(int32_t(v0[i] - zpIfm)), ofmConn->quantization, ofmConn->rounding, zpOfm);
    }

    return std::make_shared<Buffer>(std::move(c));
}

// Compute the output for a unary elementwise operation with constant input
template<typename F>
std::shared_ptr<Buffer> ConstPropUnEw(Operation *const operation)
{
    auto dataType = operation->Output(TensorUsage::OFM)->tensor->Type();

    switch ( dataType )
    {
        case DataType::Int8:
            return ConstPropUnEw<F, int8_t>(operation);
        case DataType::Int16:
            return ConstPropUnEw<F, int16_t>(operation);
        case DataType::Int32:
            return ConstPropUnEw<F, int32_t>(operation);
        default:
            return {};
    }
}

}  // namespace

Operation *ConstPropagationImpl(Graph *const graph, Operation *const operation)
{
    Operation *returnOp = operation;

    for ( auto [usage, ifmConn] : operation->Inputs().pairs() )
    {
        if ( !IsIFM(usage) ) continue;

        if ( !ifmConn.tensor->IsConstant() || !ifmConn.quantization.IsUnitScale() )
        {
            return operation;
        }
    }

    auto *ofmConn = operation->Output(TensorUsage::OFM);

    // TODO: Relax this restriction when MLBEDSW-11640 is implemented
    // Don't constant propagate operations which write to a tensor with other writers
    if ( ofmConn->tensor->Writers().size() > 1 )
    {
        return operation;
    }

    // Don't try to remove memory copy operations that produce graph output, regardless if it has constant input or not.
    if ( operation->Type() == OpType::MemoryCopy && graph->IsOutput(ofmConn->tensor.get()) )
    {
        return operation;
    }

    // Op has only constant input and result can be computed
    std::shared_ptr<Buffer> ofmBuf;
    switch ( operation->Type() )
    {
        case OpType::SHL:
            ofmBuf = ConstPropBinEw<EwShl>(operation);
            break;
        case OpType::Mul:
            ofmBuf = ConstPropBinEw<EwMul>(operation);
            break;
        case OpType::MemoryCopy:
            ofmBuf = ConstPropUnEw<EwMemoryCopy>(operation);
            break;
        case OpType::Quantize:
            ofmBuf = ConstPropUnEw<EwMemoryCopy>(operation);
            break;
        default:
            break;
    }

    if ( ofmBuf )
    {
        auto *ofm = ofmConn->tensor.get();
        if ( graph->IsOutput(ofm) )
        {
            // Don't propagate the computed result to the graph output. If we do that and remove this operation, we will
            // not have any operation left in the graph that writes the graph output. Instead, replace it with a memory
            // copy.
            auto constant = std::make_shared<Tensor>("constprop", ofm->Type(), ofm->StorageShape(), ofmBuf);
            auto copy = std::make_shared<Operation>(OpType::MemoryCopy);
            copy->ConnectInput(TensorUsage::IFM, constant);
            copy->ConnectOutput(TensorUsage::OFM, ofmConn->tensor);
            returnOp = copy.get();
            operation->Disconnect();
        }
        else
        {
            ofm->SetBuffer(ofmBuf);

            // Remove op from ifm readers and ofm writers.
            // Note the Inputs/Outputs on operation should still be intact to not break the traversal.
            for ( auto [usage, ifmConn] : operation->Inputs().pairs() )
            {
                ifmConn.tensor->RemoveReader(operation->shared_from_this());
            }
            ofm->RemoveWriter(operation->shared_from_this());
        }
    }

    return returnOp;
}

namespace
{

int ScalarIfmIndex(Operation *operation)
{
    Tensor *ifm0 = operation->IFM(0);
    if ( ifm0->StorageShape().IsScalar() && ifm0->IsConstant() )
    {
        return 0;
    }
    Tensor *ifm1 = operation->IFM(1);
    if ( ifm1 && ifm1->StorageShape().IsScalar() && ifm1->IsConstant() )
    {
        return 1;
    }
    return -1;
}


//  All validation should be performed here
bool IsLUTFoldCandidate(Operation *op)
{
    if ( op->OFM()->Type() != DataType::Int8 || op->IFM(0)->Type() != DataType::Int8 )
    {
        return false;
    }
    switch ( op->Type() )
    {
        // TODO MLBEDSW-11962: isActivation, but for now only support LUT
        case OpType::LUT:
        {
            // TODO MLBEDSW-11963: scalar lut input should be constant propagated
            return true;
        }
        // TODO MLBEDSW-11964: isBinaryElementwise, for now only support Mul
        case OpType::Mul:
        {
            // TODO MLBEDSW-11966: Support binary elementwise ops with same tensor on both inputs
            return ScalarIfmIndex(op) != -1;
        }
        default:
            return false;
    }
}
}  // namespace


template<typename F, typename T>
static std::vector<T> UnaryLutFoldEw(const std::vector<T> &source, Operation *op)
{
    std::vector<T> ret(TABLE_SIZE);
    TensorConnection *ofmConn = op->Output(TensorUsage::OFM);
    TensorConnection *ifmConn = op->Input(TensorUsage::IFM0);
    const auto zpIfm = ifmConn->quantization.zeroPoints.size() ? ifmConn->quantization.zeroPoints[0] : 0;
    const auto zpOfm = ofmConn->quantization.zeroPoints.size() ? ofmConn->quantization.zeroPoints[0] : 0;
    for ( int i = 0; i < TABLE_SIZE; i++ )
    {
        ret[i] = Scale<T>(F()(int32_t(source[i] - zpIfm)), ofmConn->quantization, ofmConn->rounding, zpOfm);
    }
    return ret;
}

template<typename F, typename T>
static std::vector<T> BinaryLutFoldEw(const std::vector<T> &source, const std::vector<T> &source1, Operation *op)
{
    TensorConnection *ifm0 = op->Input(TensorUsage::IFM0);
    TensorConnection *ifm1 = op->Input(TensorUsage::IFM1);

    const int64_t zp0 = ifm0->quantization.zeroPoints.size() ? ifm0->quantization.zeroPoints[0] : 0;
    const int64_t zp1 = ifm1->quantization.zeroPoints.size() ? ifm1->quantization.zeroPoints[0] : 0;
    auto *ofmConn = op->Output(TensorUsage::OFM);
    const auto zpOfm = ofmConn->quantization.zeroPoints.size() ? ofmConn->quantization.zeroPoints[0] : 0;
    std::vector<T> ret(TABLE_SIZE);

    for ( int i = 0; i < TABLE_SIZE; i++ )
    {
        ret[i] = Scale<T>(F()(int32_t(source[i] - zp0), int32_t(source1[i] - zp1)), ofmConn->quantization, ofmConn->rounding, zpOfm);
    }
    return ret;
}

template<typename F, typename T>
static std::vector<T> BinaryLutFoldEw(const std::vector<T> &source, Operation *op)
{
    // TODO MLBEDSW-11966: Support binary elementwise ops with same tensor on both inputs
    int scalarIndex = ScalarIfmIndex(op);
    const std::vector<T> *a = &source;
    std::vector<T> bVec(TABLE_SIZE, Scalar<T>(*(op->IFM(scalarIndex))));
    const std::vector<T> *b = &bVec;
    if ( scalarIndex == 0 ) std::swap(a, b);
    return BinaryLutFoldEw<F, T>(*a, *b, op);
}

template<typename T>
static std::vector<T> FoldOp(std::vector<T> &source, Operation *op)
{
    switch ( op->Type() )
    {
        case OpType::Mul:
        {
            return BinaryLutFoldEw<EwMul, T>(source, op);
        }
        case OpType::LUT:
        {
            auto lutConn = op->Input(TensorUsage::LUT);
            auto lutValues = lutConn->tensor.get()->View().Values<T>(lutConn->tensor->Type());

            for ( int i = 0; i < TABLE_SIZE; i++ )
            {
                source[i] = lutValues[source[i] + 128];
            }
            return source;
        }
        default:
            return source;
    }
}

template<typename T>
std::vector<T> CreateLUTVector(Operation *op, Operation *parent)
{
    std::vector<T> c(TABLE_SIZE);

    for ( int i = 0; i < TABLE_SIZE; i++ )
    {
        c[i] = i - 128;
    }

    if ( parent ) c = FoldOp<T>(c, parent);
    return FoldOp<T>(c, op);
}

/*
 * This pass finds operations that can be reduced to a LUT operation, and if possible, fold with parent operations.
 */
Operation *LutFoldingImpl(Graph *const graph, Operation *const operation)
{
    Operation *returnOp = operation;

    if ( !IsLUTFoldCandidate(operation) )
    {
        return operation;
    }

    TensorConnection *ifmConn =
        IsUnaryElementwise(operation->Type()) ?
            operation->Input(TensorUsage::IFM) :
            operation->Input(ScalarIfmIndex(operation) == 0 ? TensorUsage::IFM1 : TensorUsage::IFM0);
    if ( ifmConn->tensor->Writers().size() != 1 )
    {
        return operation;
    }

    Operation *parent = ifmConn->tensor->Writers().front().get();
    TensorConnection *parentIfmConn =
        IsUnaryElementwise(parent->Type()) ? parent->Input(TensorUsage::IFM) : parent->Input(ScalarIfmIndex(parent) == 0 ? TensorUsage::IFM1 : TensorUsage::IFM0);

    if ( !IsLUTFoldCandidate(parent) )
    {
        return operation;
    }

    if ( !ifmConn->tensor->IsSinglePath() || parentIfmConn->SliceShape() != ifmConn->SliceShape() )
    // Single path restriction is removed when minimal subgraph folding is added
    // TODO MLBEDSW-11368: Handle slice shape mismatch
    {
        return operation;
    }

    std::shared_ptr<Buffer> lutBuf = std::make_shared<Buffer>(CreateLUTVector<int8_t>(operation, parent));

    TensorConnection *ofmConn = operation->Output(TensorUsage::OFM);
    auto newLutTensor = CreateConstTensor("LUT_" + ofmConn->tensor->Name(), DataType::Int8, lutBuf);

    returnOp = CreateLUT(parentIfmConn->tensor, newLutTensor, Quantization(), Quantization(), newLutTensor->Type(),
        &parentIfmConn->shape, ofmConn->tensor, parentIfmConn->slice, ofmConn->slice);
    returnOp->Output(TensorUsage::OFM)->Set(RoundMode::NATURAL);

    auto parentOfmTensor = parent->Output(TensorUsage::OFM)->tensor.get();
    if ( !graph->IsOutput(parentOfmTensor) && !graph->IsPersistent(parentOfmTensor) )
    {
        parent->Disconnect();
    }
    operation->Disconnect();

    return returnOp;
}

}  // namespace regor
