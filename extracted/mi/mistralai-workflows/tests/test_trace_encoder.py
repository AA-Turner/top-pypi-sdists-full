import json
from unittest.mock import patch

import pytest
from mistralai.extra.workflows.encoding import PayloadEncryptionConfig, PayloadEncryptionMode
from pydantic import BaseModel

from mistralai.workflows.core.encoding.trace_encoder import ENCRYPTED_TRACE_DATA, TraceEncoder
from mistralai.workflows.core.tracing._temporal_tracing_interceptor import TraceDataSerializer

PARTIAL = TraceEncoder(PayloadEncryptionConfig(mode=PayloadEncryptionMode.PARTIAL))
FULL = TraceEncoder(PayloadEncryptionConfig(mode=PayloadEncryptionMode.FULL))


class _NeverBuilt(BaseModel):
    """Forward reference that is never resolved, so serializing an instance raises."""

    later: "_DefinedAfterwards"


class _DefinedAfterwards(BaseModel):
    value: int = 1


class TestPartialTraceEncoding:
    def test_masks_encrypted_fields(self) -> None:
        data = json.dumps({"token": {"field_type": "__encrypted_str__", "data": "secret"}, "name": "plain"})

        masked = json.loads(PARTIAL.encode_trace_data(data))

        assert masked == {"token": {"field_type": "__encrypted_str__", "data": ENCRYPTED_TRACE_DATA}, "name": "plain"}

    @pytest.mark.parametrize("escaped_underscore", ["\\u005f", "\\u005F"])
    def test_masks_a_marker_spelled_with_escapes(self, escaped_underscore: str) -> None:
        marker = "__encrypted_str__".replace("_", escaped_underscore)
        data = '{"token": {"field_type": "' + marker + '", "data": "secret"}}'

        assert "secret" not in PARTIAL.encode_trace_data(data)

    @pytest.mark.parametrize(
        "data",
        [
            '{"name":"plain","nested":[{"a":1},{"b":"text"}]}',
            '{"text":"caf\\u00e9 \\u001b[0m"}',
            "not json",
        ],
    )
    def test_returns_data_without_a_marker_as_is(self, data: str) -> None:
        assert PARTIAL.encode_trace_data(data) == data


class TestFullTraceEncoding:
    @pytest.mark.parametrize(
        ("encoder", "masks_all_data"),
        [(TraceEncoder(None), False), (PARTIAL, False), (FULL, True)],
    )
    def test_masks_all_data_only_in_full_mode(self, encoder: TraceEncoder, masks_all_data: bool) -> None:
        assert encoder.masks_all_data is masks_all_data
        assert (encoder.encode_trace_data('{"a": 1}') == ENCRYPTED_TRACE_DATA) is masks_all_data

    def test_serializer_masks_without_serializing(self) -> None:
        unserializable = _NeverBuilt.model_construct(later=_DefinedAfterwards())

        with patch.object(TraceDataSerializer, "_trace_encoder", FULL):
            assert TraceDataSerializer().serialize([unserializable]) == ENCRYPTED_TRACE_DATA
