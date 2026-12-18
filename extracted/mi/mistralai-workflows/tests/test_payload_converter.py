from datetime import datetime
from typing import Any

import pytest
import temporalio.api.common.v1
from pydantic import BaseModel, ValidationError
from pydantic_core import to_json

from mistralai.workflows.core.encoding import (
    CUSTOM_ENCODING_FORMAT,
    LEGACY_ENCODING_FORMAT,
    build_temporal_payload_metadata,
)
from mistralai.workflows.core.temporal.payload_converter import (
    LegacyWithContextJSONPayloadConverter,
    MistralWorkflowsPayloadConverter,
    WithContextJSONPayloadConverter,
)
from mistralai.workflows.models import EncodedPayloadOptions, PayloadMetadataKeys, PayloadWithContext, WorkflowContext


class MyModel(BaseModel):
    name: str
    value: int


def _make_payload_with_context(payload_data: Any, encoding: str) -> temporalio.api.common.v1.Payload:
    """Build a Temporal Payload mimicking what the SDK produces.

    The inner payload must be JSON-encoded bytes inside the PayloadWithContext
    wrapper, matching what `from_json()` expects during deserialization.
    """
    context = WorkflowContext(namespace="test-ns", execution_id="test-exec-id")
    pwc = PayloadWithContext(context=context, payload=to_json(payload_data))
    return temporalio.api.common.v1.Payload(
        metadata={PayloadMetadataKeys.ENCODING: encoding.encode()},
        data=pwc.model_dump_json().encode(),
    )


def _make_stored_payload(payload_data: Any, encoding: str) -> temporalio.api.common.v1.Payload:
    """Build a Temporal Payload in the stored form: the context in the metadata, the payload's JSON as the data."""
    context = WorkflowContext(namespace="test-ns", execution_id="test-exec-id")
    metadata = build_temporal_payload_metadata(context, encoding_options=[])
    metadata[PayloadMetadataKeys.ENCODING] = encoding.encode()
    return temporalio.api.common.v1.Payload(metadata=metadata, data=to_json(payload_data))


PAYLOAD_FORMS = pytest.mark.parametrize("make_payload", [_make_payload_with_context, _make_stored_payload])


class TestWithContextJSONPayloadConverter:
    def test_encoding_property(self):
        converter = WithContextJSONPayloadConverter()
        assert converter.encoding == CUSTOM_ENCODING_FORMAT

    def test_to_payload_with_payload_with_context(self):
        context = WorkflowContext(namespace="test-ns", execution_id="test-exec-id")
        pwc = PayloadWithContext(context=context, payload={"name": "test", "value": 42})
        converter = WithContextJSONPayloadConverter()

        result = converter.to_payload(pwc)
        assert result is not None
        assert result.metadata[PayloadMetadataKeys.ENCODING] == CUSTOM_ENCODING_FORMAT.encode()

    def test_to_payload_with_non_payload_with_context(self):
        converter = WithContextJSONPayloadConverter()
        result = converter.to_payload({"not": "a PayloadWithContext"})
        assert result is None

    @PAYLOAD_FORMS
    def test_from_payload_without_type_hint(self, make_payload):
        converter = WithContextJSONPayloadConverter()
        payload = make_payload({"name": "test", "value": 42}, CUSTOM_ENCODING_FORMAT)

        result = converter.from_payload(payload)
        assert isinstance(result, PayloadWithContext)
        assert result.payload == {"name": "test", "value": 42}
        assert result.context.namespace == "test-ns"

    @PAYLOAD_FORMS
    def test_from_payload_with_type_hint(self, make_payload):
        converter = WithContextJSONPayloadConverter()
        payload = make_payload({"name": "test", "value": 42}, CUSTOM_ENCODING_FORMAT)

        result = converter.from_payload(payload, type_hint=MyModel)
        assert isinstance(result, PayloadWithContext)
        assert isinstance(result.payload, MyModel)
        assert result.payload.name == "test"
        assert result.payload.value == 42

    @PAYLOAD_FORMS
    def test_from_payload_null_with_scalar_type_hint_keeps_null(self, make_payload):
        # A null activity result under a non-nullable scalar hint (e.g. the
        # bool-typed internal registration activity on replayed histories)
        # must decode to None, not raise and fail the workflow task.
        converter = WithContextJSONPayloadConverter()
        payload = make_payload(None, CUSTOM_ENCODING_FORMAT)

        result = converter.from_payload(payload, type_hint=bool)
        assert isinstance(result, PayloadWithContext)
        assert result.payload is None

    @PAYLOAD_FORMS
    def test_from_payload_null_with_dict_hint_yields_empty_dict(self, make_payload):
        converter = WithContextJSONPayloadConverter()
        payload = make_payload(None, CUSTOM_ENCODING_FORMAT)

        result = converter.from_payload(payload, type_hint=dict)
        assert result.payload == {}

    @PAYLOAD_FORMS
    def test_from_payload_null_without_type_hint(self, make_payload):
        converter = WithContextJSONPayloadConverter()
        payload = make_payload(None, CUSTOM_ENCODING_FORMAT)

        result = converter.from_payload(payload)
        assert result.payload is None


