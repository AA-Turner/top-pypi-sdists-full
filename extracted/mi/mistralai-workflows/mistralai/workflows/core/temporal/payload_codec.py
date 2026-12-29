import asyncio
from contextlib import AsyncExitStack
from types import TracebackType
from typing import Awaitable, Callable, Iterable, Self

from mistralai.extra.workflows import WorkflowEncodingConfig
from mistralai.extra.workflows.encoding import payload_encoder as client_payload_encoder
from mistralai.extra.workflows.encoding.payload_compressor import build_compressor
from mistralai.extra.workflows.encoding.payload_encoder import OffloadedPayloadData, PayloadEncoder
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
    is_custom_encoding_format,
    parse_encoding_options,
    serialize_encoding_options,
)
from mistralai.workflows.core.storage.blob_storage import BlobStorage
from mistralai.workflows.core.temporal.payload_converter import WithContextJSONPayloadConverter
from mistralai.workflows.models import (
    EncodedPayloadOptions,
    PayloadMetadataKeys,
    PayloadWithContext,
)

logger = get_logger(__name__)

_WITH_CONTEXT_CONVERTER = WithContextJSONPayloadConverter()

# Offloaded payloads one encode or decode call transfers at once. botocore pools 10 connections per client.
_MAX_CONCURRENT_TRANSFORMS = 8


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
        self._blob_storage: BlobStorage | None = None
        self._blob_storage_lock = asyncio.Lock()
        self._blob_storage_stack = AsyncExitStack()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the blob storage client that decoding opened."""
        async with self._blob_storage_lock:
            self._blob_storage = None
            stack, self._blob_storage_stack = self._blob_storage_stack, AsyncExitStack()
            await stack.aclose()

    async def _shared_blob_storage(self) -> BlobStorage:
        async with self._blob_storage_lock:
            if self._blob_storage is None:
                offloading_config = self.payload_encoder.offloading_config
                assert offloading_config is not None and offloading_config.storage_config is not None
                # Looked up on the encoder's module, so downloads use the same storage factory as its uploads.
                self._blob_storage = await self._blob_storage_stack.enter_async_context(
                    client_payload_encoder.get_blob_storage(offloading_config.storage_config)
                )
            return self._blob_storage

    async def _decode_content(self, data: bytes, encoding_options: list[EncodedPayloadOptions]) -> bytes:
        offloading_config = self.payload_encoder.offloading_config
        if (
            EncodedPayloadOptions.OFFLOADED not in encoding_options
            or offloading_config is None
            or offloading_config.storage_config is None
        ):
            return await self.payload_encoder.decode_payload_content(data, encoding_options)
        # The encoder's own decode opens a storage client per payload: a worker replaying a history spends
        # most of its workflow task on those. This runs the same steps with one client for the whole worker.
        offloaded = encoding_options.index(EncodedPayloadOptions.OFFLOADED)
        reference = await self.payload_encoder.decode_payload_content(data, encoding_options[offloaded + 1 :])
        blob_storage = await self._shared_blob_storage()
        blob = await blob_storage.get_blob(OffloadedPayloadData.model_validate_json(reference).key)
        return await self.payload_encoder.decode_payload_content(blob, encoding_options[:offloaded])

    async def _encode(self, payload: Payload) -> Payload:
        if payload.metadata.get(PayloadMetadataKeys.IS_UNENCODED_MEMO):
            return payload
        encoding_bytes = payload.metadata.get(PayloadMetadataKeys.ENCODING, b"")
        is_custom_encoded = is_custom_encoding_format(encoding_bytes)
        if is_custom_encoded and PayloadMetadataKeys.EXECUTION_ID not in payload.metadata:
            # A PayloadWithContext JSON document, the form the converter wrote before it wrote the stored one.
            stored = _WITH_CONTEXT_CONVERTER.to_payload(PayloadWithContext.model_validate_json(payload.data))
            assert stored is not None
            payload = stored

        metadata = dict(payload.metadata)
        # Everything coming from activities/signals/queries/updates should be encoded with the custom format, which
        # the converter already writes in its stored form. We still handle other payloads for backward compatibility
        # and to ensure that every data going through the codec will be encrypted properly if needed whatever the
        # format.
        # The encoder reads the context only to name offloaded blobs.
        offloads = is_custom_encoded and self.payload_encoder.offloading_config is not None
        context = build_info_from_payload_metadata(metadata)[0] if offloads else None
        encoded_data, encoding_options = await self.payload_encoder.encode_payload_content(payload.data, context)
        if is_custom_encoded:
            metadata[PayloadMetadataKeys.ENCODING] = CUSTOM_ENCODING_FORMAT.encode()
            metadata[PayloadMetadataKeys.ENCODING_OPTIONS] = serialize_encoding_options(encoding_options)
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
        return await self._map(self._encode, payloads)

    async def _decode(self, payload: Payload) -> Payload:
        encoding_bytes = payload.metadata.get(PayloadMetadataKeys.ENCODING, b"")
        if is_custom_encoding_format(encoding_bytes):
            if not payload.metadata.get(PayloadMetadataKeys.EXECUTION_ID):
                logger.error("[TemporalCodec] Incomplete context for custom encoded payload")
                raise ValueError("Incomplete context for custom encoded payload")
            encoding_options = parse_encoding_options(payload.metadata.get(PayloadMetadataKeys.ENCODING_OPTIONS))
            metadata = dict(payload.metadata)
            metadata[PayloadMetadataKeys.ENCODING] = CUSTOM_ENCODING_FORMAT.encode()
            metadata[PayloadMetadataKeys.ENCODING_OPTIONS] = b""
            payload = Payload(metadata=metadata, data=await self._decode_content(payload.data, encoding_options))
        elif PayloadMetadataKeys.ENCODING_OPTIONS in payload.metadata:
            encoding_options = parse_encoding_options(payload.metadata[PayloadMetadataKeys.ENCODING_OPTIONS])
            payload.data = await self._decode_content(payload.data, encoding_options)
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
        return await self._map(self._decode, payloads)

    async def _map(
        self, transform: Callable[[Payload], Awaitable[Payload]], payloads: Iterable[Payload]
    ) -> list[Payload]:
        payloads = list(payloads)
        # Only offloading waits on I/O. Without it a task per payload costs far more than the transform itself.
        if self.payload_encoder.offloading_config is None or len(payloads) <= 1:
            return [await transform(payload) for payload in payloads]
        semaphore = asyncio.Semaphore(_MAX_CONCURRENT_TRANSFORMS)

        async def bounded(payload: Payload) -> Payload:
            async with semaphore:
                return await transform(payload)

        return list(await asyncio.gather(*(bounded(payload) for payload in payloads)))
