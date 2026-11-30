//
// SPDX-FileCopyrightText: Copyright 2025-2026 Arm Limited and/or its affiliates <open-source-office@arm.com>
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

#include "lstm.hpp"

#include "operation_util.hpp"
#include "quantization.hpp"
#include "tflite/tflite_scaling.hpp"

namespace regor
{

static constexpr double Q0_15_SCALE = 1.0 / (1 << 15);
static constexpr double Q3_12_SCALE = 1.0 / (1 << 12);
static constexpr int LSTM_WHILE_UNROLL_FACTOR = 20;

namespace
{

// Convert Quantization to EXPLICIT unit (zero points preserved)
Quantization ExplicitUnit(const Quantization &quant)
{
    assert(quant.type == QuantizationType::TFLITE);
    Quantization result = quant;
    result.type = QuantizationType::EXPLICIT;
    result.scales = {QuantizedScale::Unit()};
    return result;
}

// Convert Quantization with scales to EXPLICIT (zero points preserved)
Quantization ExplicitScale(const Quantization &quant, const QuantizedScale &scale, DataType type)
{
    Quantization result = quant;
    result.type = QuantizationType::EXPLICIT;
    result.scales = {scale};
    if ( result.quantMin.empty() && result.quantMax.empty() )
    {
        result.quantMin = {IntegerMin(type)};
        result.quantMax = {int64_t(IntegerMax(type))};
    }
    return result;
}

// Combine the source and weight scales into an explicit rescale to Q3.12.
Quantization MakeFcQuant(const Quantization &inputQuant, const Quantization &weightQuant, DataType biasType, DataType inputType)
{
    Quantization outputQuant;
    outputQuant.type = QuantizationType::TFLITE;
    outputQuant.scales = {Q3_12_SCALE};
    outputQuant.zeroPoints = {0};
    outputQuant.quantMin = {IntegerMin(DataType::Int16)};
    outputQuant.quantMax = {int64_t(IntegerMax(DataType::Int16))};

    auto quant = RescalePerChannelToExplicit(inputQuant, weightQuant, outputQuant, biasType, inputType, OpType::FullyConnected);
    if ( quant.scales.empty() )
    {
        quant.scales = {QuantizedScale::Unit()};
    }
    return quant;
}

std::shared_ptr<Tensor> CloneLoopTensor(const std::string &name, const TensorConnection &conn)
{
    auto tensor = conn.tensor->Clone();
    tensor->SetName(name);
    tensor->SetBuffer(nullptr);
    return std::shared_ptr<Tensor>(std::move(tensor));
}

}  // namespace

LSTM::LSTM(UniqueId sourceId, const Inputs &inputs, TensorConnection *ofmConn, OptimiserDatabase *db, Graph *graph,
    std::vector<std::unique_ptr<Graph>> &graphs, IArchitectureConstraints *constraints) :
        _sourceId(sourceId),
        _db(db), _graph(graph), _graphs(graphs), _constraints(constraints), _cellClip(inputs.cellClip),
        _isTimeMajor(inputs.isTimeMajor), _ifmConn(inputs.ifmConn), _ofmConn(ofmConn), _stateConn(inputs.stateConn),
        _cellStateConn(inputs.cellStateConn), _hiddenScaleConn(inputs.hiddenScaleConn), _weights(inputs.weights),
        _biases(inputs.biases)
{
    // Input dimensions
    const auto &ifmShape = _ifmConn->shape;
    _nFeature = ifmShape[-1];
    _nTime = ifmShape[_isTimeMajor ? 0 : 1];
    _nBatch = ifmShape[_isTimeMajor ? 1 : 0];

    // Compute the quantization parameters used to rescale the LSTM cell state before the final tanh activation.
    //
    // The int16 tanh kernel expects its input in Q0.15 format — real values in approximately [-1, 1] encoded as
    // [-32768, 32767]. The cell-state tensor, however, is quantized independently and may use a different scale (i.e. a
    // different real range). To make the cell state compatible with tanh, it must be rescaled into Q0.15.
    //
    // The effective pre-tanh shift is computed as (15 + cellStateScalePower) - 3 scaling used by the reference.
    // The 3 term comes from the LUT's required input scale of 1/(3*4096).
    // If this value is negative, it indicates a right shift is required and the sign is
    // flipped and compensated for with a multiplier.
    // If the value is non-negative, the left shift can be applied to the multiplier of 3.
    int cellStateScalePower = std::log2(_cellStateConn->quantization.scales[0].Dequantize());
    int leftShift = (15 + cellStateScalePower) - 3;
    int inputMultiplier = 0;
    if ( leftShift < 0 )
    {
        leftShift = -leftShift;
        inputMultiplier = 3;
    }
    else
    {
        inputMultiplier = 3 << leftShift;
        leftShift = 0;
    }

    _cellStateRescaleQuant = Quantization::Unit();
    _cellStateRescaleQuant.scales[0] = QuantizedScale(inputMultiplier, leftShift);
}

LSTM::LSTM(const LSTM &source, OptimiserDatabase *db, Graph *graph, TensorConnection *ifmConn,
    TensorConnection *ofmConn, TensorConnection *stateConn, TensorConnection *cellStateConn, bool isTimeMajor) :
        _sourceId(source._sourceId),
        _db(db), _graph(graph), _graphs(source._graphs), _constraints(source._constraints), _nFeature(source._nFeature),
        _nTime(source._nTime), _nBatch(source._nBatch), _cellClip(source._cellClip), _isTimeMajor(isTimeMajor), _ifmConn(ifmConn),
        _ofmConn(ofmConn), _stateConn(stateConn), _cellStateConn(cellStateConn), _hiddenScaleConn(source._hiddenScaleConn),
        _weights(source._weights), _biases(source._biases), _cellStateRescaleQuant(source._cellStateRescaleQuant)
{
}

void LSTM::RecordOptimisation(Operation *op)
{
    if ( _db )
    {
        _db->AddOptimised(_sourceId, op);
    }
}

Operation *LSTM::ConvertOp()
{
    return ConvertSteps(0);
}

Operation *LSTM::ConvertSteps(int startTime, std::pair<TensorConnection *, TensorConnection *> *finalStates)
{
    // Returning the final states is used by the time-major tail, which processes all batches together.
    assert(!finalStates || _isTimeMajor);
    Operation *returnOp = nullptr;
    int numBatches = _isTimeMajor ? 1 : _nBatch;
    for ( int batch = 0; batch < numBatches; batch++ )
    {
        TensorConnection *outputState = GetInitialState(TensorUsage::State, batch);
        TensorConnection *cellState = GetInitialState(MakeTensorUsage(TensorUsage::State, 1), batch);
        for ( int time = startTime; time < _nTime; time++ )
        {
            TensorConnection *feature = ExtractFeatureSlice(time, batch);
            assert(feature);
            std::tie(outputState, cellState) = Step(feature, outputState, cellState, time, batch);
            if ( startTime > 0 )
            {
                // Tail output copies may run after later steps. Give each state separate storage so those steps
                // cannot overwrite the values waiting to be copied into the output sequence.
                const auto suffix = fmt::format("_tail_b{}.t{}", batch, time);
                outputState->tensor->SetName(_stateConn->tensor->Name() + suffix);
                cellState->tensor->SetName(_cellStateConn->tensor->Name() + suffix);
            }
            returnOp = SetOutputWrite(outputState, time, batch);
        }
        if ( finalStates )
        {
            *finalStates = {outputState, cellState};
        }
    }

    return returnOp;
}

bool LSTM::NeedsConvertToWhile() const
{
    return _nTime >= LSTM_WHILE_UNROLL_FACTOR;
}

bool LSTM::CanConvertToWhile() const
{
    assert(_constraints);
    return _constraints->OperatorQuery(OpType::While).Any(QueryResult::Native) &&
           _constraints->OperatorQuery(OpType::Gather).Any(QueryResult::Native) &&
           _constraints->OperatorQuery(OpType::Scatter).Any(QueryResult::Native);
}

std::unique_ptr<Graph> LSTM::CreateWhileCondGraph(const std::string &namePrefix, int loopTimeSteps)
{
    const auto counterShape = Shape(1);
    const auto condName = namePrefix + "_cond";
    auto condGraph = std::make_unique<Graph>(GraphNotation::GraphIR);
    condGraph->SetName(condName);
    auto condCounter = std::make_shared<Tensor>(namePrefix + "_cond_counter", DataType::Int32, counterShape);
    condGraph->AddInput(condCounter);
    // The body always executes a fixed number of steps, leaving any remaining steps outside the loop.
    auto limit = CreateConstTensor(namePrefix + "_limit", int32_t(loopTimeSteps));
    auto *cond = CreateBinaryElementwise(OpType::Greater, limit, condCounter, Quantization::Unit(),
        Quantization::Unit(), Quantization::Unit(), DataType::Bool8);
    cond->Output(TensorUsage::OFM)->tensor->SetName(namePrefix + "_continue");
    condGraph->AddOutput(cond->Output(TensorUsage::OFM)->tensor);

    return condGraph;
}

std::unique_ptr<Graph> LSTM::CreateWhileBodyGraph(const std::string &namePrefix, TensorConnection *loopInputConn,
    TensorConnection *loopOutputConn, const Shape &timeMajorIfmShape, const Shape &timeMajorOfmShape)
{
    const auto counterShape = Shape(1);
    const auto *stateConn = _stateConn;
    const auto *cellStateConn = _cellStateConn;
    assert(stateConn && cellStateConn);
    const auto bodyName = namePrefix + "_body";
    auto bodyGraph = std::make_unique<Graph>(GraphNotation::GraphIR);
    bodyGraph->SetName(bodyName);
    auto bodyCounter = std::make_shared<Tensor>(namePrefix + "_body_counter", DataType::Int32, counterShape);
    auto bodyInput = std::make_shared<Tensor>(namePrefix + "_body_input", loopInputConn->tensor->Type(), timeMajorIfmShape);
    auto bodyOutput = std::make_shared<Tensor>(namePrefix + "_body_output", loopOutputConn->tensor->Type(), timeMajorOfmShape);
    auto bodyState = std::make_shared<Tensor>(namePrefix + "_body_state", stateConn->tensor->Type(), stateConn->shape);
    auto bodyCellState = std::make_shared<Tensor>(
        namePrefix + "_body_cell_state", cellStateConn->tensor->Type(), cellStateConn->shape);

    // Keep this order in sync with the WHILE op input/outputs below
    bodyGraph->AddInput(bodyCounter);
    bodyGraph->AddInput(bodyInput);
    bodyGraph->AddInput(bodyOutput);
    bodyGraph->AddInput(bodyState);
    bodyGraph->AddInput(bodyCellState);

    auto makeCopy =
        [&](const TensorConnection &source, const std::shared_ptr<Tensor> &destination, const Shape &destinationShape,
            const TensorSlice &sourceSlice = {}, const TensorSlice &destinationSlice = {})
    {
        auto op = std::make_shared<Operation>(OpType::MemoryCopy);
        // The source operation's explicit scale has already been applied when it produced the state.
        auto copyQuant = source.quantization;
        copyQuant.scales = {QuantizedScale::Unit()};
        op->ConnectInput(TensorUsage::IFM, source.tensor).Set(source.shape).Set(copyQuant).Set(sourceSlice);
        op->ConnectOutput(TensorUsage::OFM, destination).Set(destinationShape).Set(copyQuant).Set(destinationSlice).Set(RoundMode::NATURAL);
        return op->Output(TensorUsage::OFM);
    };

    // Advance by the count of statically lowered inner steps.
    auto *nextCounter = CreateAdd(bodyCounter, CreateConstTensor(namePrefix + "_increment", int32_t(LSTM_WHILE_UNROLL_FACTOR)),
        Quantization::Unit(), Quantization::Unit(), Quantization::Unit(), DataType::Int32, &counterShape, &counterShape);
    nextCounter->Output(TensorUsage::OFM)->tensor->SetName(namePrefix + "_next_counter");

    auto currentState = bodyState;
    auto currentCellState = bodyCellState;
    TensorConnection *nextStateConn = nullptr;
    TensorConnection *nextCellStateConn = nullptr;
    std::vector<TensorConnection> stepOutputs;
    TensorConnection stepState = *stateConn;
    TensorConnection stepCellState = *cellStateConn;
    LSTM stepLowering(*this, nullptr, bodyGraph.get(), _ifmConn, _ofmConn, &stepState, &stepCellState, true);

    // Each body execution performs LSTM_WHILE_UNROLL_FACTOR consecutive time steps. The
    // hidden/cell states produced by one inner step feed the next; only the
    // final state tensors are returned through the While carries.
    for ( int step = 0; step < LSTM_WHILE_UNROLL_FACTOR; ++step )
    {
        const auto suffix = fmt::format("_{}", step);
        std::shared_ptr<Tensor> timeIndex = bodyCounter;
        if ( step > 0 )
        {
            auto *stepIndex = CreateAdd(bodyCounter, CreateConstTensor(namePrefix + "_step_" + std::to_string(step), int32_t(step)),
                Quantization::Unit(), Quantization::Unit(), Quantization::Unit(), DataType::Int32, &counterShape, &counterShape);
            stepIndex->Output(TensorUsage::OFM)->tensor->SetName(namePrefix + "_time_index" + suffix);
            timeIndex = stepIndex->Output(TensorUsage::OFM)->tensor;
        }

        // One Gather index selects all batches' features at this timestep.
        const auto gatherSourceShape = Shape(1, 1, _nTime, _nBatch * _nFeature);
        const auto gatherIndexShape = Shape(1, 1, 1, 1);
        auto feature = std::make_shared<Tensor>(namePrefix + "_feature" + suffix, bodyInput->Type(), Shape(1, 1, 1, _nBatch * _nFeature));
        auto featureOp = std::make_shared<Operation>(OpType::Gather);
        const auto featureQuant = ExplicitUnit(loopInputConn->quantization);
        featureOp->ConnectInput(TensorUsage::IFM0, bodyInput).Set(gatherSourceShape).Set(featureQuant);
        featureOp->ConnectInput(TensorUsage::IFM1, timeIndex).Set(gatherIndexShape).Set(Quantization::Unit());
        featureOp->ConnectOutput(TensorUsage::OFM, feature)
            .Set(gatherIndexShape.WithDepth(_nBatch * _nFeature))
            .Set(featureQuant)
            .Set(RoundMode::DBL);
        auto featureConn = *featureOp->Output(TensorUsage::OFM);
        featureConn.shape = Shape(_nBatch, _nFeature);

        // Gather moves encoded bytes with unit scaling. The original input's
        // quantization is used when calculating the fully connected rescale factors.
        stepState.tensor = currentState;
        stepCellState.tensor = currentCellState;
        std::tie(nextStateConn, nextCellStateConn) = stepLowering.Step(&featureConn, &stepState, &stepCellState, step, 0);

        // Give each inner state a distinct identity while later steps consume it.
        nextStateConn->tensor->SetName(namePrefix + "_step_state" + suffix);
        nextCellStateConn->tensor->SetName(namePrefix + "_step_cell_state" + suffix);
        stepOutputs.push_back(*nextStateConn);

        currentState = nextStateConn->tensor;
        currentCellState = nextCellStateConn->tensor;
    }

    // Concatenate all step outputs from a single iteration into one tensor. Then copy the step outputs into the right
    // location into the original output tensor with SCATTER. A SCATTER is needed because the location of each step
    // output in the original output depends on the loop counter, i.e. not known at compile time.
    const int outputDepth = _nBatch * _ofmConn->shape[-1];
    const auto scatterValuesShape = Shape(1, 1, _nTime, outputDepth);
    const auto scatterIndexShape = Shape(1, 1, 1, LSTM_WHILE_UNROLL_FACTOR);
    const auto scatterUpdateShape = Shape(1, 1, LSTM_WHILE_UNROLL_FACTOR, outputDepth);
    // Each body execution writes consecutive time steps.
    std::vector<int32_t> offsets;
    for ( int step = 0; step < LSTM_WHILE_UNROLL_FACTOR; ++step )
        offsets.push_back(step);
    auto offsetTensor = CreateConstTensor(namePrefix + "_output_offsets", DataType::Int32,
        std::make_shared<Buffer>(std::move(offsets)), &scatterIndexShape);
    auto *indexOp = CreateAdd(bodyCounter, offsetTensor, Quantization::Unit(), Quantization::Unit(),
        Quantization::Unit(), DataType::Int32, &counterShape, &scatterIndexShape);
    auto scatterIndices = indexOp->Output(TensorUsage::OFM)->tensor;
    scatterIndices->SetName(namePrefix + "_output_indices");

    // Pack the hidden states in time order for one indexed DMA.
    auto scatterUpdates = std::make_shared<Tensor>(namePrefix + "_output_updates", bodyOutput->Type(), scatterUpdateShape);
    auto concatOp = std::make_shared<Operation>(OpType::Concat);
    concatOp->Attribute<axis_attr_t>()->axis = 2;
    const auto stepUpdateShape = Shape(1, 1, 1, outputDepth);
    // Packing step results moves their encoded values without applying the producing Mul's scale again.
    const auto outputCopyQuant = ExplicitUnit(loopOutputConn->quantization);
    for ( int step = 0; step < LSTM_WHILE_UNROLL_FACTOR; ++step )
    {
        concatOp->ConnectInput(MakeTensorUsage(TensorUsage::IFM, step), stepOutputs[step].tensor).Set(stepUpdateShape).Set(outputCopyQuant);
    }
    concatOp->ConnectOutput(TensorUsage::OFM, scatterUpdates).Set(scatterUpdateShape).Set(outputCopyQuant);

    auto scatterValues = std::make_shared<Tensor>(namePrefix + "_scatter_values", bodyOutput->Type(), timeMajorOfmShape);
    auto scatterOp = std::make_shared<Operation>(OpType::Scatter);
    // The WHILE output retains earlier iterations' writes, so copying the values_in/IFM0 input is unnecessary.
    scatterOp->Attribute<internal_scatter_attr_t>()->skip_values_copy = true;
    scatterOp->ConnectInput(TensorUsage::IFM0, scatterValues).Set(scatterValuesShape).Set(outputCopyQuant);
    scatterOp->ConnectInput(TensorUsage::IFM1, scatterIndices).Set(scatterIndexShape).Set(Quantization::Unit());
    scatterOp->ConnectInput(TensorUsage::IFM2, scatterUpdates).Set(scatterUpdateShape).Set(outputCopyQuant);
    scatterOp->ConnectOutput(TensorUsage::OFM, bodyOutput).Set(scatterValuesShape).Set(outputCopyQuant).Set(RoundMode::NATURAL);

    auto nextState = CloneLoopTensor(namePrefix + "_next_state", *nextStateConn);
    auto nextCellState = CloneLoopTensor(namePrefix + "_next_cell_state", *nextCellStateConn);
    makeCopy(*nextStateConn, nextState, stateConn->shape);
    makeCopy(*nextCellStateConn, nextCellState, cellStateConn->shape);

    // Returning both carried tensors themselves avoids copying either one back after each iteration.
    bodyGraph->AddOutput(nextCounter->Output(TensorUsage::OFM)->tensor);
    bodyGraph->AddOutput(bodyInput);   // Not copied after each iteration
    bodyGraph->AddOutput(bodyOutput);  // Not copied after each iteration
    bodyGraph->AddOutput(nextState);
    bodyGraph->AddOutput(nextCellState);

    return bodyGraph;
}

Operation *LSTM::ConvertToWhile()
{
    assert(CanConvertToWhile());

    // Lower an LSTM op into into a loop where the loop body evaluates one or more time steps, like the following pseudo
    // code. If the total number of LSTM time steps are not a multiple of stepsPerIteration, the remaining steps are
    // added after the loop.
    //
    // FOR (step = 0; step < totalSteps; step += stepsPerIteration)
    //   GATHER # gather LSTM input
    //   LSTM_STEP(step + 0)
    //   LSTM_STEP(step + 1) # if stepsPerIteration > 1
    //   LSTM_STEP(step + 2) # if stepsPerIteration > 2
    //   ...
    //   CONCAT # concat all step outputs
    //   SCATTER # scatter all step outputs to LSTM output
    // END FOR
    // ...
    // LSTM_STEP(totalSteps - 3) # if totalSteps % stepsPerIteration > 2
    // LSTM_STEP(totalSteps - 2) # if totalSteps % stepsPerIteration > 1
    // LSTM_STEP(totalSteps - 1) # if totalSteps % stepsPerIteration > 0
    //
    // A gather op is used before each iteration to read [step, step + stepsPerIteration -1]'s input from the LSTM input
    // tensor and a scatter op is similarily used after each iteration to write [step, step + stepsPerIteration - 1]'s
    // output to the LSTM output tensor.
    //
    // The loop condition is lowered to a new subgraph ("*_cond").
    // The loop body is lowered to a new subgraph ("*_body").

    const int loopTimeSteps = (_nTime / LSTM_WHILE_UNROLL_FACTOR) * LSTM_WHILE_UNROLL_FACTOR;

    const auto namePrefix = fmt::format("{}_lstm_{}", _ofmConn->tensor->Name(), _sourceId);
    const auto counterShape = Shape(1);
    const auto *stateConn = _stateConn;
    const auto *cellStateConn = _cellStateConn;
    assert(stateConn && cellStateConn);

    // While carries a time counter, an invariant time-major input sequence,
    // an accumulated output sequence, and the hidden/cell states. Gather
    // indexes the input and Scatter updates the output at each timestep.
    const auto timeMajorIfmShape = Shape(_nTime, _nBatch, _nFeature);
    const auto timeMajorOfmShape = Shape(_nTime, _nBatch, _ofmConn->shape[-1]);
    const bool hasTail = loopTimeSteps < _nTime;
    auto *loopInputConn = _ifmConn;
    auto *loopOutputConn = _ofmConn;
    if ( !_isTimeMajor )
    {
        // The loop always consumes the leading time dimension. Convert at the
        // boundary instead of making the body handle batch-major indexing.
        const auto batchTimePermutation = Shape(1, 0, 2);
        auto *inputTranspose = CreateTranspose(batchTimePermutation, _ifmConn->tensor, _ifmConn->shape, TensorUsage::IFM);
        inputTranspose->Input(TensorUsage::IFM)->Set(_ifmConn->quantization);
        inputTranspose->Output(TensorUsage::OFM)->Set(_ifmConn->quantization);
        loopInputConn = inputTranspose->Output(TensorUsage::OFM);
        RecordOptimisation(inputTranspose);

        auto *outputTranspose = CreateTranspose(batchTimePermutation, _ofmConn->tensor, _ofmConn->shape, TensorUsage::OFM);
        outputTranspose->Input(TensorUsage::IFM)->Set(_ofmConn->quantization);
        outputTranspose->Output(TensorUsage::OFM)->Set(_ofmConn->quantization);
        loopOutputConn = outputTranspose->Input(TensorUsage::IFM);
        RecordOptimisation(outputTranspose);
    }

    auto loopCounter = CreateConstTensor(namePrefix + "_counter", int32_t(0));
    // Every output timestep is written by the loop or the tail, so the initial contents are unused.
    auto loopOutput = std::make_shared<Tensor>(namePrefix + "_output_init", loopOutputConn->tensor->Type(), timeMajorOfmShape);
    auto loopState = stateConn->tensor;
    auto loopCellState = cellStateConn->tensor;

    auto loopCounterOut = std::make_shared<Tensor>(namePrefix + "_counter_out", DataType::Int32, counterShape);
    auto loopInputOut = std::make_shared<Tensor>(namePrefix + "_input_out", loopInputConn->tensor->Type(), timeMajorIfmShape);
    auto loopStateOut = CloneLoopTensor(namePrefix + "_state_out", *stateConn);
    auto loopCellStateOut = CloneLoopTensor(namePrefix + "_cell_state_out", *cellStateConn);

    auto condGraph = CreateWhileCondGraph(namePrefix, loopTimeSteps);
    auto bodyGraph = CreateWhileBodyGraph(namePrefix, loopInputConn, loopOutputConn, timeMajorIfmShape, timeMajorOfmShape);
    const auto condName = condGraph->Name();
    const auto bodyName = bodyGraph->Name();

    _graphs.push_back(std::move(condGraph));
    _graphs.push_back(std::move(bodyGraph));

    // Create the WHILE op
    auto whileOp = std::make_shared<Operation>(OpType::While);
    auto *whileAttr = whileOp->Attribute<while_attr_t>();
    whileAttr->cond_branch = condName;
    whileAttr->body_branch = bodyName;
    // These positions must match the body inputs and outputs above: counter,
    // input sequence, output sequence, hidden state, then cell state.
    whileOp->ConnectInput(MakeTensorUsage(TensorUsage::IFM, 0), loopCounter).Set(counterShape).Set(Quantization::Unit());
    whileOp->CopyInput(MakeTensorUsage(TensorUsage::IFM, 1), *loopInputConn);
    whileOp->ConnectInput(MakeTensorUsage(TensorUsage::IFM, 2), loopOutput).Set(timeMajorOfmShape).Set(loopOutputConn->quantization);
    whileOp->ConnectInput(MakeTensorUsage(TensorUsage::IFM, 3), loopState).Set(stateConn->shape).Set(stateConn->quantization);
    whileOp->ConnectInput(MakeTensorUsage(TensorUsage::IFM, 4), loopCellState)
        .Set(cellStateConn->shape)
        .Set(cellStateConn->quantization);
    whileOp->ConnectOutput(MakeTensorUsage(TensorUsage::OFM, 0), loopCounterOut).Set(counterShape).Set(Quantization::Unit());
    whileOp->ConnectOutput(MakeTensorUsage(TensorUsage::OFM, 1), loopInputOut).Set(timeMajorIfmShape).Set(loopInputConn->quantization);
    if ( hasTail )
    {
        auto accumulatedOutput = std::make_shared<Tensor>(namePrefix + "_output_accum", loopOutputConn->tensor->Type(), timeMajorOfmShape);
        whileOp->ConnectOutput(MakeTensorUsage(TensorUsage::OFM, 2), accumulatedOutput)
            .Set(timeMajorOfmShape)
            .Set(loopOutputConn->quantization);
    }
    else
    {
        whileOp->CopyOutput(MakeTensorUsage(TensorUsage::OFM, 2), *loopOutputConn);
    }
    whileOp->ConnectOutput(MakeTensorUsage(TensorUsage::OFM, 3), loopStateOut).Set(stateConn->shape).Set(stateConn->quantization);
    whileOp->ConnectOutput(MakeTensorUsage(TensorUsage::OFM, 4), loopCellStateOut)
        .Set(cellStateConn->shape)
        .Set(cellStateConn->quantization);

    RecordOptimisation(whileOp.get());
    Operation *returnOp = whileOp.get();
    auto finalStates = std::make_pair(
        whileOp->Output(MakeTensorUsage(TensorUsage::OFM, 3)), whileOp->Output(MakeTensorUsage(TensorUsage::OFM, 4)));
    if ( hasTail )
    {
        // Continue from the While's output states and write the remaining
        // timesteps into its time-major output before the boundary transpose.
        LSTM tailLowering(*this, _db, _graph, whileOp->Output(MakeTensorUsage(TensorUsage::OFM, 1)),
            whileOp->Output(MakeTensorUsage(TensorUsage::OFM, 2)), whileOp->Output(MakeTensorUsage(TensorUsage::OFM, 3)),
            whileOp->Output(MakeTensorUsage(TensorUsage::OFM, 4)), true);
        tailLowering.ConvertSteps(loopTimeSteps, &finalStates);

        // Keep the accumulated output separate from the graph output. The
        // control-flow fixup may insert a whole-tensor copy for a While graph
        // output, which would otherwise overwrite the trailing timesteps.
        auto outputCopy = std::make_shared<Operation>(OpType::MemoryCopy);
        outputCopy->CopyInput(TensorUsage::IFM, *whileOp->Output(MakeTensorUsage(TensorUsage::OFM, 2)));
        outputCopy->CopyOutput(TensorUsage::OFM, *loopOutputConn);
        outputCopy->Output(TensorUsage::OFM)->Set(RoundMode::NATURAL);
        RecordOptimisation(outputCopy.get());
        returnOp = outputCopy.get();
    }

    // Control-flow fixup copies persistent inputs into temporary storage. Write the final states back explicitly,
    // retaining the original variable names so MapPersistent assigns the writes to the original storage.
    auto writeState = [&](const TensorConnection &source, const TensorConnection &destination)
    {
        std::shared_ptr<Tensor> state = destination.tensor->Clone();
        auto copy = std::make_shared<Operation>(OpType::MemoryCopy);
        const auto copyQuant = ExplicitUnit(destination.quantization);
        copy->ConnectInput(TensorUsage::IFM, source.tensor).Set(source.shape).Set(copyQuant);
        copy->ConnectOutput(TensorUsage::OFM, state).Set(destination.shape).Set(copyQuant).Set(RoundMode::NATURAL);
        _graph->AddPersistent(state);
        _graph->AddOutput(state);
        RecordOptimisation(copy.get());
    };
    writeState(*finalStates.first, *stateConn);
    writeState(*finalStates.second, *cellStateConn);
    return returnOp;
}

// Extract time and batch slice of the input tensor.
TensorConnection *LSTM::ExtractFeatureSlice(int time, int batch)
{
    std::shared_ptr<Tensor> featureTensor = _ifmConn->tensor->Clone();
    featureTensor->SetName(fmt::format("{0}_feauture_b{1}.t{2}", featureTensor->Name(), batch, time));
    featureTensor->SetStorageShape({(_isTimeMajor ? _nBatch : 1), _nFeature});
    auto op = std::make_shared<Operation>(OpType::Slice);

    auto readShape = featureTensor->StorageShape();
    auto readOffset = _isTimeMajor ? Shape(time, 0, 0) : Shape(batch, time, 0);
    auto *attr = op->Attribute<slice_attr_t>();
    attr->size = readShape;
    attr->begin = readOffset;

    op->CopyInput(TensorUsage::IFM, *_ifmConn);
    op->Input(TensorUsage::IFM)->Set(ExplicitUnit(_ifmConn->quantization));
    op->ConnectOutput(TensorUsage::OFM, featureTensor).Set(ExplicitUnit(_ifmConn->quantization));
    RecordOptimisation(op.get());
    return op->Output(TensorUsage::OFM);
}

// Get state tensor for provided state type and batch
TensorConnection *LSTM::GetInitialState(TensorUsage stateUsage, int batch)
{
    TensorConnection *stateConn = stateUsage == TensorUsage::State ? _stateConn : _cellStateConn;
    if ( _isTimeMajor )
    {
        // For time major, return the state tensor directly since all
        // batches are calculated in the same step.
        return stateConn;
    }
    else
    {
        // For batch major, return one batch slice of the state tensor.
        // The tensor has to be cloned in order to resolve graph dependencies correctly but
        // the clone will share the underlying buffer with the original state tensor which
        // ensure they are allocated to the same address.
        std::shared_ptr<Tensor> newStateTensor = stateConn->tensor->Clone();

        // Set read/write shape to be one batch and read/write offset to the current batch.
        TensorSlice slice({0, 0, batch, 0}, {1, 1, 1, stateConn->shape[-1]});
        const auto stateQuant = ExplicitUnit(stateConn->quantization);

        auto op = std::make_shared<Operation>(OpType::MemoryCopy);
        op->ConnectInput(TensorUsage::IFM, stateConn->tensor).Set(slice).Set(stateQuant);
        op->ConnectOutput(TensorUsage::OFM, newStateTensor).Set(slice).Set(stateQuant);

        // Mark the cloned tensor as persistent to require linear format and avoid fusing with
        // other tensors.
        _graph->AddPersistent(newStateTensor);
        RecordOptimisation(op.get());
        return op->Output(TensorUsage::OFM);
    }
}

// Setup the correct read shape and offset for reading from a state tensor.
void LSTM::SetStateRead(Operation *op, int batch)
{
    if ( !_isTimeMajor && _nBatch > 1 )
    {
        Shape cellStateShape = _cellStateConn->shape;
        const Shape ifmShape = op->Input(TensorUsage::IFM)->shape;
        op->Input(TensorUsage::IFM)->Set(cellStateShape).Set({{0, 0, batch, 0}, {1, 1, 1, ifmShape[-1]}});
    }
}

// Write the state for the provided batch by pointing the operations ofm to the state tensor.
void LSTM::SetStateWrite(Operation *op, TensorUsage stateUsage, int batch)
{
    TensorConnection *stateConn = stateUsage == TensorUsage::State ? _stateConn : _cellStateConn;

    auto ofmConn = op->Output(TensorUsage::OFM);
    auto ofmShape = Shape::PadAxes(ofmConn->shape, 4, 1);
    const auto &ofmQuant = ofmConn->quantization;

    std::shared_ptr<Tensor> newStateTensor = stateConn->tensor->Clone();
    op->ConnectOutput(TensorUsage::OFM, newStateTensor).Set(stateConn->shape).Set(ofmQuant);

    if ( !_isTimeMajor && _nBatch > 1 )
    {
        auto writeOffset = Shape(0, 0, batch, 0);
        ofmConn->Set({writeOffset, ofmShape});
    }

    // Mark the cloned tensor as persistent to require linear format and avoid fusing with
    // other tensors.
    _graph->AddPersistent(newStateTensor);
}

// Copy the output state to the time/batch slice of the final output.
Operation *LSTM::SetOutputWrite(TensorConnection *stateConn, int time, int batch)
{
    auto concatOp = std::make_shared<Operation>(OpType::MemoryCopy);

    const auto outputQuant = ExplicitUnit(_ofmConn->quantization);
    auto concatIfmConn = &concatOp->ConnectInput(TensorUsage::IFM, stateConn->tensor).Set(stateConn->shape).Set(outputQuant);

    if ( !_isTimeMajor && _nBatch > 1 )
    {
        Shape readOffset(0, 0, batch, 0);
        Shape readSize(1, 1, 1, stateConn->shape[-1]);
        concatIfmConn->Set({readOffset, readSize});
    }

    Shape writeOffset = _isTimeMajor ? Shape(0, time, 0, 0) : Shape(0, batch, time, 0);
    Shape writeShape = _isTimeMajor ? Shape(1, 1, stateConn->shape[-2], stateConn->shape[-1]) : Shape(1, 1, 1, stateConn->shape[-1]);
    concatOp->ConnectOutput(TensorUsage::OFM, _ofmConn->tensor)
        .Set(_ofmConn->shape)
        .Set(outputQuant)
        .Set({writeOffset, writeShape})
        .Set(RoundMode::NATURAL);

    RecordOptimisation(concatOp.get());
    return concatOp.get();
}

// LSTM activations are int16. Attach the fixed LUT only when required by the target; otherwise use native activation.
void LSTM::AttachActivationLUT(Operation *op) const
{
    assert(_constraints);
    assert(op->Type() == OpType::Sigmoid || op->Type() == OpType::Tanh);
    assert(op->IFM(0)->Type() == DataType::Int16 && op->OFM()->Type() == DataType::Int16);

    ArchOperatorQuery query;
    Set(query.ifm[0], op->Input(TensorUsage::IFM));
    Set(query.ofm, op->Output(TensorUsage::OFM));
    ArchRequirements req;
    const auto result = _constraints->OperatorQuery(op->Type(), &query, &req);
    assert(result.Any(QueryResult::Native));
    if ( result.Any(QueryResult::HasRequirements) && req.req.Any(ArchRequirement::OpSubstitution) && req.substitution == OpType::LUT )
    {
        AttachTanhSigmoidLUT16(op);
    }
}

// Generate a gate for the provided input and weights
// Activation( Add( FullyConnected(input feature), FullyConnected(output state) ) )
TensorConnection *LSTM::CalculateGate(const std::string &name, TensorConnection *featureConn, TensorConnection *stateConn,
    TensorConnection *inputWeightConn, TensorConnection *inputBiasConn, TensorConnection *recurrentWeightConn, OpType activationType, int batch)
{
    // FullyConnected combines the source feature/state and weight scales into
    // an explicit output rescale. Keep source scales out of the GraphIR inputs.
    const auto &inputQuant = _ifmConn->quantization;
    const auto &stateQuant = _stateConn->quantization;
    const auto featureFcQuant = MakeFcQuant(
        inputQuant, inputWeightConn->quantization, inputBiasConn->tensor->Type(), featureConn->tensor->Type());
    const auto recurrentFcQuant = MakeFcQuant(stateQuant, recurrentWeightConn->quantization,
        stateConn->tensor->Type() == DataType::Int16 ? DataType::Int64 : DataType::Int32, stateConn->tensor->Type());

    auto biasQuant = inputBiasConn->quantization;
    biasQuant.type = QuantizationType::EXPLICIT;
    Operation *inputFC = CreateFullyConnected(fmt::format("{0}_feature_fc", name), featureConn->tensor,
        inputWeightConn->tensor, ExplicitUnit(inputQuant), ExplicitUnit(inputWeightConn->quantization), featureFcQuant,
        featureConn->SliceShape(), DataType::Int16, inputBiasConn->tensor, biasQuant);
    TensorConnection *inputFCOfmConn = inputFC->Output(TensorUsage::OFM);

    Operation *recurrentFC = CreateFullyConnected(fmt::format("{0}_recurrent_fc", name), stateConn->tensor,
        recurrentWeightConn->tensor, ExplicitUnit(stateQuant), ExplicitUnit(recurrentWeightConn->quantization),
        recurrentFcQuant, stateConn->SliceShape(), DataType::Int16);
    SetStateRead(recurrentFC, batch);
    TensorConnection *recurrentFCOfmConn = recurrentFC->Output(TensorUsage::OFM);

    double inputRescale = 0;
    double recurrentRescale = 0;
    QuantizedScale outputRescale;
    ElementwiseAddSubScale(Q3_12_SCALE, Q3_12_SCALE, 1.0 / 0x3000, 16, inputRescale, recurrentRescale, outputRescale);
    Quantization addQuant;
    addQuant.zeroPoints = {0};
    Operation *add = CreateAdd(inputFCOfmConn->tensor, recurrentFCOfmConn->tensor,
        ExplicitScale(addQuant, QuantizedScale(inputRescale), DataType::Int16),
        ExplicitScale(addQuant, QuantizedScale(recurrentRescale), DataType::Int16),
        ExplicitScale(addQuant, outputRescale, DataType::Int16));
    add->Attribute<double_round_shift_attr_t>()->shift = 15;

    auto activation = std::make_shared<Operation>(activationType);
    auto addOfmTensor = add->Output(TensorUsage::OFM)->tensor;

    activation->ConnectInput(TensorUsage::IFM, addOfmTensor).Set(Quantization::Unit());
    activation->ConnectOutput(TensorUsage::OFM, addOfmTensor->Clone()).Set(Quantization::Unit());
    AttachActivationLUT(activation.get());

    auto returnConn = activation->Output(TensorUsage::OFM);
    if ( activationType == OpType::Sigmoid )
    {
        // For Sigmoid we need to set the activation min/max values to match the possible range
        // in the reference. The values below are the quantized min/max values that the reference
        // can achive for the LUT based Sigmoid/Logistic. (The NPU does however have a larger range
        // due to intermediate higher precision.)
        auto clamp = std::make_shared<Operation>(OpType::Clamp);
        auto *attr = clamp->Attribute<clamp_attr_t>();

        // Create clamp quantization
        Quantization clampQuant;
        clampQuant.type = QuantizationType::EXPLICIT;
        clampQuant.scales = {1.0f};
        clampQuant.zeroPoints = {0};

        attr->max = Quantize(32757.0f, clampQuant);
        attr->min = Quantize(11.0f, clampQuant);

        clamp->CopyInput(TensorUsage::IFM, *returnConn);
        auto clampOfm = std::make_shared<Tensor>(
            returnConn->tensor->Name() + "/Clamp", returnConn->tensor->Type(), returnConn->tensor->StorageShape());
        clamp->ConnectOutput(TensorUsage::OFM, clampOfm).Set(returnConn->quantization);

        RecordOptimisation(clamp.get());
        returnConn = clamp->Output(TensorUsage::OFM);
    }

    RecordOptimisation(inputFC);
    RecordOptimisation(recurrentFC);
    RecordOptimisation(add);
    RecordOptimisation(activation.get());
    return returnConn;
}

// Calculate and update the cell state from the provided gates
// Clip( Add( Mul( cell state, forget gate ), Mul( cell gate, input gate ) ) )
TensorConnection *LSTM::CalculateCellState(TensorConnection *cellStateConn, TensorConnection *inputGateConn,
    TensorConnection *forgetGateConn, TensorConnection *cellGateConn, int time, int batch)
{
    const Quantization &cellStateQuant = _cellStateConn->quantization;
    double cellStateScale = cellStateQuant.scales[0].Dequantize();
    // Calculate explicit scales based on the cell state quantization
    const auto mulCFQuant = ExplicitScale(cellStateQuant,
        ElementwiseMulScale(cellStateScale, Q0_15_SCALE, cellStateScale), cellStateConn->tensor->Type());
    // Create Mul(cell_state, forget_gate)
    Operation *mulCF = CreateMul(cellStateConn->tensor, forgetGateConn->tensor, ExplicitUnit(cellStateQuant),
        Quantization::Unit(), mulCFQuant, DataType::None, &forgetGateConn->shape, &forgetGateConn->shape);
    SetStateRead(mulCF, batch);

    // Calculate explicit scales based on the cell state quantization
    const auto mulCIQuant = ExplicitScale(
        cellStateQuant, ElementwiseMulScale(Q0_15_SCALE, Q0_15_SCALE, cellStateScale), cellStateConn->tensor->Type());
    // Create Mul(cell_gate, input_gate)
    Operation *mulCI = CreateMul(cellGateConn->tensor, inputGateConn->tensor, Quantization::Unit(), Quantization::Unit(), mulCIQuant);

    // Create Add with cell state quantization
    double mulCFRescale = 0;
    double mulCIRescale = 0;
    QuantizedScale addRescale;
    ElementwiseAddSubScale(cellStateScale, cellStateScale, cellStateScale, 16, mulCFRescale, mulCIRescale, addRescale);
    Operation *add = CreateAdd(mulCF->Output(TensorUsage::OFM)->tensor, mulCI->Output(TensorUsage::OFM)->tensor,
        ExplicitScale(cellStateQuant, QuantizedScale(mulCFRescale), cellStateConn->tensor->Type()),
        ExplicitScale(cellStateQuant, QuantizedScale(mulCIRescale), cellStateConn->tensor->Type()),
        ExplicitScale(cellStateQuant, addRescale, cellStateConn->tensor->Type()));
    add->Attribute<double_round_shift_attr_t>()->shift = 15;
    RecordOptimisation(mulCF);
    RecordOptimisation(mulCI);
    RecordOptimisation(add);

    TensorConnection *returnConn = add->Output(TensorUsage::OFM);
    if ( _cellClip != 0 )
    {
        // If the cell clip attribute is non-zero the output needs to be clamped.
        auto clamp = std::make_shared<Operation>(OpType::Clamp);
        auto *attr = clamp->Attribute<clamp_attr_t>();
        // Quantized clip range is [-cellClip, +cellClip]. If cellClip exceeds int16, it is clamped to INT16_MAX, i.e.
        // 32767, which gives a lower bound of -32767.
        attr->max = Quantize(float(_cellClip), cellStateQuant);
        attr->min = std::max(int64_t(-32767), Quantize(float(-_cellClip), cellStateQuant));

        clamp->CopyInput(TensorUsage::IFM, *returnConn);
        clamp->Input(TensorUsage::IFM)->Set(ExplicitUnit(cellStateQuant));
        auto clampOfm = std::make_shared<Tensor>(
            returnConn->tensor->Name() + "/Clamp", returnConn->tensor->Type(), returnConn->tensor->StorageShape());
        clamp->ConnectOutput(TensorUsage::OFM, clampOfm).Set(ExplicitUnit(cellStateQuant));
        // The Add writes to an intermediate tensor. The Clamp writes the clamped result to the cell state.
        SetStateWrite(clamp.get(), MakeTensorUsage(TensorUsage::State, 1), batch);

        RecordOptimisation(clamp.get());
        returnConn = clamp->Output(TensorUsage::OFM);
    }
    else
    {
        // Without clipping, the Add writes directly to the cell state.
        SetStateWrite(add, MakeTensorUsage(TensorUsage::State, 1), batch);
    }

    return returnConn;
}

// Calculate and update the output state from the provided gate output
// Mul( Tanh(cell state), output gate )
TensorConnection *LSTM::CalculateOutputState(TensorConnection *outputGateConn, TensorConnection *cellStateConn, int time, int batch)
{
    // Create tanh(cell state)
    auto tanh = std::make_shared<Operation>(OpType::Tanh);
    tanh->ConnectInput(TensorUsage::IFM, cellStateConn->tensor)
        .Set(cellStateConn->SliceShape())
        .Set(ExplicitUnit(_cellStateConn->quantization));

    // Tanh reads from the cell state. This may set an ifm slice which the ofm shape needs to honour.
    SetStateRead(tanh.get(), batch);
    auto tanhIfmConn = tanh->Input(TensorUsage::IFM);
    Shape tanhOfmShape = tanhIfmConn->SliceShape();
    // Create a new tensor for ofm instead of cloning, this ensures that the tanh output will not
    // overwrite the cell state.
    auto ofmName = fmt::format("{0}_tanh_b{1}.t{2}", cellStateConn->tensor->Name(), batch, time);
    auto tanhOfm = std::make_shared<Tensor>(ofmName, cellStateConn->tensor->Type(), tanhOfmShape);
    // Ofm scaling occurs before activation function in hardware so the this effectively scales the input to Tanh
    // rather than the output - which is always Q0.15 format.
    tanh->ConnectOutput(TensorUsage::OFM, tanhOfm).Set(_cellStateRescaleQuant);
    AttachActivationLUT(tanh.get());

    // Create Mul( Tanh, output gate )
    // Ofm quantization is based on the hidden scale.
    double hiddenScale = _hiddenScaleConn->quantization.scales[0].Dequantize();
    auto mulQuant = ExplicitScale(
        _ofmConn->quantization, ElementwiseMulScale(Q0_15_SCALE, Q0_15_SCALE, hiddenScale), _ofmConn->tensor->Type());
    Operation *mul = CreateMul(tanhOfm, outputGateConn->tensor, Quantization::Unit(), Quantization::Unit(), mulQuant,
        _ifmConn->tensor->Type());

    // Save new output state
    SetStateWrite(mul, TensorUsage::State, batch);

    RecordOptimisation(tanh.get());
    RecordOptimisation(mul);
    return mul->Output(TensorUsage::OFM);
}


// Generate one step of the LSTM for the provided feature, batch and time
std::pair<TensorConnection *, TensorConnection *> LSTM::Step(TensorConnection *featureConn,
    TensorConnection *outputStateConn, TensorConnection *cellStateConn, int time, int batch)
{
    assert(outputStateConn && cellStateConn);
    auto suffix = fmt::format("b{0}.t{1}", batch, time);

    auto inputToInputWeightConn = _weights[0];
    auto recurrentToInputWeightConn = _weights[4];
    auto inputBiasConn = _biases[0];
    TensorConnection *inputGate = CalculateGate(fmt::format("input_gate_{0}", suffix), featureConn, outputStateConn,
        inputToInputWeightConn, inputBiasConn, recurrentToInputWeightConn, OpType::Sigmoid, batch);

    auto inputToForgetWeightConn = _weights[1];
    auto recurrentToForgetWeightConn = _weights[5];
    auto forgetBiasConn = _biases[1];
    TensorConnection *forgetGate = CalculateGate(fmt::format("forget_gate_{0}", suffix), featureConn, outputStateConn,
        inputToForgetWeightConn, forgetBiasConn, recurrentToForgetWeightConn, OpType::Sigmoid, batch);

    auto inputToCellWeightConn = _weights[2];
    auto recurrentToCellWeightConn = _weights[6];
    auto cellBiasConn = _biases[2];
    TensorConnection *cellGate = CalculateGate(fmt::format("cell_gate_{0}", suffix), featureConn, outputStateConn,
        inputToCellWeightConn, cellBiasConn, recurrentToCellWeightConn, OpType::Tanh, batch);

    // Calculate and update cell state
    cellStateConn = CalculateCellState(cellStateConn, inputGate, forgetGate, cellGate, time, batch);

    auto inputToOutputWeightConn = _weights[3];
    auto recurrentToOutputWeightConn = _weights[7];
    auto outputBiasConn = _biases[3];
    TensorConnection *outputGate = CalculateGate(fmt::format("output_gate_{0}", suffix), featureConn, outputStateConn,
        inputToOutputWeightConn, outputBiasConn, recurrentToOutputWeightConn, OpType::Sigmoid, batch);

    // Calculate and update ouput state
    assert(cellStateConn);
    outputStateConn = CalculateOutputState(outputGate, cellStateConn, time, batch);

    return {outputStateConn, cellStateConn};
}

}  // namespace regor
