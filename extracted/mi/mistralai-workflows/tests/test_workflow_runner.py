import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Self

import pytest
from mistralai.extra.workflows.encoding.config import PayloadEncryptionConfig, PayloadEncryptionMode
from temporalio.api.common.v1 import Payload
from temporalio.converter import (
    ActivitySerializationContext,
    CompositePayloadConverter,
    DataConverter,
    DefaultFailureConverter,
    JSONPlainPayloadConverter,
    NexusSerializationContext,
    PayloadCodec,
    PayloadConverter,
    SerializationContext,
    WithSerializationContext,
)
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Replayer, WorkflowInstance
from temporalio.worker.workflow_sandbox import SandboxedWorkflowRunner

from mistralai.workflows import prepare_workflows
from mistralai.workflows.core.sandbox import (
    _ContextFreeSandboxedWorkflowRunner,
    _ContextFreeWorkflowInstance,
    get_workflow_runner,
)
from mistralai.workflows.core.temporal.payload_codec import MistralWorkflowsPayloadCodec
from mistralai.workflows.core.temporal.payload_converter import MistralWorkflowsPayloadConverter
from mistralai.workflows.core.utils.contextvars import unwrap_contextual_result

from .fixtures_workflow_runner import GreetWorkflow, greet
from .utils import create_test_worker


class ContextRecordingCodec(PayloadCodec, WithSerializationContext):
    def __init__(self, seen: list[SerializationContext | None], context: SerializationContext | None = None) -> None:
        self.seen = seen
        self.context = context

    def with_context(self, context: SerializationContext) -> Self:
        return type(self)(self.seen, context)

    async def encode(self, payloads: Sequence[Payload]) -> list[Payload]:
        self.seen.append(self.context)
        return list(payloads)

    async def decode(self, payloads: Sequence[Payload]) -> list[Payload]:
        self.seen.append(self.context)
        return list(payloads)


class NexusOnlyCodec(ContextRecordingCodec):
    def __init__(self, context: SerializationContext | None = None) -> None:
        super().__init__([], context)

    def with_context(self, context: SerializationContext) -> Self:
        return type(self)(context) if isinstance(context, NexusSerializationContext) else self


class WorkflowIdKeyedCodec(ContextRecordingCodec):
    def __init__(self, context: SerializationContext | None = None) -> None:
        super().__init__([], context)

    def with_context(self, context: SerializationContext) -> Self:
        return type(self)(context) if getattr(context, "workflow_id", None) else self


class ContextAwareJSONConverter(JSONPlainPayloadConverter, WithSerializationContext):
    def with_context(self, context: SerializationContext) -> Self:
        return type(self)()


class ContextAwarePayloadConverter(CompositePayloadConverter):
    def __init__(self) -> None:
        super().__init__(ContextAwareJSONConverter())


class CompositeWithOwnContext(CompositePayloadConverter):
    def __init__(self) -> None:
        super().__init__(JSONPlainPayloadConverter())

    def with_context(self, context: SerializationContext) -> Self:
        return type(self)()


@dataclass(frozen=True)
class DataConverterWithOwnContext(DataConverter):
    def with_context(self, context: SerializationContext) -> Self:
        return dataclasses.replace(self)


@dataclass(frozen=True)
class DataConverterInstallingItsOwnConverter(DataConverter):
    def _new_payload_converter(self) -> PayloadConverter:
        return ContextAwarePayloadConverter()


class ContextAwareFailureConverter(DefaultFailureConverter, WithSerializationContext):
    def with_context(self, context: SerializationContext) -> Self:
        return type(self)()


def _encrypting_codec() -> MistralWorkflowsPayloadCodec:
    return MistralWorkflowsPayloadCodec(
        None, PayloadEncryptionConfig(mode=PayloadEncryptionMode.FULL, main_key="00" * 16)
    )