class TestStoredForm:
    def test_to_payload_writes_the_context_in_metadata_and_the_payload_as_plain_json(self):
        context = WorkflowContext(namespace="test-ns", execution_id="test-exec-id", execution_token="tok")
        pwc = PayloadWithContext(context=context, payload=to_json(MyModel(name="a", value=1)))

        result = WithContextJSONPayloadConverter().to_payload(pwc)

        assert result is not None
        assert result.data == b'{"name":"a","value":1}'
        assert dict(result.metadata) == build_temporal_payload_metadata(context, encoding_options=[])

    @pytest.mark.parametrize("payload", [{"name": "a", "value": 1}, '{"name":"a","value":1}'])
    def test_to_payload_accepts_a_value_or_its_json_text(self, payload):
        context = WorkflowContext(namespace="test-ns", execution_id="test-exec-id")

        result = WithContextJSONPayloadConverter().to_payload(PayloadWithContext(context=context, payload=payload))

        assert result is not None
        assert result.data == b'{"name":"a","value":1}'

    @pytest.mark.parametrize("carried_state", [{}, {"cursor": 3}])
    @pytest.mark.parametrize("empty", [False, True])
    def test_round_trip_keeps_context_empty_flag_and_carried_state(self, carried_state, empty):
        context = WorkflowContext(
            namespace="test-ns",
            execution_id="test-exec-id",
            extensions={"k": "v"},
            continued_run_id="run-prev",
        )
        pwc = PayloadWithContext(
            context=context, payload=to_json({"name": "a", "value": 1}), empty=empty, carried_state=carried_state
        )
        converter = MistralWorkflowsPayloadConverter()

        [result] = converter.from_payloads(converter.to_payloads([pwc]), [MyModel])

        assert result.payload == MyModel(name="a", value=1)
        assert result.context == context
        assert result.empty is empty
        assert result.carried_state == carried_state

    def test_from_payload_refuses_a_payload_the_codec_did_not_decode(self):
        context = WorkflowContext(namespace="test-ns", execution_id="test-exec-id")
        payload = temporalio.api.common.v1.Payload(
            metadata=build_temporal_payload_metadata(context, encoding_options=[EncodedPayloadOptions.ENCRYPTED]),
            data=b"ciphertext",
        )

        with pytest.raises(ValueError, match="no payload codec decoded it"):
            WithContextJSONPayloadConverter().from_payload(payload, type_hint=MyModel)

    @PAYLOAD_FORMS
    def test_from_payload_keeps_python_mode_union_resolution(self, make_payload):
        # JSON-mode validation would resolve this string to a datetime: replays must see what live runs saw.
        payload = make_payload("2024-01-01T00:00:00", CUSTOM_ENCODING_FORMAT)

        result = WithContextJSONPayloadConverter().from_payload(payload, type_hint=datetime | str)

        assert result.payload == "2024-01-01T00:00:00"

    @PAYLOAD_FORMS
    @pytest.mark.parametrize(
        ("value", "type_hint", "expected"),
        [
            (None, type(None), None),
            ({"name": "a", "value": "1"}, MyModel, MyModel(name="a", value=1)),
            ([1, "2"], list[int], [1, 2]),
        ],
    )
    def test_from_payload_validates_against_the_hint(self, make_payload, value, type_hint, expected):
        payload = make_payload(value, CUSTOM_ENCODING_FORMAT)

        assert WithContextJSONPayloadConverter().from_payload(payload, type_hint=type_hint).payload == expected

    @pytest.mark.parametrize(("value", "type_hint"), [(1, type(None)), ({"name": "a"}, MyModel)])
    def test_from_payload_rejects_a_value_its_hint_refuses(self, value, type_hint):
        payload = _make_stored_payload(value, CUSTOM_ENCODING_FORMAT)

        with pytest.raises(ValidationError):
            WithContextJSONPayloadConverter().from_payload(payload, type_hint=type_hint)

    def test_from_payload_validation_errors_surface(self):
        payload = _make_stored_payload({"name": "a"}, CUSTOM_ENCODING_FORMAT)

        with pytest.raises(ValidationError):
            WithContextJSONPayloadConverter().from_payload(payload, type_hint=MyModel)


