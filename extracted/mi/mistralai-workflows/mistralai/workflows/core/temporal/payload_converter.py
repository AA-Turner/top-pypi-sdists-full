import types
from typing import Any, Type, Union, get_args, get_origin

import temporalio.api.common.v1
from pydantic import BaseModel, TypeAdapter, ValidationError
from pydantic_core import from_json, to_json
from temporalio.contrib.pydantic import PydanticJSONPlainPayloadConverter
from temporalio.converter import (
    CompositePayloadConverter,
    DefaultPayloadConverter,
    EncodingPayloadConverter,
    JSONPlainPayloadConverter,
)

from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core.encoding import (
    CUSTOM_ENCODING_FORMAT,
    LEGACY_ENCODING_FORMAT,
    build_info_from_payload_metadata,
    build_temporal_payload_metadata,
)
from mistralai.workflows.models import PayloadMetadataKeys, PayloadWithContext

logger = get_logger(__name__)


class WithContextJSONPayloadConverter(EncodingPayloadConverter):
    """Custom payload converter for the "json/wf_v1" encoding format.

    Handles PayloadWithContext values: deserializes the inner payload
    to the requested type hint, while preserving the surrounding context.
    Workers unwrap the payload before forwarding it to the activity.

    It writes the stored form: the context in the metadata and the payload's JSON as the data, so the
    payload's JSON is written and parsed once. The codec only encodes that data. It still reads the older
    form, a PayloadWithContext JSON document.
    """

    @property
    def encoding(self) -> str:
        return CUSTOM_ENCODING_FORMAT

    def _allows_none(self, type_hint: Type | None) -> bool:
        if type_hint is None:
            return True
        if type_hint is type(None):
            return True
        if get_origin(type_hint) is Union:
            return type(None) in get_args(type_hint)
        if isinstance(type_hint, types.UnionType):
            return type(None) in type_hint.__args__
        return False

    def _null_payload(self, type_hint: Type) -> Any:
        # A null payload is a real None value (e.g. a `-> None` activity result). Substitute {} only when the
        # hint accepts it; a scalar hint keeps None instead of failing validation.
        try:
            return TypeAdapter(type_hint).validate_python({})
        except ValidationError:
            return None

    def _validate_python(self, value: Any, type_hint: Type | None) -> Any:
        if type_hint is None:
            return value
        if value is None and not self._allows_none(type_hint):
            return self._null_payload(type_hint)
        if value is None and type_hint is types.NoneType:
            return None
        if isinstance(type_hint, type) and issubclass(type_hint, BaseModel):
            # Same validation as a TypeAdapter, without building one: in the workflow sandbox that costs far more.
            return type_hint.model_validate(value)
        return TypeAdapter(type_hint).validate_python(value)

    def from_payload(
        self,
        payload: temporalio.api.common.v1.Payload,
        type_hint: Type | None = None,
    ) -> Any:
        if PayloadMetadataKeys.EXECUTION_ID not in payload.metadata:
            return self._from_wrapped_payload(payload, type_hint)

        context, encoding_options, empty = build_info_from_payload_metadata(payload.metadata)
        if encoding_options:
            raise ValueError(f"Payload still encoded ({encoding_options}): no payload codec decoded it")
        if payload.metadata.get(PayloadMetadataKeys.HAS_CARRIED_STATE):
            carried = from_json(payload.data)
            return PayloadWithContext(
                context=context,
                payload=self._validate_python(carried["payload"], type_hint),
                empty=empty,
                carried_state=carried["carried_state"],
            )
        return PayloadWithContext(
            context=context, payload=self._validate_python(from_json(payload.data), type_hint), empty=empty
        )

    def _from_wrapped_payload(self, payload: temporalio.api.common.v1.Payload, type_hint: Type | None) -> Any:
        try:
            payload_with_context = PayloadWithContext.model_validate_json(payload.data)
        except ValueError:
            return None
        payload_with_context.payload = self._validate_python(from_json(payload_with_context.payload), type_hint)
        return payload_with_context

    def to_payload(self, value: Any) -> temporalio.api.common.v1.Payload | None:
        if not isinstance(value, PayloadWithContext):
            return None
        data = _to_json_bytes(value.payload)
        metadata = build_temporal_payload_metadata(value.context, [], value.empty)
        if value.carried_state:
            # Both stay JSON objects so that partial encryption still finds their encrypted fields.
            data = to_json({"payload": from_json(data), "carried_state": value.carried_state})
            metadata[PayloadMetadataKeys.HAS_CARRIED_STATE] = b"true"
        return temporalio.api.common.v1.Payload(metadata=metadata, data=data)


def _to_json_bytes(payload: Any) -> bytes:
    """The payload's JSON: the interceptors hand it already serialized, as bytes or str."""
    if isinstance(payload, bytes):
        return payload
    if isinstance(payload, str):
        return payload.encode()
    return to_json(payload)


class LegacyWithContextJSONPayloadConverter(WithContextJSONPayloadConverter):
    """Read-only converter for the legacy "json/abraxas_v1" encoding.

    Supports decoding payloads created with the old encoding format,
    but always returns None from to_payload to prevent creating new
    payloads with the legacy encoding.
    """

    @property
    def encoding(self) -> str:
        return LEGACY_ENCODING_FORMAT

    def to_payload(self, value: Any) -> temporalio.api.common.v1.Payload | None:
        return None


class MistralWorkflowsPayloadConverter(CompositePayloadConverter):
    def __init__(self) -> None:
        converters: list[EncodingPayloadConverter] = []
        for converter in DefaultPayloadConverter.default_encoding_payload_converters:
            if isinstance(converter, JSONPlainPayloadConverter):
                converters.extend(
                    [
                        WithContextJSONPayloadConverter(),
                        LegacyWithContextJSONPayloadConverter(),
                        PydanticJSONPlainPayloadConverter(),
                    ]
                )
            else:
                converters.append(converter)

        super().__init__(*converters)
