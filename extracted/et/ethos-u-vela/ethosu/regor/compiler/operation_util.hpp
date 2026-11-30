//
// SPDX-FileCopyrightText: Copyright 2021-2026 Arm Limited and/or its affiliates <open-source-office@arm.com>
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

#pragma once

#include "architecture/architecture.hpp"
#include "architecture/architecture_constraints.hpp"
#include "common/buffer_view.hpp"
#include "operation.hpp"
#include "quantization.hpp"
#include "shape_util.hpp"
#include "tensor.hpp"

#include <numeric>
#include <vector>

namespace regor
{

#define FOR_ALL_INT_TYPES(functor, sep) \
    functor(uint8_t) sep functor(uint16_t) \
    sep functor(uint32_t) \
    sep functor(uint64_t) \
    sep functor(int8_t) \
    sep functor(int16_t) \
    sep functor(int32_t) \
    sep functor(int64_t)

inline std::shared_ptr<Tensor> CreateConstTensor(
    const std::string &name, DataType type, const std::shared_ptr<Buffer> &buffer, const Shape *shape = nullptr)
{
    Shape tensorShape;
    if ( shape == nullptr )
    {
        tensorShape = Shape(DataTypeElements(type, buffer->Size()));
    }
    else
    {
        tensorShape = *shape;
    }
    auto tensor = std::make_shared<Tensor>(name, type, tensorShape, buffer);
    return tensor;
}

template<typename T>
std::shared_ptr<Tensor> CreateConstTensor(const std::string &name, T value)
{
    using T2 = typename std::conditional<std::is_same<T, bool>::value, uint8_t, T>::type;
    return CreateConstTensor(name, DataTypeOf<T>::value, std::make_shared<Buffer>(Buffer::ConstValue<T2>(T2(value))));
}

// Create a single element constant tensor with the specified data type and value (value is not bounds-checked)
inline std::shared_ptr<Tensor> CreateConstTensor(const std::string &name, DataType type, int value)
{
    switch ( type )
    {
#define TYPE_FUNC(x) \
    case DataTypeOf<x>::value: \
        return CreateConstTensor(name, type, std::make_shared<Buffer>(std::vector<x>{x(value)}));
        FOR_ALL_INT_TYPES(TYPE_FUNC, ;);
#undef TYPE_FUNC
        default:
            return CreateConstTensor(name, value);
    };
}

// Returns the DataType scalar value from a Buffer as the templated type
template<typename TYPE>
TYPE Scalar(const Buffer &from, DataType type)
{
    assert(from.Size() >= DataTypeStorageSizeBytes(type, 1) && "Not enough data for scalar of DataType");
    switch ( type )
    {
        case DataType::Int4Packed8:
            return TYPE((from.Data<int8_t>()[0] << 4) >> 4);
        case DataType::Bool8:
            return TYPE(from.Data<uint8_t>()[0]);
        case DataType::Int48:
            return TYPE(int64_t(from.Data<int48_t>()[0]));
#define TYPE_FUNC(x) \
    case DataTypeOf<x>::value: \
        return TYPE(from.Data<x>()[0])
            FOR_ALL_INT_TYPES(TYPE_FUNC, ;);
#undef TYPE_FUNC
        default:
            assert(false && "Unexpected DataType");
            return TYPE(from.Data<uint64_t>()[0]);
    }
}

// Returns the scalar value of a Tensor's buffer as the templated type
template<typename TYPE>
TYPE Scalar(const Tensor &from)
{
    assert(from.IsConstant() && "Tensor has no constant buffer");
    return Scalar<TYPE>(*from.Buffer(), from.Type());
}

// Convert a constant Tensor to a Shape
// Parameters:
// - tensor: Tensor to convert to shape.
// - size: Number of elements to read from tensor.
// - stride: Number of elements to step after each read.
// - offset:  Number of elements to step before first read.
inline Shape TensorToShape(Tensor *tensor, int size, int stride = 1, int offset = 0)
{
    Shape shape(nullptr, size);
    switch ( tensor->Type() )
    {
#define TYPE_FUNC(x) \
    case DataTypeOf<x>::value: \
    { \
        const auto values = tensor->View().Values<x>(); \
        for ( int i = 0; i < size; i++ ) \
            shape[i] = int(values[stride * i + offset]); \
    } \
    break;
        FOR_ALL_INT_TYPES(TYPE_FUNC, ;);
#undef TYPE_FUNC
        default:
            assert(false);
    }
#undef FOR_ALL_INT_TYPES
    return shape;
}

inline Operation *CreateLUT(const std::shared_ptr<Tensor> &ifm, const std::shared_ptr<Tensor> &lut, const Quantization &ifmQuantization,
    const Quantization &ofmQuantization, DataType dtype = DataType::None, const Shape *ifmShape = nullptr,
    std::shared_ptr<Tensor> ofm = nullptr, TensorSlice ifmSlice = {}, TensorSlice ofmSlice = {})
{
    auto op = std::make_shared<Operation>(OpType::LUT);
    if ( dtype == DataType::None )
    {
        dtype = lut->Type();
    }
    if ( ifmShape == nullptr )
    {
        ifmShape = &ifm->StorageShape();
    }
    op->ConnectInput(TensorUsage::IFM, ifm).Set(*ifmShape).Set(ifmQuantization).Set(ifmSlice);

    op->ConnectInput(TensorUsage::LUT, lut);
    if ( ofm == nullptr )
    {
        ofm = std::make_shared<Tensor>(ifm->Name() + "/lut", dtype);
        ofm->SetStorageShape(*ifmShape);
    }
    op->ConnectOutput(TensorUsage::OFM, ofm).Set(*ifmShape).Set(ofmQuantization).Set(ofmSlice);
    return op.get();
}

// Int16 Sigmoid/Tanh use a fixed hardware LUT. Keep the original operation so
// the command stream generator can select its activation-specific LUT mode.
inline Operation *AttachTanhSigmoidLUT16(Operation *const op)
{
    auto ifmConn = op->Input(TensorUsage::IFM0);
    auto ofmConn = op->Output(TensorUsage::OFM);
    if ( ifmConn->tensor->Type() != DataType::Int16 || ofmConn->tensor->Type() != DataType::Int16 )
    {
        return op;
    }

    // clang-format off
    // Table of sigmoid(i/24)*65536
    static const uint16_t SIGMOID_TABLE[256] =
    {
        32768, 33451, 34133, 34813, 35493, 36169, 36843, 37513,
        38180, 38841, 39498, 40149, 40794, 41432, 42064, 42688,
        43304, 43912, 44511, 45102, 45683, 46255, 46817, 47369,
        47911, 48443, 48964, 49475, 49975, 50464, 50942, 51409,
        51865, 52311, 52745, 53169, 53581, 53983, 54374, 54755,
        55125, 55485, 55834, 56174, 56503, 56823, 57133, 57433,
        57724, 58007, 58280, 58544, 58800, 59048, 59288, 59519,
        59743, 59959, 60168, 60370, 60565, 60753, 60935, 61110,
        61279, 61441, 61599, 61750, 61896, 62036, 62172, 62302,
        62428, 62549, 62666, 62778, 62886, 62990, 63090, 63186,
        63279, 63368, 63454, 63536, 63615, 63691, 63765, 63835,
        63903, 63968, 64030, 64090, 64148, 64204, 64257, 64308,
        64357, 64405, 64450, 64494, 64536, 64576, 64614, 64652,
        64687, 64721, 64754, 64786, 64816, 64845, 64873, 64900,
        64926, 64950, 64974, 64997, 65019, 65039, 65060, 65079,
        65097, 65115, 65132, 65149, 65164, 65179, 65194, 65208,
        65221, 65234, 65246, 65258, 65269, 65280, 65291, 65301,
        65310, 65319, 65328, 65337, 65345, 65352, 65360, 65367,
        65374, 65381, 65387, 65393, 65399, 65404, 65410, 65415,
        65420, 65425, 65429, 65433, 65438, 65442, 65445, 65449,
        65453, 65456, 65459, 65462, 65465, 65468, 65471, 65474,
        65476, 65479, 65481, 65483, 65485, 65488, 65489, 65491,
        65493, 65495, 65497, 65498, 65500, 65501, 65503, 65504,
        65505, 65507, 65508, 65509, 65510, 65511, 65512, 65513,
        65514, 65515, 65516, 65517, 65517, 65518, 65519, 65520,
        65520, 65521, 65522, 65522, 65523, 65523, 65524, 65524,
        65525, 65525, 65526, 65526, 65526, 65527, 65527, 65528,
        65528, 65528, 65529, 65529, 65529, 65529, 65530, 65530,
        65530, 65530, 65531, 65531, 65531, 65531, 65531, 65532,
        65532, 65532, 65532, 65532, 65532, 65533, 65533, 65533,
        65533, 65533, 65533, 65533, 65533, 65534, 65534, 65534,
        65534, 65534, 65534, 65534, 65534, 65534, 65534, 65535
        // clang-format on
    };

    auto lut = std::make_unique<uint32_t[]>(512);
    for ( int i = -256; i < 256; ++i )
    {
        int j0, j1, v0, v1;
        if ( i >= 0 )
        {
            j0 = i;
            j1 = i == 255 ? 255 : i + 1;
            v0 = SIGMOID_TABLE[j0] - 0x8000;
            v1 = SIGMOID_TABLE[j1] - 0x8000;
        }
        else
        {
            j0 = i == -256 ? 255 : -i;
            if ( op->Type() == OpType::Sigmoid )
            {
                j1 = j0 - 1;
            }
            else
            {
                j1 = i == -256 ? 255 : j0 - 1;
            }

            v0 = 0x8000 - SIGMOID_TABLE[j0];
            v1 = 0x8000 - SIGMOID_TABLE[j1];
        }

        uint32_t base = v0 & 0xffff;
        uint32_t slope = 0;
        if ( v1 - v0 > 0 ) slope = v1 - v0;
        lut[256 + i] = (slope << 16) | base;
    }

    auto lutTens = CreateConstTensor("LUT", DataType::Int16, std::make_shared<Buffer>(std::move(lut), 512));
    op->ConnectInput(TensorUsage::LUT, lutTens);
    return op;
}

inline Operation *CreateDepthwiseMaxpool(const std::shared_ptr<Tensor> &ifm, const Shape &ifmShape,
    const Quantization &ifmQuantization, const Quantization &ofmQuantization)
{
    auto op = std::make_shared<Operation>(OpType::MaxPool);
    int height = ifmShape.ElementsWH();
    int width = ifmShape.Depth();
    auto kernel = std::make_unique<Kernel>(Point2i(width, 1), Point2i(1, 1), Point2i(1, 1));
    auto ofm = std::make_shared<Tensor>("MaxPool#" + ifm->Name(), ifm->Type());
    ofm->SetStorageShape(Shape(1, ifmShape.Height(), ifmShape.Width(), 1));
    op->SetKernel(std::move(kernel));

    op->ConnectInput(TensorUsage::IFM, ifm).Set(ifmQuantization);
    op->Input(TensorUsage::IFM)->shape = Shape(1, height, width, 1);
    op->ConnectOutput(TensorUsage::OFM, ofm).Set(ofmQuantization);
    op->Output(TensorUsage::OFM)->shape = Shape(1, height, 1, 1);
    return op.get();
}

inline Operation *CreateReduceSum(const std::shared_ptr<Tensor> &ifm, const Quantization &ifmQuantization, const Quantization &ofmQuantization)
{
    const auto &ifmShape = ifm->StorageShape();
    auto op = std::make_shared<Operation>(OpType::ReduceSum);
    auto attr = op->Attribute<axis_attr_t>();
    attr->axis = ifmShape.Size() - 1;  // Depth dimension
    auto ofm = std::make_shared<Tensor>(ifm->Name() + "/reducesum", DataType::Int32);
    ofm->SetStorageShape(ifmShape.WithDepth(1));
    op->ConnectInput(TensorUsage::IFM, ifm).Set(ifmQuantization);
    op->ConnectOutput(TensorUsage::OFM, ofm).Set(ofmQuantization);
    return op.get();
}

inline Operation *CreateElementwise(OpType type, const std::shared_ptr<Tensor> &ifm, const std::shared_ptr<Tensor> &ifm2,
    const Quantization &ifmQuantization, const Quantization &ifm2Quantization, const Quantization &ofmQuantization,
    DataType dtype = DataType::None, const Shape *ifmShape = nullptr, const Shape *ifm2Shape = nullptr)
{
    assert(IsElementwise(type));
    auto op = std::make_shared<Operation>(type);
    op->ConnectInput(TensorUsage::IFM, ifm).Set(ifmQuantization);
    if ( ifmShape ) op->Input(TensorUsage::IFM)->shape = *ifmShape;
    Shape ofmShape;
    if ( ifm2 )
    {
        op->ConnectInput(TensorUsage::IFM1, ifm2).Set(ifm2Quantization);
        if ( ifm2Shape ) op->Input(TensorUsage::IFM1)->shape = *ifm2Shape;

        // Compute the broadcasted OFM shape
        const Shape &a = op->Input(TensorUsage::IFM0)->shape;
        const Shape &b = op->Input(TensorUsage::IFM1)->shape;
        const unsigned dims = std::clamp(std::min(a.Size(), b.Size()), 0, 31);
        assert(dims < 32);
        const unsigned mask = (1u << dims) - 1u;
        assert(((a.EqualMask(a.WithOnes()) | b.EqualMask(b.WithOnes()) | a.EqualMask(b)) & mask) == mask);
        ofmShape = Shape::Max(a, b);
    }
    else
    {
        ofmShape = op->Input(TensorUsage::IFM)->shape;
    }

    if ( dtype == DataType::None ) dtype = ifm->Type();
    auto ofm = std::make_shared<Tensor>(ifm->Name() + "/" + OpTypeToString(type), dtype);
    ofm->SetStorageShape(ofmShape);
    op->ConnectOutput(TensorUsage::OFM, ofm).Set(ofmQuantization);
    return op.get();
}

inline Operation *CreateBinaryElementwise(OpType type, const std::shared_ptr<Tensor> &ifm, const std::shared_ptr<Tensor> &ifm2,
    const Quantization &ifmQuantization, const Quantization &ifm2Quantization, const Quantization &ofmQuantization,
    DataType dtype = DataType::None, const Shape *ifmShape = nullptr, const Shape *ifm2Shape = nullptr)
{
    assert(IsBinaryElementwise(type));
    return CreateElementwise(type, ifm, ifm2, ifmQuantization, ifm2Quantization, ofmQuantization, dtype, ifmShape, ifm2Shape);
}

inline Operation *CreateUnaryElementwise(OpType type, const std::shared_ptr<Tensor> &ifm, const Quantization &ifmQuantization,
    const Quantization &ofmQuantization, DataType dtype = DataType::None, const Shape *ifmShape = nullptr)
{
    assert(IsUnaryElementwise(type));
    return CreateElementwise(type, ifm, nullptr, ifmQuantization, {}, ofmQuantization, dtype, ifmShape);
}

inline Operation *CreateClz(const std::shared_ptr<Tensor> &ifm, const Quantization &ifmQuantization,
    const Quantization &ofmQuantization, DataType dtype = DataType::None, const Shape *ifmShape = nullptr)
{
    return CreateUnaryElementwise(OpType::CLZ, ifm, ifmQuantization, ofmQuantization, dtype, ifmShape);
}

inline Operation *CreateAdd(const std::shared_ptr<Tensor> &ifm, const std::shared_ptr<Tensor> &ifm2,
    const Quantization &ifmQuantization, const Quantization &ifm2Quantization, const Quantization &ofmQuantization,
    DataType dtype = DataType::None, const Shape *ifmShape = nullptr, const Shape *ifm2Shape = nullptr)
{
    return CreateBinaryElementwise(OpType::Add, ifm, ifm2, ifmQuantization, ifm2Quantization, ofmQuantization, dtype, ifmShape, ifm2Shape);
}

inline Operation *CreateMul(const std::shared_ptr<Tensor> &ifm, const std::shared_ptr<Tensor> &ifm2,
    const Quantization &ifmQuantization, const Quantization &ifm2Quantization, const Quantization &ofmQuantization,
    DataType dtype = DataType::None, const Shape *ifmShape = nullptr, const Shape *ifm2Shape = nullptr)
{
    return CreateBinaryElementwise(OpType::Mul, ifm, ifm2, ifmQuantization, ifm2Quantization, ofmQuantization, dtype, ifmShape, ifm2Shape);
}

inline Operation *CreateSub(const std::shared_ptr<Tensor> &ifm, const std::shared_ptr<Tensor> &ifm2,
    const Quantization &ifmQuantization, const Quantization &ifm2Quantization, const Quantization &ofmQuantization,
    DataType dtype = DataType::None, const Shape *ifmShape = nullptr, const Shape *ifm2Shape = nullptr)
{
    return CreateBinaryElementwise(OpType::Sub, ifm, ifm2, ifmQuantization, ifm2Quantization, ofmQuantization, dtype, ifmShape, ifm2Shape);
}

inline Operation *CreateShl(const std::shared_ptr<Tensor> &ifm, const std::shared_ptr<Tensor> &ifm2,
    const Quantization &ifmQuantization, const Quantization &ifm2Quantization, const Quantization &ofmQuantization,
    DataType dtype = DataType::None, const Shape *ifmShape = nullptr, const Shape *ifm2Shape = nullptr)
{
    return CreateBinaryElementwise(OpType::SHL, ifm, ifm2, ifmQuantization, ifm2Quantization, ofmQuantization, dtype, ifmShape, ifm2Shape);
}

inline Operation *CreateAsr(const std::shared_ptr<Tensor> &ifm, const std::shared_ptr<Tensor> &ifm2,
    const Quantization &ifmQuantization, const Quantization &ifm2Quantization, const Quantization &ofmQuantization,
    DataType dtype = DataType::None, const Shape *ifmShape = nullptr, const Shape *ifm2Shape = nullptr)
{
    return CreateBinaryElementwise(OpType::Asr, ifm, ifm2, ifmQuantization, ifm2Quantization, ofmQuantization, dtype, ifmShape, ifm2Shape);
}

inline Operation *CreateRescaleAdd(const std::shared_ptr<Tensor> &ifm, const std::shared_ptr<Tensor> &ifm2, const Quantization &ifmQuantization,
    const Quantization &ifm2Quantization, const Quantization &ofmQuantization, int32_t scale, int shift)
{
    auto op = CreateBinaryElementwise(OpType::Add, ifm, ifm2, ifmQuantization, ifm2Quantization, ofmQuantization);
    op->Output(TensorUsage::OFM)->quantization.scales.push_back(QuantizedScale(scale, shift));
    return op;
}

inline Operation *CreateFullyConnected(const std::string &name, const std::shared_ptr<Tensor> &ifm,
    const std::shared_ptr<Tensor> &weights, const Quantization &ifmQuantization, const Quantization &weightQuantization,
    const Quantization &ofmQuantization, const Shape &ifmShape, DataType ofmDtype = DataType::None,
    std::shared_ptr<Tensor> bias = nullptr, const Quantization &biasQuantization = Quantization::Unit())
{
    int numOutputs = weights->StorageShape()[0];

    auto op = std::make_shared<Operation>(OpType::FullyConnected);
    op->ConnectInput(TensorUsage::IFM, ifm).Set(ifmShape).Set(ifmQuantization);
    op->ConnectInput(TensorUsage::Weights, weights).Set(weights->StorageShape()).Set(weightQuantization);

    if ( bias == nullptr )
    {
        DataType biasType = ifm->Type() == DataType::Int16 ? DataType::Int64 : DataType::Int32;
        std::vector<uint8_t> zeroBuf(DataTypeStorageSizeBytes(biasType, 1), 0);
        bias = CreateConstTensor(name + std::string("_bias"), biasType, std::make_shared<Buffer>(std::move(zeroBuf)));
    }

    op->ConnectInput(TensorUsage::Scales, bias).Set(Shape(numOutputs)).Set(biasQuantization);

    // Setup OFM
    if ( ofmDtype == DataType::None ) ofmDtype = ifm->Type();
    auto ofm = std::make_shared<Tensor>(name + "_ofm", ofmDtype, Shape(ifmShape[0], numOutputs));
    op->ConnectOutput(TensorUsage::OFM, ofm).Set(ofmQuantization);
    return op.get();
}

inline std::shared_ptr<Operation> CreateBiasFillForPadding(const TensorConnection &ofmConn,
    const TensorConnection &biasConn, const TensorSlice &padSlice, const std::string &name)
{
    // Implement a bias-only write by running a depthwise 1x1 over a zero input.
    std::shared_ptr<Tensor> zeroInput;
    auto fillOp = std::make_shared<Operation>(OpType::DepthwiseConv2D);
    int sliceElems = padSlice.shape.Elements();

    // Choose input type and rounding to match the bias accumulation width.
    DataType biasType = biasConn.tensor->Type();
    RoundMode rounding;
    if ( biasType == DataType::Int48 || biasType == DataType::Int64 )
    {
        auto zeroBuf = std::make_shared<Buffer>(std::vector<int16_t>(sliceElems, 0));
        zeroInput = std::make_shared<Tensor>(name + "_inputZero", DataType::Int16, padSlice.shape, zeroBuf);
        rounding = RoundMode::NATURAL;
    }
    else
    {
        auto zeroBuf = std::make_shared<Buffer>(std::vector<int8_t>(sliceElems, 0));
        zeroInput = std::make_shared<Tensor>(name + "_inputZero", DataType::Int8, padSlice.shape, zeroBuf);
        rounding = RoundMode::DBL;
    }

    // Unit weights make the op act as a bias broadcast.
    Shape weightShape(1, 1, 1, padSlice.shape.Depth());
    std::vector<int8_t> ones(weightShape.Elements(), 1);
    auto weightBuf = std::make_shared<Buffer>(std::move(ones));
    auto weightTensor = std::make_shared<Tensor>(name + "_unitWeights", DataType::UInt8, weightShape, weightBuf);

    fillOp->SetKernel(std::make_unique<Kernel>(Kernel::UnitKernel()));
    fillOp->ConnectInput(TensorUsage::IFM, zeroInput).Set(Quantization::Unit());
    fillOp->ConnectInput(TensorUsage::Weights, weightTensor).Set(Quantization::Unit());
    fillOp->CopyInput(TensorUsage::Scales, biasConn);
    fillOp->CopyOutput(TensorUsage::OFM, ofmConn);
    fillOp->Output(TensorUsage::OFM)->Set(padSlice).Set(rounding);

    return fillOp;
}

inline TransposeType CalculateTransposeType(const Operation &operation)
{
    const auto *paramsConn = operation.Input(TensorUsage::Params);
    assert(paramsConn);
    // We can only handle permutation vectors up 8 elements
    if ( paramsConn->shape.Depth() > 8 ) throw std::invalid_argument("Permutation vector has more than 8 elements");
    // We can only handle constant permutation vectors
    if ( !paramsConn->tensor->IsConstant() ) throw std::invalid_argument("Permutation vector is non-constant");
    Shape perm = TensorToShape(paramsConn->tensor.get(), paramsConn->shape.Depth(), 1, 0);
    return TransposeTypeFromShape(perm);
}

inline Operation *CreateTranspose(const Shape &permutation, const std::shared_ptr<Tensor> &tensor, const Shape &tensorShape, TensorUsage usage)
{
    auto transposeOp = std::make_shared<Operation>(OpType::Transpose);
    auto *attr = transposeOp->Attribute<transpose_attr_t>();
    attr->perm = permutation;

    Shape transposedShape = tensorShape.Permute(permutation.ToMask());
    auto transposedTens = std::make_shared<Tensor>(tensor->Name() + "_transpose", tensor->Type(), transposedShape);

    if ( usage == TensorUsage::IFM )
    {
        // `tensor` is input to the transpose
        transposeOp->ConnectInput(TensorUsage::IFM, tensor).Set(tensorShape);
        transposeOp->ConnectOutput(TensorUsage::OFM, transposedTens);
    }
    else
    {
        // `tensor` is output from the transpose
        assert(usage == TensorUsage::OFM && "Usage must be IFM or OFM");
        transposeOp->ConnectInput(TensorUsage::IFM, transposedTens);
        transposeOp->ConnectOutput(TensorUsage::OFM, tensor).Set(tensorShape);
    }

    return transposeOp.get();
}

// Is the scaling of Tensor connection a and b valid and equal.
inline bool IsScalingValidAndEqual(const TensorConnection &a, const TensorConnection &b)
{
    return (a.quantization.IsValid() && b.quantization.IsValid() && a.quantization.scales == b.quantization.scales &&
            a.quantization.zeroPoints == b.quantization.zeroPoints);
}

#undef FOR_ALL_INT_TYPES

inline ArchFM &Set(ArchFM &fm, const TensorConnection *conn)
{
    if ( conn )
    {
        fm.type = conn->tensor->Type();
        fm.shape = conn->shape;
        fm.quantization = &conn->quantization;
    }
    return fm;
}

}  // namespace regor