class TestRunnerChoice:
    @pytest.mark.parametrize(
        "codec",
        [None, _encrypting_codec()],
        ids=["no-codec", "encrypting-codec"],
    )
    def test_sdk_converter_skips_context_lookups(self, codec: PayloadCodec | None) -> None:
        data_converter = DataConverter(payload_converter_class=MistralWorkflowsPayloadConverter, payload_codec=codec)

        assert isinstance(get_workflow_runner(data_converter), _ContextFreeSandboxedWorkflowRunner)

    @pytest.mark.parametrize(
        "data_converter",
        [
            DataConverter(
                payload_converter_class=MistralWorkflowsPayloadConverter, payload_codec=ContextRecordingCodec([])
            ),
            DataConverter(payload_converter_class=MistralWorkflowsPayloadConverter, payload_codec=NexusOnlyCodec()),
            DataConverter(
                payload_converter_class=MistralWorkflowsPayloadConverter, payload_codec=WorkflowIdKeyedCodec()
            ),
            DataConverter(payload_converter_class=ContextAwarePayloadConverter),
            DataConverter(payload_converter_class=CompositeWithOwnContext),
            DataConverterWithOwnContext(payload_converter_class=MistralWorkflowsPayloadConverter),
            DataConverterInstallingItsOwnConverter(payload_converter_class=MistralWorkflowsPayloadConverter),
            DataConverter(
                payload_converter_class=MistralWorkflowsPayloadConverter,
                failure_converter_class=ContextAwareFailureConverter,
            ),
        ],
        ids=[
            "recording-codec",
            "nexus-only-codec",
            "workflow-id-keyed-codec",
            "payload-converter",
            "composite-with-own-context",
            "data-converter-with-own-context",
            "data-converter-installing-its-own-converter",
            "failure-converter",
        ],
    )
    def test_context_aware_component_keeps_the_sandbox_lookups(self, data_converter: DataConverter) -> None:
        assert type(get_workflow_runner(data_converter)) is SandboxedWorkflowRunner

    def test_instance_wrapper_forwards_every_instance_method(self) -> None:
        methods = {name for name in dir(WorkflowInstance) if not name.startswith("_")}

        assert methods <= set(vars(_ContextFreeWorkflowInstance))


class TestRunnerInWorkflows:
    @pytest.mark.asyncio
    async def test_context_aware_codec_still_sees_activity_contexts(self) -> None:
        seen: list[SerializationContext | None] = []
        data_converter = DataConverter(
            payload_converter_class=MistralWorkflowsPayloadConverter, payload_codec=ContextRecordingCodec(seen)
        )
        async with await WorkflowEnvironment.start_time_skipping(data_converter=data_converter) as env:
            async with create_test_worker(env, workflows=[GreetWorkflow], activities=[greet]):
                result = await env.client.execute_workflow(
                    "workflow_runner_test", "ada", id="runner-context-aware", task_queue="test-task-queue"
                )

        assert unwrap_contextual_result(result)[1] == {"result": "hello ada"}
        assert None not in seen
        assert any(isinstance(context, ActivitySerializationContext) for context in seen)

    @pytest.mark.asyncio
    async def test_encrypted_run_replays_on_both_runners(self) -> None:
        data_converter = DataConverter(
            payload_converter_class=MistralWorkflowsPayloadConverter, payload_codec=_encrypting_codec()
        )
        async with await WorkflowEnvironment.start_time_skipping(data_converter=data_converter) as env:
            async with create_test_worker(env, workflows=[GreetWorkflow], activities=[greet]):
                handle = await env.client.start_workflow(
                    "workflow_runner_test", "ada", id="runner-encrypted", task_queue="test-task-queue"
                )
                result: Any = await handle.result()
                history = await handle.fetch_history()

        assert unwrap_contextual_result(result)[1] == {"result": "hello ada"}
        context_free = get_workflow_runner(data_converter)
        assert isinstance(context_free, _ContextFreeSandboxedWorkflowRunner)
        with prepare_workflows([GreetWorkflow], replay_only=True) as prepared:
            for runner in [context_free, SandboxedWorkflowRunner(restrictions=context_free.restrictions)]:
                replayer = Replayer(workflows=prepared, data_converter=data_converter, workflow_runner=runner)
                await replayer.replay_workflow(history)
