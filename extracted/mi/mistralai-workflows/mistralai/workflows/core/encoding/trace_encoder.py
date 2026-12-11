import json
import re

from mistralai.extra.workflows.encoding import (
    PayloadEncoder,
    PayloadEncryptionConfig,
    PayloadEncryptionMode,
)
from mistralai.extra.workflows.encoding.models import EncryptableFieldTypes

ENCRYPTED_TRACE_DATA = "**ENCRYPTED**"

_MARKERS = tuple(field_type.value for field_type in EncryptableFieldTypes)
# JSON can spell a character of a marker as a \u escape. Standard encoders never do, so a payload that does is
# scanned in full rather than trusted to hold no marker.
_ESCAPED_MARKER_CHARACTER = re.compile(
    "|".join(re.escape(f"\\u{ord(character):04x}") for character in sorted(set("".join(_MARKERS)))), re.IGNORECASE
)


def may_hold_encrypted_fields(data: str) -> bool:
    return any(marker in data for marker in _MARKERS) or _ESCAPED_MARKER_CHARACTER.search(data) is not None


class TraceEncoder:
    """Temporal-specific encoder for masking encrypted data in traces."""

    def __init__(
        self,
        encryption_config: PayloadEncryptionConfig | None = None,
    ) -> None:
        self.encryption_config = encryption_config

    @property
    def masks_all_data(self) -> bool:
        return self.encryption_config is not None and self.encryption_config.mode == PayloadEncryptionMode.FULL

    def encode_trace_data(self, data: str) -> str:
        if self.encryption_config is None:
            return data

        if self.masks_all_data:
            return ENCRYPTED_TRACE_DATA

        if self.encryption_config.mode == PayloadEncryptionMode.PARTIAL:
            if not may_hold_encrypted_fields(data):
                return data
            try:
                obj = json.loads(data)
            except json.decoder.JSONDecodeError:
                return data
            encrypted_fields = PayloadEncoder._extract_encrypted_fields(obj)
            for encrypted_field in encrypted_fields:
                encrypted_field["data"] = ENCRYPTED_TRACE_DATA
            return json.dumps(obj)

        return data