class TestLegacyWithContextJSONPayloadConverter:
    def test_encoding_property(self):
        converter = LegacyWithContextJSONPayloadConverter()
        assert converter.encoding == LEGACY_ENCODING_FORMAT

    def test_to_payload_always_returns_none(self):
        converter = LegacyWithContextJSONPayloadConverter()
        context = WorkflowContext(namespace="test-ns", execution_id="test-exec-id")
        pwc = PayloadWithContext(context=context, payload={"name": "test"})

        result = converter.to_payload(pwc)
        assert result is None

    def test_from_payload_decodes_legacy_encoding(self):
        converter = LegacyWithContextJSONPayloadConverter()
        payload = _make_payload_with_context({"name": "test", "value": 42}, LEGACY_ENCODING_FORMAT)

        result = converter.from_payload(payload)
        assert isinstance(result, PayloadWithContext)
        assert result.payload == {"name": "test", "value": 42}

    def test_from_payload_with_type_hint(self):
        converter = LegacyWithContextJSONPayloadConverter()
        payload = _make_payload_with_context({"name": "test", "value": 42}, LEGACY_ENCODING_FORMAT)

        result = converter.from_payload(payload, type_hint=MyModel)
        assert isinstance(result, PayloadWithContext)
        assert isinstance(result.payload, MyModel)
        assert result.payload.name == "test"
        assert result.payload.value == 42


class TestMistralWorkflowsPayloadConverter:
    def test_decodes_new_encoding(self):
        converter = MistralWorkflowsPayloadConverter()
        payload = _make_payload_with_context({"name": "test", "value": 1}, CUSTOM_ENCODING_FORMAT)

        result = converter.from_payloads([payload])
        assert len(result) == 1
        assert isinstance(result[0], PayloadWithContext)
        assert result[0].payload == {"name": "test", "value": 1}

    def test_decodes_legacy_encoding(self):
        converter = MistralWorkflowsPayloadConverter()
        payload = _make_payload_with_context({"name": "legacy", "value": 2}, LEGACY_ENCODING_FORMAT)

        result = converter.from_payloads([payload])
        assert len(result) == 1
        assert isinstance(result[0], PayloadWithContext)
        assert result[0].payload == {"name": "legacy", "value": 2}

    def test_encodes_with_new_format_only(self):
        converter = MistralWorkflowsPayloadConverter()
        context = WorkflowContext(namespace="test-ns", execution_id="test-exec-id")
        pwc = PayloadWithContext(context=context, payload={"name": "test"})

        payloads = converter.to_payloads([pwc])
        assert len(payloads) == 1
        assert payloads[0].metadata[PayloadMetadataKeys.ENCODING] == CUSTOM_ENCODING_FORMAT.encode()


class TestPayloadMetadataRoundTrip:
    """build_temporal_payload_metadata <-> build_info_from_payload_metadata."""

    def test_trusted_extensions_round_trips_independently_of_extensions(self):
        from mistralai.workflows.core.encoding.utils import (
            build_info_from_payload_metadata,
            build_temporal_payload_metadata,
        )

        context = WorkflowContext(
            namespace="test-ns",
            execution_id="test-exec-id",
            extensions={"mistralai": {"connectors": {"bindings": [{"credentials_name": "caller"}]}}},
            trusted_extensions={"mistralai": {"resolved_connectors": {"bindings": [{"connector_name": "github"}]}}},
        )

        metadata = build_temporal_payload_metadata(context, encoding_options=[])
        restored, _, _ = build_info_from_payload_metadata(metadata)

        assert restored.extensions == context.extensions
        assert restored.trusted_extensions == context.trusted_extensions
        # Distinct metadata keys — the two channels never bleed into each other.
        assert PayloadMetadataKeys.EXTENSIONS in metadata
        assert PayloadMetadataKeys.TRUSTED_EXTENSIONS in metadata
        assert metadata[PayloadMetadataKeys.EXTENSIONS] != metadata[PayloadMetadataKeys.TRUSTED_EXTENSIONS]

    def test_absent_trusted_extensions_defaults_to_empty(self):
        from mistralai.workflows.core.encoding.utils import (
            build_info_from_payload_metadata,
            build_temporal_payload_metadata,
        )

        context = WorkflowContext(namespace="test-ns", execution_id="test-exec-id")
        metadata = build_temporal_payload_metadata(context, encoding_options=[])

        assert PayloadMetadataKeys.TRUSTED_EXTENSIONS not in metadata
        restored, _, _ = build_info_from_payload_metadata(metadata)
        assert restored.trusted_extensions == {}
