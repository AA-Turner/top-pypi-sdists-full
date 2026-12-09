import asyncio
from typing import Any, Iterable

from mistralai.extra.workflows import WorkflowEncodingConfig
from mistralai.extra.workflows.encoding.payload_compressor import build_compressor
from mistralai.extra.workflows.encoding.payload_encoder import PayloadEncoder
from pydantic_core import from_json, to_json
from temporalio.api.common.v1 import Payload
from temporalio.converter import PayloadCodec

from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core.config.config import (
    PayloadCompressionConfig,
    PayloadEncryptionConfig,
    PayloadOffloadingConfig,
)
from mistralai.workflows.core.encoding import (
    CUSTOM_ENCODING_FORMAT,
    build_info_from_payload_metadata,
    build_temporal_payload_metadata,
    is_custom_encoding_format,
    parse_encoding_options,
    serialize_encoding_options,
)
from mistralai.workflows.models import (
    EncodedPayloadOptions,
    PayloadMetadataKeys,
    PayloadWithContext,
    WorkflowContext,
)

logger = get_logger(__name__)


class MistralWorkflowsPayloadCodec(PayloadCodec):
    """Temporal codec for workers.
    It will encode/decode every payload sent and received to the temporal server.
    (workers [MistralWorkflowsPayloadCodec] <-> temporal server)
    """

    BINARY_ENCRYPTED_ENCODING = b"binary/encrypted"

    def __init__(
        self,
        payload_offloading_config: PayloadOffloadingConfig | None,
        payload_encryption_config: PayloadEncryptionConfig | None,
        payload_compression_config: PayloadCompressionConfig | None = None,
    ) -> None:
        self.payload_encoder = PayloadEncoder(
            encoding_config=WorkflowEncodingConfig(
                payload_offloading=payload_offloading_config,
                payload_encryption=payload_encryption_config,
            ),
        )
        if payload_compression_config is not None:
            self.payload_encoder.compression_config = payload_compression_config
            self.payload_encoder.compressor = build_compressor(payload_compression_config)

    async def _encode(self, payload: Payload) -> Payload:
        if payload.metadata.get(PayloadMetadataKeys.IS_UNENCODED_MEMO):
            return payload
        encoding_bytes = payload.metadata.get(PayloadMetadataKeys.ENCODING, b"")
        is_custom_encoded = is_custom_encoding_format(encoding_bytes)

        metadata = dict(payload.metadata)
        data: bytes
        context: WorkflowContext | None = None

        # Everything coming from activities/signals/queries/updates should be encoded with the custom format.
        # We still handle other payload for backward compatibility and to ensure that every data going through the codec
        # will be encrypted properly if needed whatever the format.

        if is_custom_encoded:
            payload_with_context = PayloadWithContext.model_validate_json(payload.data)
            data = payload_with_context.payload
            context = payload_with_context.context
            if payload_with_context.carried_state:
                # The context travels in plain metadata, so the carried state goes with the payload, encoded. Both
                # stay JSON objects so that partial encryption still finds their encrypted fields.
                data = to_json({"payload": from_json(data), "carried_state": payload_with_context.carried_state})
        else:
            data = payload.data

        encoded_data, encoding_options = await self.payload_encoder.encode_payload_content(data, context)
        if is_custom_encoded:
            assert context, "[TemporalCodec] context is required for custom encoding format"  # Just to please mypy
            metadata = build_temporal_payload_metadata(context, encoding_options, payload_with_context.empty)
            if payload_with_context.carried_state:
                metadata[PayloadMetadataKeys.HAS_CARRIED_STATE] = b"true"
        elif encoding_options:
            # The encoder may compress or partially encrypt these payloads too, so the applied
            # transforms must be recorded for decode. The binary/encrypted marker is kept as-is
            # for readers that predate the encoding_options key.
            metadata[PayloadMetadataKeys.ENCODING_OPTIONS] = serialize_encoding_options(encoding_options)
            if EncodedPayloadOptions.ENCRYPTED in encoding_options:
                metadata[PayloadMetadataKeys.ENCODING_ORIGINAL] = metadata.get(PayloadMetadataKeys.ENCODING, b"")
                metadata[PayloadMetadataKeys.ENCODING] = self.BINARY_ENCRYPTED_ENCODING

        return Payload(
            metadata=metadata,
            data=encoded_data,
        )

    async def encode(self, payloads: Iterable[Payload]) -> list[Payload]:
        new_payloads_coroutines = [asyncio.create_task(self._encode(payload)) for payload in payloads]
        encoded_payloads: list[Payload] = await asyncio.gather(*new_payloads_coroutines)
        return encoded_payloads

    async def _decode(self, payload: Payload) -> Payload:
        encoding_bytes = payload.metadata.get(PayloadMetadataKeys.ENCODING, b"")
        if is_custom_encoding_format(encoding_bytes):
            workflow_context, encoding_options, empty = build_info_from_payload_metadata(payload.metadata)
            if not workflow_context.execution_id:  # or not workflow_context.retention_ttl:
                logger.error("[TemporalCodec] Incomplete context for custom encoded payload", context=workflow_context)
                raise ValueError("Incomplete context for custom encoded payload")

            decoded_data: Any = await self.payload_encoder.decode_payload_content(payload.data, encoding_options)
            carried_state: dict[str, Any] = {}
            if payload.metadata.get(PayloadMetadataKeys.HAS_CARRIED_STATE):
                carried = from_json(decoded_data)
                decoded_data, carried_state = to_json(carried["payload"]), carried["carried_state"]

            payload = Payload(
                metadata={PayloadMetadataKeys.ENCODING: CUSTOM_ENCODING_FORMAT.encode()},
                data=PayloadWithContext(
                    context=workflow_context,
                    payload=decoded_data,
                    empty=empty,
                    carried_state=carried_state,
                )
                .model_dump_json()
                .encode(),
            )
        elif PayloadMetadataKeys.ENCODING_OPTIONS in payload.metadata:
            encoding_options = parse_encoding_options(payload.metadata[PayloadMetadataKeys.ENCODING_OPTIONS])
            payload.data = await self.payload_encoder.decode_payload_content(payload.data, encoding_options)
            del payload.metadata[PayloadMetadataKeys.ENCODING_OPTIONS]
            if EncodedPayloadOptions.ENCRYPTED in encoding_options:
                self._restore_original_encoding(payload)
        elif payload.metadata.get(PayloadMetadataKeys.ENCODING) == self.BINARY_ENCRYPTED_ENCODING:
            payload.data = await self.payload_encoder.decode_payload_content(
                payload.data, [EncodedPayloadOptions.ENCRYPTED]
            )
            self._restore_original_encoding(payload)
        elif bool(payload.metadata.get(PayloadMetadataKeys.IS_UNENCODED_MEMO, False)):
            # Allow non-encoded-memos
            pass

        return payload

    def _restore_original_encoding(self, payload: Payload) -> None:
        payload.metadata[PayloadMetadataKeys.ENCODING] = payload.metadata.get(
            PayloadMetadataKeys.ENCODING_ORIGINAL, b""
        )
        del payload.metadata[PayloadMetadataKeys.ENCODING_ORIGINAL]

    async def decode(self, payloads: Iterable[Payload]) -> list[Payload]:
        new_payloads_coroutines = [asyncio.create_task(self._decode(payload)) for payload in payloads]
        decoded_payloads = await asyncio.gather(*new_payloads_coroutines)
        return decoded_payloads
